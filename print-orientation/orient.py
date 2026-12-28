"""Which way up to print a part: how well the layers hold under its load and how much support it takes, for every build direction.

    python orient.py examples/hook.json
    python orient.py part.stl --hold -1.2,20.25,14 --hold -1.2,-15.75,14 --pull -22,0,32 --force 0,0,-1 --spread 20

A point on a face stands for the whole face. Several loads at once need a setup file. The offered ways are printed as a table; the chart, a picture
of the part on the plate and an STL file for each way, turned as it should be printed, go to the folder out.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

import elastic
import picture
from judge import Bench, Layers
from loads import Load, balanced, points
from mesh import Mesh, PartError, facing, frame, read_stl, write_stl
from voxels import WALL, Voxels, corners, working

DOUBT = 0.02  # share of the part that may be uncertain because of holes in the mesh
THIN = 0.1    # share of the surface that may belong to walls too thin for the voxels


def vector(text):
    try:
        return points(text.split(","), "")[0].tolist()
    except PartError:
        raise argparse.ArgumentTypeError(f"{text!r} is not three numbers like 1,0,-2.5")


def direction(text):
    if not any(vector(text)):
        raise argparse.ArgumentTypeError("0,0,0 has no direction")
    return vector(text)


def length(text):
    if not re.fullmatch(r"\d*\.?\d+", text) or not float(text):
        raise argparse.ArgumentTypeError(f"{text!r} is not a length in mm")
    return float(text)


def arguments(words):
    joined = []
    for word in words:                                              # argparse takes a value like -3,0,4 for an option
        if joined and joined[-1] in ("--hold", "--pull", "--force", "--torque", "--at", "--up"):
            joined[-1] += "=" + word
        else:
            joined.append(word)
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", type=Path, help="a setup (.json) or a part (.stl)")
    p.add_argument("--hold", type=vector, action="append", metavar="X,Y,Z", help="a point on a face that is held; repeat it for more faces")
    p.add_argument("--pull", type=vector, action="append", metavar="X,Y,Z", help="a point on a face that carries the load")
    p.add_argument("--force", type=direction, metavar="X,Y,Z", help="direction of the force, any length")
    p.add_argument("--torque", type=direction, metavar="X,Y,Z", help="a torque about this axis instead of a force, right-handed")
    p.add_argument("--spread", type=float, metavar="DEGREES", help="the force may lean so far to any side; 90 stands for any direction at all")
    p.add_argument("--both", action="store_true", default=None, help="the force acts the opposite way as well")
    p.add_argument("--at", type=vector, metavar="X,Y,Z", help="where the force acts, if not in the middle of its faces")
    p.add_argument("--up", type=direction, action="append", metavar="X,Y,Z", help="also judge this build direction; may be repeated")
    p.add_argument("--voxel", type=length, metavar="MM", help="side of a voxel; if left out, up to about 120 000 of them make up the part")
    p.add_argument("--out", type=Path, default=Path("out"), help="folder for the results")
    return p.parse_args(joined)


def read_setup(args):
    """The setup from the file, or a bare part, with what the command line says on top."""
    try:
        setup = {"stl": args.file.name} if args.file.suffix.lower() != ".json" else json.loads(args.file.read_text("utf-8"))
        setup["stl"] = args.file.parent / setup["stl"]
    except (ValueError, KeyError, TypeError) as e:
        raise PartError(f"{args.file} is not a setup file: {e!r}")
    for key in setup:
        if key not in ("stl", "hold", "loads"):
            raise PartError(f"{args.file} cannot have {json.dumps(key)}, only stl, hold and loads")
    load = {key: value for key in ("pull", "force", "torque", "spread", "both", "at") if (value := getattr(args, key)) is not None}
    if load and setup.get("loads") and not ("pull" in load and ("force" in load or "torque" in load)):
        raise PartError("these options describe one whole load, which replaces all the loads in the file: give --pull and --force or --torque as well")
    setup.update({key: value for key, value in (("hold", args.hold), ("loads", load and [load])) if value})
    if not setup.get("hold"):
        raise PartError("nothing is held: give at least one point on a held face (hold)")
    if not setup.get("loads"):
        raise PartError("nothing is loaded: give at least one load, a face (pull) and a force or a torque on it")
    if not isinstance(setup["loads"], list):
        raise PartError('loads must be a list like [{"pull": [[-22, 0, 32]], "force": [0, 0, -1]}]')
    several = len(setup["loads"]) > 1
    setup["loads"] = [Load(given, f"load {i}" if several else "the load", not several) for i, given in enumerate(setup["loads"], 1)]
    setup["hold"] = points(setup["hold"], "hold")
    return setup


def stressed(grid, held, loads):
    """The part under its loads. held: triangles. Returns the plastic in the voxels that take part, which of them are at the held and pulled faces,
    and for every load the stress and the shift of its faces in each of its cases.

    The faces of one load move together as one stiff piece, and those of the others are free meanwhile: what the loads do adds up."""
    fixed, on, sets, found = grid.nodes(held), False, {}, {}
    for load in loads:
        moved = grid.nodes(load.faces)
        if (fixed & moved).sum() > min(fixed.sum(), moved.sum()) / 2:
            raise PartError(f"a face of {load.name} is held as well")
        joined = working(grid.share, fixed & ~moved, moved)
        if not joined.any():
            raise PartError(f"the held faces and those of {load.name} are not joined by the part")
        on |= joined
        sets.setdefault(moved.tobytes(), (moved, []))[1].append(load)               # loads on the same faces are solved together
    if all(balanced(some) for _, some in sets.values()):
        raise PartError("the loads cancel each other out, nothing is left for the part to carry")
    share, clamped = np.where(on, grid.share, 0), corners(np.any([fixed, *(moved for moved, _ in sets.values())], 0)) > 0
    for moved, some in sets.values():
        about = some[0].middle
        cases = [load.wrenches(about) for load in some]
        conn, xyz, u = elastic.solve(share, grid.h, fixed & ~moved, moved, about - grid.lo, np.concatenate(cases))
        sig, shift = elastic.stress(conn, u, grid.h), u[moved[tuple(xyz.T)]].mean(0).T
        ends = np.cumsum([len(w) for w in cases])[:-1]
        found.update(zip(some, zip(np.split(sig, ends), np.split(shift, ends))))
    return share, clamped, *zip(*(found[load] for load in loads))


def turned(t, up):
    """The triangles as they lie on the plate at z = 0, in the middle of it."""
    q = t @ frame(up)
    low, high = q.min((0, 1)), q.max((0, 1))
    return q - [*(low + high)[:2] / 2, low[2]]


def main():
    args = arguments(sys.argv[1:])
    setup = read_setup(args)
    mesh = Mesh(read_stl(setup["stl"]))
    grid = Voxels(mesh, args.voxel)
    if grid.doubt > DOUBT:
        raise PartError("the mesh has holes too large to tell inside from outside: repair it first")
    if mesh.open:
        print(f"warning: the mesh is not closed ({mesh.open} open edges), {100 * grid.doubt:.1f} % of the part is uncertain")
        mesh.cm3 = grid.share.sum() * grid.h ** 3 / 1e3
        mesh.middle = grid.lo + (np.array(ndimage.center_of_mass(grid.share)) + 0.5) * grid.h
    if grid.thin > THIN:
        print(f"warning: {100 * grid.thin:.0f} % of the surface belongs to walls thinner than {WALL * grid.h:.1f} mm, less than {WALL} voxels. "
              "That is too few to tell how such a wall bends: a smaller --voxel is more exact")
    held, loads = mesh.pick_all(setup["hold"]), [load.on(mesh) for load in setup["loads"]]
    share, clamped, sig, _ = stressed(grid, held, loads)
    left = 1 - share.sum() / grid.share.sum()
    if left > 0.001:
        print(f"warning: {100 * left:.1f} % of the part hangs together with no held and loaded face and is left out of the strength")
    bench = Bench(mesh, Layers(loads, sig, share, clamped), grid.h)
    ways = {**bench.ways, **{f"asked-{i}": bench.way(np.array(up) / np.linalg.norm(up)) for i, up in enumerate(args.up or [], 1)}}

    name = args.file.stem
    held_area, *areas = (f"{facing(t)[1].sum():.0f}" for t in (held, *(load.faces for load in loads)))
    print(f"{name}: {mesh.cm3:.1f} cm3, voxels of {grid.h:.2f} mm; held {held_area} mm2, loaded {' + '.join(areas)} mm2\n")
    print("way               layers    supports   brim   build direction")
    for key, way in ways.items():
        print(f"{picture.label(key, None):16s}  {way['layers']:4.0f} %  {way['support']:6.1f} cm3   {'yes' if way['brim'] else 'no':4s}  "
              + " ".join(f"{x + 0:6.3f}" for x in way["up"].round(3)) + ("   suggested" if key == bench.best else ""))
    args.out.mkdir(parents=True, exist_ok=True)
    picture.chart(args.out / f"{name}-chart.png", bench, ways, name)
    picture.positions(args.out / f"{name}-ways.png", bench, ways, held, np.concatenate([load.faces for load in loads]), name)
    for key, way in ways.items():
        write_stl(args.out / f"{name}-{key}.stl", turned(mesh.t, way["up"]))
    print(f"\nwritten to {args.out}: {name}-chart.png, {name}-ways.png, " + ", ".join(f"{name}-{key}.stl" for key in ways))


if __name__ == "__main__":
    try:
        main()
    except (PartError, OSError, RuntimeError) as e:
        sys.exit(f"error: {e}")
