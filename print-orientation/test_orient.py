"""Checks against cases that can be worked out by hand: python test_orient.py, or pytest."""
import tempfile
from pathlib import Path

import numpy as np

import elastic
from judge import Bench, Layers, lie
from mesh import Mesh, PartError, read_stl, write_stl
from orient import stressed, turned
from picture import BOX

HERE = Path(__file__).parent


def box(low, high):
    corner = np.array([[(low, high)[i][0], (low, high)[j][1], (low, high)[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)], float)
    return corner[BOX]


def bench(mesh, hold, pull, force, h, swing="one"):
    grid, share, clamped, sig, _ = stressed(mesh, mesh.pick(hold), mesh.pick(pull), force, swing, h)
    return Bench(mesh, Layers(sig, share, clamped, grid.h, swing), grid.h)


def test_bar_pulled_along_its_length():
    mesh = Mesh(box((0, 0, 0), (60, 10, 6)))
    b = bench(mesh, (0, 5, 3), (60, 5, 3), (1, 0, 0), 1.0)
    assert abs(b.ways["strong"]["up"][0]) < 0.1, b.ways                             # its length lies on the plate
    assert abs(b.up[b.strength.argmin()][0]) > 0.99                                 # the worst is to print it standing
    assert b.way(np.array([1.0, 0, 0]))["layers"] < 5


def test_force_through_a_section():
    mesh = Mesh(np.concatenate([box((0, 0, 0), (10, 10, 30)), box((10, 0, 20), (40, 10, 30))]))      # a bracket of two boxes
    grid, share, _, sig, _ = stressed(mesh, mesh.pick((5, 5, 0)), mesh.pick((40, 5, 25)), (0.6, 0, -0.8), h=1.0)
    carried = np.zeros((6, *share.shape))
    carried[:, share > 0] = sig[0] * share[share > 0] * grid.h ** 2
    # xx yy zz xy yz zx: through the plate z = 10 goes the whole force, and through the plate x = 25 as well
    assert np.allclose(carried[[5, 4, 2], :, :, 10].sum((1, 2)), (0.6, 0, -0.8), atol=2e-3)
    assert np.allclose(carried[[0, 3, 5], 25].sum((1, 2)), (0.6, 0, -0.8), atol=2e-3)


def test_cantilever():
    length, side = 80.0, 8.0
    mesh = Mesh(box((0, 0, 0), (length, side, side)))
    *_, shift = stressed(mesh, mesh.pick((0, 4, 4)), mesh.pick((length, 4, 4)), (0, 0, -1), h=1.0)
    bend = length ** 3 / 3 / elastic.E / (side ** 4 / 12)
    shear = 1.2 * length / (elastic.E / 2 / (1 + elastic.NU)) / side ** 2
    assert abs(-shift[2, 0] / (bend + shear) - 1) < 0.03, (shift, bend + shear)


def test_supports_of_a_table():
    mesh = Mesh(np.concatenate([box((15, 10, 0), (25, 20, 20)), box((0, 0, 20), (40, 30, 25))]))     # a slab of 40 x 30 on a leg of 10 x 10 x 20
    upright, upside_down = lie(mesh, np.array([0, 0, 1.0]), 0.7)
    assert abs(upright[0] - (40 * 30 - 10 * 10) * 20 / 1000) < 0.3, upright
    assert abs(upright[1] - 1) < 0.1 and abs(upside_down[1] - 12) < 0.1             # it stands on the leg, or on the slab
    assert upside_down[0] == 0
    safe = lie(mesh, np.array([0, 0, 1.0]), 0.7)[0][3], lie(Mesh(box((0, 0, 0), (2, 2, 60))), np.array([0, 0, 1.0]), 0.4)[0][3]
    assert safe[0] > 0 > safe[1]                                              # held up by its supports; a rod falls over


def test_faces_of_the_hook():
    mesh = Mesh(read_stl(HERE / "examples/hook.stl"))
    arm, hole = mesh.t[mesh.pick((-22, 0, 32))], mesh.t[mesh.pick((-1.2, 20.25, 14))]
    assert np.allclose([arm.min((0, 1)), arm.max((0, 1))], [(-26, -7, 32), (-12, 7, 32)], atol=0.05)                      # without the fillets
    assert np.allclose(np.hypot(hole[..., 1] - 18, hole[..., 2] - 14), 2.25, atol=0.01)
    assert abs(hole[..., 0].min() + 2.5) < 0.03                                    # without the countersink


def test_both_ends_of_a_direction():
    mesh = Mesh(read_stl(HERE / "examples/hook.stl"))
    held = np.concatenate([mesh.pick((-1.2, y, z)) for y in (20.25, -15.75) for z in (14, 66)])
    grid, share, clamped, sig, _ = stressed(mesh, held, mesh.pick((-22, 0, 32)), (0, 0, -1), h=1.0)
    layers = Layers(sig, share, clamped, grid.h, "one")
    one, other = layers.risk(np.eye(3)), layers.risk(-np.eye(3))
    assert np.allclose(one, other, rtol=0.05), (one, other)
    assert one[0] > 2 * one[1]                                                      # on its back the neck of the arm is pulled off the plate


def test_turned_file():
    mesh = Mesh(read_stl(HERE / "examples/hook.stl"))
    up = np.array([0.48, -0.6, 0.64])
    with tempfile.TemporaryDirectory() as folder:
        write_stl(Path(folder) / "turned.stl", turned(mesh.t, up))
        again = Mesh(read_stl(Path(folder) / "turned.stl"))
    assert abs(again.t[..., 2].min()) < 1e-4 and abs(again.cm3 - mesh.cm3) < 1e-3 and not again.open
    assert abs(np.ptp(again.t[..., 2]) - np.ptp(mesh.t @ up)) < 1e-3               # what was along up is the height


def test_open_mesh():
    whole = Mesh(read_stl(HERE / "examples/hook.stl"))
    holed = Mesh(np.delete(whole.t, whole.pick((-1.2, 20.25, 14))[:4], 0))
    grid, *_ = stressed(holed, holed.pick((-1.2, -15.75, 14)), holed.pick((-22, 0, 32)), (0, 0, -1), h=1.0)
    assert holed.open and abs(grid.share.sum() * grid.h ** 3 / 1e3 - whole.cm3) < 0.3, grid.doubt


def test_errors():
    apart = Mesh(np.concatenate([box((0, 0, 0), (10, 10, 10)), box((20, 0, 0), (30, 10, 10))]))
    for wrong in (lambda: stressed(apart, apart.pick((0, 5, 5)), apart.pick((30, 5, 5)), (0, 0, 1), h=1.0),
                  lambda: stressed(apart, apart.pick((0, 5, 5)), apart.pick((0, 4, 4)), (0, 0, 1), h=1.0),
                  lambda: apart.pick((0, 0, 500)),
                  lambda: read_stl(__file__)):
        try:
            wrong()
        except PartError as e:
            print("   ", e)
        else:
            raise AssertionError("no error")


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
