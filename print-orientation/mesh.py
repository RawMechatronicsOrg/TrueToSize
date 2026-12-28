"""The part as a mesh: reading and writing STL files, its smooth faces and the sides it can stand on. Units: mm."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import ConvexHull

COPLANAR, SMOOTH = 1.0, 30.0 # degrees between two triangles up to which they are one flat region, and up to which they join smoothly
FLAT, WIDER = 0.003, 3.0     # a flat face has at least this share of the surface, and is so many times larger than all that joins it smoothly
HOLE, SMALL = 61.0, 0.1      # the sides of a hole meet at less than this, degrees, and none has more than this share of the surface
WHOLE, SPOT = 0.4, 0.08      # of a face that is not flat and has more than this share of the surface a spot of this share of the diagonal is taken
SIDES, LEAST = 12, 0.02      # how many flat sides are tried, and the least share of the hull's surface that one has
SAME = 2.0                   # degrees between two sides of the hull that count as one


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
            t = np.array([line.split()[1:4] for line in data.splitlines() if line.strip().lower().startswith(b"vertex")], float).reshape(-1, 3, 3)
        except ValueError:
            t = np.zeros((0, 3, 3))
    if not len(t) or not np.isfinite(t).all():
        raise PartError(f"{path} is not an STL file that can be read")
    return t.astype(float)


def write_stl(path, t):
    out = np.zeros(len(t), np.dtype([("n", "<f4", 3), ("t", "<f4", (3, 3)), ("end", "<u2")]))
    out["n"], out["t"] = facing(t)[0], t
    with open(path, "wb") as f:
        f.write(b"print orientation".ljust(80) + len(t).to_bytes(4, "little") + out.tobytes())


def facing(t):
    """The way each triangle looks and its area."""
    c = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    twice = np.linalg.norm(c, axis=1)
    return c / twice[:, None].clip(1e-30), twice / 2


def finer(t, longest):
    """The same surface in triangles with no side longer than this."""
    done = []
    while len(t):
        side = np.linalg.norm(np.roll(t, -1, 1) - t, axis=2)
        long, k = side.max(1) > longest, side.argmax(1)[:, None, None]
        done.append(t[~long])
        a, b, c = (np.take_along_axis(t, (k + i) % 3, 1)[long, 0] for i in range(3))
        t = np.concatenate([np.stack([a, (a + b) / 2, c], 1), np.stack([(a + b) / 2, b, c], 1)])
    return np.concatenate(done)


def joined(pairs, count):
    """Number of the connected piece of each of count things, of which these pairs hang together."""
    return connected_components(coo_matrix((np.ones(pairs.shape[1]), tuple(pairs)), (count, count)), False)[1]


def outward(t, corner):
    """Turns every shell that is inside out, as a mirrored body often is. One that lies in a larger one is the wall of a hollow and stays."""
    shell = joined(np.stack([corner[:, :2].ravel(), corner[:, 1:].ravel()]), corner.max() + 1)[corner[:, 0]]
    low, high = np.full((shell.max() + 1, 3), np.inf), np.full((shell.max() + 1, 3), -np.inf)
    np.minimum.at(low, shell, t.min(1))
    np.maximum.at(high, shell, t.max(1))
    a, b, c = (t - ((low + high) / 2)[shell][:, None]).swapaxes(0, 1)
    volume = np.bincount(shell, (a * np.cross(b, c)).sum(1))
    turn = np.full(len(volume), volume.sum() < 0)                                   # a hollow part may be inside out as a whole
    volume *= np.where(turn, -1, 1)
    for k in np.flatnonzero(volume < 0):
        turn[k] ^= not ((abs(volume) > -volume[k]) & (low < low[k]).all(1) & (high > high[k]).all(1)).any()
    order = np.where(turn[shell][:, None], [2, 1, 0], [0, 1, 2])
    return np.take_along_axis(t, order[:, :, None], 1), np.take_along_axis(corner, order, 1)


def frame(up):
    """Rotation whose columns are x and y of the plate and the build direction: points @ frame(up) lie as they are printed."""
    d = np.asarray(up, float) / np.linalg.norm(up)
    e = np.cross(np.eye(3)[np.argmin(np.abs(d))], d)
    e /= np.linalg.norm(e)
    return np.stack([e, np.cross(d, e), d], 1)


class Mesh:
    """t: triangles; n: their normals; area; face: number of the face of each; flat: whether that is a flat one; cm3: volume;
    middle: centre of mass; open: edges without a partner."""

    def __init__(self, t):
        size = np.ptp(t.reshape(-1, 3), 0)
        self.diagonal = np.linalg.norm(size)
        if not size.min() > 0:
            raise PartError("the part is flat, it has no volume")
        place = np.round((t.reshape(-1, 3) - t[0, 0]) / self.diagonal * 1e6).astype(np.int64)
        corner = np.unique(place, axis=0, return_inverse=True)[1].reshape(-1, 3)
        whole = (corner != np.roll(corner, -1, 1)).all(1)
        self.t, corner = outward(t[whole], corner[whole])
        self.n, self.area = facing(self.t)
        centre = t.reshape(-1, 3).min(0) + size / 2                                 # far from the part a hole in its surface would weigh too much
        q = self.t - centre
        six = (q[:, 0] * np.cross(q[:, 1], q[:, 2])).sum(1)
        self.cm3, self.middle = abs(six.sum()) / 6e3, (six @ q.sum(1)) / 4 / (six.sum() or 1) + centre

        a, b = corner.ravel(), np.roll(corner, -1, 1).ravel()                       # every edge, from corner to corner
        edge = np.minimum(a, b) * (corner.max() + 1) + np.maximum(a, b)
        order = np.argsort(edge, kind="stable")
        start = np.flatnonzero(np.diff(edge[order], prepend=-1))
        count = np.diff(start, append=len(edge))
        self.open = int((np.add.reduceat(np.sign(b - a)[order], start) != 0).sum())
        two = np.stack([order[start[count == 2] + k] for k in (0, 1)])               # the two sides of every edge between two triangles
        across = np.full(len(edge), -1)
        across[two[0]], across[two[1]] = two[1] // 3, two[0] // 3
        self._faces(two // 3, self._regions(across.reshape(-1, 3)))

    def _faces(self, two, region):
        """The faces: flat regions, and between them all that is smooth and hangs together. two: triangles side by side."""
        lean, whole = np.einsum("ij,ij->i", *self.n[two]), self.area.sum()
        size, beside = np.bincount(region, self.area), np.zeros(region.max() + 1)
        smooth = lean > np.cos(np.radians(SMOOTH))
        other = two[:, smooth & (region[two[0]] != region[two[1]])]
        np.maximum.at(beside, region[other], size[region[other[::-1]]])
        flat = ((size >= FLAT * whole) & (size >= WIDER * beside))[region]
        face = joined(two[:, (smooth & ~flat[two].any(0)) | (region[two[0]] == region[two[1]])], len(region))
        # a hole with few sides is one face too: small faces that meet in inner edges and close to a ring, so that together they look nowhere
        size, middle = np.bincount(face, self.area), self.t.mean(1)
        inner = (self.n[two[0]] * (middle[two[1]] - middle[two[0]])).sum(1) > 0
        edge = face[two[:, inner & (lean > np.cos(np.radians(HOLE))) & (size[face[two]] < SMALL * whole).all(0)]]
        ring = joined(edge, len(size))[face]
        look = np.stack([np.bincount(ring, self.area * n) for n in self.n.T], 1)
        closed = (np.linalg.norm(look, axis=1) < 0.05 * np.bincount(ring, self.area))[ring]
        self.face, self.flat = np.where(closed, len(size) + ring, face), flat & ~closed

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
        """The face that a point stands for, as triangles; of a sculpted shape a spot of it, as small pieces of triangles."""
        far = self.distance(p)
        first = int(np.argmin(far))
        if far[first] > self.diagonal / 5:
            raise PartError(f"the point {', '.join(f'{x:g}' for x in p)} is {far[first]:.0f} mm away from the part")
        face = self.face == self.face[first]
        if self.flat[first] or self.area[face].sum() <= WHOLE * self.area.sum():
            return self.t[face]
        t = finer(self.t[face], self.diagonal / 100)
        far = np.linalg.norm(t.mean(1) - p, axis=1)
        far[facing(t)[0] @ self.n[first] <= 0] = np.inf                             # the other side of a thin wall
        return t[far <= max(SPOT * self.diagonal, far.min())]

    def pick_all(self, points):
        """The faces that several points stand for, each triangle once."""
        return np.unique(np.concatenate([self.pick(p) for p in points]), axis=0)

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
