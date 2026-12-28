"""Checks against cases that can be worked out by hand: python test_orient.py, or pytest."""
import json
import tempfile
from pathlib import Path

import numpy as np

import elastic
import orient
from judge import Bench, Layers, lie
from mesh import Mesh, PartError, facing, read_stl, write_stl
from orient import stressed, turned
from picture import BOX
from voxels import Voxels

HERE = Path(__file__).parent


def box(low, high):
    corner = np.array([[(low, high)[i][0], (low, high)[j][1], (low, high)[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)], float)
    return corner[BOX]


def turning(sides, *outline):
    """A part turned on a lathe with so many sides. outline: radius and height, from corner to corner."""
    a = np.arange(sides + 1) % sides * 2 * np.pi / sides
    ring = [np.stack([r * np.cos(a), r * np.sin(a), 0 * a + z], 1) for r, z in outline]
    quads = [(p[i], p[i + 1], q[i + 1], q[i]) for p, q in zip(ring, ring[1:]) for i in range(sides)]
    return Mesh(np.array([t for p, q, r, s in quads for t in ((p, q, r), (p, r, s))]))


def bench(mesh, hold, pull, force, h, swing="one"):
    grid = Voxels(mesh, h)
    share, clamped, sig, _ = stressed(grid, mesh.pick(hold), mesh.pick(pull), force, swing)
    return Bench(mesh, Layers(sig, share, clamped, swing), h)


def fails(work):
    """What the program says about a wrong input."""
    try:
        work()
    except PartError as e:
        return str(e)
    raise AssertionError("no error")


def test_bar_pulled_along_its_length():
    b = bench(Mesh(box((0, 0, 0), (60, 10, 10))), (0, 5, 5), (60, 5, 5), (1, 0, 0), 1.0)
    up = b.ways["strong"]["up"]
    assert np.allclose(np.sort(abs(up)), (0, 0, 1)) and up[0] == 0, up              # flat on its side, not on an edge
    assert not b.ways["strong"]["brim"] and b.best == "strong"
    assert abs(b.up[b.strength.argmin()][0]) > 0.95 and b.way(np.array([1.0, 0, 0]))["layers"] < 15                      # standing it is weakest


def test_force_through_a_section():
    mesh = Mesh(np.concatenate([box((0, 0, 0), (10, 10, 30)), box((10, 0, 20), (40, 10, 30))]))      # a bracket of two boxes
    share, _, sig, _ = stressed(Voxels(mesh, 1.0), mesh.pick((5, 5, 0)), mesh.pick((40, 5, 25)), (0.6, 0, -0.8))
    carried = np.zeros((6, *share.shape))
    carried[:, share > 0] = sig[0] * share[share > 0]
    # xx yy zz xy yz zx: through the plate z = 10 goes the whole force, and through the plate x = 25 as well
    assert np.allclose(carried[[5, 4, 2], :, :, 10].sum((1, 2)), (0.6, 0, -0.8), atol=2e-3)
    assert np.allclose(carried[[0, 3, 5], 25].sum((1, 2)), (0.6, 0, -0.8), atol=2e-3)


def test_cantilever():
    length, side = 80.0, 8.0
    mesh = Mesh(box((0, 0, 0), (length, side, side)))
    *_, shift = stressed(Voxels(mesh, 1.0), mesh.pick((0, 4, 4)), mesh.pick((length, 4, 4)), (0, 0, -1))
    bend = length ** 3 / 3 / elastic.E / (side ** 4 / 12)
    shear = 1.2 * length / (elastic.E / 2 / (1 + elastic.NU)) / side ** 2
    assert abs(-shift[2, 0] / (bend + shear) - 1) < 0.03, (shift, bend + shear)


def test_neck_on_a_wide_plate():
    """What else of the plate lies as high as its neck does not make it stronger: a small tilt changes little."""
    mesh = Mesh(np.concatenate([box((-30, -30, 0), (30, 30, 10)), box((-1.5, -1.5, 10), (1.5, 1.5, 20)), box((-10, -10, 20), (10, 10, 30))]))
    b = bench(mesh, (20, 20, 0), (0, 0, 30), (1, 0, 0), 0.75)
    tilted = [b.way(np.array([np.sin(a), 0, np.cos(a)]))["layers"] for a in np.radians([0, 5, 11])]
    assert max(tilted) < 20 and max(tilted) < 1.3 * min(tilted), tilted
    one, other = (b.layers.risk(np.array([0, 0, z])) for z in (1.0, -1.0))
    assert abs(one / other - 1) < 0.05                                              # both ends of a direction are as strong
    assert abs(b.ways["strong"]["up"][2]) < 0.3


def test_thin_tab():
    """A tab that is bent back and forth is weaker the thinner it is."""
    risk = []
    for thick in (1.6, 4):
        mesh = Mesh(np.concatenate([box((-15, -15, 0), (15, 15, 6)), box((-thick / 2, -6, 6), (thick / 2, 6, 31))]))
        b = bench(mesh, (10, 10, 0), (0, 0, 31), (1, 0, 0), 0.4, "both")
        risk.append(b.layers.risk(np.array([0, 0, 1.0])))
    # by hand the stress in the surface goes with 1 / thickness^2
    assert risk[0] > 3 * risk[1], risk


def test_supports_of_a_table():
    mesh = Mesh(np.concatenate([box((15, 10, 0), (25, 20, 20)), box((0, 0, 20), (40, 30, 25))]))     # a slab of 40 x 30 on a leg of 10 x 10 x 20
    up = np.array([0, 0, 1.0])
    upright, upside_down = lie(mesh, up, 0.7)
    assert abs(upright[0] - (40 * 30 - 10 * 10) * 20 / 1000) < 0.3, upright
    assert abs(upright[1] - 1) < 0.1 and abs(upside_down[1] - 12) < 0.1             # it stands on the leg, or on the slab
    assert upside_down[0] == 0
    assert upright[3] > 0 > lie(Mesh(box((0, 0, 0), (2, 2, 60))), up, 0.4)[0][3]     # held up by its supports; a rod falls over


def test_faces():
    mesh = Mesh(read_stl(HERE / "examples/hook.stl"))
    arm, hole = mesh.pick((-22, 0, 32)), mesh.pick((-1.2, 20.25, 14))
    assert np.allclose([arm.min((0, 1)), arm.max((0, 1))], [(-26, -7, 32), (-12, 7, 32)], atol=0.05)                      # without the fillets
    assert np.allclose(np.hypot(hole[..., 1] - 18, hole[..., 2] - 14), 2.25, atol=0.01)
    assert abs(hole[..., 0].min() + 2.5) < 0.03                                    # without the countersink
    # a nut with six sides: the hole is one face, each side outside is its own
    nut = turning(6, (12, 0), (12, 10), (5, 10), (5, 0), (12, 0))
    middle = np.array([np.cos(np.pi / 6), np.sin(np.pi / 6), 0]) * np.cos(np.pi / 6)
    assert not nut.open and [round(facing(nut.pick(r * middle + (0, 0, 5)))[1].sum()) for r in (5, 12)] == [300, 120]
    # a plate is taken whole, of a long round rod only a spot
    rod = turning(48, (0, 0), (3, 0), (3, 200), (0, 200))
    assert facing(Mesh(box((0, 0, 0), (100, 60, 2))).pick((50, 30, 2)))[1].sum() == 6000
    assert np.ptp(rod.pick((3, 0, 100))[..., 2]) < 40


def test_shells():
    one, other, hollow = box((0, 0, 0), (10, 10, 10)), box((20, 0, 0), (30, 10, 10)), box((3, 3, 3), (6, 6, 6))
    for shells, cm3 in (([one, other[:, ::-1]], 2), ([one, hollow[:, ::-1]], 0.973), ([one[:, ::-1], hollow], 0.973)):
        mesh = Mesh(np.concatenate(shells))
        assert abs(mesh.cm3 - cm3) < 1e-6 and abs(Voxels(mesh, 0.5).share.sum() * 0.5 ** 3 / 1e3 - cm3) < 1e-3


def test_files():
    mesh, up = Mesh(read_stl(HERE / "examples/hook.stl")), np.array([0.48, -0.6, 0.64])
    with tempfile.TemporaryDirectory() as folder:
        write_stl(Path(folder) / "turned.stl", turned(mesh.t, up))
        again = Mesh(read_stl(Path(folder) / "turned.stl"))
        cube = box((0, 0, 0), (10, 10, 10))
        lines = ["  VERTEX {} {} {}\n".format(*p) for p in cube.reshape(-1, 3)]
        facets = ["FACET NORMAL 0 0 0\nOUTER LOOP\n" + "".join(lines[i:i + 3]) + "ENDLOOP\nENDFACET\n" for i in range(0, len(lines), 3)]
        Path(folder, "text.stl").write_text("SOLID CUBE\n" + "".join(facets) + "ENDSOLID\n")
        assert np.array_equal(read_stl(Path(folder) / "text.stl"), cube)
    assert abs(again.t[..., 2].min()) < 1e-4 and abs(again.cm3 - mesh.cm3) < 1e-3 and not again.open
    assert abs(np.ptp(again.t[..., 2]) - np.ptp(mesh.t @ up)) < 1e-3               # what was along up is the height


def test_open_mesh():
    whole = read_stl(HERE / "examples/hook.stl")
    holed = Mesh(np.delete(whole, np.flatnonzero((abs(whole[..., 0]) < 2.6).all(1) & (np.ptp(whole[..., 0], 1) > 1))[:4], 0))
    grid = Voxels(holed, 1.0)
    assert holed.open and grid.doubt < 0.02 and abs(grid.share.sum() / 1e3 - 28.9) < 0.3, grid.doubt


def test_wrong_input():
    apart = Mesh(np.concatenate([box((0, 0, 0), (10, 10, 10)), box((20, 0, 0), (30, 10, 10))]))
    grid, left, right = Voxels(apart, 1.0), apart.pick((0, 5, 5)), apart.pick((30, 5, 5))
    said = [fails(lambda: stressed(grid, left, right, (0, 0, 1))),
            fails(lambda: stressed(grid, left, left, (0, 0, 1))),
            fails(lambda: apart.pick((0, 0, 500))),
            fails(lambda: read_stl(__file__)),
            fails(lambda: Voxels(Mesh(box((0, 0, 0), (2.4, 1.2, 0.2))))),               # inches
            fails(lambda: Voxels(apart, 0.001))]
    good = {"stl": "a.stl", "hold": [0, 5, 5], "pull": [[30, 5, 5]], "force": [0, 0, 1]}
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / "setup.json"

        def read(**changed):
            file.write_text(json.dumps({**good, **changed}))
            return orient.read_setup(orient.arguments([str(file)]))

        assert read()["hold"].tolist() == [[0, 5, 5]]                               # one point without the inner brackets
        for wrong in ({"hold": [[0, 5]]}, {"pull": [[1, 2, 3], [4, 5]]}, {"pull": "here"}, {"force": "down"}, {"force": [0, -1]},
                      {"force": [0, 0, 0]}, {"force": [float("nan"), 0, 1]}, {"hold": []}, {"swing": "round"}, {"stl": 5}):
            said.append(fails(lambda: read(**wrong)))
    print("   ", "\n    ".join(said))


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
