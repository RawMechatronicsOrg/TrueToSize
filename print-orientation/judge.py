"""What a build direction means for the part: how hard the load pulls its layers apart, how much support it takes, and which ways to offer.

The layers part when they are pulled along the build direction n: the pull at a point is n.S.n of the stress S there. A direction is
judged by the hardest pull anywhere and by the mean pull over the layer that carries most of it. The rules and their numbers come from
Joint Maker, https://github.com/RawMechatronicsOrg/generative-design-lab.
"""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy import ndimage

from mesh import frame
from voxels import crossings

SPREAD = 700            # directions tried on the half sphere, besides the flat sides
EVEN = 2.5              # the stress is averaged over a box of this side, mm, but not less than 3 voxels: corners are singular points of the model
POINTS = 60_000         # points in the plastic that a direction is judged on
TOP = 0.998             # the hardest pull is this quantile
LAYER, THIN = 2.5, 8    # thickness of a layer in voxels; one with no more plastic than so many voxels does not count
LEAN = 50.0             # degrees from vertical a surface may lean before it needs supports
STAND = 1.5             # the part stands on what looks down so near to the plate, mm, but not less than 1.5 voxels
FOOT, FLAT = 0.05, 0.01 # least area to stand on, and least area that lies flat, in volume^(2/3); with less of the second it needs a brim
ROUND, SAFE = 16, 0.1   # it falls over unless, in so many ways round, it touches the plate further out than its centre of mass, by this
                        # share of the height of that centre
NEAR, BETTER = 22.0, 1.25  # a flat side stands in for directions so near to it, degrees, unless it is so many times weaker,
AS_FEW = 0.05           # and for any other one, if besides it takes at most this share of the part more supports
EQUAL = 1.05            # ways are equally strong up to this ratio
NEARLY = 1.2, 0.01      # as few supports: up to this ratio and this share of the part more
SAVE = 0.03             # every next step saves at least this share of the supports of the strongest way
BEND = 0.8              # the way in between is offered if it gives up less than this share of what the two ends differ in


def directions(sides):
    """Build directions to try, each stands for its opposite as well: the flat sides and an even spread over the half sphere."""
    k = np.arange(SPREAD) + 0.5
    z, turn = k / SPREAD, k * np.pi * (3 - 5 ** 0.5)
    half = np.stack([np.sqrt(1 - z * z) * np.cos(turn), np.sqrt(1 - z * z) * np.sin(turn), z], 1)
    return np.concatenate([sides, half])


class Layers:
    """The stressed plastic, ready to be asked how hard its layers are pulled apart in any direction."""

    def __init__(self, sig, share, clamped, h, swing):
        """sig (cases, 6, voxels of share > 0): stress of the plastic; share: plastic in the voxels that take part; clamped: the ones at the
        held and pulled faces, where the glued edge is a singular line of the model."""
        on = share > 0
        weight = np.where(clamped, 0, share)
        side = 2 * max(round((EVEN / h - 1) / 2), 1) + 1
        box = lambda f: ndimage.uniform_filter(f, side, mode="constant")[on]
        f, near = np.zeros_like(weight), box(weight).clip(1e-6)
        self.sig = np.empty_like(sig)
        for case, even in zip(sig, self.sig):
            for i in range(6):
                f[on] = case[i]
                even[i] = box(f * weight) / near
        w = weight[on].astype(float).cumsum()
        pick = np.searchsorted(w, (np.arange(POINTS) + 0.5) / POINTS * w[-1])       # evenly over the plastic
        self.p, self.sig = np.argwhere(on)[pick] + 0.5, self.sig[..., pick]
        self.each, self.swing = w[-1] / POINTS, swing               # plastic that a point stands for, in voxels

    def pull(self, n):
        """The hardest pull between layers along n at every point; pressed together is 0."""
        x, y, z = n
        g = np.array([x * x, y * y, z * z, 2 * x * y, 2 * y * z, 2 * z * x], np.float32) @ self.sig
        if self.swing == "any":                                     # the cases are forces along x, y, z: the worst direction adds them up
            return np.linalg.norm(g, axis=0)
        return np.abs(g[0]) if self.swing == "both" else g[0].clip(0)

    def risk(self, dirs):
        """How easily the layers part, per direction; only good for comparing."""
        out = []
        for n in dirs:
            t = self.pull(n)
            hard = np.partition(t, int(TOP * len(t)))[int(TOP * len(t))]
            z = self.p @ n
            layer = ((z - z.min()) / LAYER + 0.02).astype(int)      # a little more, so that no rounding splits a flat row of voxels
            count = np.bincount(layer)
            mean = np.bincount(layer, t) / count.clip(1)
            out.append(np.sqrt(max(hard * mean[count * self.each > THIN].max(), 1e-30)))
        return np.array(out)


def lie(mesh, up, h, posts=False):
    """The part printed with up on top, and upside down: for both the support in cm3, the area it stands on and what of it lies flat, cm2,
    and by how much it is safe from falling over, mm. Lines about h apart along the build direction tell what is above what. posts: only
    this way up, and as a second value the supports themselves, as printed: x, y, bottom and top of each, and their distance along x and y."""
    turn = np.radians(360 / ROUND * np.arange(ROUND))
    turn, middle = np.stack([np.cos(turn), np.sin(turn)]), mesh.middle @ frame(up)
    q = mesh.t @ frame(up)
    low, high = q.reshape(-1, 3).min(0), q.reshape(-1, 3).max(0)
    tall, n = high[2] - low[2], np.ceil((high - low)[:2] / h).astype(int)
    step = (high - low)[:2] / n
    x, y, z, k = crossings((q - low) / [*step, 1] - [0.5, 0.5, 0], n)
    c = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    down = -(c[:, 2] / np.linalg.norm(c, axis=1).clip(1e-30))[k]
    line = x * n[1] + y
    order = np.lexsort((z, line))
    line, z, down = line[order], z[order], down[order]
    places = np.stack([x, y], 1)[order] * step + step / 2 + low[:2] - middle[:2]
    out = []
    for line, z, down, places, high in ((line, z, down, places, middle[2] - low[2]),
                                        (line[::-1], tall - z[::-1], -down[::-1], places[::-1], tall + low[2] - middle[2])):
        first = np.diff(line, prepend=-1) != 0
        way = np.sign(down)                                         # 1 where the line enters the part from below
        deep = way.cumsum() - way
        deep -= deep[first][first.cumsum() - 1]
        bottom = np.where(first, 0, np.roll(z, 1))
        hang = (down > np.sin(np.radians(LEAN))) & (deep == 0)
        stand = first & (down > 0) & (z < max(STAND, 1.5 * h))
        out.append([*np.array([(z - bottom)[hang].sum() / 10, stand.sum(), (stand & (down > 0.98) & (z < h)).sum()]) * step.prod() / 100,
                    (places[stand | (hang & first)] @ turn).max(0, initial=-1e9).min() - SAFE * high])
        if posts:
            hang &= z - bottom > h
            return out[0], np.column_stack([places + middle[:2], bottom, z])[hang], step
    return out


class Bench:
    """All tried ways up of one part.

    Of every direction tried: up, strength (of the layers, % of the strongest offered way), support, stands. ways: the offered ones by name."""

    def __init__(self, mesh, layers, h):
        self.mesh, self.layers, self.h = mesh, layers, h
        sides = mesh.sides()
        lines = directions(sides)
        with ThreadPoolExecutor(4) as pool:
            both = np.array(list(pool.map(lambda n: lie(mesh, n, h), lines))).reshape(-1, 4)
        self.up, risk = np.stack([lines, -lines], 1).reshape(-1, 3), layers.risk(lines).repeat(2)
        self.support, foot, _, safe = both.T
        self.stands = (foot > FOOT * mesh.cm3 ** (2 / 3)) & (safe > 0)
        use = self.stands if self.stands.any() else ~self.stands
        side = use & (np.arange(len(use)) < 2 * len(sides)) & (np.arange(len(use)) % 2 == 0)
        for k in np.flatnonzero(side):
            near = (self.up @ self.up[k] > np.cos(np.radians(NEAR))) | (self.support[k] < self.support + AS_FEW * mesh.cm3)
            use = use & (side | ~near | (risk[k] >= BETTER * risk))
        some = np.flatnonzero(use)
        k = some[steps(risk[some] / risk[some].min(), self.support[some], mesh.cm3)]
        self.least, self.strength = risk[k[0]], 100 * risk[k[0]] / risk
        self.ways = {name: self.way(self.up[k[i]]) for name, i in offers(risk[k] / risk[k[0]], self.support[k]).items()}

    def way(self, up):
        """One way up: layers (their strength, %), support (cm3) and brim (whether it needs one)."""
        support, _, flat, _ = lie(self.mesh, up, self.h)[0]
        return {"up": up, "layers": min(100 * self.least / self.layers.risk(up[None])[0], 100), "support": support,
                "brim": flat < FLAT * self.mesh.cm3 ** (2 / 3)}


def steps(worse, support, cm3):
    """Which of the ways lead from the strongest to the one with the fewest supports: each is weaker than the one before and takes clearly
    fewer supports. worse: how many times weaker than the strongest; cm3: volume of the part."""
    fewest = lambda weakest: int(np.lexsort((worse, support, worse > weakest))[0])
    few = support <= NEARLY[0] * support.min() + NEARLY[1] * cm3
    first, end = fewest(EQUAL), fewest(EQUAL * worse[few].min())
    out, least = [first], SAVE * support[first]
    for k in np.lexsort((support, worse)):
        if worse[k] < worse[end] and support[k] < support[out[-1]] - least:
            out.append(int(k))
    if len(out) > 1 and support[out[-1]] - support[end] < least:
        out.pop()                                                   # the last one goes a little further for as good as nothing
    return out if end == first else [*out, end]


def offers(worse, support):
    """Which of the steps to offer: both ends, and between them the one that has most of both, if there is such a one."""
    end = len(worse) - 1
    if not end:
        return {"strong": 0}
    weak, held = np.log(worse / worse[0]) / np.log(worse[end] / worse[0]), (support - support[end]) / (support[0] - support[end])
    k = int(np.argmin(np.hypot(weak, held)[1:end])) + 1 if end > 1 else 0
    return {"strong": 0, **({"even": k} if k and weak[k] + held[k] < BEND else {}), "few": end}
