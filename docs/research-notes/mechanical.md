# Mechanical / machine-level calibrations of FDM printers (state as of late 2026)

Scope: machine-level calibrations (extruder and axis motion constants, belts, squareness, bed geometry, Z offset, Z artifacts, stepper effects, heater control). Per-filament tuning (flow/EM, pressure advance, temperature, retraction, shrinkage, input shaping) is only touched where it interacts with these. Every entry ends with a "flatbed scan?" verdict for TrueToSize (1200 dpi ≈ 21 µm/px, photometric stereo gives normals and relative micro-relief, accurate XY outlines and hole positions, NO absolute Z height). Verdicts are the researcher's inferences, built on the cited facts.

Recommended order (synthesised from the dependencies stated in the sources below; see Inferences in each section): mechanics sound and belts tensioned → axis rotation_distance from hardware (not measured) → frame squareness / skew → extruder rotation_distance → PID/MPC → bed tramming / Z-tilt / QGL → axis twist compensation (probe on X carriage) → Z offset / first layer → bed mesh → (filament-level: flow, PA, shrinkage, hole compensation) → re-check skew/scale on a large object.

---

## 1. Extruder e-steps / Klipper rotation_distance (and its relation to flow)

### Takeaway
Extruder calibration makes "100 mm requested = 100 mm pushed"; it is a machine constant, separate from the per-filament extrusion multiplier/flow. Klipper's own doc now recommends a slow 50 mm extrusion (G1 E50 F60) measured from a ~70 mm mark; Ellis uses 100 mm at 1 mm/s from a 120 mm mark. Fast extrusion from an LCD "extrude" button is explicitly discouraged.

### Cited Findings
- Definition: rotation_distance = distance the axis moves per full motor revolution; conversion from Marlin steps/mm: `rotation_distance = full_steps_per_rotation × microsteps / steps_per_mm` (200 full steps for 1.8° motors, 400 for 0.9°) — [Klipper Rotation_Distance](https://www.klipper3d.org/Rotation_Distance.html)
- Initial extruder estimate: `rotation_distance = hobbed-gear diameter × 3.14`; grip "varies between printers and even between spools", so calibrate — [Klipper Rotation_Distance](https://www.klipper3d.org/Rotation_Distance.html)
- Klipper procedure: mark filament ~70 mm from extruder intake, measure with calipers, `G91` then `G1 E50 F60` (≈50 s), re-measure; `new = old × actual / requested`, rounded to 3 decimals; repeat if actual and requested differ by more than ~2 mm. Don't use a GUI extrude button ("runs fast and skews results") — [Klipper Rotation_Distance](https://www.klipper3d.org/Rotation_Distance.html)
- gear_ratio: e.g. `gear_ratio: 50:17` for BMG (advertised "3:1" is really 50:17); a "5.18:1" planetary is really 57:11 — [Klipper Rotation_Distance](https://www.klipper3d.org/Rotation_Distance.html)
- Ellis procedure: tape at 120 mm, `M83` then `G1 E100 F60` (1 mm/s), measure remainder; Klipper `new rotation_distance = previous × (actual/100)` (temporary: `SET_EXTRUDER_ROTATION_DISTANCE`); Marlin/RRF `new e-steps = current × (100/actual)` (temporary: `M92`; save `M500` in Marlin, edit `M92` in config.g for RRF). Klipper needs `max_extrude_only_distance` ≥ 101 — [Ellis: Extruder Calibration](https://ellis3dp.com/Print-Tuning-Guide/articles/extruder_calibration.html)
- Hot vs cold: Bowden can be calibrated cold with the tube disconnected; direct drive usually hot; cold test needs `min_extrude_temp: 0` (Klipper) or `M302 P1` (RRF). Inconsistent back-to-back results indicate an extruder or partial-clog problem; iterate several rounds — [Ellis: Extruder Calibration](https://ellis3dp.com/Print-Tuning-Guide/articles/extruder_calibration.html)
- Relation to flow: "Extruder calibration simply ensures that 100mm requested = 100mm extruded"; it is separate from the per-filament extrusion multiplier, and calibrated extruders make EM values comparable across printers — [Ellis: Extruder Calibration](https://ellis3dp.com/Print-Tuning-Guide/articles/extruder_calibration.html)
- Ellis rejects "the slicer knows best, so only e-steps is needed": the slicer flow model is idealised, so EM must still be tuned from real results; and rejects tuning EM by measuring 1–2 cube walls with calipers (a 0.02 mm misread on a 0.4 mm wall ≈ 5 % error) — [Ellis: Misconceptions](https://ellis3dp.com/Print-Tuning-Guide/articles/misconceptions.html)
- Default Marlin `DEFAULT_AXIS_STEPS_PER_UNIT { 80, 80, 400, 500 }` (X, Y, Z, E); M92 editable when `EDITABLE_STEPS_PER_UNIT` is enabled — [Marlin Configuration.h](https://raw.githubusercontent.com/MarlinFirmware/Marlin/bugfix-2.1.x/Marlin/Configuration.h)

Parameter names: Klipper `[extruder] rotation_distance`, `gear_ratio`, `microsteps`, `full_steps_per_rotation`; Marlin `M92 E…` / `DEFAULT_AXIS_STEPS_PER_UNIT`; RRF `M92 E…` in config.g (sources above). Prusa/Bambu: (see Gaps).

### Inferences
- Outdated practice: "extrude 100 mm with the LCD at default speed" — superseded by slow (1 mm/s) commanded extrusion per Klipper and Ellis. Klipper's newer doc uses 50 mm, Ellis 100 mm; both are current.
- Flow (EM) and e-steps are mathematically degenerate in a printed sample: a printed object only reveals their product (volume per mm of filament command). A closed loop that scans prints cannot separate them; TrueToSize should treat e-steps as fixed (calibrated once by the filament-mark test) and fit only EM per filament.
- Flatbed scan? **Partly, but not from a printed sample.** The filament itself can be laid on the scanner glass: a marked filament segment (before/after a commanded extrusion, or a cut-off extruded length) measured at 21 µm/px gives length to ~0.05 mm over 100 mm (~0.05 %), better than a ruler/caliper reading. From printed samples only the e-steps × EM product is observable (line width via relief/outline), so "partly".

### Gaps
- Prusa (Buddy firmware) and Bambu do not expose a user e-steps calibration in the sources I read; I found no official doc on whether/how they calibrate extruder steps (Bambu's flow-dynamics/flow-rate calibration are per-filament, not covered here).
- No source gives a numeric acceptance tolerance beyond Klipper's "repeat if > ~2 mm off over 50 mm".

---

## 2. X/Y/Z steps per mm / rotation_distance; belt pitch; lead screws

### Takeaway
For X/Y/Z, rotation_distance (or steps/mm) should be computed from hardware (belt pitch × pulley teeth; lead-screw lead), not "measured and trimmed" from prints. Klipper explicitly warns that measure-and-trim on axes is not accurate enough and will likely make things worse; CNC Kitchen adds that dimensional error from prints is mostly material shrinkage and should be corrected per material in the slicer, not by changing machine steps.

### Cited Findings
- Belt axis: `rotation_distance = belt_pitch × pulley_teeth`; 2 mm pitch × 20T = 40 — [Klipper Rotation_Distance](https://www.klipper3d.org/Rotation_Distance.html)
- Lead screw: `rotation_distance = screw_pitch × number_of_separate_threads`; T8 (2 mm pitch, 4 starts) = 8; threaded rods: M6 = 1, M8 = 1.25 — [Klipper Rotation_Distance](https://www.klipper3d.org/Rotation_Distance.html)
- "Almost all X, Y, and Z axes should have whole-number values"; round if within 0.01 of a whole number — [Klipper Rotation_Distance](https://www.klipper3d.org/Rotation_Distance.html)
- Warning: measure-and-trim on X/Y/Z is "not accurate enough" and "will likely lead to a worse configuration"; measure belts, pulleys and lead screws instead — [Klipper Rotation_Distance](https://www.klipper3d.org/Rotation_Distance.html)
- Cubes: "a 0.1 mm measuring error on a 20 mm cube is 0.5 %"; elephant foot and bulged corners distort faces; cubes cannot detect skew — [CNC Kitchen](https://www.cnckitchen.com/blog/calibration-cubes-are-bad-this-is-how-you-calibrate-your-3d-printer)
- CaliFlower approach: 100 mm and 50 mm nominal features, 10 reference dimensions each measured 3×, inside and outside measured and averaged to cancel over/under-extrusion; outputs X and Y scale and XY skew — [CNC Kitchen](https://www.cnckitchen.com/blog/calibration-cubes-are-bad-this-is-how-you-calibrate-your-3d-printer)
- Measured: uncalibrated RatRig V-Core 3 was 0.3–0.4 % undersized in X/Y; material shrinkage PLA 0.35 %, PETG 0.4 %, ABS/ASA ≈ 0.7 %. Change steps/mm only if you print a single material; otherwise use a per-material shrink factor (Cura and OrcaSlicer have one built in). X and Y error may differ. One calibration cycle cut machine error by ~an order of magnitude; < 0.1 mm is usually good enough — [CNC Kitchen](https://www.cnckitchen.com/blog/calibration-cubes-are-bad-this-is-how-you-calibrate-your-3d-printer)
- OrcaSlicer's per-filament "Shrinkage (XY)" is a single factor for X and Y; users note X≠Y usually indicates skew; shrinkage should be calibrated before hole/contour compensation — [MakerWorld CaliCross](https://makerworld.com/en/models/15531), [Kingroon on Orca hole compensation](https://kingroon.com/blogs/3d-print-101/understanding-orca-slicer-hole-compensation), [Bambu forum](https://forum.bambulab.com/t/dimensional-accuracy-calibration/112292/13); Orca tolerance test covers X-Y hole and contour compensation — [OrcaSlicer wiki: tolerance calib](https://www.orcaslicer.com/wiki/calibration/tolerance_calib)
- Full-step Z distance with a 1.8° motor and 8 mm lead screw is 0.04 mm (relevant for layer height, §7) — [Snapmaker forum](https://forum.snapmaker.com/t/recommended-layer-heights-multiples-of-0-04mm-between-0-08mm-and-0-28mm/4083), [Duet forum](https://forum.duet3d.com/post/287077)

Parameter names: Klipper `[stepper_x|y|z] rotation_distance` (+ `microsteps`, `full_steps_per_rotation`, `gear_ratio`); Marlin `M92 X Y Z` / `DEFAULT_AXIS_STEPS_PER_UNIT`; RRF `M92`; slicer-side correction: OrcaSlicer filament "Shrinkage (XY)", Cura "Scaling Factor Shrinkage Compensation" (named only generically by CNC Kitchen as Cura's built-in shrink factor).

### Inferences
- Outdated practice: tuning X/Y steps/mm from a 20 mm calibration cube. Current consensus (Klipper, CNC Kitchen) is hardware-derived axis constants + per-material shrinkage + skew correction, measured on large (≥100 mm) features.
- Residual non-integer scale on belt axes (e.g. 0.3–0.4 % on the RatRig) can come from belt tooth/pitch-line effects and tension; it is real but small and is usually lumped into the shrink factor.
- Flatbed scan? **Yes for X/Y, partly for Z.** A 200–280 mm long scan-friendly plate with holes/fiducials gives X and Y scale separately; hole-centre-to-centre distances are insensitive to over/under-extrusion (the same principle as CaliFlower's inner/outer averaging). The machine-vs-material split is still not observable from one material — need two materials or accept a combined "scale per filament". Z: no absolute height, but a tall bar printed upright and laid on its side shows layer lines in the photometric-stereo relief; counting N layer periods over a long length gives mean Z step accuracy (requires layer lines to be resolvable: 0.2 mm layers ≈ 9.5 px at 21 µm — feasible). Critical prerequisite: the scanner's own X (CCD) and Y (carriage) scale must be calibrated against a certified reference, otherwise the scanner's error is folded into the printer's.

### Gaps
- No primary source found on the magnitude of belt pitch-line deviation (GT2 effective pitch diameter vs nominal) on printers.
- No source on flatbed scanner geometric accuracy (carriage-axis vs CCD-axis scale error); this must be measured by TrueToSize itself.
- Prusa and Bambu: no user-facing axis steps calibration documented in the sources read (closed firmware tuning).

---

## 3. Belt tension (frequency method; Klipper/Voron, Prusa, Bambu)

### Takeaway
Belt tension is now set by vibration frequency of a known free span (phone spectrum app, or printer-driven excitation), and on CoreXY the two belts must match. Voron: ~110 Hz on a 150 mm span (A/B), ~140 Hz Z belts. Prusa CORE One: 98/92 Hz (upper/lower) via app or the firmware 6.4.0+ belt-tuning wizard. Bambu: spring auto-tensioners plus a frequency scan that tells you when to re-tension. Klippain Shake&Tune compares belt resonance curves (relative, not absolute).

### Cited Findings
- Voron: A/B span 150 mm (X/Y idler centres to front idler centres), target ≈ 110 Hz ("roughly 2 lb", lower end of the range); tighten/loosen each in turn until equal, move the gantry and recheck. Voron V2 Z belts: 150 mm span, ≈ 140 Hz starting point. Apps: Spectroid (Android), Sound Spectrum Analysis (iOS), Gates Carbon Drive ("motorcycle" mode) — [Voron secondary tuning](https://docs.vorondesign.com/tuning/secondary_printer_tuning.html)
- Ellis's layer-shifting page cites belt tension figures of 120 Hz (X/Y) and 140 Hz (Z) — [Ellis: Layer shifting](https://ellis3dp.com/Print-Tuning-Guide/articles/troubleshooting/layer_shifting.html) (note: differs from Voron's 110 Hz; span conventions may differ — not verified)
- Shake&Tune `COMPARE_BELTS_RESPONSES` (CoreXY/CoreXZ only, not suited to Cartesians): plots both belts' frequency responses; "estimated similarity" near 100 % = matched; unpaired peaks point to belt-path issues; > 2 main peaks hint at mechanical problems; typical main peak magnitude 500k–2M; belts should be same brand, same install time, same tooth count; re-measure after a few hours of printing on new belts. It gives no absolute tension target and defers to Voron's 110 Hz guidance — [Shake&Tune docs](https://github.com/Frix-x/klippain-shaketune/blob/main/docs/macros/compare_belts_responses.md)
- Prusa CORE One: belt tuning wizard from firmware 6.4.0 using controlled excitation + stroboscopic feedback; later moved to Control → Calibrations & Tests and requires axis self-tests to pass; gantry/CoreXY alignment first. Targets: upper 98 Hz, lower 92 Hz (older text: 96/92); allowed: difference ≤ 8 Hz and both within 90–98 Hz; CORE One L: ≤ 95 Hz upper, ≥ 85 Hz lower. Adjust tensioner screws by ½ turn steps — [Prusa: Adjusting belt tension (CORE One)](https://help.prusa3d.com/article/adjusting-belt-tension-core-one_845048), [Prusa: Belt tuning wizard](https://help.prusa3d.com/article/belt-tuning-wizard_973716)
- Prusa forum users report phone readings off by an octave (46 Hz read as 92) and belts drifting from 98/92 into the 80s within a week — [Prusa forum](https://forum.prusa3d.com/forum/prusa-core-one-hardware-firmware-and-software-help/how-often-are-you-tensioning-your-belts) (anecdotal)
- Bambu X1: tension monitored by the printer's frequency scan (f = √(k/m)); when natural frequency changes, re-tension; move axis to end before tightening; recalibrate resonance afterwards. A1: printer prompts during printing; loosen two H2.0 screws one turn, move bed 3× along Y, retighten. H2S: spring tensioner sets tension automatically when the four screws are tightened. A1 mini: run Vibration Compensation afterwards — [Bambu wiki X1](https://wiki.bambulab.com/en/x1/maintenance/belt-tension), [Bambu wiki A1](https://wiki.bambulab.com/en/a1/maintenance/belt_tension), [Bambu wiki H2S](https://wiki.bambulab.com/en/h2s/maintenance/belt-tension), [Bambu wiki A1 mini](https://wiki.bambulab.com/en/A1-mini/maintenance/belt_tension) (from search snippets; X1 page returned HTTP 402 on direct fetch)
- Prusa phase-stepping calibration fails can indicate belt tension problems — [Prusa: Phase Stepping](https://help.prusa3d.com/article/phase-stepping-core-one_914247)

### Inferences
- Order: belt tension before input shaper, phase stepping/motor calibration, skew and scale calibration — every downstream accelerometer- or dimension-based calibration assumes final tension (Bambu and Prusa both re-run resonance/phase calibration after tensioning).
- Outdated practice: "tight as a guitar string" by feel, or tension by deflection without a measured frequency.
- Flatbed scan? **Partly/indirect.** Tension is not directly observable. Symptoms are: X vs Y scale difference on CoreXY when belts mismatch, circles turning elliptical or with flat spots (backlash), and ringing pattern period/amplitude after corners (relief visible in photometric stereo). A scan can flag "belts likely mismatched/loose" but cannot give Hz; the primary measurement should stay acoustic/accelerometer.

### Gaps
- No primary source giving tension in N for GT2 6 mm on printers vs frequency, beyond Voron's "~2 lb".
- Bambu X1/P1 exact procedure not fully retrieved (wiki returned 402).

---

## 4. Frame/axis squareness and skew correction

### Takeaway
Skew is measured on a large printed square/flower/lantern (diagonals AC, BD and side AD, or multi-feature calipers measurement) and corrected in firmware (Klipper `[skew_correction]` + SET_SKEW, Marlin M852 / SKEW_CORRECTION, RRF M556) or, on locked firmware, by G-code post-processing. All firmware docs say: fix mechanics first if skew is significant. Typical consumer printers measure < 0.1°, outliers 0.3–0.55°.

### Cited Findings
- Klipper: measure AC, BD, AD per plane (exclude corner flats for AD); planes XY, XZ, YZ (each optional); `SET_SKEW XY=AC,BD,AD [XZ=…] [YZ=…]`, `SET_SKEW CLEAR=1`, `SKEW_PROFILE SAVE|LOAD|REMOVE=` (+SAVE_CONFIG), `CALC_MEASURED_SKEW AC= BD= AD=`, `GET_CURRENT_SKEW`. Apply in start G-code after homing and after purge/wipe moves near the edge; `SET_SKEW CLEAR=1` in end G-code; correction can push the tool beyond limits; fix mechanics first if significantly skewed — [Klipper Skew_Correction](https://www.klipper3d.org/Skew_Correction.html)
- Klipper `[skew_correction]` section has no options — [Klipper Config_Reference](https://www.klipper3d.org/Config_Reference.html)
- Marlin: `SKEW_CORRECTION` with `XY_DIAG_AC`, `XY_DIAG_BD`, `XY_SIDE_AD` (or `XY_SKEW_FACTOR` directly); `SKEW_CORRECTION_FOR_Z` adds `XZ_DIAG_AC/BD`, `YZ_DIAG_AC/BD`, `YZ_SIDE_AD` or `XZ_SKEW_FACTOR`, `YZ_SKEW_FACTOR`; `SKEW_CORRECTION_GCODE` enables runtime M852 — [Marlin Configuration.h](https://raw.githubusercontent.com/MarlinFirmware/Marlin/bugfix-2.1.x/Marlin/Configuration.h); M852 `I` (XY), `J` (XZ), `K` (YZ), `S` alias of I; factor range −1…1 — [Marlin M852](https://marlinfw.org/docs/gcode/M852.html)
- RRF: `M556 S<d> X<XY> Y<YZ> Z<XZ>`: S = length over which deviation was measured, X/Y/Z = deviations; positive = obtuse angle, negative = acute; only the ratio deviation/S matters; S handling changed across 3.4.5/3.4.6/3.5 — [Duet: Orthogonal axis compensation](https://docs.duet3d.com/User_manual/Tuning/Orthogonal_axis_compensation) (page body did not render; details via [Duet forum](https://forum.duet3d.com/post/305036) and [Duet forum](https://forum.duet3d.com/post/320132)). Maintainer advice: square it mechanically, run minimal compensation — [Duet forum](https://forum.duet3d.com/post/305060)
- CaliFlower (Vector 3D): STL + spreadsheet for X/Y scale and XY skew; scale print up (e.g. 150 %, no rotation) for better accuracy; no Z skew — [Printables CaliFlower](https://www.printables.com/model/682023-califlower-calibration-stl-calculator-mk1), [Bambu forum](https://forum.bambulab.com/t/anyone-used-a-califlower-or-calilatern-for-calibration/187541)
- Measured skew: most printers < 0.1°; Snapmaker J1S > 0.3°; a pre-production A1 Mini 0.55° (~1.7 mm across the bed); RatRig V-Core 3 0.4° fully removed after calibration. Locked firmware (Bambu, Prusa): use OctoPrint plugins / G-code post-processing or square mechanically — [CNC Kitchen](https://www.cnckitchen.com/blog/calibration-cubes-are-bad-this-is-how-you-calibrate-your-3d-printer)
- User example: CaliLantern at 135 % on a Sovol Zero measured −0.266° XY — [Sovol forum](https://forum.sovol3d.com/t/skew-correction-present-on-zero/9294) (anecdotal)
- On Orca/Bambu, some users fold skew into calculators and report residual skew ≈ −0.005° after correction — [CaliCross / skew spreadsheet](https://docs.google.com/spreadsheets/d/16GbZkK-qBmA-TsSA_l0wJZI_Dtr3uakR/edit) (user work, not official)
- Prusa CORE One / Voron V2: gantry squaring/racking is a mechanical procedure before belt tuning — [Prusa belt tension](https://help.prusa3d.com/article/adjusting-belt-tension-core-one_845048), [Voron secondary tuning](https://docs.vorondesign.com/tuning/secondary_printer_tuning.html)

### Inferences
- Skew is the single best fit for TrueToSize. Geometry: for diagonals d1=AC, d2=BD over a square of side ~100 mm, a 0.1° skew changes diagonals by ≈ ±0.12 mm each (Δ ≈ L·sin(θ)/√2 per diagonal); at 21 µm/px a sub-pixel edge fit (typically 0.1–0.2 px ≈ 2–4 µm) resolves ~0.005–0.01° if the scanner itself is square. The scanner's own orthogonality (CCD line vs carriage direction) becomes the limiting error and must be calibrated (e.g. scan the same sample at 0° and 90° rotation; printer skew rotates with the part, scanner skew does not — a reversal method).
- Flatbed scan? **Yes for XY** (hole grid / diagonals, inner+outer edges, no calipers). **Partly for XZ/YZ**: print a thin vertical plate (or an L/triangle standing in XZ or YZ), lay it flat, scan the outline; the layer-line direction visible in relief gives the "X" reference inside the same image. Height limited only by the plate, not by scanner Z.

### Gaps
- Duet doc body not retrieved; exact current RRF M556 sign convention per version needs confirming.
- No official accuracy spec for CaliFlower; accuracy figures are user reports.

---

## 5. Bed leveling: manual tramming, screws_tilt_adjust, Z tilt / QGL, mesh bed leveling, interpolation

### Takeaway
Physical tramming (screws or motorised Z-tilt/QGL) comes first; mesh compensation corrects the remaining non-planarity. Klipper's SCREWS_TILT_CALCULATE outputs "CW 01:15"-style clock-face turns and you iterate until every screw is < 6 minutes. Mesh defaults: probe_count ≥ 3×3, Lagrange ≤ 6 points per axis, bicubic ≥ 4, mesh_pps 2, adaptive meshing available, eddy-current probes can scan. Voron: mesh variance < ~0.05 mm may not need a mesh.

### Cited Findings
- Klipper manual: `BED_SCREWS_ADJUST` visits each screw at Z=0; adjust until paper has "a small amount of friction"; `ADJUSTED` if > ~1/8 turn needed, else `ACCEPT` — [Klipper Manual_Level](https://www.klipper3d.org/Manual_Level.html)
- `SCREWS_TILT_CALCULATE`: screw1 is reference; output "adjust CW 01:15" = 1 full turn + 15 clock minutes (¼ turn); repeat until all adjustments < 6 minutes; rerun probe calibration if the probe has an XY offset; `DIRECTION=CW|CCW` for one-way screws; a `MAX_DEVIATION` parameter exists (exact abort semantics not verified in my fetch) — [Klipper Manual_Level](https://www.klipper3d.org/Manual_Level.html); `screw_thread` default `CW-M3`, options CW/CCW-M3/M4/M5 — [Klipper Config_Reference](https://www.klipper3d.org/Config_Reference.html)
- Z endstop: `Z_ENDSTOP_CALIBRATE` + paper test, then `ACCEPT`, `SAVE_CONFIG` — [Klipper Manual_Level](https://www.klipper3d.org/Manual_Level.html)
- `[z_tilt]` (z_positions, points, retries default 0, retry_tolerance default 0) and `[quad_gantry_level]` (gantry_corners, 4 points, max_adjust default 4, retries, retry_tolerance) — [Klipper Config_Reference](https://www.klipper3d.org/Config_Reference.html)
- Klipper bed mesh: `probe_count` default 3,3 (min 3 per axis); `algorithm` lagrange (capped at 6 probed points) or bicubic (needs ≥ 4 points/axis; `bicubic_tension` 0.2); `mesh_pps` default 2,2 (0 disables interpolation); `move_check_distance` 5 mm, `split_delta_z` 0.025 mm; `fade_start` 1, `fade_end` 0 (disabled; 10 mm suggested); `zero_reference_position`; `ADAPTIVE=1` with `adaptive_margin` (adaptive meshes must not be reused); `faulty_region_N`; `METHOD=scan|rapid_scan` for eddy probes, scan height 2 mm, invalid above 4 mm — [Klipper Bed_Mesh](https://www.klipper3d.org/Bed_Mesh.html)
- Voron: run BED_MESH_CALIBRATE after homing and leveling in PRINT_START; stock-endstop machines need `zero_reference_position` at bed centre; mesh "Variance" < ~0.05 mm may not need a mesh — [Voron secondary tuning](https://docs.vorondesign.com/tuning/secondary_printer_tuning.html)
- Marlin: `MESH_BED_LEVELING` (manual grid, no probe), `AUTO_BED_LEVELING_BILINEAR` (probed grid, `GRID_MAX_POINTS_X` default 3), `AUTO_BED_LEVELING_UBL`; `LCD_BED_TRAMMING` corner menu with `BED_TRAMMING_USE_PROBE` (tolerance default 0.1 mm) and `BED_TRAMMING_VERIFY_RAISED` — [Marlin Configuration.h](https://raw.githubusercontent.com/MarlinFirmware/Marlin/bugfix-2.1.x/Marlin/Configuration.h)
- Axis twist compensation (probe on X carriage, twisted X rail; common on Prusa MK3, Sovol SV06): `AXIS_TWIST_COMPENSATION_CALIBRATE` (default 3 points, `SAMPLE_COUNT=`, `AXIS=Y` supported); must precede screws tilt / Z tilt / mesh; probe XY offsets must be right; not for dockable probes — [Klipper Axis_Twist_Compensation](https://www.klipper3d.org/Axis_Twist_Compensation.html)
- Bambu: "Auto bed leveling" calibration (plus high-temperature bed leveling on H2 for ABS/ASA/PC/PA) — [Bambu wiki: printer calibration](https://wiki.bambulab.com/en/general/printer-calibration), [Bambu H2 screen operation](https://wiki.bambulab.com/en/h2/manual/screen-operation)
- Prusa MK4/S, MK3.9/S, XL: loadcell probes the mesh and sets the first layer automatically before each print — [Prusa: Loadcell](https://help.prusa3d.com/article/loadcell-mk4-s-mk3-9-s-xl_401253)

### Inferences
- Dependency chain: frame square → gantry level (Z-tilt/QGL or screws) → axis twist compensation (if probe on carriage) → probe Z offset → mesh. A mesh measured with an uncompensated twisted X rail bakes probe error into the bed.
- Flatbed scan? **Partly.** A full-bed array of first-layer patches (Ellis-style) scanned with photometric stereo shows local over/under-squish texture (gaps vs ridges, line visibility) per region, which maps to residual local Z-error relative to the rest of the bed — a relative map, not mm. It can validate a mesh/tramming result and detect axis twist (squish trend along X), but cannot replace probing. Calibrating "texture score → µm of Z error" would need a deliberate wedge/ramp of Z-offsets in one print (known Δz per patch) as an in-image ruler.

### Gaps
- Klipper `MAX_DEVIATION` exact semantics not verified (my fetch summary was ambiguous).
- No source fetched for RRF G29/M671 (leadscrew levelling) or Prusa/Bambu mesh density specifics.

---

## 6. Z offset / first-layer calibration (Prusa Live-Z, test patterns, probe offsets, thermal expansion)

### Takeaway
Z offset is set coarsely (paper/PROBE_CALIBRATE) and finished visually on first-layer patches with 0.01 mm live baby-steps; loadcell/nozzle-contact printers (Prusa MK4/CORE One family, Bambu) automate it each print. On enclosed and large printers Z drifts with frame/gantry thermal expansion: heat soak (≥ 1 h for Voron V2/Trident), gantry backers, or Klipper `z_thermal_adjust`.

### Cited Findings
- Ellis first layer: scatter `First_Layer_Patch-<h>mm` squares across the bed; not enough squish = gaps / light through lines; too much = lines vanish, ridges/hairs, waviness; target: lines clearly visible at centre; err slightly toward more squish. Adjust in 0.01 steps: Klipper `SET_GCODE_OFFSET Z_ADJUST=±0.01 MOVE=1`; Marlin `M290 Z±0.01` (babystepping enabled). Save: Klipper `Z_OFFSET_APPLY_ENDSTOP` or `Z_OFFSET_APPLY_PROBE` + `SAVE_CONFIG`; Marlin `M500`. Author prefers first layer ≥ 0.25 mm, line width ≥ 120 % — [Ellis: First layer squish](https://ellis3dp.com/Print-Tuning-Guide/articles/first_layer_squish.html)
- Paper gives only a relative, rough starting point, not an absolute measure — [Ellis: Misconceptions](https://ellis3dp.com/Print-Tuning-Guide/articles/misconceptions.html)
- Klipper `PROBE_CALIBRATE` (Switchwire/Tap/other probes) for probe Z offset — [Voron secondary tuning](https://docs.vorondesign.com/tuning/secondary_printer_tuning.html)
- Prusa loadcell machines: first layer calibrated automatically during mesh bed leveling; manual first-layer calibration and sheet profiles not necessary; live-adjust during a print is not saved for the next print; persistent offset via PrusaSlicer Printer → General → Z offset (negative = more squish) — [Prusa: Loadcell](https://help.prusa3d.com/article/loadcell-mk4-s-mk3-9-s-xl_401253); older MK3S text says Live-Z adjustments persist — [Prusa: Live adjust Z](https://help.prusa3d.com/article/live-adjust-z_112427)
- Thermal drift: Z offset drifts upward as the chamber heats on Voron V2; heat soak ≥ 1 h for V2/Trident; 5–10 min suffices for unenclosed printers with thick or extrusion-mounted beds; mitigations: gantry backers (MGN9/titanium/steel) + `z_thermal_adjust`, or auto-Z (Klicky/Euclid, klipper_z_calibration) — [Ellis: Thermal drift](https://ellis3dp.com/Print-Tuning-Guide/articles/troubleshooting/first_layer_squish_consistency_issues/thermal_drift.html)
- `[z_thermal_adjust]`: frame-mounted sensor; `temp_coeff` default 0.0 mm/°C, `smooth_time` 2 s, `z_adjust_off_above`, `max_z_adjustment` — [Klipper Config_Reference](https://www.klipper3d.org/Config_Reference.html); `temp_coeff` fitted with measure_thermal_behavior — [tanaes/measure_thermal_behavior](https://github.com/tanaes/measure_thermal_behavior); frame settling ≈ 1 h, up to 1–2 h reported — [Duet forum](https://forum.duet3d.com/post/276855)

### Inferences
- Outdated: paper test as the final Z offset; manual Live-Z on loadcell machines (still possible as fine-tune).
- Flatbed scan? **Partly.** No absolute thickness, so the scanner cannot read "first layer = 0.20 mm". But the squish criterion itself is a surface-texture criterion (Ellis judges by eye), which photometric stereo can quantify: gaps between lines show as deep narrow normals discontinuities; over-squish shows as ridges/wavy relief. A print with patches at known Z-offset steps (e.g. −0.06…+0.06 mm) gives a self-referenced optimum: pick the patch whose texture metric is best and set offset accordingly. Backlit (transmission) scanning, if the scanner has a transparency unit, would additionally reveal gaps as light leakage — consistent with Ellis's "light through the lines" cue.

### Gaps
- No numeric magnitude of thermal Z drift found in text (Ellis shows it only as a graph image).
- Bambu's nozzle-offset/first-layer lidar internals not retrieved.

---

## 7. Z wobble / Z banding and Z-axis artifacts

### Takeaway
Regularly spaced horizontal bands point to mechanics (lead screw, nut, coupler, Z belt); irregular bands point to thermal/extrusion causes. A band period equal to the lead-screw lead (e.g. 8 mm on T8) implicates the screw/coupler. "Magic number" layer heights (multiples of the full-step Z distance, 0.04 mm for 1.8° + 8 mm lead) avoid microstep-position error per layer; their benefit is debated and small on modern drivers.

### Cited Findings
- Regularly spaced bands are a strong clue of a mechanical cause (lead screw, belt, pulleys); irregular spacing suggests temperature/extrusion instability — [Obico Z banding guide](https://www.obico.io/blog/fixing-z-banding-wobble-a-comprehensive-guide/), [Flashforge](https://www.flashforge.com/blogs/news/z-banding-in-3d-printing)
- A user matched band spacing to the leadscrew and found a bent screw producing a once-per-revolution wobble; roll the screw on a flat surface to test straightness; Oldham couplers reduce runout transfer from slightly bent screws — [V1 Engineering forum](https://forum.v1engineering.com/t/z-banding-bent-z-screw/5789), [Anycubic guide](https://store.anycubic.com/blogs/3d-printing-guides/fix-z-banding-wobble)
- Magic numbers: 1.8° motor + 8 mm lead → 0.04 mm per full step → layer heights 0.08/0.12/0.16/0.20/0.24/0.28; with a 2 mm lead the full step is 0.01 mm and the issue mostly disappears; skeptics note mesh compensation moves Z in small increments anyway — [Snapmaker forum](https://forum.snapmaker.com/t/recommended-layer-heights-multiples-of-0-04mm-between-0-08mm-and-0-28mm/4083), [Duet forum](https://forum.duet3d.com/post/287077), [Duet forum](https://forum.duet3d.com/post/1705)
- Microsteps are less positionally precise than full steps (windings at intermediate current); microsteps "bunch" non-linearly — [Monolithic Power](https://www.monolithicpower.com/en/learning/resources/why-microstepping-isnt-as-good-as-you-think), [TI SLOA293](https://ti.com/lit/sloa293)

### Inferences
- With bed-mesh compensation active, the Z motor is constantly at non-full-step positions, which weakens the magic-number argument (forum skeptic point above); fade_end (§5) restores full-step positions after the fade height.
- Flatbed scan? **Partly — good fit if the part is laid on its side.** Print a tall thin wall/bar, lay it on the glass: (a) the side-wall relief shows layer lines and any periodic band (period measurable to ~0.02 mm over many cycles; compare to lead-screw lead → screw/coupler diagnosis, compare to layer-height pattern → magic-number/microstep issue); (b) the silhouette of the wall edge shows lateral wobble amplitude (XY displacement vs height) with sub-pixel edge fits. Z wobble (lateral) is directly measurable; Z banding (layer thickness modulation) shows as relief/gloss modulation — relative only.

### Gaps
- No primary measurement study of band amplitude vs lead-screw runout found.
- No Klipper doc on magic numbers retrieved (full-step Z distance follows from rotation_distance/200, but I did not find it stated in Klipper docs).

---

## 8. Microstepping and stepper current effects on accuracy (salient cycle / VFA)

### Takeaway
Microstepping adds resolution, not accuracy: microstep positions are non-linear within each full step and incremental torque per microstep is small (≈ 5 % of full-step torque at 1/32). This shows up as fine periodic surface marks (VFA). Prusa CORE One's "Phase Stepping" and Bambu's "Motor noise cancellation" calibrate per-motor drive waveforms with an accelerometer to suppress them.

### Cited Findings
- Microsteps are not as precise as full steps; feedback is used to compensate — [US patent 6013998 (microstep compensation)](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6013998)
- TI: microsteps bunch rather than spread evenly; ±0.05° stopping accuracy on a 1.8° motor is "excellent"; DRV8424 showed ±0.03° (vendor test) — [TI SLOA293](https://ti.com/lit/sloa293)
- Incremental torque: 1/8 step ≈ 20 % of full-step torque; 1/32 ≈ 5 %; driver current accuracy ~5 % of full scale and channel mismatch degrade positioning; even perfect sine/cosine current doesn't give perfectly linear motion — [Monolithic Power](https://www.monolithicpower.com/en/learning/resources/why-microstepping-isnt-as-good-as-you-think)
- Hackaday: microsteps are physically executed but usually don't add positioning accuracy — [Hackaday microstep tag](https://hackaday.com/tag/microstep)
- Prusa Phase Stepping (CORE One family): per-motor custom drive signal to reduce VFAs and noise from motor manufacturing variance; calibration records accelerometer data (external accelerometer on CORE One, built-in on CORE One L); don't calibrate several printers side by side; failure → check belt tension — [Prusa: Phase Stepping](https://help.prusa3d.com/article/phase-stepping-core-one_914247)
- Bambu "Motor noise cancellation": measures each motor's imperfections and applies compensation in real time; makes surface smoother; may only be available from Bambu Studio's device calibration menu on some models — [Bambu wiki: printer calibration](https://wiki.bambulab.com/en/general/printer-calibration), [Bambu forum](https://forum.bambulab.com/t/motor-noise-cancelling-calibration-issue/47078)

### Inferences
- Expected VFA spatial periods (derived, not sourced): GT2 20T (rotation_distance 40 mm), 200 full steps → 0.2 mm per full step, 0.8 mm per electrical cycle (4 full steps); 0.9° motors halve these. At 21 µm/px both are 10 and 38 px — resolvable. A spectrum of wall relief along X/Y vs these frequencies separates motor artifacts from belt-tooth artifacts (2 mm period for GT2) and from pulley eccentricity (40 mm period).
- Flatbed scan? **Partly — promising.** Lay printed walls (e.g. a square tube with walls parallel to X, Y and 45°) on the scanner; photometric stereo relief + FFT along the wall gives VFA period and relative amplitude. Cannot set the firmware compensation (Prusa/Bambu calibrations are closed and accelerometer-based), but can verify before/after and diagnose cause (motor vs belt vs pulley).

### Gaps
- No primary source quantifying VFA amplitude (µm) on printers; no Klipper-native equivalent of phase stepping found in sources read.
- "Salient cycle" term: no source found in this pass.

---

## 9. Nozzle/hotend and bed PID tuning (briefly), MPC

### Takeaway
PID autotune is a one-off machine calibration done at printing temperature (fan state matching printing), redone after changing heater/thermistor/sock. Marlin, Prusa firmware and Kalico (Klipper fork) offer MPC as a model-based alternative; mainline Klipper documents `pid`/`watermark` control.

### Cited Findings
- Klipper: `PID_CALIBRATE HEATER=extruder TARGET=<t>` / `HEATER=heater_bed TARGET=60`, then `SAVE_CONFIG` — [3DPrintBeginner](https://3dprintbeginner.com/hotend-and-heatbed-pid-tuning-in-klipper/), [Obico](https://obico.io/blog/klipper-pid-tuning); mainline `control:` is `pid` or `watermark` — [Klipper Config_Reference](https://www.klipper3d.org/Config_Reference.html)
- Marlin: `M303 E0 C8 S210` (hotend), `M303 E-1 C8 S90` (bed), `M303 E-2 C8 S50` (chamber); `PIDTEMP`, `PIDTEMPBED` — [Marlin Configuration.h](https://raw.githubusercontent.com/MarlinFirmware/Marlin/bugfix-2.1.x/Marlin/Configuration.h), [Marlin M303](https://marlinfw.org/docs/gcode/M303.html); MPC via `MPCTEMP` and `M306 T` — [DREMC guide](https://support.dremc.com.au/support/solutions/articles/51000266870-pid-calibration)
- Prusa: PID calibration in LCD Menu → Calibration (Buddy fw ≥ 2.0.12, optional) — [Prusa: PID tuning](https://help.prusa3d.com/en/article/pid-tuning_2265)
- Kalico: `control: mpc` with `heater_power`, filament density/heat-capacity; `MPC_CALIBRATE HEATER=<h> [TARGET=] [FAN_BREAKPOINTS=]`; ported from Marlin — [Kalico MPC docs](https://docs.kalico.gg/MPC.html), [Klipper discourse](https://klipper.discourse.group/t/model-predictive-temperature-control-port-for-klipper/12850)
- PID constants are not portable across printers or firmware — [DREMC guide](https://support.dremc.com.au/support/solutions/articles/51000266870-pid-calibration)

### Inferences
- Dependency: PID before e-steps-hot test and before first layer (temperature oscillation → extrusion oscillation).
- Flatbed scan? **No (weakly indirect).** Temperature oscillation can produce periodic gloss/width banding on walls, which scan relief could detect, but it is not separable from other Z-banding causes without the heater log; use the firmware's autotune and temperature log.

### Gaps
- Bambu does not expose PID tuning in sources read.

---

## 10. Summary: which mechanical calibrations can a flatbed scan close the loop on?

### Takeaway
Strong fits: XY skew, X/Y scale (via hole centres, independent of extrusion width), lateral Z wobble and periodic surface artifacts (VFA/belt/pulley spectra) on parts laid on their side. Partial: XZ/YZ skew (plate laid flat), Z scale via layer-line counting, first-layer/Z-offset and bed-flatness as a relative texture map, belt mismatch symptoms. Not observable: e-steps separately from flow (except by scanning the filament itself), belt tension in Hz, PID, absolute first-layer thickness.

### Cited Findings
- Large features beat cubes; average inner and outer dimensions to cancel extrusion; < 0.1 mm error is usually good enough; typical skew < 0.1°, outliers 0.3–0.55°; shrinkage 0.35–0.7 % by material — [CNC Kitchen](https://www.cnckitchen.com/blog/calibration-cubes-are-bad-this-is-how-you-calibrate-your-3d-printer)
- Firmware skew inputs are exactly diagonals AC, BD and side AD per plane (Klipper SET_SKEW, Marlin XY_DIAG_AC/BD, XY_SIDE_AD) — [Klipper Skew_Correction](https://www.klipper3d.org/Skew_Correction.html), [Marlin Configuration.h](https://raw.githubusercontent.com/MarlinFirmware/Marlin/bugfix-2.1.x/Marlin/Configuration.h)
- Axis constants should come from hardware, not from measured prints — [Klipper Rotation_Distance](https://www.klipper3d.org/Rotation_Distance.html)
- First-layer judgment is visual texture (gaps/light through lines vs ridges) — [Ellis: First layer squish](https://ellis3dp.com/Print-Tuning-Guide/articles/first_layer_squish.html)

### Inferences
| Calibration | Scan verdict | What to print / measure |
|---|---|---|
| Extruder e-steps | Partly (scan the filament, not the print) | Marked filament strip before/after G1 E50 F60; length on glass |
| X/Y axis scale | Yes | Long plate with hole grid; centre-to-centre distances; correct as per-filament shrinkage unless single material |
| Z axis scale | Partly | Tall bar laid on side; count layer-line periods over length |
| Belt tension | Partly/indirect | X vs Y scale mismatch on CoreXY, circle ellipticity, ringing relief; Hz still needs mic/accelerometer |
| XY skew | Yes (best fit) | Hole grid/diagonals ≥ 150 mm; output SET_SKEW AC,BD,AD or M852/M556 values |
| XZ/YZ skew | Partly | Vertical plate/triangle printed upright, scanned flat |
| Tramming / mesh / axis twist | Partly (relative map) | Full-bed first-layer patches; texture metric per patch |
| Z offset | Partly | Patches at stepped Z offsets in one print; pick best texture |
| Z wobble / banding | Partly (good) | Tall wall on its side; silhouette wobble + relief period vs lead-screw lead |
| Microstep / VFA | Partly (diagnostic) | Walls along X, Y, 45°; relief FFT at 0.2/0.8/2/40 mm periods |
| PID | No | Use autotune + temp log |

- Scanner self-calibration is the gating prerequisite for every "Yes": scale along CCD vs carriage axes and their orthogonality must be known better than the printer error targeted (~0.05 % scale, ~0.01° angle). A reversal method (scan sample at 0°/90°/180°) separates scanner from part error.
- Outdated practices to flag in the almanac: 20 mm cube for steps/mm; X/Y steps tuned from prints; fast LCD extrusion for e-steps; paper test as final Z; belt tension by feel; EM from caliper-measured single walls; skew ignored because "cube edges measure right".

### Gaps
- No published study found of flatbed-scanner-based printer calibration; all scan verdicts above are engineering inferences to be validated by TrueToSize experiments.
