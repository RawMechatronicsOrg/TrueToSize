# How to repeat it

You need a printer with Klipper, a flatbed scanner that gives 1200 dpi, a dark build sheet that comes off the bed, and
Python 3.10 or newer (`pip install -r requirements.txt`). Matte, opaque filament works best.

## 1. Describe your printer

Edit `generators/printer.json`. **Do not print with our values:** if a macro does not exist on your printer, Klipper
skips it and goes on, and then the nozzle runs without a mesh.

| Field | What to put |
|---|---|
| `bed` | Size of the bed, mm |
| `z_speed` | `max_z_velocity` from `printer.cfg`, mm/s |
| `probe_nozzle_temp` | Nozzle temperature while probing, °C. 150 suits a probe that uses the nozzle itself |
| `mesh_command` | `BED_MESH_CALIBRATE`, unless you renamed it as we did |
| `mesh_profile` | Any name; the mesh is taken for each test and is not saved |
| `end_gcode` | Your end macro. It must switch the heaters off |
| `prime` | How much filament your end macro pulls back, mm; 0 if none |
| `pressure_advance`, `max_accel` | Your present values. Every test puts them back at the end |

The scripts assume a 0.5 mm nozzle. For another one pass `--width` and `--layer`. `--help` lists all options; `--temp`,
`--bed` and `--glass` (usable size of the sheet) are the ones to check. Look at the preview PNG before printing, and
stay near the printer during the first layer.

## 2. Print, in this order

| | Test | Command | Time on ours | Gives |
|---|---|---|---|---|
| 1 | Maximum flow | `python generators/max_flow_lines.py` | 5 min | Flow limit, extruder faults, nozzle height along X |
| 2 | Pressure advance | `python generators/pa_lines.py` | 6 min | Pressure advance |
| 3 | Combined sheet | `python generators/combo_sheet.py` | 12 min | Flow, ringing, retraction |
| 4 | Elephant foot | `python generators/foot_comb.py` | 13 min | Elephant foot compensation |

Heating and probing add 10 to 15 minutes to each. If test 1 shows a fault that repeats with the extruder's gear, repair
the extruder first: the other results would be wrong. `temp_flow_plate.py` compares four temperatures, but takes 38 minutes.

## 3. Scan

- Let the sheet cool and leave the lines on it. Lay it print side down, the whole printed frame on the glass.
- Scan at **1200 dpi, 8-bit grey, saved as PNG**, with every automatic correction off (sharpening, contrast, dust removal).
- Tests 1 and 2 need one scan, with the lines along the long side of the scanner, the way the carriage moves.
- Test 3 needs at least two scans, the sheet turned by 90° between them, and four for the 3D relief.
- Test 4 is scanned as a part: lying on its side with the teeth up in the picture, and standing on its teeth. Both across the
  scanner, under the white lid.

## 4. Find the frame

One corner of the printed frame is cut, so that a scan can only be read one way. Turn the scan until that corner is at the
lower right:

```
python analysis/prepare_scan.py scan.png scans/pa --turn 90
```

Open `scans/pa/plate.png`, read off the four corners of the frame in pixels (within about 1 mm, that is 45 px) and run it
again. The order is front-left, back-left, back-right, front-right; for the cut corner give the place where it would be.

```
python analysis/prepare_scan.py scan.png scans/pa --turn 90 --corners "160,5610 160,150 6940,150 6940,5610"
```

It should report a miss of a few pixels for every side.

## 5. Measure

**Maximum flow, extruder, beam**

```
python analysis/line_width.py scans/flow out/max_flow_lines_v0.json out/max_flow_lines_v0.gcode
python analysis/plot_width.py scans/flow
python analysis/feed_rhythm.py scans/flow --turn 22.679 --gear-ratio 5
python analysis/beam_sag.py out/max_flow_lines_v0.json scans/flow
```

`--turn` is your extruder's `rotation_distance`, `--gear-ratio` its gearing. Take 70-80 % of the last flow at which the lines
stay even. Use the output of `beam_sag.py` only if two prints agree.

**Pressure advance**

```
python analysis/score_pa.py scans/pa out/pa_lines_v0.json
```

Trust it when the repeats agree and the measured slope is close to the expected one.

**Combined sheet.** For each scan make a folder with `prepare_scan.py`, then copy the results into one folder as
`plate000.png` with `frame000.json`, `plate090.png` with `frame090.json` and so on. The number says how the sheet was turned
on the scanner; it is `000` when the cut corner is at the upper left of the raw scan, `090` lower left, `180` lower right,
`270` upper right.

```
python analysis/ringing.py scans/combo out/combo_sheet_v0.json
python analysis/flow_tiles.py scans/combo out/combo_sheet_v0.json
python analysis/retraction.py scans/combo out/combo_sheet_v0.json
```

`flow_tiles.py` reads the scans 000, 090 and 270; `ringing.py` says "not resolved" when the waves do not repeat.

**Elephant foot**

```
python analysis/foot.py soles.png side.png out/foot_comb_v0.json
```

## 6. Change one thing and print again

Keep a copy of `printer.cfg` before every change. The number from a scan is a proposal: the next print is the proof.
