"""The loads of the part: forces and torques, each on faces of its own. They act at the same time, each at its worst whatever the others do.

The stress goes in proportion with the load, so a force that may lean is known from three cases: along its axis and along two ways square to it.
"""
import json
from math import cos, inf, radians, sin

import numpy as np

from mesh import PartError, facing, frame

KEYS = {"force": ("newtons", "spread", "both", "at"), "torque": ("newton_metres",)}     # what each kind may have; the strength comes first


def points(value, name):
    """One point or a list of them, as an array (points, 3)."""
    try:
        p = np.atleast_2d(np.array(value, float))
    except (ValueError, TypeError):
        p = np.zeros(0)
    if p.ndim != 2 or p.shape[1] != 3 or not np.isfinite(p).all():
        raise PartError(f"{name} must be a point like [1, 0, -2.5] or a list of such points, not {json.dumps(value)}")
    return p


def number(value):
    """The value, or nan if it is not a number."""
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else float("nan")


class Load:
    """One load as the setup file gives it. axes: the way it points and two ways square to it; size: N, of a torque N mm; turns: whether it is
    a torque; spread: degrees it may lean from the axis, 90 stands for any direction; both: the opposite way as well. After on():
    faces: the triangles it pulls, middle: of these faces, at: where it acts."""

    def __init__(self, given, name="the load", alone=True):
        """alone: there is no other load, so that its strength does not matter."""
        self.name = name
        kinds = [kind for kind in KEYS if kind in given] if isinstance(given, dict) else []
        if len(kinds) != 1:
            raise PartError(f"{name} needs either a force or a torque, and only one of them")
        kind, strength = kinds[0], KEYS[kinds[0]][0]
        for key in given:
            if key not in ("pull", kind, *KEYS[kind]):
                raise PartError(f"{name} is a {kind}, it cannot have {json.dumps(key)}, only pull, {', '.join(KEYS[kind])}")
        if not given.get("pull"):
            raise PartError(f"{name} has no face: give at least one point on a face that carries it (pull)")
        if not alone and strength not in given:
            raise PartError(f"{name} needs its strength ({strength}): with several loads it matters how strong each is")
        self.pull, way = (points(given[key], f"{key} of {name}") for key in ("pull", kind))
        if len(way) != 1 or not way.any():
            raise PartError(f"{kind} of {name} must be one direction like [0, 0, -1], and not 0")
        self.turns, self.spread, self.both = kind == "torque", given.get("spread", 0), given.get("both", False)
        if not 0 < number(given.get(strength, 1)) < inf:
            raise PartError(f"{strength} of {name} must be a number above 0, not {json.dumps(given[strength])}")
        if not 0 <= number(self.spread) <= 90:
            raise PartError(f"spread of {name} must be a number of degrees from 0 to 90, not {json.dumps(self.spread)}")
        if not isinstance(self.both, bool):
            raise PartError(f"both of {name} must be true or false, not {json.dumps(self.both)}")
        self.place = points(given["at"], f"at of {name}") if "at" in given else None
        if self.place is not None and len(self.place) != 1:
            raise PartError(f"at of {name} must be one point")
        self.axes, self.size = frame(way[0]).T[[2, 0, 1]], given.get(strength, 1) * (1000 if self.turns else 1)

    def on(self, mesh):
        self.faces = mesh.pick_all(self.pull)
        self.middle = np.average(self.faces.mean(1), axis=0, weights=facing(self.faces)[1])
        self.at = self.middle if self.place is None else self.place[0]
        return self

    def wrenches(self, about):
        """Its cases as force and torque about a point: (1 or 3, 6)."""
        way = self.size * self.axes[:3 if self.spread else 1]
        return np.hstack([0 * way, way] if self.turns else [way, np.cross(self.at - about, way)])

    def worst(self, g):
        """The most that the load makes of something in proportion with it. g: what each of its cases makes."""
        if not self.spread:
            return g[0]
        most = np.linalg.norm(g, axis=0)                            # in the worst direction of all, which may be outside the cone
        if self.spread == 90:
            return most
        c, s = cos(radians(self.spread)), sin(radians(self.spread))
        return np.where(g[0] >= c * most, most, c * g[0] + s * np.linalg.norm(g[1:], axis=0))


def balanced(loads):
    """Whether loads on the same faces cancel each other out."""
    if any(load.spread or load.both for load in loads):
        return False
    force, turn = np.split(np.concatenate([load.wrenches(loads[0].middle) for load in loads]), 2, 1)
    total, turns = (np.linalg.norm(v, axis=1).sum() for v in (force, turn))
    return np.linalg.norm(force.sum(0)) <= 1e-6 * total and np.linalg.norm(turn.sum(0)) <= 1e-6 * (turns + total)
