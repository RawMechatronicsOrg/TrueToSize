"""Checks against cases that can be worked out by hand: python test_orient.py, or pytest."""
import json
import tempfile
from pathlib import Path

import numpy as np

import elastic
import orient
from judge import Bench, Layers, lie
from loads import Load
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


def load(mesh, pull, **given):
    return Load({"pull": [pull], **given}).on(mesh)


def layers(mesh, grid, hold, *loads):
    share, clamped, sig, _ = stressed(grid, mesh.pick(hold), loads)
    return Layers(loads, sig, share, clamped)


def bench(mesh, hold, pull, force, h, **more):
    return Bench(mesh, layers(mesh, Voxels(mesh, h), hold, load(mesh, pull, force=force, **more)), h)


def section(grid, share, sig, z):
    """Force and torque that the plastic above the height z, a middle of voxels, puts on what is below: the torque about the point 0, 0, z."""
    carried = np.zeros((6, *share.shape))
    carried[:, share > 0] = sig * share[share > 0]
    k = round((z - grid.lo[2]) / grid.h - 0.5)
    f = carried[[5, 4, 2], :, :, k] * grid.h ** 2                                   # xx yy zz xy yz zx
    x, y = (grid.lo[a] + (np.arange(share.shape[a]) + 0.5) * grid.h for a in (0, 1))
    x, y = np.meshgrid(x, y, indexing="ij")
    return f.sum((1, 2)), np.array([(y * f[2]).sum(), -(x * f[2]).sum(), (x * f[1] - y * f[0]).sum()])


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
    share, _, sig, _ = stressed(Voxels(mesh, 1.0), mesh.pick((5, 5, 0)), [load(mesh, (40, 5, 25), force=(0.6, 0, -0.8))])
    carried = np.zeros((6, *share.shape))
    carried[:, share > 0] = sig[0][0] * share[share > 0]
    # xx yy zz xy yz zx: through the plate z = 10 goes the whole force, and through the plate x = 25 as well
    assert np.allclose(carried[[5, 4, 2], :, :, 10].sum((1, 2)), (0.6, 0, -0.8), atol=2e-3)
    assert np.allclose(carried[[0, 3, 5], 25].sum((1, 2)), (0.6, 0, -0.8), atol=2e-3)


def test_cantilever():
    length, side = 80.0, 8.0
    mesh = Mesh(box((0, 0, 0), (length, side, side)))
    *_, (shift,) = stressed(Voxels(mesh, 1.0), mesh.pick((0, 4, 4)), [load(mesh, (length, 4, 4), force=(0, 0, -1))])
    bend = length ** 3 / 3 / elastic.E / (side ** 4 / 12)
    shear = 1.2 * length / (elastic.E / 2 / (1 + elastic.NU)) / side ** 2
    assert abs(-shift[0, 2] / (bend + shear) - 1) < 0.03, (shift, bend + shear)


def test_neck_on_a_wide_plate():
    """What else of the plate lies as high as its neck does not make it stronger: a small tilt changes little."""
    mesh = Mesh(np.concatenate([box((-30, -30, 0), (30, 30, 10)), box((-1.5, -1.5, 10), (1.5, 1.5, 20)), box((-10, -10, 20), (10, 10, 30))]))
    b = bench(mesh, (20, 20, 0), (0, 0, 30), (1, 0, 0), 0.75)
    tilted = [b.way(np.array([np.sin(a), 0, np.cos(a)]))["layers"] for a in np.radians([0, 5, 11])]
    assert max(tilted) < 20 and max(tilted) < 1.3 * min(tilted), tilted
    one, other = (b.layers.risk(np.array([0, 0, z])) for z in (1.0, -1.0))
    assert abs(one / other - 1) < 0.05                                              # both ends of a direction are as strong
    assert abs(b.ways["strong"]["up"][2]) < 0.3


def test_strongest_is_the_measure():
    """The other rows are compared with the strongest offered way as it is printed, also where that is the lower end of a tried direction."""
    mesh = Mesh(read_stl(HERE / "examples/hook.stl"))
    b = bench(mesh, (-1.2, 20.25, 14), (-22, 0, 32), (0, 0, -1), 1.4)
    assert abs(b.ways["strong"]["layers"] - 100) < 1e-6 and all(way["layers"] < 100 for name, way in b.ways.items() if name != "strong"), b.ways


def test_thin_tab():
    """A tab that is bent back and forth is weaker the thinner it is."""
    risk = []
    for thick in (1.6, 4):
        mesh = Mesh(np.concatenate([box((-15, -15, 0), (15, 15, 6)), box((-thick / 2, -6, 6), (thick / 2, 6, 31))]))
        b = bench(mesh, (10, 10, 0), (0, 0, 31), (1, 0, 0), 0.4, both=True)
        risk.append(b.layers.risk(np.array([0, 0, 1.0])))
    # by hand the stress in the surface goes with 1 / thickness^2
    assert risk[0] > 3 * risk[1], risk


def test_torque_on_a_rod():
    """By hand the shear in a round rod is T r / J, square to the radius."""
    rod = turning(96, (0, 0), (6, 0), (6, 40), (0, 40))
    grid = Voxels(rod, 0.5)
    twist = load(rod, (1, 1, 40), torque=(0, 0, 1), newton_metres=1)
    share, clamped, sig, _ = stressed(grid, rod.pick((1, 1, 0)), [twist])
    force, torque = section(grid, share, sig[0][0], 20.25)
    assert np.allclose(force, 0, atol=0.01) and np.allclose(torque, (0, 0, 1000), atol=15), (force, torque)
    place = grid.lo + (np.argwhere(share > 0) + 0.5) * grid.h
    x, y, z = place[inner := (np.hypot(*place[:, :2].T) < 5) & (abs(place[:, 2] - 20) < 5)].T
    J = np.pi * 6 ** 4 / 2
    by_hand = 1000 / J * np.array([0 * x, 0 * x, 0 * x, 0 * x, x, -y])
    assert abs(sig[0][0][:, inner] - by_hand).max() < 0.03 * by_hand.max()
    # layers at 45 degrees to the axis are pulled as hard as that shear, those along and across it are not
    judged = Layers([twist], sig, share, clamped)
    slanted, across, along = (judged.pull(np.array(n) / np.linalg.norm(n)).max() for n in ((0, 1, 1), (0, 1, 0), (0, 0, 1)))
    assert abs(slanted / (1000 * 5.75 / J) - 1) < 0.03 and max(across, along) < 0.05 * slanted, (slanted, across, along)


def post(*loads):
    """A post of 10 x 10 x 60 with an arm in the middle, held at its foot. Loads are on its top, or on the end of the arm."""
    mesh = Mesh(np.concatenate([box((-5, -5, 0), (5, 5, 60)), box((5, -5, 25), (20, 5, 35))]))
    grid = Voxels(mesh, 1.0)
    loads = [load(mesh, {"top": (1, 1, 60), "arm": (20, 1, 31)}[where], **given) for where, given in loads]
    return grid, loads, *stressed(grid, mesh.pick((1, 1, 0)), loads)


def test_loads_on_different_faces():
    """By hand: what is above a section, or out on the arm, loads it, with its lever."""
    grid, (top, arm), share, clamped, sig, _ = post(("top", {"force": (1, 0, 0), "newtons": 5}), ("arm", {"force": (0, 0, -1), "newtons": 10}))
    total = sig[0][0] + sig[1][0]
    for z, force, torque in ((45.5, (5, 0, 0), (0, 5 * 14.5, 0)), (15.5, (5, 0, -10), (0, 5 * 44.5 + 10 * 20, 0))):
        f, t = section(grid, share, total, z)
        assert np.allclose(f, force, atol=0.02) and np.allclose(t, torque, rtol=0.03, atol=0.1), (z, f, t)
    assert np.allclose(top.at, (0, 0, 60)) and np.allclose(arm.at, (20, 0, 30))
    # the ends of the arm and of the post do not count, whichever load is there; the middle does
    ends = np.array([(0.2, 0.2, 0.2), (0.2, 0.2, 59.8), (19.8, 0.2, 30.2), (0.2, 0.2, 30.2)])
    assert clamped[tuple(((ends - grid.lo) / grid.h).astype(int).T)].tolist() == [True, True, True, False]


def test_loads_on_two_pieces():
    """Two parts in one file, each held and loaded on its own: neither feels the load of the other."""
    mesh = Mesh(np.concatenate([box((0, 0, 0), (10, 10, 20)), box((20, 0, 0), (30, 10, 20))]))
    grid = Voxels(mesh, 1.0)
    share, _, sig, _ = stressed(grid, mesh.pick_all([(5, 5, 0), (25, 5, 0)]), [load(mesh, (x, 5, 20), force=(1, 0, 0)) for x in (5, 25)])
    left = np.argwhere(share > 0)[:, 0] < 15
    assert left.sum() == (~left).sum() == 2000 and abs(sig[0][0][:, ~left]).max() == abs(sig[1][0][:, left]).max() == 0
    assert np.allclose(sig[0][0][:, left], sig[1][0][:, ~left], atol=1e-4)


def test_loads_add_up():
    """Two forces on a face are one, and a force that acts far away is one in the middle with a torque."""
    way, middle, far = np.array([3, 0, -4]), np.array([0, 0, 60]), np.array([10, -40, 75])
    *_, sig, _ = post(("top", {"force": (1, 0, 0), "newtons": 3}), ("top", {"force": (0, 0, -1), "newtons": 4}),
                      ("top", {"force": way, "newtons": 5}), ("top", {"force": way, "newtons": 5, "at": far}),
                      ("top", {"torque": (turn := np.cross(far - middle, way)), "newton_metres": np.linalg.norm(turn) / 1000}))
    x, z, one, away, twist = (s[0] for s in sig)
    assert abs(x + z - one).max() < 1e-3 * abs(one).max()
    assert abs(one + twist - away).max() < 1e-3 * abs(away).max() and abs(twist).max() > 0.3 * abs(one).max()


def test_there_and_back():
    """Loads that go there and back do so on their own: the worst of all combinations counts."""
    _, loads, share, clamped, sig, _ = post(("top", {"force": (0.2, 0.1, 1), "newtons": 9}),
                                            ("arm", {"force": (0, 1, 0.3), "newtons": 3, "both": True}),
                                            ("top", {"force": (1, 0, 0.4), "newtons": 1, "both": True}))
    straight = [Load({"pull": [[0, 0, 0]], "force": [0, 0, 1]})]
    for n in np.array([(0, 0, 1), (0.6, 0, 0.8), (0, 1, 0)]):
        by_hand = [Layers(straight, [sig[0] + a * sig[1] + b * sig[2]], share, clamped).pull(n) for a in (1, -1) for b in (1, -1)]
        assert np.allclose(Layers(loads, sig, share, clamped).pull(n), np.max(by_hand, 0), atol=1e-5 * np.max(by_hand))


def cap(spread, leans=40, turns=90):
    """Many directions that lean up to spread degrees from the first axis."""
    lean, turn = np.meshgrid(np.radians(np.linspace(0, spread, leans)), np.arange(turns) * 2 * np.pi / turns)
    return np.stack([np.cos(lean), np.sin(lean) * np.cos(turn), np.sin(lean) * np.sin(turn)], -1).reshape(-1, 3)


def test_worst_direction():
    g = np.random.default_rng(3).standard_normal((3, 400))
    for spread, reach in ((0, 0), (5, 5), (40, 40), (85, 85), (90, 180)):           # 90 stands for all directions, not for half of them
        worst = Load({"pull": [0, 0, 0], "force": [0, 0, 1], "spread": spread}).worst(g)
        assert (abs(worst - (cap(reach) @ g).max(0)) < 3e-3 * np.linalg.norm(g, axis=0)).all(), spread


def test_cone():
    """A force that may lean pulls the layers as hard as the worst of many straight ones, and harder the further it may lean."""
    way, steps = (0.8, 0, -0.6), (0, 1, 15, 30, 90)
    rim = Load({"pull": [0, 0, 0], "force": way}).axes.T @ cap(30, 4, 20).T
    _, loads, share, clamped, sig, _ = post(*(("top", {"force": way, "spread": s}) for s in steps), ("top", {"force": (0, 1, 0), "spread": 90}),
                                            *(("top", {"force": d}) for d in rim.T))
    for n in np.array([(0, 0, 1), (0.6, 0, 0.8), (0.48, 0.6, 0.64)]):
        pull = [Layers([load], [s], share, clamped).pull(n) for load, s in zip(loads, sig)]
        straight, little, some, cone, every, again = pull[:6]
        single, tiny = np.max(pull[6:], 0), 2e-3 * every.max()
        assert abs(little - straight).max() < 0.02 * every.max() and abs(every - again).max() < tiny
        assert all((more > less - tiny).all() for less, more in ((straight, some), (some, cone), (cone, every)))
        assert (cone > single - tiny).all() and abs((cone ** 2).sum() / (single ** 2).sum() - 1) < 0.02, (cone ** 2).sum() / (single ** 2).sum()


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


def test_wrong_part():
    apart = Mesh(np.concatenate([box((0, 0, 0), (10, 10, 10)), box((20, 0, 0), (30, 10, 10))]))
    grid, left = Voxels(apart, 1.0), apart.pick((0, 5, 5))
    near, far, held = (load(apart, (x, 5, 5), force=(0, 0, 1)) for x in (10, 30, 0))
    up, down, aside = (load(apart, (10, 5, 5), force=(0, 0, z), **more) for z, more in ((1, {}), (-1, {}), (-1, {"at": (10, 6, 5)})))
    said = [fails(lambda: stressed(grid, left, [far])),
            fails(lambda: stressed(grid, left, [near, far])),                       # one of two is on a loose piece
            fails(lambda: stressed(grid, left, [held])),
            fails(lambda: stressed(grid, left, [up, down])),
            fails(lambda: apart.pick((0, 0, 500))),
            fails(lambda: read_stl(__file__)),
            fails(lambda: Voxels(Mesh(box((0, 0, 0), (2.4, 1.2, 0.2))))),               # inches
            fails(lambda: Voxels(apart, 0.001))]
    stressed(grid, left, [up, aside])                                               # the same forces 1 mm apart are a torque
    stressed(grid, left, [up, down, load(apart, (5, 5, 10), force=(0, 0, 1))])      # and one more leaves something to carry
    print("   ", "\n    ".join(said))


def test_wrong_setup():
    force, torque = {"pull": [[30, 5, 5]], "force": [0, 0, 1]}, {"pull": [[30, 5, 5]], "torque": [0, 0, 1]}
    good, said = {"stl": "a.stl", "hold": [0, 5, 5], "loads": [force]}, []
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / "setup.json"

        def read(*words, **changed):
            file.write_text(json.dumps({**good, **changed}))
            return orient.read_setup(orient.arguments([str(file), *words]))

        def wrong(*loads):
            said.append(fails(lambda: read(loads=list(loads))))

        assert read()["hold"].tolist() == [[0, 5, 5]]                               # one point without the inner brackets
        for value in ({"hold": [[0, 5]]}, {"hold": []}, {"stl": 5}, {"loads": []}, {"loads": force}, {"loads": None}):
            said.append(fails(lambda: read(**value)))
        for value in ({"pull": [[1, 2, 3], [4, 5]]}, {"pull": "here"}, {"pull": []}, {"force": "down"}, {"force": [0, -1]}, {"force": [0, 0, 0]},
                      {"force": [float("nan"), 0, 1]}, {"torque": [0, 0, 1]}, {"newtons": 0}, {"newtons": "20"}, {"newtons": float("inf")},
                      {"spread": 91}, {"spread": -1}, {"spread": True}, {"both": 1}, {"at": [1, 2]}, {"at": [[1, 2, 3], [4, 5, 6]]},
                      {"swing": "both"}):
            wrong({**force, **value})
        wrong({"pull": [[30, 5, 5]]})
        wrong("down")
        wrong({**torque, "spread": 20})
        wrong({**torque, "newtons": 3})
        wrong({**force, "newtons": 20}, torque)                                     # two loads need to be weighed
        wrong(force, {**torque, "newton_metres": 3})
        one, two = read(loads=[{**force, "newtons": 20}, {**torque, "newton_metres": 3}])["loads"]
        assert not one.turns and two.turns and one.size == 20 and two.size == 3000 and np.allclose(two.axes[0], (0, 0, 1))
        # the command line gives one load, instead of all those in the file
        only, = read("--pull", "-22,0,32", "--force", "-1,0,-1", "--spread", "20", "--both", "--at", "-30,0,32", loads=[force, torque])["loads"]
        assert only.spread == 20 and only.both and only.place.tolist() == [[-30, 0, 32]] and np.allclose(only.axes[0] * 2 ** 0.5, (-1, 0, -1))
        assert read("--pull", "-22,0,32", "--torque", "-1,0,0")["loads"][0].turns
        for words in (("--spread", "20"), ("--force", "0,1,0"), ("--pull", "1,2,3", "--both")):
            said.append(fails(lambda: read(*words)))
            assert "one whole load" in said[-1]
        for value in ({"voxel": 1.2}, {"up": [0, 0, 1]}):
            said.append(fails(lambda: read(**value)))
    for example in HERE.glob("examples/*.json"):
        assert orient.read_setup(orient.arguments([str(example)]))["stl"].exists()
    print("   ", "\n    ".join(said))


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
