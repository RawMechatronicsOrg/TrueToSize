"""The part as a mesh: reading and writing STL files, its smooth faces and the sides it can stand on. Units: mm."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import ConvexHull

COPLANAR, SMOOTH = 1.0, 30.0 # degrees between two triangles up to which they are one flat region, and up to which they join smoothly
FLAT, WIDER = 0.003, 3.0     # a flat face has at least this share of the surface, and is so many times larger than all that joins it smoothly
WHOLE, SPOT = 0.4, 0.08      # a face with more than this share of the surface is cut down to a spot of this share of the diagonal
SIDES, LEAST = 12, 0.02      # how many flat sides are tried, and the least share of the hull's surface that one has
SAME = 3.0                   # degrees between two sides of the hull that count as one


class PartError(Exception):
    """Something is wrong with the file or the setup; the text is for the person who runs the program."""


def read_stl(path):
    """The triangles of an STL file, binary or text: (triangles, 3 corners, xyz)."""
    data = open(path, "rb").read()
    count = int.from_bytes(data[80:84], "little")
    if len(data) > 84 and count and len(data) >= 84 + 50 * count:
        t = np.frombuffer(data, np.uint8, 50 * count, 84).reshape(count, 50)[:, 12:48].copy().view("<f4").reshape(-1, 3, 3)
    else:
        try:
            t = np.array([line.split()[1:4] for line in data.splitlines() if line.strip().startswith(b"vertex")], float).reshape(-1, 3, 3)
        except ValueError:
            t = np.zeros((0, 3, 3))
    if not len(t) or not np.isfinite(t).all():
        raise PartError(f"{path} is not an STL file that can be read")
    return t.astype(float)


def write_stl(path, t):
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True).clip(1e-30)
    out = np.zeros(len(t), np.dtype([("n", "<f4", 3), ("t", "<f4", (3, 3)), ("end", "<u2")]))
    out["n"], out["t"] = n, t
    with open(path, "wb") as f:
        f.write(b"print orientation".ljust(80) + len(t).to_bytes(4, "little") + out.tobytes())


def frame(up):
    """Rotation whose columns are x and y of the plate and the build direction: points @ frame(up) lie as they are printed."""
    d = np.asarray(up, float) / np.linalg.norm(up)
    e = np.cross(np.eye(3)[np.argmin(np.abs(d))], d)
    e /= np.linalg.norm(e)
    return np.stack([e, np.cross(d, e), d], 1)


class Mesh:
    """t: triangles; n: their normals; area; face: number of the face of each; cm3: volume; middle: centre of mass; open: edges without a partner."""

    def __init__(self, t):
        size = np.ptp(t.reshape(-1, 3), 0)
        if min(size) <= 0:
            raise PartError("the part is flat, it has no volume")
        self.diagonal = np.linalg.norm(size)
        corner = np.unique(np.round(t.reshape(-1, 3) / self.diagonal * 1e6).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1, 3)
        cross = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        volume = np.einsum("ij,ij->", t[:, 0] - t[0, 0], cross) / 6
        if volume < 0:                                                              # inside out
            t, corner, cross = t[:, ::-1], corner[:, ::-1], -cross
        self.middle = np.einsum("ij,ij,ik->k", t[:, 0] - t[0, 0], cross, t.sum(1) + t[0, 0] - 4 * t[0, 0]) / 24 / abs(volume) + t[0, 0]
        twice = np.linalg.norm(cross, axis=1)
        self.t, self.area, self.n, self.cm3 = t, twice / 2, cross / twice[:, None].clip(1e-30), abs(volume) / 1e3

        a, b = corner.ravel(), np.roll(corner, -1, 1).ravel()                       # every edge, from corner to corner
        edge = np.minimum(a, b) * (corner.max() + 1) + np.maximum(a, b)
        order = np.argsort(edge, kind="stable")
        start = np.flatnonzero(np.diff(edge[order], prepend=-1))
        count = np.diff(start, append=len(edge))
        self.open = int((np.add.reduceat(np.sign(b - a)[order], start) != 0).sum())
        two = np.stack([order[start[count == 2] + k] for k in (0, 1)])               # the two sides of every edge between two triangles
        across = np.full(len(edge), -1)
        across[two[0]], across[two[1]] = two[1] // 3, two[0] // 3
        region = self._regions(across.reshape(-1, 3))
        two = two // 3
        two = two[:, np.einsum("ij,ij->i", *self.n[two]) > np.cos(np.radians(SMOOTH))]
        size, beside = np.bincount(region, self.area), np.zeros(region.max() + 1)
        other = two[:, region[two[0]] != region[two[1]]]
        np.maximum.at(beside, region[other], size[region[other[::-1]]])
        flat = ((size >= FLAT * self.area.sum()) & (size >= WIDER * beside))[region]
        self.pairs = two[:, ~flat[two].any(0) | (region[two[0]] == region[two[1]])]
        self.face = self._joined(np.ones(len(t), bool))

    def _regions(self, across):
        """Number of the flat region of each triangle: from the largest triangle on, over the edges to all that look the same way as the first."""
        same, n, across = np.cos(np.radians(COPLANAR)), self.n.tolist(), across.tolist()
        region = [-1] * len(n)
        for first in np.argsort(-self.area).tolist():
            if region[first] < 0:
                region[first], (x, y, z), edge = first, n[first], [first]
                while edge:
                    for k in across[edge.pop()]:
                        if k >= 0 and region[k] < 0 and n[k][0] * x + n[k][1] * y + n[k][2] * z > same:
                            region[k] = first
                            edge.append(k)
        return np.unique(region, return_inverse=True)[1]

    def _joined(self, use):
        """Number of the connected piece of each triangle, over the edges inside of faces and between the triangles in use."""
        one, two = self.pairs[:, use[self.pairs].all(0)]
        return connected_components(coo_matrix((np.ones(len(one)), (one, two)), (len(use), len(use))), False)[1]

    def distance(self, p):
        """From a point to every triangle."""
        a, b, c = self.t.swapaxes(0, 1) - np.asarray(p, float)
        inside, best = np.ones(len(a), bool), np.full(len(a), np.inf)
        for u, v in ((a, b), (b, c), (c, a)):
            e = v - u
            s = (-(u * e).sum(1) / (e * e).sum(1).clip(1e-30)).clip(0, 1)
            best = np.minimum(best, np.linalg.norm(u + s[:, None] * e, axis=1))
            inside &= (np.cross(e, -u) * self.n).sum(1) >= 0
        return np.where(inside & (self.area > 0), np.abs((a * self.n).sum(1)), best)

    def pick(self, p):
        """The triangles of the face that a point stands for."""
        far = self.distance(p)
        first = int(np.argmin(far))
        if far[first] > self.diagonal / 5:
            raise PartError(f"the point {list(p)} is {far[first]:.0f} mm away from the part")
        face = self.face == self.face[first]
        if self.area[face].sum() > WHOLE * self.area.sum():
            face &= np.linalg.norm(self.t.mean(1) - p, axis=1) < SPOT * self.diagonal
            face[first] = True
            joined = self._joined(face)
            face &= joined == joined[first]
        return np.flatnonzero(face)

    def sides(self):
        """Build directions in which the part stands on a flat side of its convex hull, the largest side first."""
        p = self.t.reshape(-1, 3)
        hull = ConvexHull(p)
        a, b, c = p[hull.simplices].swapaxes(0, 1)
        area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
        plane, which = np.unique(np.round(hull.equations[:, :3], 4), axis=0, return_inverse=True)
        plane, area = plane / np.linalg.norm(plane, axis=1, keepdims=True), np.bincount(which.ravel(), area)
        left, found = np.ones(len(area), bool), []
        for k in np.argsort(-area):
            if left[k]:
                near = left & (plane @ plane[k] > np.cos(np.radians(SAME)))
                left &= ~near
                found.append((area[near].sum(), k))
        found = sorted(found, reverse=True)[:SIDES]
        return -np.array([plane[k] for size, k in found if size > LEAST * area.sum()]).reshape(-1, 3)
