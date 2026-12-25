# FDM calibration order and the ecosystem of guides and test generators (state as of Dec 2026)

Scope: for TrueToSize (closed loop: generate sample → print → flatbed scan → correction → repeat). Covers the order of calibrations across the major guides, the catalogue of test generators, where each value is stored, and how people currently score test prints.

Fetch notes: every page on wiki.bambulab.com returned HTTP 402 to the fetcher, so the Bambu claims below come from search-result excerpts of those wiki pages and from Bambu forum threads. The OrcaSlicer wiki was read on github.com/OrcaSlicer/OrcaSlicer/wiki. The licences were checked with the GitHub API (`gh api repos/<owner>/<repo>`) on 2026-12-21.

## Q1. Calibration order across the major sources, the consensus order, and when to redo what

### Takeaway
Every source starts with mechanics and heaters: frame and belts, PID, extruder steps/rotation distance, then first layer or Z offset. Next comes the per-filament block, in which temperature always comes first. Max volumetric speed sits near temperature in Orca's order but late in Obico's. The sources disagree only on the PA ↔ flow/EM order. Orca, Ellis and Bambu put PA (Flow Dynamics) before flow. Obico and Teaching Tech put flow before PA, and Teaching Tech says flow should be revisited after PA. Orca itself says "either can be calibrated first" and asks you to rerun PA if flow changed a lot. The working answer is to iterate PA ⇄ flow until both settle. Retraction comes after PA and flow. Dimensional work (shrinkage, skew, hole/contour compensation) comes last, after the filament profile is settled. Motion tuning (input shaper, cornering, max speed/accel) is a printer-level branch that is mostly independent of the filament, except that turning the input shaper on or off changes PA.

### Cited Findings

**OrcaSlicer (official wiki, Calibration Guide)**
- Order of the filament block, "repeat for each new filament": 1 Temperature, 2 Max Volumetric Speed, 3 Pressure Advance, 4 Flow Ratio, 5 Retraction. The guide says to "Follow them in the order shown, as each test builds on the results of the ones before it." — [OrcaSlicer wiki: calibration_guide](https://github.com/OrcaSlicer/OrcaSlicer/wiki/calibration_guide)
- Temperature comes first because it sets viscosity and "every following test depends on it". Max volumetric speed is run after temperature, and the limit is then set 10–20 % below the result. — [OrcaSlicer calibration_guide](https://github.com/OrcaSlicer/OrcaSlicer/wiki/calibration_guide)
- PA comes before Flow Ratio because PA is "the value most often wrong (or never calibrated at all)". A tip on the same page says "either can be calibrated first", and a quick PA test should be rerun if Flow Ratio changes a lot. — [OrcaSlicer calibration_guide](https://github.com/OrcaSlicer/OrcaSlicer/wiki/calibration_guide)
- Retraction comes after PA and Flow Ratio, and "The default values usually work well." Optional advanced tests follow: Cornering, Input Shaping, VFA, Adaptive PA. Tolerance comes last. — [OrcaSlicer calibration_guide](https://github.com/OrcaSlicer/OrcaSlicer/wiki/calibration_guide)

**Andrew Ellis — Print Tuning Guide (Klipper/Voron community de-facto standard)**
- Order of the Tuning section in the site menu: Extruder Calibration → Build Surface Preparation → First Layer Squish → Pressure/Linear Advance (Pattern, Tower, and the deprecated Lines method) → Extrusion Multiplier → PA/EM Oddities → Cooling and Layer Times → Retraction → Infill/Perimeter Overlap → Stepover. The Advanced section follows: Max Volumetric Flow, Motor Currents, Max Speeds and Accels. Gantry squaring appears in the menu before Tuning. — [Ellis Print Tuning Guide](https://ellis3dp.com/Print-Tuning-Guide/)
- Prerequisites for EM: calibrate the extruder first ("100mm requested = 100mm extruded") and tune PA first. — [Ellis: Extrusion Multiplier](https://ellis3dp.com/Print-Tuning-Guide/articles/extrusion_multiplier.html)
- The only stated prerequisite for PA is "You should calibrate your extruder first". — [Ellis: PA introduction](https://ellis3dp.com/Print-Tuning-Guide/articles/pressure_linear_advance/introduction.html)
- First layer squish requires a calibrated extruder and a rough Z offset. — [Ellis: First Layer Squish](https://ellis3dp.com/Print-Tuning-Guide/articles/first_layer_squish.html)
- Temperature: "temp changes can have a minor effect on PA values". — [Ellis: PA/EM Oddities](https://ellis3dp.com/Print-Tuning-Guide/articles/pa_em_oddities.html)
- Ellis has no separate temperature-tower step in the Tuning menu, as seen in the menu listing. — [Ellis guide index](https://ellis3dp.com/Print-Tuning-Guide/)

**Teaching Tech (Michael Laws) calibration site**
- Tab order: Frame Check → PID Autotune → E-steps → First Layer → Baseline Print (20 mm cube) → Slicer Flow Calibration (single-wall cube, measured with calipers) → Stepper driver current → Temperature tower → Retraction tower → Speed & Max Flow → Acceleration/Jerk tower → Linear Advance → XYZ steps (with a dial gauge, optional). — [Teaching Tech calibration](https://teachingtechyt.github.io/calibration.html)
- Reasons given on the page: the frame check comes first so that mechanical faults are not mistaken for tuning problems. PID comes early for heater safety. The first layer is "intentionally placed before others". E-steps must be correct before flow. Temperature and retraction may be done in either order and may need several passes. Flow may need revisiting after linear advance. XYZ steps come only after belts and driver current. — [Teaching Tech calibration](https://teachingtechyt.github.io/calibration.html)

**Klipper (official docs)**
- Config checks, in order: verify temperature → M112 → heaters → stepper enable pin → endstops → stepper motors → extruder motor → PID. Next steps: bed levelling, slicer setup, pressure advance ("After one has verified that basic printing works"), resonance compensation (if there is ringing), and other calibration. — [Klipper Config checks](https://www.klipper3d.org/Config_checks.html)
- `rotation_distance` and nozzle temperature must be tuned before PA. PA depends on the extruder, the nozzle and the filament, including manufacturer and pigment, and on temperature and extrusion rate. Calibrate "on each printer and with each spool". — [Klipper Pressure Advance](https://www.klipper3d.org/Pressure_Advance.html)

**Voron docs**
- Tuning is described as "steps and processes after everything is working". Secondary printer tuning order: Gantry racking & squaring → Belt tension (about 110 Hz A/B, 140 Hz Z) → Bed mesh → Input shaper (links to Klipper) → Print tuning (delegated to Ellis's guide for PA and EM). — [Voron Secondary Printer Tuning](https://docs.vorondesign.com/tuning/secondary_printer_tuning.html); [Voron tuning index](https://docs.vorondesign.com/tuning/)
- Voron recommends generating a mesh before every print instead of using a saved one, because the mesh changes with bed, chamber and frame temperatures. — [Voron Secondary Printer Tuning](https://docs.vorondesign.com/tuning/secondary_printer_tuning.html)

**Prusa**
- Printers with a LoadCell (CORE One, MK4/S, MK3.9/S, XL) calibrate the first layer automatically. On other models, Live Adjust Z is used, typically between −1.5 and −0.2. After replacing the sensor or disassembling the extruder, run the full First Layer Calibration. — [Prusa KB: Live adjust Z](https://help.prusa3d.com/article/live-adjust-z_112427)
- Input shaper is pre-calibrated at the factory. Calibration with the optional accelerometer is needed mainly on modified printers. Phase stepping calibration (against VFA and noise) is part of the starting wizard and also needs the accelerometer. Do not run it next to other working printers, whose motion disturbs the measurement. — [Prusa KB: Accelerometer](https://help.prusa3d.com/article/accelerometer-core-one-mk4-s-mk3-9-s_729349); [Prusa KB: Phase stepping](https://help.prusa3d.com/cs/article/phase-stepping-core-one_914247)
- Order, according to a Prusa support reply on the forum: input shaper before phase stepping. Belt tension should be fixed before both. — [Prusa KB: Accelerometer](https://help.prusa3d.com/article/accelerometer-core-one-mk4-s-mk3-9-s_729349) (search summary; the forum reply was not opened)
- Community thread (not official): "a perfectly calibrated live z will change after extrusion multiplier has changed", so Live Z has to be rechecked after EM changes. — [Prusa forum: Correct Order of Calibration?](https://forum.prusa3d.com/forum/original-prusa-i3-mk3s-mk3-assembly-and-first-prints-troubleshooting/correct-order-of-calibration)

**Bambu Lab**
- The printer's automatic calibration covers bed levelling, vibration compensation (a resonance measurement), motor noise cancellation and nozzle height. Flow dynamics (K) is calibrated per filament, and the result is saved in the printer. On the X1, auto flow-rate calibration measures the patterns with the Micro-Lidar. The A1 uses an eddy-current sensor in the nozzle. — [Bambu wiki: printer calibration](https://wiki.bambulab.com/en/general/printer-calibration); [Bambu wiki: flowrate calibration by microlidar](https://wiki.bambulab.com/en/knowledge-sharing/flowrate-calibration-by-microlidar) (search excerpts; the wiki returns HTTP 402 to direct fetches)
- The Bambu wiki advises running Flow Dynamics calibration "prior to" Flow Rate calibration. Manual flow-rate calibration has two stages, Coarse and Fine. Max volumetric speed is needed mainly for generic or third-party filaments, and its formula is `start + height × step`. — [Bambu wiki: calibration_flow_rate](https://wiki.bambulab.com/en/software/bambu-studio/calibration_flow_rate); [Bambu wiki: volumetric speed](https://wiki.bambulab.com/en/knowledge-sharing/volumetric-speed) (search excerpts)
- A Bambu forum user recommends the opposite order, flow rate first and K after it. This is community advice. — [Bambu forum: flow dynamics and flow rate](https://forum.bambulab.com/t/flow-dynamics-and-flow-rate/172602)

**Obico (blog guide built on OrcaSlicer)**
- Order: 1 Temperature → 2 Flow Rate → 3 Pressure Advance → 4 Retraction → 5 Tolerance → 6 Max Volumetric Speed → 7 Cornering/Jerk/JD → 8 Input Shaping. It says outright: "Always perform Pressure Advance calibration after Flow Rate calibration", because with wrong flow, PA compensates inaccurately. — [Obico: OrcaSlicer comprehensive calibration guide](https://www.obico.io/blog/orcaslicer-comprehensive-calibration-guide/)
- Note: this contradicts the order in the official Orca guide (PA → Flow). — [OrcaSlicer calibration_guide](https://github.com/OrcaSlicer/OrcaSlicer/wiki/calibration_guide)

**SuperSlicer (calibration menu, built-in help)**
- "The printer has to be calibrated first, then the filament and then the slicer." Printer group: extruder calibration (no menu entry, "can't be calibrated by a print") and bed levelling (5 patches). Filament group: flow, then temperature. Slicer group: bridge flow, ironing, calibration cube (XY compensation). — [SuperSlicer resources/calibration/introduction.html](https://github.com/supermerill/SuperSlicer/blob/master/resources/calibration/introduction.html)

**CNC Kitchen (dimensional accuracy)**
- Order: first the filament profile (temperature, flow, retraction, PA), then print the CaliFlower and measure it, correct skew in firmware or the slicer, apply a per-material shrink factor, and reprint to verify. One cycle cuts the error by about 10×, with a target of about 0.1 mm. — [CNC Kitchen: Calibration cubes are bad](https://www.cnckitchen.com/blog/calibration-cubes-are-bad-this-is-how-you-calibrate-your-3d-printer)

**Cura Calibration Shapes (wiki)**
- Retraction "can change according to temperature so it's better to do this at the end". — [5axes Calibration-Shapes wiki: Retract Tower](https://github.com/5axes/Calibration-Shapes/wiki/Retract-Tower)

**Redo triggers (what to recalibrate after which change)**
- Redo PA when changing: filament type or brand (colours of one material are usually close), nozzle size, a large hotend temperature change, input shaper on/off, hotend, extruder or bowden length. — [Ellis: PA introduction](https://ellis3dp.com/Print-Tuning-Guide/articles/pressure_linear_advance/introduction.html)
- Klipper: PA per printer and per spool. Temperature and extrusion rate affect it. — [Klipper Pressure Advance](https://www.klipper3d.org/Pressure_Advance.html)
- EM is "a per-filament setting": at least per brand and type, and possibly per colour or spool. — [Ellis: Extrusion Multiplier](https://ellis3dp.com/Print-Tuning-Guide/articles/extrusion_multiplier.html)
- Obico: temperature for each new filament; MVS for each filament used at high speed; PA when the material changes; tolerance when the filament type or brand changes (different shrinkage). — [Obico guide](https://www.obico.io/blog/orcaslicer-comprehensive-calibration-guide/)
- Skew is a printer property. Shrinkage is a material property (PLA ≈0.35 %, PETG ≈0.4 %, ABS/ASA ≈0.7 % in the author's tests). — [CNC Kitchen](https://www.cnckitchen.com/blog/calibration-cubes-are-bad-this-is-how-you-calibrate-your-3d-printer)
- Prusa: full first-layer calibration after a sensor replacement or extruder disassembly. — [Prusa KB: Live adjust Z](https://help.prusa3d.com/article/live-adjust-z_112427)
- Voron: bed mesh before every print. — [Voron docs](https://docs.vorondesign.com/tuning/secondary_printer_tuning.html)

### Inferences
- **Consensus dependency graph** (assembled from the sources above, not stated anywhere as one list):
  - L0 mechanics: frame/gantry squaring and belt tension → heater PID → extruder steps/rotation distance (an "is 100 mm really 100 mm" test, not a print).
  - L1 geometry and bed: bed levelling/mesh → Z offset/first layer.
  - L2 per filament: temperature → (MVS) → PA ⇄ flow/EM, iterated → retraction → cooling/bridge flow.
  - L3 motion, per printer, a branch parallel to L2: input shaper → cornering/JD → max speed/accel. An IS change invalidates PA.
  - L4 dimensional: XY shrinkage (per filament) + skew (per printer) → hole/contour compensation (process) → tolerance/fit test.
- PA ↔ flow is a coupled pair, not a strict order. An automated loop can do flow → PA → a short flow check, and stop when both corrections fall below their thresholds. This matches Orca's "rerun PA if flow changes a lot" and Teaching Tech's "flow may need revisiting after LA".
- First layer/Z offset is coupled with flow: per the Prusa forum, Live Z shifts after an EM change. The loop should therefore check the first layer again after a large flow correction.
- Dimensional tests (shrinkage, skew, holes) must come last. All of them depend on a correct flow, because over- or under-extrusion shifts outer dimensions, as CNC Kitchen notes. For a scanner this means measuring inner and outer contours together and averaging them.

### Gaps
- The Bambu wiki could not be read directly (HTTP 402). The exact wording of Bambu's recommended order comes from search excerpts.
- The Voron "Initial Startup" page for a specific model was not read: the V2 URL returned 404. The Voron order rests on the Secondary Printer Tuning page.
- UltiMaker/Cura has no official calibration-order page; none was found. Cura has no built-in calibration menu, only plugins.
- Ellis's "Saving Your Value" page returned 404, so his storage recommendation (firmware vs slicer gcode) was not confirmed.

## Q2. Catalogue of test generators and calibration tools

### Takeaway
The ecosystem has three layers: (1) built-in slicer menus (Orca is the richest: temperature, MVS, PA in 3 methods, flow in 3 methods, retraction, input shaping, cornering, VFA, tolerance; SuperSlicer; Bambu Studio); (2) web G-code generators (Ellis PA pattern, Teaching Tech, the Marlin K-factor tool); (3) measured STL+spreadsheet kits for dimensions (Califlower/Calilantern, the open Calistar, CaliCross, YACS) and firmware macros (Klipper TUNING_TOWER, TEST_SPEED, auto-speed). Almost everything is open source (AGPL/GPL/CC-BY-SA). The exception is the Vector 3D kits (Calilantern MK2 is sold).

### Cited Findings

**OrcaSlicer, Calibration menu** (AGPL-3.0, [repo](https://github.com/OrcaSlicer/OrcaSlicer); resource folders: `cornering, filament_flow, input_shaping, pressure_advance, retraction, temperature_tower, vfa, volumetric_speed` — [resources/calib](https://github.com/OrcaSlicer/OrcaSlicer/tree/main/resources/calib))
- Temperature tower: blocks at different temperatures. "Auto-scale for nozzle" scales the model to the nozzle diameter and sets the layer height to half of it. Evaluated on stringing, adhesion and strength, overhangs and bridges, surface. — [Orca temp_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/temp_calib)
- Max volumetric speed: a model whose flow rises with height (defaults 5→20 mm³/s, step 0.5). Read three points: gloss lost, quality lost, failure. `MVS = start + height × step`. "Max external volumetric speed" is set just below the gloss loss. — [Orca volumetric_speed_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/volumetric_speed_calib)
- Pressure Advance: Tower (PA rises by one step per mm; `start + step × height`; does not depend on the first layer), Pattern (prisms with parameters in the object names; adapted from Ellis's pattern), Line (lines; pick the "most even line"; depends strongly on the first layer). Adaptive PA is a separate test. — [Orca pressure_advance_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/pressure_advance_calib); [Orca wiki index](https://github.com/SoftFever/OrcaSlicer/wiki/Calibration)
- Flow Ratio: YOLO (±0.05, step 0.01; Perfectionist −0.04…+0.035, step 0.005), the legacy 2-Pass (9 blocks, then 10), and the recommended Archimedean Chords + YOLO (11 blocks; the inner spiral is printed last). YOLO formula: `old ± modifier`. 2-Pass formula: `old × (100+mod)/100`. — [Orca flow_ratio_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/flow_ratio_calib)
- Retraction tower: defaults 0→2 mm, step 0.1 (direct drive); for bowden 1→6, step 0.2. Find the length from the height via the `Calib_Retraction_tower` comment in the G-code. — [Orca retraction_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/retraction_calib)
- Input Shaping: frequency tests ("Ringing Tower"/"Fast Tower", 15–110 Hz) and damping tests. Measure the ringing heights on X/Y. Values go to M593 (Marlin/RRF) or SET_INPUT_SHAPER (Klipper). — [Orca input_shaping_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/input_shaping_calib)
- Tolerance: a base with 6 hexagonal holes at nominal tolerances of 0/0.05/0.1/0.2/0.3/0.4 mm, plus a hex tester. Check with a 6 mm Allen key or the tester, or with calipers. Feeds X-Y hole compensation and X-Y contour compensation. — [Orca tolerance_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/tolerance_calib)
- Cornering (jerk/JD) and VFA exist in the menu. Their pages were not read. — [Orca wiki index](https://github.com/SoftFever/OrcaSlicer/wiki/Calibration)

**SuperSlicer, Calibration menu** (AGPL-3.0, [repo](https://github.com/supermerill/SuperSlicer))
- Resource folders: `bed_leveling, bridge_flow, calibration_cube, cube, extruder_flow, filament_flow, filament_pressure (PA), filament_temp, over-bridge_tuning, retraction` (checked through the GitHub API). — [SuperSlicer resources/calibration](https://github.com/supermerill/SuperSlicer/tree/master/resources/calibration)
- Bed levelling: 5 one-layer patches. Flow: a series of blocks with different multipliers. Temperature tower. Retraction. Bridge flow ("inconclusive" for one reviewer). Ironing. Calibration cube for XY compensation. — [Fabbaloo: Hands On With SuperSlicer's Calibration Set](https://www.fabbaloo.com/news/hands-on-with-superslicers-calibration-set)
- Over-bridge flow ratio test: images for 100–125 %, i.e. a test of the first layer above a bridge. — [SuperSlicer over-bridge_tuning](https://github.com/supermerill/SuperSlicer/tree/master/resources/calibration/over-bridge_tuning)
- Orca says its flow and retraction tests were inspired by SuperSlicer. — [Fabbaloo / search summary](https://www.fabbaloo.com/news/hands-on-with-superslicers-calibration-set)

**PrusaSlicer** (AGPL-3.0, [repo](https://github.com/prusa3d/PrusaSlicer))
- The repository's `resources/` has no calibration folder (folders: fonts, icons, localization, lua, presets, shaders, test_data, web; checked through the GitHub API on 2026-12-21). PrusaSlicer has no built-in calibration menu of the SuperSlicer/Orca kind. Prusa's calibration lives in the firmware wizards: LoadCell first layer, input shaper, phase stepping. — [PrusaSlicer resources](https://github.com/prusa3d/PrusaSlicer/tree/master/resources); [Prusa KB: Accelerometer](https://help.prusa3d.com/article/accelerometer-core-one-mk4-s-mk3-9-s_729349)

**Bambu Studio** (AGPL-3.0, [repo](https://github.com/bambulab/BambuStudio))
- Calibration tab: Flow Dynamics (auto through lidar/eddy current, or manual), Flow Rate (auto, or manual Coarse/Fine), Max Volumetric Speed, plus Temperature and Retraction (the latter not confirmed in the sources read). K results are managed in Flow Dynamics → Manage Result. — [Bambu wiki: calibration_pa](https://wiki.bambulab.com/en/software/bambu-studio/calibration_pa); [Bambu forum: K value](https://forum.bambulab.com/t/why-is-k-value-stored-on-the-printer-and-flow-rate-on-the-filament/28612) (search excerpts)

**Web generators**
- Ellis' Pressure Advance / Linear Advance Calibration Tool: generates G-code for the PA pattern. It is "the original Marlin calibration tool by Sineos, heavily modified and rewritten by Andrew Ellis". It supports Klipper (the `[EXTRUDER_NAME]` placeholder, an option to step PA smooth_time). GPL-3.0. — [Tool](https://ellis3dp.com/Pressure_Linear_Advance_Tool); [repo AndrewEllis93/Pressure_Linear_Advance_Tool](https://github.com/AndrewEllis93/Pressure_Linear_Advance_Tool)
- The Ellis Print Tuning Guide itself: GitHub reports no licence for the repository (`license: null`). — [AndrewEllis93/Print-Tuning-Guide](https://github.com/AndrewEllis93/Print-Tuning-Guide)
- The Ellis tool's lineage: Orca's pattern method is "adapted from Andrew Ellis' pattern method generator, which was itself derived from the Marlin pattern method developed by Sineos". So "Sineos tools" means the original Marlin K-factor pattern. — [OrcaSlicer PA wiki (via search)](https://www.orcaslicer.com/wiki/calibration/pressure_advance_calib)
- Marlin K-factor generator: generates G-code lines or a pattern with slow/fast segments over a range of K. LA version 1.5 is required for Marlin 1.1.9/2.x. Pick the K at which the transition between the slow and fast segments is most even. Saved with M900 K / LIN_ADVANCE_K + M500. — [Prusa forum: LA calibration](https://forum.prusa3d.com/forum/original-prusa-i3-mk2-s-multi-material-others-archive/linear-advance-calibration-cube); [Prusa KB: Linear advance](https://help.prusa3d.com/en/article/linear-advance_2252)
- Teaching Tech: a web G-code generator for the first layer (5 squares), a 20 mm baseline cube, a 5-segment temperature tower, a retraction tower (distance, speed, extra restart, Z-hop), a vase-mode feedrate tower for max flow, and an acceleration/jerk (JD) tower. Calculators for E-steps, flow and XYZ steps. Repository licence CC-BY-SA-4.0. — [teachingtechyt.github.io/calibration.html](https://teachingtechyt.github.io/calibration.html); [repo](https://github.com/teachingtechYT/teachingtechYT.github.io)
- Other PA pattern generators: realdeuce (Voron PA pattern), and OPAL (MIT, works with Orca's pattern generator). — [realdeuce PA](https://realdeuce.github.io/Voron/PA/pressure_advance.html); [OPAL](https://github.com/doingthedoings/OPAL)

**Firmware macros and modules (Klipper)**
- `TUNING_TOWER COMMAND=SET_PRESSURE_ADVANCE PARAMETER=ADVANCE START=0 FACTOR=.005` (direct) / `.020` (bowden) on `square_tower.stl`. Beforehand: `SET_VELOCITY_LIMIT SQUARE_CORNER_VELOCITY=1 ACCEL=500`. — [Klipper Pressure Advance](https://www.klipper3d.org/Pressure_Advance.html)
- Ellis TEST_SPEED: homes, runs QGL, moves in a test pattern at the given SPEED/ACCEL, homes again. Lost steps are judged by sound and by comparing positions before and after. — [Ellis: Determining max speeds and accels](https://ellis3dp.com/Print-Tuning-Guide/articles/determining_max_speeds_accels.html)
- klipper_auto_speed (MIT): automatically finds max accel/velocity with a MAX_MISSED threshold (default 1.0 full step). Warns that Ellis's pattern "is NOT a safe movement pattern". — [Anonoei/klipper_auto_speed](https://github.com/Anonoei/klipper_auto_speed)
- Klipper is GPL-3.0. — [Klipper3d/klipper](https://github.com/Klipper3d/klipper)

**Cura plugins**
- Calibration Shapes (5axes, AGPL-3.0): simple shapes plus "24 Calibration and test parts + 7 Postprocessing scripts". Temperature towers for PLA/PETG/ABS/PC, Retract Tower, Linear/Pressure Advance Tower (M900 K for Marlin, M572 D0 S for RRF). — [5axes/Calibration-Shapes](https://github.com/5axes/Calibration-Shapes); [wiki: Retract Tower](https://github.com/5axes/Calibration-Shapes/wiki/Retract-Tower)
- AutoTowersGenerator (kartchnb, AGPL-3.0): automates temperature, retraction and other towers in Cura. — [kartchnb/AutoTowersGenerator](https://github.com/kartchnb/AutoTowersGenerator)

**Dimensional kits (STL + spreadsheet)**
- Califlower MK1 (Vector 3D): an STL plus a spreadsheet calculator for scale and skew in XY. The calculator was later extended with an M556 command for RRF skew. — [Printables: Califlower MK1](https://www.printables.com/model/682023-califlower-calibration-stl-calculator-mk1); [Duet forum](https://forum.duet3d.com/post/289576)
- Calilantern (successor): XY, ZX and ZY planes. The MK2 is sold as a product, and the listing has "no Bambu support". — [Printables: Calilantern MK1](https://www.printables.com/model/900441-calilantern-calibration-stl-calculator-mk1); [Calilantern MK2 (shop)](https://shop.app/products/10117855019346/calilantern-calibration-tool-mk2)
- Calistar: "parametric, open source alternative to Califlower", for dimensions and skew, with spreadsheet and browser versions. Later versions added "smart shrinkage detection". It assumes linear motion per axis. — [Printables: Calistar](https://www.printables.com/model/778188-calistar-parametric-open-source-alternative-to-cal)
- CaliCross: an XY shrinkage print with a spreadsheet for Orca's per-filament XY Shrinkage %. — [MakerWorld: CaliCross](https://makerworld.com/models/15531)
- YACS = "Yet Another Calibration Square" (not "Sculpture"): a square on Printables. The update notes mention a vertical test piece and corners that stand on the exact square corner. — [Printables: YACS](https://printables.com/model/275910-yacs-yet-another-calibration-square)

**Automatic or sensor-based calibration (closest to TrueToSize)**
- Bambu: auto flow rate measured by the Micro-Lidar (X1), an eddy-current sensor in the nozzle on the A1, and auto Flow Dynamics. — [Bambu wiki (search excerpt)](https://wiki.bambulab.com/en/knowledge-sharing/flowrate-calibration-by-microlidar)
- CNC Kitchen PrusaPATuner (AGPL-3.0, 2026): measures PA with the bed-levelling load cell. The tool reads the load-cell signal during speed changes. Works on stock Prusa firmware and was tried on the Snapmaker U1. "still a work in progress". — [Hackaday 2026-07-19](https://hackaday.com/2026/07/19/automated-pressure-advance-using-a-bed-leveling-sensor/); [CNCKitchen/PrusaPATuner](https://github.com/CNCKitchen/PrusaPATuner)
- An E3D add-on for Voron by Mark Yu automates PA calibration. Not read in detail. — [Hackster](https://www.hackster.io/news/mark-yu-s-e3d-voron-3d-printer-add-on-automates-the-tricky-process-of-pressure-advance-calibration-76588c83fb45)

**3DBenchy**
- Creative Tools calls it "the jolly 3D printing torture-test". It checks overhangs, bridges, small holes, curved surfaces, fine detail and cooling. It is a holistic check of a profile, not a dimensional calibration. No source says outright that it is unsuitable for dimensions; that conclusion is an inference. — [Wikipedia: 3DBenchy](https://en.wikipedia.com/wiki/3DBenchy); [Snapmaker: Benchy troubleshooting](https://www.snapmaker.com/blog/3d-benchy-troubleshooting-guide/)
- Calibration cubes: CNC Kitchen considers 20 mm cubes bad for dimensions. A 0.1 mm caliper error is 0.5 % on 20 mm against 0.1 % on 100 mm. Elephant foot and bulged corners distort the measured faces, outer dimensions depend on extrusion, and a cube cannot show skew. — [CNC Kitchen](https://www.cnckitchen.com/blog/calibration-cubes-are-bad-this-is-how-you-calibrate-your-3d-printer)

### Inferences
- The almanac can treat Orca's set as the "canonical" list of tests. Every Orca generator is open (AGPL) and parameterised (start/end/step), and the parameters are written into object names or G-code comments. That makes them a natural source of geometry for TrueToSize: the parameter-to-position mapping is known.
- Califlower, Calistar and CaliCross are the closest analogues of TrueToSize in the dimensional part, but the measuring is done by hand with calipers. Replacing calipers with a flatbed scan is a direct upgrade, and the scan sees all edges at once instead of 10 dimensions.

### Gaps
- Licences of the Califlower MK1 files and Calistar, and the exact Printables licence fields, were not checked.
- The Orca Cornering and VFA tests and the Adaptive PA test were not read in detail.
- The exact set of Bambu Studio manual tests in the 2026 version (temperature or retraction) was not confirmed directly from the wiki.
- "Calibration Tower" sites (various online tower generators) were not catalogued separately.

## Q3. Per-filament vs per-printer: where each value is stored

### Takeaway
Per filament: temperature, flow ratio/EM, PA/K (except on Bambu, where K lives on the printer per nozzle and filament), max volumetric speed, XY/Z shrinkage (Orca), retraction (overrides are possible). Per printer or firmware: rotation distance/e-steps, PID, Z offset/mesh, input shaper, skew, max accel/velocity. Per process: X-Y hole/contour compensation, elephant foot.

### Cited Findings
- Orca: PA "should be saved to the material profile". — [Orca pressure_advance_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/pressure_advance_calib)
- Orca: flow ratio goes into the filament settings ("save the filament profile"). — [Orca flow_ratio_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/flow_ratio_calib)
- Orca: Max volumetric speed and Max external volumetric speed go into the filament settings. — [Orca volumetric_speed_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/volumetric_speed_calib)
- Orca: X-Y hole and X-Y contour compensation sit in the process profile (Quality → Precision). — [Orca tolerance_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/tolerance_calib)
- Orca: input shaping for Marlin/RRF is set in Printer settings → Motion ability → Resonance Compensation (M593 + M500 in firmware). For Klipper it goes through SET_INPUT_SHAPER in the machine start G-code. — [Orca input_shaping_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/input_shaping_calib)
- Orca has a per-filament "Shrinkage" setting. Bambu Studio removed its filament shrinkage setting. — [Bambu forum: Vector 3D Califlower corrections](https://forum.bambulab.com/t/vector-3d-califlower-corrections/29042)
- Bambu: K values live on the printer (on the order of 16–30 slots per filament and nozzle, per user reports). Flow rate lives in the filament preset. Orca can put K into the filament preset, and Studio uses it in the G-code. — [Bambu forum: Why is K stored on printer](https://forum.bambulab.com/t/why-is-k-value-stored-on-the-printer-and-flow-rate-on-the-filament/28612/11); [Bambu forum: >16 K factors](https://forum.bambulab.com/t/how-to-store-more-than-16-k-factors-for-filament/77932)
- Klipper: pressure_advance is saved in `[extruder]` in printer.cfg. rotation_distance is in the config. — [Klipper Pressure Advance](https://www.klipper3d.org/Pressure_Advance.html)
- Marlin: K via M900 K or LIN_ADVANCE_K in Configuration.h, then M500. E-steps via M92 E + M500. PID via M303/M301/M304. Input shaping via M593. — [Prusa KB: Linear advance](https://help.prusa3d.com/en/article/linear-advance_2252); [Teaching Tech](https://teachingtechyt.github.io/calibration.html); [Orca input_shaping_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/input_shaping_calib)
- PrusaSlicer: PA is set in the filament profile's custom start G-code with `M572 S`. This is a community source. — [search summary, Prusa KB/third-party guide](https://help.prusa3d.com/article/live-adjust-z_112427)
- Prusa: Live adjust Z is stored permanently in the printer. Input shaper is set on the printer (calibrated at the factory). — [Prusa KB: Live adjust Z](https://help.prusa3d.com/article/live-adjust-z_112427); [Prusa KB: Accelerometer](https://help.prusa3d.com/article/accelerometer-core-one-mk4-s-mk3-9-s_729349)
- Ellis: EM is per filament. He advises against changing steps_per_mm/rotation_distance to fix dimensions; use shrinkage compensation instead. — [Ellis: Extrusion Multiplier](https://ellis3dp.com/Print-Tuning-Guide/articles/extrusion_multiplier.html)
- CNC Kitchen: skew goes in firmware (Klipper, RRF M556, Marlin) or in a G-code post-processor. Shrinkage goes as a per-material factor, not in steps/mm. — [CNC Kitchen](https://www.cnckitchen.com/blog/calibration-cubes-are-bad-this-is-how-you-calibrate-your-3d-printer)

### Inferences
- TrueToSize should hold its own key (printer × nozzle × filament [× spool]) and export values to the target formats: an Orca filament/process/printer JSON, the Klipper `[extruder]`/SET_SKEW, Marlin M-codes, and Bambu (K on the printer via Studio).
- In Orca, temperature and retraction overrides are almost certainly part of the filament profile, but the pages read do not say so directly (see Gaps).

### Gaps
- Not confirmed from the pages read: where Orca stores retraction from the calibration (filament override or printer); the exact Prusa MK4/CORE One mechanism for PA per filament (official text not found); exactly how many K slots the Bambu printers have (user figures of 16 and 30 differ).
- The Klipper Skew Correction docs (SET_SKEW) and Resonance Compensation docs were not read in this pass.

## Q4. How humans score test prints today (visual or measured)

### Takeaway
Most tests (EM/flow, first layer, PA pattern and lines, temperature, retraction, bridge) are scored by eye or by touch, with explicit "when in doubt" heuristics. Measurement appears only where the test converts height into a value (towers: calipers on the height of the "best" band) and in dimensional kits (calipers on 10 dimensions, 3 times each). Automation exists only for PA and flow (lidar, eddy current, load cell). Everything else is open ground for a scanner.

### Cited Findings
- Ellis EM: the top surface of the cubes is judged by eye and touch; near the right EM it "should feel noticeably smoother". Judge the centre, not the edges. When unsure, "pick the higher EM". Measuring walls with calipers is under "Methods I'm Not a Fan Of". — [Ellis: Extrusion Multiplier](https://ellis3dp.com/Print-Tuning-Guide/articles/extrusion_multiplier.html)
- Ellis first layer: visual. No gaps between lines, but the lines should still be visible. Too much squish shows as vanished lines or waves. When unsure, err towards slightly more squish. — [Ellis: First Layer Squish](https://ellis3dp.com/Print-Tuning-Guide/articles/first_layer_squish.html)
- Klipper PA: inspect the corners, then measure the height of the best corner with calipers. "When in doubt, prefer a lower height". Ignore the corner with the layer change. `PA = start + height × factor`. — [Klipper Pressure Advance](https://www.klipper3d.org/Pressure_Advance.html)
- Orca PA tower: inspect "each corner and seams", then the height goes into the formula. Line method: the "most even line". — [Orca pressure_advance_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/pressure_advance_calib)
- Orca Flow: by eye. Smoothest top surface, no gaps between arcs, minimal seam line between the inner spiral and the outer arcs. — [Orca flow_ratio_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/flow_ratio_calib)
- Orca temperature: "the highest-quality print with the fewest issues". With several good neighbours, take the middle. For fast printing, the upper end. — [Orca temp_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/temp_calib)
- Orca MVS: heights of the gloss loss and the quality loss by calipers or ruler, or by the "Flow" colour scheme in the preview. — [Orca volumetric_speed_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/volumetric_speed_calib)
- Orca Input shaping: measure the heights where ringing is lowest on X/Y. — [Orca input_shaping_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/input_shaping_calib)
- Orca retraction: the section with the least stringing, measured in height. — [Orca retraction_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/retraction_calib)
- Orca tolerance: a fit test (Allen key or tester) or calipers. — [Orca tolerance_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/tolerance_calib)
- Marlin K / Prusa: the K where the line is "most consistent" at the slow/fast transition. — [Prusa forum](https://forum.prusa3d.com/forum/original-prusa-i3-mk2-s-multi-material-others-archive/linear-advance-calibration-cube)
- Cura PA tower: the band with the sharpest corners. — [Hackaday.io: calibration print generator](https://hackaday.io/project/206979-calibration-print-generator-for-fdm-printers)
- Teaching Tech flow: measure the wall of a single-wall cube with calipers and use the calculator (target vs measured thickness). Ellis disputes this method. — [Teaching Tech](https://teachingtechyt.github.io/calibration.html); [Ellis EM](https://ellis3dp.com/Print-Tuning-Guide/articles/extrusion_multiplier.html)
- CNC Kitchen/Califlower: each of the 10 dimensions measured 3 times, calipers parallel to the part, consistent pressure. Averaging the inner and outer dimension "cancels over- and under-extrusion completely". — [CNC Kitchen](https://www.cnckitchen.com/blog/calibration-cubes-are-bad-this-is-how-you-calibrate-your-3d-printer)
- Max speed/accel (TEST_SPEED): by sound and by the position difference before and after. A forum user's threshold is >0.25 mm. Users report the result is not reproducible between runs. — [Ellis: max speeds](https://ellis3dp.com/Print-Tuning-Guide/articles/determining_max_speeds_accels.html); [Klipper discourse: Testing for Max Speed](https://klipper.discourse.group/t/testing-for-max-speed/21628)
- Automatic scoring: Bambu lidar or eddy current measures the patterns. CNC Kitchen measures with the load cell (2026, WIP). Klipper auto-speed counts missed steps. — [Bambu wiki (excerpt)](https://wiki.bambulab.com/en/knowledge-sharing/flowrate-calibration-by-microlidar); [Hackaday 2026](https://hackaday.com/2026/07/19/automated-pressure-advance-using-a-bed-leveling-sensor/); [klipper_auto_speed](https://github.com/Anonoei/klipper_auto_speed)
- Users report Bambu K values being lost or reset, so automation alone does not remove the need for a check. — [Bambu forum (search summary)](https://forum.bambulab.com/t/why-is-k-value-stored-on-the-printer-and-flow-rate-on-the-filament/28612)

### Inferences
These map the human criteria above onto scanner measurements. They are proposals for TrueToSize and are not taken from the sources.
- Flow/EM ("smoothest top surface", "no gaps between lines"): measure the top surface with photometric stereo, using RMS relief and the amplitude of the line-spacing frequency. Over-extrusion shows as ridges, under-extrusion as valleys or gaps. This replaces the subjective "feel smoother".
- First layer ("visible lines, no gaps, no waves"): scan the bottom side and analyse the line period and the gaps between lines.
- PA pattern or lines (corner sharpness, even line width): a flatbed XY contour, using line-width profiles along the slow→fast transition and bulge or gap at the corners. In plan view this fits better than towers, which need a side view or a height measurement.
- Temperature, retraction, bridges and MVS are vertical towers. A flatbed sees them badly, so TrueToSize would need either flat versions of these tests (strings between pins lying flat, bridges scanned from below) or towers laid on their side.
- Dimensional (shrinkage, skew, holes): a direct fit. The scanner measures all inner and outer contours and the diagonals at once, and averages inside and outside as CNC Kitchen recommends. It needs a calibrated scanner scale; the flatbed's own XY error has to be known separately.
- The human tie-breaking heuristics ("pick the higher EM", "prefer a lower height", "middle of the range") can be encoded as a prior for choosing the optimum when the metric is flat.

### Gaps
- No published metrics were found that quantify top-surface quality, such as roughness against EM. Ellis and Orca describe only qualitative criteria.
- No open-source project was found that scores calibration prints from a flatbed scan or a photo. Only lidar (proprietary Bambu) and load cell (PrusaPATuner) were found.
