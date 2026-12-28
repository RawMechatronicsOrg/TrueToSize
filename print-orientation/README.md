# Print Orientation

Which way up should a part be printed? Printed layers hold on to each other worse than the plastic itself, so a hook printed in the wrong
position can break at its neck. The position that holds best often needs the most supports. This program takes any STL file, the faces where the
part is held, the faces where it is loaded and the direction of the force. It tries about 1400 positions and offers up to three: the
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

"Layers" is how well the layers hold, compared with the strongest offered position. The build direction is given in the coordinates of the STL
file: it points up on the printer.

![Supports and strength of every position](docs/hook-chart.png)

A dot above 100 % is a position with stronger layers that is not offered: the part would fall over, or a flat side that is nearly as good was
taken instead.

The hook is screwed to a wall and carries a load in its arm. Lying on its back it takes the fewest supports, and the load then pulls the
layers apart at the neck of the arm: 23 %. Printed on its side it is four times stronger and takes 11.2 cm³ of supports.

## Your own part

```
python orient.py part.stl --hold 0,20,14 --hold 0,-16,14 --pull -22,0,32 --force 0,0,-1
```

| Option | Meaning |
|---|---|
| `--hold X,Y,Z` | a point on a face that is held. Repeat it for more faces |
| `--pull X,Y,Z` | a point on a face that carries the load. Repeat it for more faces, they then move together |
| `--force X,Y,Z` | direction of the force, any length |
| `--swing one` | the force acts that way only (the default). `both`: that way and back. `any`: in any direction |
| `--up X,Y,Z` | also judge this position, for example the one you would have chosen |
| `--voxel MM` | side of a voxel. If left out, the part gets up to about 120 000 of them and the box around it 700 000, none smaller than 0.4 mm |
| `--out FOLDER` | where to write the results |

A point stands for the whole face it lies on: a flat side up to its edges and fillets, or the whole wall of a screw hole. Of a round or sculpted
face that makes up more than 40 % of the surface only a spot around the point is taken. Coordinates are those of the STL file, in mm. A mesh viewer
or a CAD program shows them. The first line of the output and the colours in `*-ways.png` tell which faces were taken: look at them before you
believe the rest.

The same can be kept in a setup file:

```json
{
  "stl": "hook.stl",
  "hold": [[-1.2, 20.25, 14], [-1.2, -15.75, 14], [-1.2, 20.25, 66], [-1.2, -15.75, 66]],
  "pull": [[-22, 0, 32]],
  "force": [0, 0, -1],
  "swing": "one"
}
```

## How it works

1. **Stress.** The part is cut into voxels, softer where they are only partly filled. The held faces do not move, the loaded ones move together as one
   stiff piece. Linear elasticity gives the stress S everywhere (`elastic.py`).
2. **Pull between the layers.** For a build direction n the pull at a point is n·S·n. A face that is glued to something stiff cannot get thinner
   when it is drawn out, and that leaves a stress to the side which stretches nothing. So the program also works out the stress that the stretch along n
   would take alone, (1 + ν) n·S·n − ν tr S, and counts the smaller of the two. Layers that are pressed together count as 0.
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
| A tab bent back and forth, 1.2 mm thick against 4 mm | 11.1 times the pull | 10.1 times the pull |
| A plate on a neck of 3 x 3 mm, tilted by 0, 5 and 11° | hardly any difference | 10.2, 10.7 and 10.6 % |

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
- A position that stands on an edge or on small feet is offered if the numbers allow it. If you do not trust it, judge the nearest flat side with `--up`.
- A face is taken whole. On the bar mount the taper runs smoothly into the two cheeks of the fork, so they count as held too. With only the taper held
  the same two positions are offered, but the one with the fewest supports has 50 % instead of 22 %.
- Walls thinner than three voxels do not bend as they should. The program warns when they make up more than 10 % of the surface.
- Results within ten percent of each other are equal.

## Examples

| Part | Held | Loaded | Force |
|---|---|---|---|
| `hook` | four screw holes | upper side of the arm | down |
| `sensor-mount` | the pads of the three feet | the slots in the hub | any direction |
| `bar-mount` | the taper | four bolt holes of the fork | sideways and back |

The browser version has the same three parts with the same loads. It cannot read setup files. One run took 12 to 15 seconds on a desktop
computer with nothing else to do, and up to 35 on a busy one.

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
| `judge.py` | strength of the layers, supports, and the choice of positions |
| `picture.py` | the chart and the picture of the positions |
| `test_orient.py` | the checks |
