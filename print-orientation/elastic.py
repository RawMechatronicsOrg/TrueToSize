"""How the held and loaded part deforms: linear elasticity on voxels, solved by conjugate gradients with a multigrid preconditioner.

Every voxel is a brick with 8 nodes, softer by the share of plastic in it. Held nodes stay where they are; the pulled ones move together
as one rigid body, whose three shifts and three turns are unknowns like the others. N, mm, MPa.
"""
import numpy as np
from scipy import linalg, sparse

E, NU = 3500.0, 0.36
CORNERS = np.array([(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)])
EXACT, COARSEST = 1e-5, 1500   # the residual to stop at, and the number of unknowns that are solved at once


def strain_matrix(at):
    """Strain (xx yy zz xy yz zx) of a brick of side 1 from its 24 displacements, at a point in -1..1."""
    B, s = np.zeros((6, 24)), 2 * CORNERS - 1
    for a in range(8):
        f = 1 + s[a] * at
        x, y, z = s[a] * [f[1] * f[2], f[0] * f[2], f[0] * f[1]] / 4
        B[:, 3 * a:3 * a + 3] = [[x, 0, 0], [0, y, 0], [0, 0, z], [y, x, 0], [0, z, y], [z, 0, x]]
    return B


def hooke():
    """Stress from strain."""
    D = np.diag([2.0, 2, 2, 1, 1, 1]) * E / 2 / (1 + NU)
    D[:3, :3] += E * NU / (1 + NU) / (1 - 2 * NU)
    return D


def blocks(m):
    """A matrix between nodes, the same for x, y and z, as one between displacements."""
    m = m.tocsr()
    return sparse.bsr_matrix((m.data[:, None, None] * np.eye(3), m.indices, m.indptr), shape=(3 * m.shape[0], 3 * m.shape[1]))


def stiffness(share, conn, xyz, h):
    """The stiffness matrix. conn (voxels, 8): numbers of the nodes, xyz: their places on the grid."""
    gauss = (2 * CORNERS - 1) / 3 ** 0.5
    K = sum(strain_matrix(g).T @ hooke() @ strain_matrix(g) for g in gauss) * h / 8
    number = np.full(xyz.max(0) + 3, -1)
    number[tuple(xyz.T + 1)] = np.arange(len(xyz))
    around = np.stack([number[tuple((xyz + d).T)] for d in np.ndindex(3, 3, 3)], 1)
    data = np.zeros((len(xyz), 27, 3, 3))
    for a in range(8):
        for b in range(8):
            data[conn[:, a], (CORNERS[b] - CORNERS[a] + 1) @ [9, 3, 1]] += share[:, None, None] * K[3 * a:3 * a + 3, 3 * b:3 * b + 3]
    there = around >= 0
    return sparse.bsr_matrix((data[there], around[there], np.r_[0, there.sum(1).cumsum()]), shape=(3 * len(xyz),) * 2)


def coarser(xyz):
    """Interpolation from a grid twice as coarse to the free nodes; the last two rows are the shift and the turn of the rigid body."""
    odd = xyz % 2
    parents = np.stack([xyz // 2 + odd * c for c in CORNERS], 1)                       # an even place has the same parent twice
    big, col = np.unique(parents.reshape(-1, 3), axis=0, return_inverse=True)
    P = sparse.coo_matrix((np.full(col.size, 0.125), (np.repeat(np.arange(len(xyz)), 8), col.ravel())), (len(xyz), len(big)))
    return blocks(sparse.block_diag([P, sparse.eye(2)])), big


class Level:
    """One grid of the multigrid: A and the interpolation P from the next one."""

    def __init__(self, A, P):
        self.A, self.P, self.R = A, P, P.T.tobsr()
        self.d = 1 / A.diagonal()[:, None]
        v = np.random.default_rng(1).standard_normal((A.shape[0], 1))
        for _ in range(12):
            v = self.d * (A @ (v / np.linalg.norm(v)))
        self.top = 1.1 * np.linalg.norm(v)                          # largest eigenvalue of d A

    def smooth(self, r):
        """What a Chebyshev polynomial of degree 3 makes of the residual r."""
        mid, half = self.top * 7 / 12, self.top * 5 / 12            # it works on the eigenvalues from a sixth of the largest up
        step = self.d * r / mid
        x, rho = step.copy(), half / mid
        for _ in range(2):
            r = r - self.A @ step
            new = 1 / (2 * mid / half - rho)
            step = new * rho * step + 2 * new / half * self.d * r
            x, rho = x + step, new
        return x


def solve(share, h, held, pulled, about, wrenches):
    """The displacement of all nodes for loads on the pulled nodes. wrenches (cases, 6): force, and torque about the point about, which is given
    like the grid from its corner; share: plastic in the voxels that take part. Returns conn, xyz as in stiffness() and u (nodes, 3, cases)."""
    voxel = np.argwhere(share > 0)
    grid = np.array(share.shape) + 1
    flat, conn = np.unique(np.ravel_multi_index((voxel[:, None] + CORNERS).reshape(-1, 3).T, grid), return_inverse=True)
    conn, xyz = conn.reshape(-1, 8), np.stack(np.unravel_index(flat, grid), 1)
    held, pulled = held[tuple(xyz.T)], pulled[tuple(xyz.T)]
    free = np.flatnonzero(~held & ~pulled)
    stiff = np.flatnonzero(pulled)
    arm = h * max(grid)                                             # turns in a unit that makes them as large as the shifts
    x, y, z = ((xyz[stiff] * h - about) / arm).T
    o = 0 * x
    turn = np.stack([o, z, -y, -z, o, x, y, -x, o], 1).reshape(-1, 3, 3)
    rigid = np.stack([np.broadcast_to(np.eye(3), turn.shape), turn], 1).reshape(-1, 3, 3)
    # every node by the unknowns: a free one is its own, a pulled one follows the body, a held one has none
    data = np.concatenate([np.broadcast_to(np.eye(3), (len(free), 3, 3)), rigid])
    row = np.concatenate([free, np.repeat(stiff, 2)])
    col = np.concatenate([np.arange(len(free)), np.tile([len(free), len(free) + 1], len(stiff))])
    order = np.argsort(row, kind="stable")
    start = np.r_[0, np.bincount(row, minlength=len(xyz)).cumsum()]
    C = sparse.bsr_matrix((data[order], col[order], start), shape=(3 * len(xyz), 3 * len(free) + 6))

    A, place, levels = (C.T.tobsr() @ stiffness(share[tuple(voxel.T)], conn, xyz, h) @ C).tobsr((3, 3)), xyz[free], []
    while A.shape[0] > COARSEST:
        P, place = coarser(place)
        levels.append(Level(A, P))
        A = (levels[-1].R @ A @ P).tobsr((3, 3))
    last = A.toarray()
    last = linalg.cho_factor(last + np.diag(last.diagonal() * 1e-9 + 1e-12 * last.diagonal().max()))

    def cycle(r, k=0):
        if k == len(levels):
            return linalg.cho_solve(last, r)
        l = levels[k]
        x = l.smooth(r)
        x += l.P @ cycle(l.R @ (r - l.A @ x), k + 1)
        return x + l.smooth(r - l.A @ x)

    A = levels[0].A if levels else A
    b = np.zeros((A.shape[0], len(wrenches)))
    b[-6:] = (wrenches / [1, 1, 1, arm, arm, arm]).T
    x, r, p, old = 0 * b, b.copy(), 0, 1
    for _ in range(200):
        z = cycle(r)
        new = (r * z).sum(0)
        p = z + new / old * p
        q = A @ p
        a = new / (p * q).sum(0)
        x, r, old = x + a * p, r - a * q, new
        if (np.linalg.norm(r, axis=0) < EXACT * np.linalg.norm(b, axis=0)).all():
            break
    else:
        raise RuntimeError("the solver did not settle")
    return conn, xyz, (C @ x).reshape(-1, 3, len(wrenches))


def stress(conn, u, h):
    """Mean stress of the plastic in every voxel, MPa: (cases, 6, voxels). Times the share of plastic it is what the voxel carries."""
    S = hooke() @ strain_matrix(np.zeros(3)) / h
    return np.stack([(u[conn, :, k].reshape(-1, 24) @ S.T).T for k in range(u.shape[2])]).astype(np.float32)
