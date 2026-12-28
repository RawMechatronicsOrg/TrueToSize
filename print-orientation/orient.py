"""Which way up to print a part: how well the layers hold under its load and how much support it takes, for every build direction.

    python orient.py examples/hook.json
    python orient.py part.stl --hold -1.2,20.25,14 --hold -1.2,-15.75,14 --pull -22,0,32 --force 0,0,-1

A point on a face stands for the whole face. The offered ways are printed as a table; the chart, a picture of the part on the plate and an
STL file for each way, turned as it should be printed, go to the folder out.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

import elastic
import picture
from judge import Bench, Layers
from mesh import Mesh, PartError, frame, read_stl, write_stl
from voxels import Voxels, corners, working

DOUBT = 0.02  # share of the part that may be uncertain because of holes in the mesh


def vector(text):
    try:
        x, y, z = map(float, text.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not three numbers like 1,0,-2.5")
    return [x, y, z]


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
    p.add_argument("--force", type=vector, metavar="X,Y,Z", help="direction of the force, any length")
    p.add_argument("--swing", choices=("one", "both", "any"), help="the force acts that way only, that way and back, or in any direction")
    p.add_argument("--up", type=vector, action="append", metavar="X,Y,Z", help="also judge this build direction; may be repeated")
    p.add_argument("--voxel", type=float, metavar="MM", help="side of a voxel; about 300 000 fill the box around the part if left out")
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
    if setup["swing"] != "any" and not np.any(setup.get("force", 0)):
        raise PartError("the force has no direction (force)")
    return setup


def stressed(mesh, held, pulled, force, swing="one", h=None):
    """The part under its load, on voxels: the grid, the plastic in the voxels that take part, which of them are at the held and pulled faces,
    their stress for each case, and the shift of the pulled faces."""
    grid = Voxels(mesh, h)
    if grid.doubt > DOUBT:
        raise PartError("the mesh has holes too large to tell inside from outside: repair it first")
    if set(held) & set(pulled):
        raise PartError("a face is both held and loaded")
    fixed, moved = grid.nodes(mesh.t[held]), grid.nodes(mesh.t[pulled])
    moved &= ~fixed
    on = working(grid.share, fixed, moved)
    if not on.any():
        raise PartError("the held and the loaded faces are not joined by the part")
    share = np.where(on, grid.share, 0)
    about = np.average(mesh.t[pulled].mean(1), axis=0, weights=mesh.area[pulled]) - grid.lo
    forces = np.eye(3) if swing == "any" else [np.array(force) / np.linalg.norm(force)]
    conn, xyz, u = elastic.solve(share, grid.h, fixed, moved, about, forces)
    return grid, share, corners(fixed | moved) > 0, elastic.stress(conn, u, grid.h), u[moved[tuple(xyz.T)]].mean(0)


def turned(t, up):
    """The triangles as they lie on the plate at z = 0, in the middle of it."""
    q = t @ frame(up)
    low, high = q.min((0, 1)), q.max((0, 1))
    return q - [*(low + high)[:2] / 2, low[2]]


def main():
    args = arguments(sys.argv[1:])
    setup = read_setup(args)
    mesh = Mesh(read_stl(setup["stl"]))
    held, pulled = (np.unique(np.concatenate([mesh.pick(p) for p in setup[key]])) for key in ("hold", "pull"))
    grid, share, clamped, sig, _ = stressed(mesh, held, pulled, setup.get("force"), setup["swing"], args.voxel)
    if mesh.open:
        print(f"warning: the mesh is not closed ({mesh.open} open edges), {100 * grid.doubt:.1f} % of the part is uncertain")
        mesh.cm3 = grid.share.sum() * grid.h ** 3 / 1e3
        mesh.middle = grid.lo + (np.array(ndimage.center_of_mass(grid.share)) + 0.5) * grid.h
    left = 1 - share.sum() / grid.share.sum()
    if left > 0.001:
        print(f"warning: {100 * left:.1f} % of the part hangs together with no held and loaded face and is left out of the strength")
    bench = Bench(mesh, Layers(sig, share, clamped, grid.h, setup["swing"]), grid.h)
    ways = {**bench.ways, **{f"asked-{i}": bench.way(np.array(up) / np.linalg.norm(up)) for i, up in enumerate(args.up or [], 1)}}

    name = setup["stl"].stem
    print(f"{name}: {mesh.cm3:.1f} cm3, voxels of {grid.h:.2f} mm; held {mesh.area[held].sum():.0f} mm2, loaded {mesh.area[pulled].sum():.0f} mm2\n")
    print("way               layers    supports   brim   build direction")
    for key, way in ways.items():
        print(f"{picture.label(key):16s}  {way['layers']:4.0f} %  {way['support']:6.1f} cm3   {'yes' if way['brim'] else 'no':4s}  "
              + " ".join(f"{x + 0:6.3f}" for x in way["up"].round(3)))
    args.out.mkdir(parents=True, exist_ok=True)
    picture.chart(args.out / f"{name}-chart.png", bench, ways, name)
    picture.positions(args.out / f"{name}-ways.png", mesh, ways, held, pulled, grid.h, name)
    for key, way in ways.items():
        write_stl(args.out / f"{name}-{key}.stl", turned(mesh.t, way["up"]))
    print(f"\nwritten to {args.out}: {name}-chart.png, {name}-ways.png, " + ", ".join(f"{name}-{key}.stl" for key in ways))


if __name__ == "__main__":
    try:
        main()
    except (PartError, OSError, RuntimeError) as e:
        sys.exit(f"error: {e}")
