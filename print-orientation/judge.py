"""What a build direction means for the part: how hard the load pulls its layers apart, how much support it takes, and which ways to offer.

The layers part when they are pulled along the build direction n: the pull at a point is n.S.n of the stress S there. But only what is
stretched across the layers is pulled apart. Where a face is glued to something stiff the plastic cannot get thinner as it is drawn out:
that leaves a stress to the side without any stretch. So the lesser of n.S.n and of what the stretch along n would take alone counts, each
summed over all loads.
"""
from concurrent.futures import ThreadPoolExecutor
from functools import reduce
from itertools import product

import numpy as np

from elastic import NU
from mesh import facing, frame
from voxels import crossings

SPREAD = 700            # directions tried on the half sphere, besides the flat sides
LAYER, THIN = 2.5, 8    # thickness of a layer in voxels; one of no more voxels than this does not count
NONE = 0.1              # a risk below this share of the worst one of all directions is as good as none
LEAN = 50.0             # degrees from vertical a surface may lean before it needs supports
STAND = 1.5             # the part stands on what looks down so near to the plate, mm, but not less than 1.5 voxels
FOOT = 0.05             # least area to stand on, in volume^(2/3); it lies flat if as much touches the plate, else it needs a brim
ROUND, SAFE = 16, 0.1   # it falls over unless, in so many ways round, it touches the plate further out than its centre of mass, by this
                        # share of the height of that centre
BETTER, NEAR = 1.5, 22.0  # a flat side is taken instead of a direction, unless it is so many times weaker, if they are so near, degrees,
AS_FEW = 0.3            # or if it takes at most this share of the part more supports: an edge prints worse and wants a brim
TWICE = 2               # supports count so many times in the cost: they take plastic and time, and somebody has to break them off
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

    def __init__(self, loads, sig, share, clamped):
        """sig: for each load the stress of the plastic in its cases (cases, 6, voxels of share > 0); share: plastic in the voxels that take
        part; clamped: the ones at the held and pulled faces, where the glued edge is a singular line of the model."""
        use = share > 0
        judged = ~clamped[use]
        self.loads, self.ends = loads, np.cumsum([len(s) for s in sig])[:-1]
        self.sig, self.full, self.p = np.concatenate(sig)[..., judged], share[use][judged], np.argwhere(use)[judged].astype(np.float32)
        self.sum = self.sig[:, :3].sum(1)

    def pull(self, n):
        """The hardest pull between layers along n at every voxel; pressed together is 0."""
        x, y, z = n
        g = np.array([x * x, y * y, z * z, 2 * x * y, 2 * y * z, 2 * z * x], np.float32) @ self.sig
        g = np.stack([g, (1 + NU) * g - NU * self.sum], 1)          # and what the stretch along n would take alone: (cases, 2, voxels)
        each = [[load.worst(way * part) for way in ((1, -1) if load.both else (1,))] for load, part in zip(self.loads, np.split(g, self.ends))]
        # a load that goes there and back does so without regard to the others: every combination may come
        return reduce(np.maximum, (sum(ways).min(0) for ways in product(*each))).clip(0)

    def risk(self, n):
        """How easily the layers part along n: the pull of the worst layer, where that layer is pulled. What else of the part lies as high does
        not make it stronger. MPa."""
        t = self.pull(n)
        z = self.p @ n.astype(np.float32)
        layer = ((z - z.min()) / LAYER + 0.02).astype(int)          # a little more, so that no rounding splits a flat row of voxels
        load = np.bincount(layer, self.full * t)
        count = (np.bincount(layer) > THIN) & (load > 0)
        return (np.bincount(layer, self.full * t * t)[count] / load[count]).max(initial=0)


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
    down = -facing(q)[0][k, 2]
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
        out.append([*np.array([(z - bottom)[hang].sum() / 10, stand.sum(), (stand & (down > 0.98) & (z < h / 2)).sum()]) * step.prod() / 100,
                    (places[stand | (hang & first)] @ turn).max(0, initial=-1e9).min() - SAFE * high])
        if posts:
            hang &= z - bottom > h
            return out[0], np.column_stack([places + middle[:2], bottom, z])[hang], step
    return out


class Bench:
    """All tried ways up of one part.

    Of every direction tried: up, strength (of the layers, % of the strongest offered way), support, stands. ways: the offered ones by name;
    best: the name of the one that costs least."""

    def __init__(self, mesh, layers, h):
        self.mesh, self.layers, self.h = mesh, layers, h
        sides = mesh.sides()
        lines = directions(sides)
        with ThreadPoolExecutor(4) as pool:
            both = np.array(list(pool.map(lambda n: lie(mesh, n, h), lines))).reshape(-1, 4)
            risk = np.array(list(pool.map(layers.risk, lines))).repeat(2)
        self.none = max(NONE * risk.max(), 1e-30)
        self.up, risk = np.stack([lines, -lines], 1).reshape(-1, 3), risk.clip(self.none)
        self.support, foot, flat, safe = both.T
        self.foot = FOOT * mesh.cm3 ** (2 / 3)
        self.stands = (foot >= self.foot) & (safe >= 0)
        use = self.stands if self.stands.any() else ~self.stands
        side = use & (np.arange(len(use)) < 2 * len(sides)) & (np.arange(len(use)) % 2 == 0) & (flat >= self.foot)
        for k in np.flatnonzero(side):
            near = (self.up @ self.up[k] > np.cos(np.radians(NEAR))) | (self.support[k] < self.support + AS_FEW * mesh.cm3)
            use = use & (side | ~near | (risk[k] >= BETTER * risk))
        some = np.flatnonzero(use)
        k = some[steps(risk[some] / risk[some].min(), self.support[some], mesh.cm3)]
        # the layers of the opposite end are cut from its own bottom, so the strongest way is judged once more as it will lie
        self.least = max(layers.risk(self.up[k[0]]), self.none)
        self.strength = 100 * self.least / risk
        self.ways = {name: self.way(self.up[k[i]]) for name, i in offers(risk[k] / risk[k[0]], self.support[k]).items()}
        self.best = min(self.ways, key=lambda name: (1 + TWICE * self.ways[name]["support"] / mesh.cm3) / self.ways[name]["layers"])

    def way(self, up):
        """One way up: layers (their strength, %), support (cm3) and brim (whether it needs one)."""
        support, _, flat, _ = lie(self.mesh, up, self.h)[0]
        return {"up": up, "layers": min(100 * self.least / max(self.layers.risk(up), self.none), 100), "support": support, "brim": flat < self.foot}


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
