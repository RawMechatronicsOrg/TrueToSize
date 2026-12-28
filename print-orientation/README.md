# Print Orientation

Which way up should a part be printed? Printed layers hold on to each other worse than the plastic itself, so a hook printed in the wrong
position can break at its neck. The position that holds best often needs the most supports. This program takes any STL file, the faces where the
part is held, the faces where it is loaded and the direction of the force. It tries about 1400 positions and offers up to three: the
strongest layers, the fewest supports, and one in between if there is a good one.

The same tool runs [in the browser](https://rawmechatronics.com/tools/print-orientation/), without installing anything.

![The hook in the three offered positions](docs/hook-ways.png)

## Try it

```
pip install -r ../requirements.txt
python orient.py examples/hook.json
```

It needs only numpy, scipy and matplotlib. It prints

```
hook: 28.9 cm3, voxels of 0.86 mm; held 142 mm2, loaded 195 mm2

way               layers    supports   brim   build direction
strongest layers   100 %    11.1 cm3   no     0.000  1.000  0.000
in between          80 %     6.3 cm3   yes    0.494  0.870  0.000
fewest supports     32 %     4.1 cm3   no    -1.000  0.000  0.000
```

and writes to the folder `out`:

- `hook-chart.png`: every position that was tried, with the offered ones marked;
- `hook-ways.png`: the offered positions with their supports, as above;
- `hook-strong.stl`, `hook-even.stl`, `hook-few.stl`: the part turned so that it lies on the plate as it should be printed.

"Layers" is how well the layers hold, compared with the strongest offered position. The build direction is given in the coordinates of the STL
file: it points up on the printer.

![Supports and strength of every position](docs/hook-chart.png)

The hook is screwed to a wall and carries a load in its arm. Lying on its back it takes the fewest supports, and the load then pulls the
layers apart at the neck of the arm: 32 %. Printed on its side it is three times stronger and takes 11.1 cm³ of supports.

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
| `--voxel MM` | side of a voxel. If left out, about 300 000 of them fill the box around the part, but none is smaller than 0.4 mm |
| `--out FOLDER` | where to write the results |

A point stands for the whole face it lies on: a flat side up to its edges and fillets, or the whole wall of a screw hole. Coordinates are those
of the STL file, in mm. A mesh viewer or a CAD program shows them. The first line of the output and the colours in `*-ways.png` tell which faces were
taken: look at them before you believe the rest.

The same can be kept in a setup file, which the browser version uses as well:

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
2. **Layers.** For a build direction n the pull between layers at a point is n·S·n. A position is judged by the hardest pull (99.8 % of the
   plastic is pulled less) and by the mean pull over the layer that is loaded most: the square root of their product.
3. **Supports.** Under every surface that faces down and leans more than 50° from vertical, the space down to the part below it or to the plate.
4. **Choice.** The flat sides of the part and 700 directions over the half sphere are tried, both ends of each. A position in which the part would
   stand on next to nothing or fall over is dropped. A flat side replaces other positions if it is nearly as strong and takes hardly more supports.

The way of judging comes from [Joint Maker](https://github.com/RawMechatronicsOrg/generative-design-lab/tree/main/joint-maker), which grows joints
between beams.

## What was checked

`python test_orient.py` compares the program with cases that can be worked out by hand:

| Case | By hand | Program |
|---|---|---|
| Force through two sections of a bracket loaded with 1 N, components 0.6 and 0.8 | 0.600 and 0.800 N | 0.600 and 0.800 N |
| Tip of a cantilever 80 x 8 x 8 mm, 1 mm voxels | 0.1440 mm per N | 0.1408 mm per N |
| Supports of a table, a slab of 40 x 30 mm on a leg of 10 x 10 x 20 mm | 22.0 cm³ | 22.0 cm³ |
| A bar pulled along its length | strongest lying, weakest standing | the same |

The size of the voxels matters a little. For the hook with voxels of 1.0, 0.86, 0.65 and 0.5 mm the strongest position stays the same. Printed
as it hangs, it has 40 to 42 % of that strength, on its back 33 to 36 %. The position in between moves more, from 80 to 89 %. With 1.0 mm another
position with the fewest supports is offered, a tilted one with 52 % and 1.6 cm³.

## What it does not know

- **No part from this program has been tested to failure.** The percentages come from a model.
- It compares positions with each other. It does not say at what load the part breaks.
- The part is solid plastic, equally strong in all directions. Infill, walls and the way the lines run inside a layer are not modelled.
- Only the pull across the layers counts. Shear between them does not.
- Supports are an estimate. Your slicer may need more or less, and it is up to you whether they can be taken out.
- A position that stands on an edge or on small feet is offered if the numbers allow it. If you do not trust it, judge the nearest flat side with `--up`.
- A face is taken whole. On the bar mount the taper runs smoothly into the two cheeks of the fork, so they count as held too. With only the taper held
  the same position takes the fewest supports, but it has 16 % instead of 8 %, and a slightly different position is the strongest.
- Results within a few percent of each other are equal.

## Examples

| Part | Held | Loaded | Force |
|---|---|---|---|
| `hook` | four screw holes | upper side of the arm | down |
| `sensor-mount` | the pads of the three feet | the slot in the hub | any direction |
| `bar-mount` | the taper | four bolt holes of the fork | sideways and back |

One run took 14 to 25 seconds on a desktop computer.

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
