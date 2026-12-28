# Print Orientation

Which way up should a part be printed? Printed layers hold on to each other worse than the plastic itself, so a hook printed in the wrong
position can break at its neck. The position that holds best often needs the most supports. This program takes any STL file, the faces where the
part is held, and the loads: forces and torques, each on faces of its own. It tries about 1400 positions and offers up to three: the
strongest layers, the fewest supports, and one in between if there is a good one. One of them is suggested.

The same tool runs [in the browser](https://rawmechatronics.com/tools/print-orientation/), without installing anything.

![The hook in the two offered positions](docs/hook-ways.png)

## Try it

```
pip install -r ../requirements.txt
python orient.py examples/hook.json
```

It needs only numpy, scipy and matplotlib. It prints

```
hook: 28.9 cm3, voxels of 0.65 mm; held 142 mm2, loaded 195 mm2

way               layers    supports   brim   build direction
strongest layers   100 %    11.2 cm3   no     0.000  1.000  0.000   suggested
fewest supports     23 %     4.1 cm3   no    -1.000  0.000  0.000
```

and writes to the folder `out`:

- `hook-chart.png`: every position that was tried, with the offered ones marked;
- `hook-ways.png`: the offered positions with their supports, as above;
- `hook-strong.stl`, `hook-few.stl` (and `hook-even.stl` if there is a way in between): the part turned so that it lies on the plate as it
  should be printed.

The files are named after the setup. "Layers" is how well the layers hold, compared with the strongest offered position. The build direction is given
in the coordinates of the STL file: it points up on the printer.

![Supports and strength of every position](docs/hook-chart.png)

A dot above 100 % is a position with stronger layers that is not offered: the part would fall over, or a flat side that is nearly as good was
taken instead.

The hook is screwed to a wall and carries a load in its arm. Lying on its back it takes the fewest supports, and the load then pulls the
layers apart at the neck of the arm: 23 %. Printed on its side it is four times stronger and takes 11.2 cm³ of supports.

## Your own part

```
python orient.py part.stl --hold 0,20,14 --hold 0,-16,14 --pull -22,0,32 --force 0,0,-1 --spread 20
```

| Option | Meaning |
|---|---|
| `--hold X,Y,Z` | a point on a face that is held. Repeat it for more faces |
| `--pull X,Y,Z` | a point on a face that carries the load. Repeat it for more faces, they then move together |
| `--force X,Y,Z` | direction of the force, any length |
| `--torque X,Y,Z` | a torque about this axis instead of a force. It turns like a right-handed screw that is driven along the axis |
| `--spread DEGREES` | the force may lean so far from its direction, to any side: a cone. 90 stands for any direction at all. The default is 0 |
| `--both` | the force acts the opposite way as well, with the same spread |
| `--at X,Y,Z` | where the force acts, as if a stiff lever led from there to its faces. The default is the middle of the faces |
| `--up X,Y,Z` | also judge this position, for example the one you would have chosen |
| `--voxel MM` | side of a voxel. If left out, the part gets up to about 120 000 of them and the box around it 700 000, none smaller than 0.4 mm |
| `--out FOLDER` | where to write the results |

A point stands for the whole face it lies on: a flat side up to its edges and fillets, or the whole wall of a screw hole. Of a round or sculpted
face that makes up more than 40 % of the surface only a spot around the point is taken. Coordinates are those of the STL file, in mm. A mesh viewer
or a CAD program shows them. The first line of the output and the colours in `*-ways.png` tell which faces were taken: look at them before you
believe the rest.

The part, the held faces and the loads can also be kept in a setup file, and there a part can have several loads. `--up`, `--voxel` and `--out` are
given on the command line. This is `examples/hook-two-loads.json`: 20 N hang on the arm and may swing by 20° to any side, and something knocks
against the tip with 3 N, from the left or from the right.

```json
{
  "stl": "hook.stl",
  "hold": [[-1.2, 20.25, 14], [-1.2, -15.75, 14], [-1.2, 20.25, 66], [-1.2, -15.75, 66]],
  "loads": [
    { "pull": [[-22, 0, 32]], "force": [0, 0, -1], "newtons": 20, "spread": 20 },
    { "pull": [[-42, 0, 34]], "force": [0, 1, 0], "newtons": 3, "both": true }
  ]
}
```

| Key of a load | Meaning |
|---|---|
| `pull` | points on the faces that carry this load. A face may carry several loads |
| `force` or `torque` | the direction, or the axis. A load has one of the two |
| `newtons`, `newton_metres` | how strong the force or the torque is. With one load it changes nothing and may be left out, with several it is required |
| `spread`, `both`, `at` | as above, for a force only. Left out: 0, `false`, and the middle of the faces |

All loads act at the same time, each at its worst whatever the others do. One that presses the layers together takes from the others. Only the ratio of
their strengths matters. If they cancel each other out, the program says so and stops.

`--pull`, `--force` and the other options for the load describe one whole load. Used with a setup file they replace all the loads in it.

## How it works

1. **Stress.** The part is cut into voxels, softer where they are only partly filled. The held faces do not move, the faces of one load move together as
   one stiff piece. Linear elasticity gives the stress S everywhere (`elastic.py`). The faces of each load are worked out by themselves, with those of
   the others free, and what the loads do is added up.
2. **Pull between the layers.** For a build direction n the pull at a point is n·S·n. A face that is glued to something stiff cannot get thinner
   when it is drawn out, and that leaves a stress to the side which stretches nothing. So the program also works out the stress that the stretch along n
   would take alone, (1 + ν) n·S·n − ν tr S. Both are summed over the loads, and the smaller sum counts. Layers that are pressed together count as 0.
   A force that may lean is taken in its worst direction at every voxel, one that acts both ways in the worse of the two (`loads.py`).
3. **Strength.** The part is cut into layers of 2.5 voxels across n. Each is judged where it is pulled: the mean of the pull p in it, weighted by the
   pull itself, Σp² / Σp. Parts of the layer that carry nothing do not make it look stronger. The worst layer decides. A position with less than 10 % of the
   pull of the worst of all directions counts as having 10 %, because such small numbers say nothing.
4. **Supports.** Under every surface that faces down and leans more than 50° from vertical, the space down to the part below it or to the plate.
5. **Choice.** The flat sides of the part and 700 directions over the half sphere are tried, both ends of each. A position in which the part would
   stand on next to nothing or fall over is dropped. A flat side replaces another position if its layers are pulled less than 1.5 times as hard and it
   takes at most 30 % of the volume of the part more in supports, or if the two are within 22° of each other.
6. **Suggestion.** Of the offered positions the one with the lowest cost: how many times weaker than the strongest, times (1 + 2 x supports / volume of
   the part).

It began as a part of [Joint Maker](https://github.com/RawMechatronicsOrg/generative-design-lab/tree/main/joint-maker), which grows joints
between beams. The way of judging has changed since.

## What was checked

`python test_orient.py` compares the program with cases that can be worked out by hand:

| Case | By hand | Program |
|---|---|---|
| Force through two sections of a bracket loaded with 1 N, components 0.6 and 0.8 | 0.600 and 0.800 N | 0.600 and 0.800 N |
| Tip of a cantilever 80 x 8 x 8 mm, 1 mm voxels | 0.1440 mm per N | 0.1408 mm per N |
| Supports of a table, a slab of 40 x 30 mm on a leg of 10 x 10 x 20 mm | 22.0 cm³ | 22.0 cm³ |
| A bar 60 x 10 x 10 mm pulled along its length | strongest lying flat, weakest standing | 100 % lying flat, 10 % standing |
| A rod 12 mm thick, twisted by 1 N·m: pull on layers at 45° to its axis, 5.75 mm from the middle | 2.82 MPa | 2.86 MPa |
| A post with an arm, 5 N sideways on its top and 10 N down on the arm: force and bending moment near its foot | 5.00 and 10.00 N, 423 N·mm | 5.00 and 10.00 N, 415 N·mm |
| A force that may lean by 30°: hardest pull, against the worst of 80 straight forces, in three positions | equal | 0.1 to 0.6 % higher |
| A tab bent back and forth, 1.2 mm thick against 4 mm | 11.1 times the pull | 10.1 times the pull |
| A plate on a neck of 3 x 3 mm, tilted by 0, 5 and 11° | hardly any difference | 10.2, 10.7 and 10.6 % |

It also checks that two forces on one face do the same as their sum, that a force far from its faces does the same as one in the middle with a torque,
that the worst of all combinations counts when two loads act both ways, and that loads which cancel each other out are refused.

The size of the voxels matters. For the hook with voxels of 1.0, 0.8, 0.65 and 0.5 mm the suggested position stays the same. Printed as it hangs, it
has 29 to 32 % of that strength, on its back 22 to 25 %. With 1.0 mm another position with the fewest supports is offered, a tilted one with
42 % and 1.6 cm³. Finer voxels also show more stress at the edge of a held face. That can change a single position a lot: tilted to
(0.695, 0, -0.719) the hook has 87 % with 0.65 mm and 54 % with 0.5 mm.

## What it does not know

- **No part from this program has been tested to failure.** The percentages come from a model.
- It compares positions with each other. It does not say at what load the part breaks.
- The part is solid plastic, equally strong in all directions. Infill, walls and the way the lines run inside a layer are not modelled.
- Only the pull across the layers counts. Shear between them does not.
- Supports are an estimate. Your slicer may need more or less, and it is up to you whether they can be taken out.
- For a force that may lean, the two readings of step 2 each take their own worst direction, which need not be the same one. In 30 positions of the hook
  the pull of the worst layer differed by up to 1 % from that of the exact worst direction with a spread of 20°, by 8 % with 45° and by 17 % with
  any direction.
- A position that stands on an edge or on small feet is offered if the numbers allow it. If you do not trust it, judge the nearest flat side with `--up`.
- A face is taken whole. The outside of the taper on the bar mount runs smoothly into the two cheeks of the fork, so a point there holds the cheeks
  too. The example is held by the inside of the taper instead.
- Walls thinner than three voxels do not bend as they should. The program warns when they make up more than 10 % of the surface.
- Results within ten percent of each other are equal.

## Examples

| Setup | Held | Loaded | Force | Offered |
|---|---|---|---|---|
| `hook` | four screw holes | upper side of the arm | down | on its side 100 %, 11.2 cm³ of supports; on its back 23 %, 4.1 cm³ |
| `hook-two-loads` | four screw holes | upper side of the arm; front of the tip | 20 N down, up to 20° to any side; 3 N from the left or right | on its side 100 %, 11.2 cm³; on its back 37 %, 4.1 cm³ |
| `sensor-mount` | the pads of the three feet | the slots in the hub | any direction | tilted 100 %, 5.6 cm³; tilted a little differently 98 %, 0.8 cm³ |
| `bar-mount` | the inside of the taper | four bolt holes of the fork | sideways and back, up to 20° to any side | one position is best in both, 22.4 cm³ |

The knock from the side pulls apart the layers of the hook that is printed on its side, so its lead over the other position gets smaller.

The browser version has the same three parts, with the loads of `hook`, `sensor-mount` and `bar-mount`. It cannot read setup files. One run took 11 to 24
seconds on a desktop computer that had other work to do as well. The hook took twice as long with two loads as with one.

The hook was made for this program. `sensor-mount.stl` and `bar-mount.stl` are parts of our turntable rig
[Orbiter](https://github.com/RawMechatronicsOrg/Orbiter) and come under its hardware licence, CERN-OHL-S-2.0. The code is under the
[MIT licence](../LICENSE) of this repository.

## Files

| File | What |
|---|---|
| `orient.py` | the command line: reads the setup, prints the table, writes the files |
| `mesh.py` | STL files, the faces of a part, the sides it can stand on |
| `voxels.py` | cuts the part into voxels |
| `elastic.py` | stress under the load: conjugate gradients with multigrid |
| `loads.py` | forces and torques: what a setup may say about them, and their worst direction |
| `judge.py` | strength of the layers, supports, and the choice of positions |
| `picture.py` | the chart and the picture of the positions |
| `test_orient.py` | the checks |
