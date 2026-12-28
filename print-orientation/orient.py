"""Which way up to print a part: how well the layers hold under its load and how much support it takes, for every build direction.

    python orient.py examples/hook.json
    python orient.py part.stl --hold -1.2,20.25,14 --hold -1.2,-15.75,14 --pull -22,0,32 --force 0,0,-1

A point on a face stands for the whole face. The offered ways are printed as a table; the chart, a picture of the part on the plate and an
STL file for each way, turned as it should be printed, go to the folder out.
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


def points(value, name):
    """One point or a list of them, as an array (points, 3)."""
    try:
        p = np.atleast_2d(np.array(value, float))
    except (ValueError, TypeError):
        p = np.zeros(0)
    if p.ndim != 2 or p.shape[1] != 3 or not np.isfinite(p).all():
        raise PartError(f"{name} must be a point like [1, 0, -2.5] or a list of such points, not {json.dumps(value)}")
    return p


def arguments(words):
    joined = []
    for word in words:                                              # argparse takes a value like -3,0,4 for an option
        if joined and joined[-1] in ("--hold", "--pull", "--force", "--up"):
            joined[-1] += "=" + word
        else:
            joined.append(word)
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", type=Path, help="a setup (.json) or a part (.stl)")
    p.add_argument("--hold", type=vector, action="append", metavar="X,Y,Z", help="a point on a face that is held; repeat it for more faces")
    p.add_argument("--pull", type=vector, action="append", metavar="X,Y,Z", help="a point on a face that carries the load")
    p.add_argument("--force", type=direction, metavar="X,Y,Z", help="direction of the force, any length")
    p.add_argument("--swing", choices=("one", "both", "any"), help="the force acts that way only, that way and back, or in any direction")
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
    setup.update({key: value for key in ("hold", "pull", "force", "swing") if (value := getattr(args, key)) is not None})
    setup.setdefault("swing", "one")
    if setup["swing"] not in ("one", "both", "any"):
        raise PartError("swing must be one, both or any")
    if not setup.get("hold"):
        raise PartError("nothing is held: give at least one point on a held face (hold)")
    if not setup.get("pull"):
        raise PartError("nothing is loaded: give at least one point on a face that carries the load (pull)")
    if setup["swing"] == "any":
        setup["force"] = [1, 0, 0]
    if "force" not in setup:
        raise PartError("the force has no direction (force)")
    setup.update({key: points(setup[key], key) for key in ("hold", "pull", "force")})
    if len(setup["force"]) != 1 or not setup["force"].any():
        raise PartError("force must be one direction like [0, 0, -1], and not 0")
    return setup


def stressed(grid, held, pulled, force, swing="one"):
    """The part under its load. held, pulled: triangles. Returns the plastic in the voxels that take part, which of them are at the held and pulled
    faces, their stress for each case, and the shift of the pulled faces."""
    fixed, moved = grid.nodes(held), grid.nodes(pulled)
    if (fixed & moved).sum() > min(fixed.sum(), moved.sum()) / 2:
        raise PartError("a face is both held and loaded")
    fixed &= ~moved
    on = working(grid.share, fixed, moved)
    if not on.any():
        raise PartError("the held and the loaded faces are not joined by the part")
    share = np.where(on, grid.share, 0)
    about = np.average(pulled.mean(1), axis=0, weights=facing(pulled)[1]) - grid.lo
    forces = np.eye(3) if swing == "any" else [np.array(force) / np.linalg.norm(force)]
    conn, xyz, u = elastic.solve(share, grid.h, fixed, moved, about, forces)
    return share, corners(fixed | moved) > 0, elastic.stress(conn, u, grid.h), u[moved[tuple(xyz.T)]].mean(0)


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
    held, pulled = (np.concatenate([mesh.pick(p) for p in setup[key]]) for key in ("hold", "pull"))
    share, clamped, sig, _ = stressed(grid, held, pulled, setup["force"][0], setup["swing"])
    left = 1 - share.sum() / grid.share.sum()
    if left > 0.001:
        print(f"warning: {100 * left:.1f} % of the part hangs together with no held and loaded face and is left out of the strength")
    bench = Bench(mesh, Layers(sig, share, clamped, setup["swing"]), grid.h)
    ways = {**bench.ways, **{f"asked-{i}": bench.way(np.array(up) / np.linalg.norm(up)) for i, up in enumerate(args.up or [], 1)}}

    name = setup["stl"].stem
    area = [facing(np.unique(t, axis=0))[1].sum() for t in (held, pulled)]
    print(f"{name}: {mesh.cm3:.1f} cm3, voxels of {grid.h:.2f} mm; held {area[0]:.0f} mm2, loaded {area[1]:.0f} mm2\n")
    print("way               layers    supports   brim   build direction")
    for key, way in ways.items():
        print(f"{picture.label(key, None):16s}  {way['layers']:4.0f} %  {way['support']:6.1f} cm3   {'yes' if way['brim'] else 'no':4s}  "
              + " ".join(f"{x + 0:6.3f}" for x in way["up"].round(3)) + ("   suggested" if key == bench.best else ""))
    args.out.mkdir(parents=True, exist_ok=True)
    picture.chart(args.out / f"{name}-chart.png", bench, ways, name)
    picture.positions(args.out / f"{name}-ways.png", bench, ways, held, pulled, name)
    for key, way in ways.items():
        write_stl(args.out / f"{name}-{key}.stl", turned(mesh.t, way["up"]))
    print(f"\nwritten to {args.out}: {name}-chart.png, {name}-ways.png, " + ", ".join(f"{name}-{key}.stl" for key in ways))


if __name__ == "__main__":
    try:
        main()
    except (PartError, OSError, RuntimeError) as e:
        sys.exit(f"error: {e}")
