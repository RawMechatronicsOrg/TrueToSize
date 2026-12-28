"""The part cut into small cubes, and the one tool under it: where parallel lines pass through a mesh."""
import numpy as np
from scipy import ndimage

from mesh import PartError, facing, finer

BOX, FULL = 700_000, 120_000   # voxels in the box round the part and in the part, about
LONGEST, FINEST = 400, 0.4     # most voxels along one side of the box, and the least side of one, mm
MOST, FEWEST = 20_000_000, 200 # more voxels do not fit into the memory, with fewer nothing can be said
CUT = 4                        # samples of a voxel along each axis
LITTLE = 0.05                  # least share of plastic in a voxel that has any
WALL = 3                       # voxels: a thinner wall does not bend as it should


def spread(count):
    """For counts 2, 0, 3: the owners 0 0 2 2 2 and the places 0 1 0 1 2 within each."""
    owner = np.repeat(np.arange(len(count)), count)
    return owner, np.arange(len(owner)) - np.repeat(np.cumsum(count) - count, count)


def crossings(t, n):
    """Where the lines x = 0..n[0]-1, y = 0..n[1]-1 along z pass through triangles t, in steps of these lines: x, y, z, number of the triangle."""
    t = t + [1.3e-4, 0.7e-4, 0]                                     # no line runs exactly along an edge
    low, high = np.ceil(t[..., 1].min(1)).clip(0), np.floor(t[..., 1].max(1)).clip(None, n[1] - 1)
    k, y = spread((high - low + 1).clip(0).astype(int))             # every triangle, row by row
    y = y + low[k]
    a, b = t[k], np.roll(t, -1, 1)[k]
    over = (a[..., 1] <= y[:, None]) != (b[..., 1] <= y[:, None])
    slope = (b[..., 0] - a[..., 0]) / np.where(over, b[..., 1] - a[..., 1], 1)
    x = a[..., 0] + (y[:, None] - a[..., 1]) * slope
    some = over.any(1)
    left = np.ceil(np.where(over, x, np.inf).min(1)[some]).clip(0)
    right = np.ceil(np.where(over, x, -np.inf).max(1)[some]).clip(None, n[0]) - 1
    row, x = spread((right - left + 1).clip(0).astype(int))
    k, y, x = k[some][row], y[some][row], x + left[row]
    a = t[k, 0]
    c = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[k]
    z = a[:, 2] - (c[:, 0] * (x - a[:, 0]) + c[:, 1] * (y - a[:, 1])) / np.where(c[:, 2] == 0, 1, c[:, 2])
    return x.astype(int), y.astype(int), z.clip(t[..., 2].min(1)[k], t[..., 2].max(1)[k]), k


def inside(t, n):
    """Which of the points 0..n-1 (in steps) lie inside the mesh: counted along z, into the part and out of it."""
    x, y, z, k = crossings(t, n)
    up = np.sign(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2])[k]
    deep = np.zeros((n[0], n[1], n[2] + 1), np.int8)
    np.add.at(deep, (x, y, np.ceil(z).clip(0, n[2]).astype(int)), -up.astype(np.int8))
    return np.cumsum(deep, 2, dtype=np.int8)[..., :-1] != 0


class Voxels:
    """lo, h: corner of the grid and side of a voxel, mm; share: how much of each voxel is plastic; doubt: how much of the part is uncertain
    because the mesh is not closed; thin: how much of the surface belongs to walls thinner than WALL voxels."""

    def __init__(self, mesh, h=None):
        p = mesh.t.reshape(-1, 3)
        low, size = p.min(0), np.ptp(p, 0)
        self.h = h or max((size.prod() / BOX) ** (1 / 3), (mesh.cm3 * 1e3 / FULL) ** (1 / 3), size.max() / LONGEST, FINEST)
        n = np.ceil(size / self.h - 1e-6).clip(1)
        if n.prod() > MOST:
            raise PartError(f"voxels of {self.h:g} mm are too small for this part: it would take {n.prod():.0e} of them")
        n = n.astype(int)
        self.lo = low - (n * self.h - size) / 2
        t = (mesh.t - self.lo) / self.h * CUT - 0.5
        full, self.doubt = inside(t, n * CUT), 0.0
        if mesh.open:                                               # a hole misleads the lines through it: let three directions vote
            votes = full.astype(np.int8)
            for turn in ([1, 2, 0], [2, 0, 1]):
                votes += inside(t[..., turn], n[turn] * CUT).transpose(np.argsort(turn))
            full = votes > 1
            self.doubt = ((votes == 1) | (votes == 2)).sum() / max(full.sum(), 1)
        share = full.reshape(n[0], CUT, n[1], CUT, n[2], CUT).mean((1, 3, 5), dtype=np.float32)
        self.share = np.where(share > 0, share.clip(LITTLE), 0)
        if (share > 0).sum() < FEWEST:
            raise PartError(f"the part is too small, {' x '.join(f'{s:.3g}' for s in size)} mm. An STL file is read in mm: if it was made in inches "
                            "or metres, scale it by 25.4 or by 1000 first")
        skin = finer(mesh.t, 1.5 * self.h)
        way, area = facing(skin)
        deep = np.floor((skin.mean(1) - WALL * self.h * way - self.lo) / self.h * CUT).astype(int)
        within = ((deep >= 0) & (deep < full.shape)).all(1)
        within[within] = full[tuple(deep[within].T)]
        self.thin = area[~within].sum() / area.sum()

    def nodes(self, t):
        """The nodes (corners of voxels) nearest to the surface of the triangles t, as a mask."""
        n = np.array(self.share.shape) + 1
        t = (t - self.lo) / self.h
        found = [t.reshape(-1, 3)]
        for turn in ([0, 1, 2], [1, 2, 0], [2, 0, 1]):              # lines half a voxel apart along each axis
            x, y, z, _ = crossings(2 * t[..., turn], 2 * n[turn])
            found.append(np.stack([x, y, z], 1)[:, np.argsort(turn)] / 2)
        mask = np.zeros(n, bool)
        mask[tuple(np.rint(np.concatenate(found)).astype(int).clip(0, n - 1).T)] = True
        return mask


def corners(mask):
    """How many corners of each voxel are in a mask of nodes."""
    return sum(mask[i:mask.shape[0] - 1 + i, j:mask.shape[1] - 1 + j, k:mask.shape[2] - 1 + k].astype(np.int8)
               for i in (0, 1) for j in (0, 1) for k in (0, 1))


def working(share, held, pulled):
    """The voxels of the pieces that hang together with both a held and a pulled face."""
    piece, count = ndimage.label(share > 0)
    both = [np.bincount(piece[corners(m) > 0], minlength=count + 1) > 0 for m in (held, pulled)]
    both = both[0] & both[1]
    both[0] = False
    return both[piece]
