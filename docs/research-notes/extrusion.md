# Extrusion-related calibrations of FDM printers (for TrueToSize almanac)

Scope: flow / extrusion multiplier, filament diameter, pressure/linear advance, retraction, temperature, max volumetric flow, cooling, line width and overlaps, material shrinkage. State as of Dec 2026. Every entry ends with a flatbed-scan feasibility judgement (scanner: 1200 dpi, ~21 µm pixel, photometric-stereo normals and relative micro-relief, accurate XY outlines; no absolute Z).

Note on sources: the OrcaSlicer wiki has moved from GitHub to orcaslicer.com/wiki (search results now point to e.g. [orcaslicer.com/wiki/calibration/tolerance_calib](https://www.orcaslicer.com/wiki/calibration/tolerance_calib.html)); the GitHub wiki URLs below still served the content in Dec 2026. The Bambu Lab wiki returned HTTP 402 to automated fetching, so Bambu facts come from search snippets of wiki/forum pages and are marked as such. The Duet3D docs page returned an empty body, so RepRapFirmware details are thin.

## 0. Recommended order of extrusion calibrations (cross-cutting)

### Takeaway
Current consensus order (OrcaSlicer): extruder steps (rotation_distance/E-steps) → temperature → max volumetric speed → pressure advance → flow ratio → retraction → (optional) adaptive PA → tolerance/dimensional (shrinkage, XY compensation) last. Ellis agrees PA before EM and EM before shrinkage compensation.

### Cited Findings
- Orca's suggested order, per filament: 1 Temperature, 2 Max Volumetric Speed, 3 Pressure Advance, 4 Flow Ratio, 5 Retraction; optional printer-level: Cornering, Input Shaping, VFA, Adaptive PA (needs PA and flow ratio done first); last: Tolerance, which "depends on all the calibrations above" — [OrcaSlicer wiki: Calibration Guide](https://github.com/OrcaSlicer/OrcaSlicer/wiki/calibration_guide)
- Orca places PA before Flow Ratio because PA is "the setting most often wrong"; retraction "defaults often work", calibrate it after PA and Flow Ratio — [Orca Calibration Guide](https://github.com/OrcaSlicer/OrcaSlicer/wiki/calibration_guide)
- Ellis: calibrate the extruder first (100 mm requested = 100 mm extruded), tune PA before EM; EM is per filament — [Ellis: Extrusion Multiplier](https://ellis3dp.com/Print-Tuning-Guide/articles/extrusion_multiplier.html)
- Ellis: for true-to-CAD accuracy, tune EM first, then use shrinkage compensation; do not change steps_per_mm/rotation_distance to fix dimensions — [Ellis: Extrusion Multiplier](https://ellis3dp.com/Print-Tuning-Guide/articles/extrusion_multiplier.html)
- Klipper: tune rotation_distance and nozzle temperature before PA — [Klipper: Pressure Advance](https://www.klipper3d.org/Pressure_Advance.html)
- Bambu recommends Flow Dynamics (PA) calibration before Flow Rate calibration — [Bambu wiki, via search snippet](https://wiki.bambulab.com/en/software/bambu-studio/calibration_pa)

### Inferences
- For TrueToSize the dependency chain matters: a scan-driven flow correction is only meaningful once PA is roughly right (otherwise line ends and corners bias the top-surface texture), and a scan-driven XY scale correction (shrinkage) must come after flow, because over-extrusion also inflates outer dimensions.
- Extruder step calibration (E-steps/rotation_distance, "mark 120 mm, extrude 100 mm") is a mechanical prerequisite that a flatbed scan cannot measure directly; the loop should assume it done or fold residual error into flow ratio.

### Gaps
- No source found that formally quantifies how much a residual PA error biases a top-surface flow judgement.

## 1. Flow rate / extrusion multiplier (EM, flow ratio)

### Takeaway
Two families of methods conflict: dimensional (measure a single/double wall with calipers, scale flow to hit nominal width) versus aesthetic/top-surface (print solid tops at a sweep of EM and pick the smoothest gap-free one). The top-surface family (Ellis; Orca Pass 1/2 and YOLO; Bambu manual coarse/fine) is the current mainstream; the caliper wall method is widely considered unreliable and outdated. Typical answers land around 0.92–1.00.

### Cited Findings
**Ellis top-surface method**
- Test: 30×30×3 mm cubes; infill ≥30 %; top line width 100 % entered as an absolute mm value (e.g. 0.4); 2 bottom layers; as many top layers as fit while leaving ≥2 infill layers (~10–11 at 0.2 mm); top pattern Monotonic (PS/SS) or Lines (Cura); ironing off; top solid infill 60 mm/s; min layer time 0; moderate-high fan — [Ellis: EM](https://ellis3dp.com/Print-Tuning-Guide/articles/extrusion_multiplier.html)
- Sweep: coarse 1–2 % steps, usually starting 92–98 %; then fine 0.5 % steps; in SuperSlicer set filament EM to 1 because per-object EM multiplies against it — [Ellis: EM](https://ellis3dp.com/Print-Tuning-Guide/articles/extrusion_multiplier.html)
- Judging: look at the centre/widest areas (edges and corners look over-extruded anyway); near-correct EM feels smooth, may look shiny, no gaps; too high feels rough; too low shows gaps/valleys, check against a light; "If you can't decide, pick the higher EM"; "A bit too high is better than a bit too low" — [Ellis: EM](https://ellis3dp.com/Print-Tuning-Guide/articles/extrusion_multiplier.html)
- Pitfalls: tune per brand/type (colour/spool may matter); different slicers use different flow math so EM values do not transfer; small infill areas look over-extruded; flow drops at higher speed, so tune at real speeds; Ellis dislikes SuperSlicer's built-in flow calibration (100 % infill, ironing on by default, small objects) — [Ellis: EM](https://ellis3dp.com/Print-Tuning-Guide/articles/extrusion_multiplier.html)

**Single-wall / caliper method (controversy)**
- Teaching Tech method: hollow single-wall cube (`cube.stl`), 0 infill/top, wall e.g. 0.4 mm for 0.4 nozzle at 0.2 mm layer; measure with calipers at several points and sides, average; cutting off top/bottom helps remove elephant's foot; calculator takes previous flow, target and measured thickness (separate fields for Cura/ideaMaker vs S3D/PrusaSlicer/SuperSlicer); finish by eye (gaps vs bulging) — [Teaching Tech calibration](https://teachingtechyt.github.io/calibration.html)
- Ellis objections: calipers measure wobble and inconsistent extrusion, so "Your measurement will basically always be a bit too large"; 0.42 vs 0.40 mm is ~5 % so tiny measurement errors become large corrections; consumer calipers, pressing force and filament diameter fluctuation add error; in Slic3r-based slicers two walls ≠ 2 × line width (two 0.4 mm perimeters at 0.2 mm layer ≈ 0.757 mm, not 0.8 mm); he prefers perfect top surface then shrinkage compensation / horizontal expansion: "I don't think it makes sense to have a gappy or rough print just to compensate for dimensions" — [Ellis: Misconceptions](https://ellis3dp.com/Print-Tuning-Guide/articles/misconceptions.html)

**OrcaSlicer flow ratio tests**
- YOLO (single pass) is current; 2-pass (Pass 1/Pass 2) is called "the legacy method" — [Orca wiki: Flow ratio calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/flow_ratio_calib)
- YOLO Recommended: range [−0.05, +0.05], step 0.01 (11 blocks); YOLO Perfectionist: [−0.04, +0.035], step 0.005; new = OldFlowRatio ± modifier (e.g. 0.98 + 0.01 = 0.99) — [Orca wiki: Flow ratio](https://github.com/OrcaSlicer/OrcaSlicer/wiki/flow_ratio_calib)
- YOLO uses an "Archimedean chords" top pattern printed with the inner spiral last, so the contact line between inner spiral and outer arcs reveals excess material; criteria: smoothest top, no gaps between arcs, minimal/no visible line between spiral and arcs; in the wiki example +0.01 won despite a visible line because lower values gapped — [Orca wiki: Flow ratio](https://github.com/OrcaSlicer/OrcaSlicer/wiki/flow_ratio_calib)
- 2-pass: Pass 1 nine blocks, Pass 2 ten blocks with modifiers −9…0, both Monotonic Line; new = Old × (100 + modifier)/100 (e.g. 0.98 × 1.05 = 1.029, then 1.029 × 0.94 = 0.96726) — [Orca wiki: Flow ratio](https://github.com/OrcaSlicer/OrcaSlicer/wiki/flow_ratio_calib)
- Pitfalls: select the correct filament first (calculation uses its current flow ratio); save the filament profile after each pass; on Bambu printers do not tick "Flow calibration" — [Orca wiki: Flow ratio](https://github.com/OrcaSlicer/OrcaSlicer/wiki/flow_ratio_calib)
- Orca frames flow ratio as "for accurate dimensions and layer adhesion" — [Orca Calibration Guide](https://github.com/OrcaSlicer/OrcaSlicer/wiki/calibration_guide) (contrast with Ellis's aesthetics-first framing above)

**Bambu**
- Auto flow-rate calibration uses the Micro-Lidar to scan printed calibration lines (lines at various speeds) and compute real extrusion volume; manual mode has Coarse then Fine calibration (Pass 1 nine blocks; Pass 2 ten blocks −9…0) — [Bambu wiki: calibration_flow_rate, via search snippet](https://wiki.bambulab.com/en/software/bambu-studio/calibration_flow_rate); [Bambu wiki: flowrate calibration by microlidar](https://wiki.bambulab.com/en/knowledge-sharing/flowrate-calibration-by-microlidar)
- Transparent, translucent, silk, particle-filled materials are not supported for automatic flow calibration because of their reflectivity — [Bambu wiki (zh), via search snippet](https://wiki.bambulab.com/zh/knowledge-sharing/flowrate-calibration-by-microlidar)
- Forum: H2D has no lidar, so flow rate must be done manually; flow rate ≠ flow dynamics — [Bambu forum, via search snippet](https://forum.bambulab.com/t/auto-flow-rate-calibration-is-gone/161297)
- Bambu Studio 2.1.1 added per-object flow ratio (developer mode), per a community model description — [MakerWorld: Improved Flow ratio Calibration v3](https://makerworld.com/models/189543)

**Cura**
- Cura's "Flow" percentage controls extrusion amount; >100 % over-extrudes; community notes overlap can be tuned via flow while line width sets spacing — [Ultimaker community](https://community.ultimaker.com/topic/18300-extrusion-line-overstep-values/) (search snippet)

### Inferences
- Setting names (from prior knowledge of the UIs, not re-verified in this pass): PrusaSlicer/SuperSlicer "Extrusion multiplier" (`extrusion_multiplier`, filament); OrcaSlicer/Bambu Studio "Flow ratio" (`filament_flow_ratio`, filament; Orca also has per-printer/process flow overrides); Cura "Flow" (`material_flow`) plus per-feature "Wall Flow", "Top/Bottom Flow", "Infill Flow", "Initial Layer Flow"; firmware runtime override M221 S (Marlin, RRF, Klipper) — a global multiplier, not a substitute for per-filament slicer values.
- The Bambu Micro-Lidar flow calibration is direct prior art for TrueToSize: a printer-mounted laser profiler measuring printed line cross-sections to infer extrusion volume. TrueToSize does the same with a flatbed + photometric stereo, but offline and with far more pixels.
- **Scan feasibility: YES (strongest candidate).** The top-surface method is fundamentally a texture judgement: gaps between lines (under-extrusion) and ridged/rough surfaces (over-extrusion). Photometric-stereo normals at ~21 µm resolve individual 0.4 mm lines (~19 px per line) and the valleys/ridges between them, which is exactly the discriminating signal. A scan-based score could be: periodic relief amplitude at the line pitch, fraction of dark/gap pixels between lines, and specular "shine". The YOLO Archimedean-chord contact line is also an XY/relief feature a scan can quantify. Wall-thickness (caliper) method: PARTLY — a top-down scan of a single-wall box gives the silhouette width, which, like calipers, is the envelope of all layers (biased high per Ellis's wobble argument), but photometric relief of the very top layer could isolate the last bead width. Absolute volume (weight) cannot be scanned.

### Gaps
- No primary source found giving a quantitative mapping from top-surface roughness to EM error (all sources are visual/tactile).
- Exact Orca Pass 1 modifier list (not printed on the wiki page fetched) — the wiki only shows the +5 example.
- Bambu Studio's exact manual flow test geometry: wiki blocked automated fetch (HTTP 402).

## 2. Filament diameter measurement and its effect

### Takeaway
Slicers compute extrusion length from the entered filament diameter; flow scales with d², so a 1.70 vs 1.75 mm error is ≈5.6 % volume. Practice: measure at many points (and rotated 90° for ovality), average, enter the mean — or keep the nominal value and absorb the difference into flow ratio. Random along-spool variation cannot be compensated statically.

### Cited Findings
- Typical quality filament tolerance ±0.05 mm; Elegoo states ±0.02 mm for its PLA/PETG and suggests marking 5–6 points and measuring each twice rotated 90° to catch ovality — [Elegoo wiki: filament diameter inspection](https://wiki.elegoo.com/en/centauri-carbon-2-combo/filament-diameter-inspection-guide); [filaments.ca](https://filaments.ca/blogs/3d-printing/how-to-measure-3d-filament-diameter)
- Recommended practice: ≥10 readings at random points, enter the mean — [3DMag: filament diameter](https://www.3dmag.com/3d-wikipedia/filament-diameter-explained/)
- If diameter varies randomly along the spool, adjusting the diameter setting or flow ratio cannot compensate — [Elegoo wiki](https://wiki.elegoo.com/en/centauri-carbon-2-combo/filament-diameter-inspection-guide)
- Ovality matters because a single caliper reading misrepresents cross-section area — [MatterHackers: Importance of Ovality](https://www.matterhackers.com/articles/ovality-in-3d-printing-filament)
- Either adjust filament diameter or flow % in the slicer (equivalent levers) — [element14 roadtest](https://community.element14.com/products/roadtest/b/blog/posts/3d-printer-filament-calibration-multicomp-pro-3d-printer-filaments-roadtest)
- Klipper `[extruder] filament_diameter` is required (nominal diameter as it enters the extruder) and is used together with `max_extrude_cross_section` (default 4.0 × nozzle_diameter²) — [Klipper Config Reference](https://www.klipper3d.org/Config_Reference.html)
- Ellis lists filament diameter fluctuation among the noise sources that make caliper flow methods unreliable — [Ellis: Misconceptions](https://ellis3dp.com/Print-Tuning-Guide/articles/misconceptions.html)
- Volumetric conversion for 1.75 mm filament: mm³ = mm × 2.4 (2.85 mm: × 6.37) — [Ellis: Max volumetric flow](https://ellis3dp.com/Print-Tuning-Guide/articles/determining_max_volumetric_flow_rate.html)

### Inferences
- Effect size: area ∝ d²; 1.75→1.72 mm is −3.4 % volume, comparable to a whole Orca YOLO step range of ±5 %. So EM results are only transferable between spools if diameter is consistent; a closed loop that re-tunes flow per spool implicitly absorbs the diameter.
- Setting names (prior knowledge, unverified here): PrusaSlicer/Orca/Bambu "Diameter" in filament settings (`filament_diameter`); Cura "Diameter" in material settings (`material_diameter`); Marlin M200 D (volumetric mode) and optional filament-width sensor M404/M405; Klipper also offers hall/ADC filament-width sensors.
- **Scan feasibility: PARTLY.** A short length of filament laid on the scanner glass gives its silhouette width: 1.75 mm ≈ 83 px, so ±0.02 mm ≈ ±1 px — at the limit but averageable over many mm of length (sub-pixel edge fitting over ~1000 px of edge). Ovality needs two orientations (roll 90°). Absolute accuracy depends on the scanner's XY scale calibration (needs a reference target). Not useful for detecting along-spool variation over metres unless many samples are scanned.

### Gaps
- No source on flatbed scanner XY scale accuracy at 1200 dpi (needed to trust ±0.02 mm absolute).
- Exact Marlin/Klipper filament-width-sensor docs not fetched in this pass.

## 3. Pressure advance / linear advance (and smooth time)

### Takeaway
PA compensates nozzle pressure lag during acceleration/deceleration; it only redistributes material, not total amount. Methods: tower (Klipper TUNING_TOWER, Orca PA tower), pattern (Ellis pattern, recommended), lines (Marlin K-factor lines; Ellis calls lines deprecated). Typical direct-drive PA 0.02–0.06 s (Klipper/RRF/Orca units), bowden up to ~1.0. Marlin LA 1.5 K ≈ 0.1–2.0 (older LA 1.0 K 30–130 — outdated). Bambu does it automatically (lidar on X1, eddy-current on A1/H2D). Advanced: adaptive PA as a function of flow and acceleration.

### Cited Findings
**Klipper**
- Test: `square_tower.stl`, high speed (e.g. 100 mm/s), zero infill, layer height ~75 % of nozzle; disable dynamic acceleration control and scarf seams; first `SET_VELOCITY_LIMIT SQUARE_CORNER_VELOCITY=1 ACCEL=500` — [Klipper: Pressure Advance](https://www.klipper3d.org/Pressure_Advance.html)
- `TUNING_TOWER COMMAND=SET_PRESSURE_ADVANCE PARAMETER=ADVANCE START=0 FACTOR=.005` (direct drive) or `FACTOR=.020` (long bowden); measure height of best corners with calipers; PA = START + height × FACTOR (e.g. 0 + 12.90 × 0.020 = 0.258); when in doubt pick the lower; ignore the corner with the layer change — [Klipper: Pressure Advance](https://www.klipper3d.org/Pressure_Advance.html)
- Typical range 0.050–1.000 (high end for bowden); no improvement up to 1.0 ⇒ disable PA; above ~0.200 the extruder may skip; afterwards a small retract (~0.75 mm) and wipe may still help; disable z-lift; PA does not change print time or total filament — [Klipper: Pressure Advance](https://www.klipper3d.org/Pressure_Advance.html)
- `pressure_advance` default 0 (disabled); `pressure_advance_smooth_time` default 0.040 s (40 ms), averaging window for extruder velocity, max 200 ms, only active when PA ≠ 0 — [Klipper Config Reference](https://www.klipper3d.org/Config_Reference.html)

**Marlin**
- LA 1.0: K as spring constant, PLA K ≈ 30–130, no extruder jerk/accel checks (outdated). LA 1.5: K in mm of filament per mm/s of extrusion speed, expected 0.1–2.0; bowden needs higher K than direct; recalibrate after switching to 1.5 — [Marlin: Linear Advance](https://marlinfw.org/docs/features/lin_advance.html)
- `M900 Kxx` in start G-code (set `LIN_ADVANCE_K` 0 in firmware if using start G-code) — [Marlin LA](https://marlinfw.org/docs/features/lin_advance.html)
- K-factor pattern generator: each line 20 mm slow, 40 mm fast, 20 mm slow; K stepped line by line; best K gives "a fluid and barely visible or even invisible transition"; K too low → starved start of fast section, bulge at end of deceleration; too high → reverse — [Marlin LA](https://marlinfw.org/docs/features/lin_advance.html)
- Prerequisites/caveats: precise E-steps at low speed, minimise backlash; disable slicer "Pressure advance"/"Coast at end"/extra restart, wipe-while-retract and combing; retraction may be reduced (possibly to 0); very flexible filaments may not work — [Marlin LA](https://marlinfw.org/docs/features/lin_advance.html)
- Teaching Tech starting points: K 1.0 bowden, 0.2 direct drive (LA 1.5 units); `M900 K0.11` + `M500` — [Teaching Tech](https://teachingtechyt.github.io/calibration.html)
- Marlin 2.1.3 reportedly adds "Smooth Linear Advance" alongside a new motion system; only a news article found, no official docs — [Fabbaloo: Marlin 2.1.3](https://www.fabbaloo.com/?p=242375)

**Ellis**
- Pattern method recommended (created to fix issues with the old Marlin tool); tower easier but harder to read and less precise; lines method deprecated — [Ellis: PA introduction](https://ellis3dp.com/Print-Tuning-Guide/articles/pressure_linear_advance/introduction.html)
- Too high PA: corner divots, under-extrusion at line ends, gaps at corners. Too low: bulging at corners and line ends, gaps between straight perimeters. PA changes distribution, not amount; changes with large temperature changes, brand, nozzle size, input shaper on/off — [Ellis: PA introduction](https://ellis3dp.com/Print-Tuning-Guide/articles/pressure_linear_advance/introduction.html)
- Reading the pattern: "the sharpest corner with the fewest artifacts (gaps, bulges, divots)"; example ≈0.04; refine at 0.001–0.002 steps for direct drive; lean toward higher values; "rarely such thing as perfect pressure advance"; set accel control to external-perimeter acceleration; if both gaps and bulges appear, suspect extruder backlash/dead zone/loose bowden fittings — [Ellis: PA pattern method](https://ellis3dp.com/Print-Tuning-Guide/articles/pressure_linear_advance/pattern_method.html)

**OrcaSlicer**
- Tower: PA rises one step per mm height; PA = start + step × measured height (e.g. 0 + 0.002 × 8 = 0.016); independent of first layer. Pattern: Ellis-derived, batch support. Line: quick but depends on first-layer quality (enable bed mesh); pick "most even line". Separate direct-drive and bowden variants. Belt printers: tower only. Marlin needs LA enabled (M900) — [Orca wiki: PA calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/pressure_advance_calib)
- Adaptive PA: optimal PA is lower at higher volumetric flow and higher acceleration; calibrate an Ellis-pattern grid (e.g. accel 1k/2k/4k × speed 50/100/150/200 mm/s = 12 tests; PA step 0.001); enter triplets "PA, flow, accel" (≥3 distinct values of each); example 0.036 @ 3.84 mm³/s/1000 → 0.024 @ 15.35 mm³/s/4000; bridge PA ≈ half of normal; tested on Klipper (needs Klipper ≥ 0.13.0 / after 2024-07-11 to avoid artifacts); on Marlin each M900 stops the toolhead/look-ahead; untested on Bambu — [Orca wiki: Adaptive PA](https://github.com/OrcaSlicer/OrcaSlicer/wiki/adaptive_pressure_advance_calib)

**Bambu**
- "Flow Dynamics calibration" = PA (K factor). X1: prints lines and scans them with the lidar. A1 and H2D: eddy-current sensor with a dedicated algorithm, extruding at the purge position. H2D auto K is deliberately set higher than manual pattern-mode K to avoid corner stacking; auto may be "significantly higher" than manual and that is normal — [Bambu wiki calibration_pa, via search snippets](https://wiki.bambulab.com/en/software/bambu-studio/calibration_pa); [Bambu forum: K-factor on H2D](https://forum.bambulab.com/t/k-factor-value-on-h2d/180258)
- Community: X1 lidar results inconsistent for some; a matte light plate with chamber light off reportedly helps — [Bambu forum](https://forum.bambulab.com/t/x1c-wildly-inaccurate-or-failed-auto-calibration/187585) (search snippet)

**Prusa**
- From firmware 5.0.0, Pressure Advance replaces Linear Advance on MK4/S, MK3.9/S, XL, MINI/+; set with `M572` (S0 disables); PrusaSlicer's default start G-code sets M572 S by nozzle diameter and Prusa recommends keeping it; forum users report the default too low for high-flow nozzles and that Orca-derived values under-extruded when moved to PrusaSlicer — [Prusa KB: Pressure Advance](https://help.prusa3d.com/article/pressure-advance_814986?product=mk4); [Prusa forum: MK4S PA](https://forum.prusa3d.com/forum/english-forum-original-prusa-i3-mk4s-hardware-firmware-and-software-help/mk4s-pressure-advance)
- Older MK3/S use Linear Advance (M900) — [Prusa KB: Linear advance](https://help.prusa3d.com/en/article/linear-advance_2252)

**Cura**
- Cura has no native PA setting; a third-party plugin injects M900 per feature — [fieldOfView: Cura-LinearAdvanceSettingPlugin](https://www.github.com/fieldOfView/Cura-LinearAdvanceSettingPlugin)

### Inferences
- Setting names: Klipper `[extruder] pressure_advance`, `pressure_advance_smooth_time`, runtime `SET_PRESSURE_ADVANCE ADVANCE= SMOOTH_TIME=` (cited above); Marlin `M900 K`; Prusa Buddy `M572 S`; RRF `M572 D0 S<seconds>` (prior knowledge — Duet page could not be read); Orca/Bambu "Pressure advance"/K in filament profile.
- **Scan feasibility: YES for line and pattern tests.** Both are essentially 2D: the Marlin line test produces single lines whose width along length (bulge at deceleration, thinning at acceleration) is an XY outline measurement — at 21 µm, a 0.45 mm line is ~21 px wide, so width variation of ±10 % is ±2 px, measurable along hundreds of px. The Ellis pattern's corner sharpness (bulge vs divot vs gap) is also visible top-down, and photometric relief adds bead height bulges at corners. The tower method is less suited (needs side views of 3D corners; could be done by laying the tower down or printing short towers, but requires absolute height reading). Line test's dependence on first-layer quality (Orca note) is a real risk, since first-layer squish varies over the bed — a multi-layer (2–3 layer) pattern is more robust. Adaptive PA is a natural fit for automation: many patterns at different speed/accel combinations scored automatically instead of by eye.

### Gaps
- RRF M572 units and typical values not verified (Duet docs page blank to fetcher).
- Marlin 2.1.3 Smooth LA: no official documentation retrieved; status of S-curve + LA compatibility not verified.
- Klipper smooth_time tuning guidance (when to change from 0.040) not found in fetched pages.
- Typical PA ranges for Bambu K (auto vs manual) not quantified in retrieved sources.

## 4. Retraction distance/speed, z-hop, wipe, stringing; firmware retraction

### Takeaway
Retraction is tuned last-ish (after PA and flow), with a tower that steps retraction length per height; choose the shortest length that gives a clean tower. Direct drive typically 0.2–2 mm, bowden 1–6 mm. With good PA, much less retraction is needed. Stringing persisting at all lengths usually means wet filament or temperature too high.

### Cited Findings
- Orca retraction tower: default start 0, end 2, step 0.1 mm (direct drive); bowden suggested 1–6 mm step 0.2; pick shortest length with least stringing; find the matching length via the `Calib_Retraction_tower` G-code comment (not `; retract`, which doesn't always show actual length); PLA/ABS often clean from the start, 0.2–0.4 mm may suffice; persistent stringing → dry filament, check nozzle leaks — [Orca wiki: Retraction calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/retraction_calib)
- Teaching Tech: retraction parameters are distance, speed, extra restart distance, prime speed, z-hop; distance most important; change one parameter per print; example distance sweep 0.4–1.4 mm in 0.2 mm steps (Ender 3 direct drive with LA); profile example for a bowden-style sweep 5.5–7.5 mm at 41–45 mm/s — [Teaching Tech](https://teachingtechyt.github.io/calibration.html)
- Klipper: with PA tuned, a small retract (~0.75 mm) and wipe may still help; disable z-lift on retract — [Klipper PA](https://www.klipper3d.org/Pressure_Advance.html)
- Marlin: with LA, retraction may be reduced, possibly to 0; disable wipe-while-retract and combing for LA — [Marlin LA](https://marlinfw.org/docs/features/lin_advance.html)
- Klipper `[firmware_retraction]`: `retract_length` default 0 mm, `retract_speed` 20 mm/s, `unretract_extra_length` 0, `unretract_speed` 10 mm/s; G10/G11 — [Klipper Config Reference](https://www.klipper3d.org/Config_Reference.html)
- Klipper z-hop in firmware retraction: removed in 2019 (commit "firmware_retract: Remove z_hop support", wrong with slicers changing Z between retract/unretract), later re-added as `z_hop_height` / `SET_RETRACTION Z_HOP_HEIGHT` (PR #6239 "Support nozzle lifting on G10"); merge date unconfirmed — [Klipper discourse](https://klipper.discourse.group/t/firmware-retraction-including-zhop-and-auto-retract/7922); [commit mirror](https://gitea.escpe.net/escapegamesystem/klipper/commit/0343d0c73aed236232592e9c46874de7ab761139)
- Orca has a "Z hop when retract" extruder setting — [Orca wiki: printer extruder z hop](https://www.orcaslicer.com/wiki/printer_settings/extruder/printer_extruder_z_hop.html)

### Inferences
- Setting names (prior knowledge, unverified here): PrusaSlicer Printer › Extruder › Retraction "Length", "Lift Z", "Speed", "Deretraction speed", "Retract on layer change", "Wipe while retracting", "Use firmware retraction"; Orca "Retraction length", "Z hop when retract", "Wipe while retracting", "Retract amount before wipe", "Use firmware retraction"; Cura "Retraction Distance" (`retraction_amount`), "Retraction Speed", "Z Hop When Retracted", "Combing Mode", "Wipe Nozzle Between Layers"; Marlin FWRETRACT `M207/M208/M209`, G10/G11; RRF `M207 S R F T Z`.
- **Scan feasibility: PARTLY.** Strings are 3D filaments between towers; a flatbed scanning the pair of towers from above sees only the tops. Options: (a) lay a retraction tower on its side (strings collapse / break); (b) design a low, wide test — many short pillars or a "comb" whose gaps are scanned top-down, counting string pixels bridging gaps in the XY image (strings 20–100 µm thick are 1–5 px, detectable against a dark background). Blobs/zits at seam starts (retraction/unretraction imbalance, also coupled to PA) are visible as relief bumps on walls or top surfaces — feasible on a part scanned lying on its wall. Z-hop effects (top-surface scars from travel) show up in top-surface relief: YES.

### Gaps
- No authoritative source retrieved for retraction speed ranges (commonly cited 25–60 mm/s; not verified this pass).
- Wipe and "retract amount before wipe" behaviour not documented in fetched pages.

## 5. Temperature tower

### Takeaway
A tower of blocks printed at stepped nozzle temperatures (typical 5–10 °C steps over the filament's datasheet range); judged by stringing, bridging/overhang quality, surface, layer adhesion. Choose the middle of the good range, the upper end for high-speed/high-flow printing. Temperature is first in Orca's order because it shifts flow, PA and retraction.

### Cited Findings
- Orca: vertical tower of blocks, auto-scaled to nozzle (reference 0.4 nozzle at 0.2 mm; auto-scale sets layer = nozzle/2); judge stringing, layer adhesion, warping/overhang, bridging; pick the middle of the good range, upper end for higher speeds/flow; lower T reduces stringing (very low can also string); higher T improves adhesion but sags overhangs; low T → under-extrusion, high T → degradation/clogs — [Orca wiki: Temp calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/temp_calib)
- Teaching Tech: 5 segments A–E, lowest at bottom; example 180→260 °C in 20 °C steps; `temperaturetowerv2.stl` with a narrow pyramid per band for adhesion; segment changes at 0/9/17/25/33 mm — [Teaching Tech](https://teachingtechyt.github.io/calibration.html)
- Temperature strongly affects max flow and PA: CNC Kitchen at 15 mm³/s saw skipped steps between 185 and 215 °C, minimal slip at 275 °C — [CNC Kitchen: flow benchmark](https://www.cnckitchen.com/blog/flow-rate-benchmarking-of-a-hotend); Ellis: large T changes require re-tuning PA — [Ellis PA intro](https://ellis3dp.com/Print-Tuning-Guide/articles/pressure_linear_advance/introduction.html)

### Inferences
- Setting names (prior knowledge): Orca/Bambu "Nozzle temperature" (+ "Initial layer"); PrusaSlicer "Temperature" (+ "First layer"); Cura "Printing Temperature"; firmware M104/M109.
- Pitfall: the tower's thermal mass and per-band fan/time differences mean the optimum at the tower differs from a real part; temperature tower is also confounded with max flow (a block printed fast may look under-extruded at the low end).
- **Scan feasibility: PARTLY.** Surface gloss/roughness per band (photometric relief + reflectance) and overhang curl shape seen top-down are measurable; bridge sag is mostly a Z quantity (relative relief can show droop profile along a bridge if scanned from below/side). Layer adhesion/strength: NO (needs mechanical test). Stringing: same limitations as retraction. A flat "temperature mosaic" (separate tiles printed at different temperatures, each scanned top-down) would be more scan-friendly than a tower, but requires per-object temperature (possible in Orca as a per-object/per-plate trick? not verified).

### Gaps
- Per-material default temperature ranges/steps in Orca's generator not on the fetched page.

## 6. Maximum volumetric flow rate

### Takeaway
Hotend melt capacity limit in mm³/s. Methods: (1) extrude-in-air length test (Ellis 100 mm), (2) weighing extrudate (CNC Kitchen, most precise), (3) printed test with speed ramp (Orca: note heights where gloss lost / quality lost / failure). Use 10–20 % below the measured limit; Orca separates "max external volumetric speed" (gloss loss) from overall max.

### Cited Findings
- Orca test: defaults 5→20 mm³/s, step 0.5; measure heights of (1) gloss lost → Max external volumetric speed, (2) quality lost (walls deform, curves first) → Max volumetric speed, (3) failure; VS = start + height × step; example: gloss 8.5 mm → 9.25, quality 36 mm → 23, failure 40 mm → 25 mm³/s; set 10–20 % (or more) below the quality point (example 20) and external just below gloss point (example 9); brand/colour change max flow significantly — [Orca wiki: Volumetric speed calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/volumetric_speed_calib)
- Ellis extrusion test: raise Klipper `max_extrude_only_distance` ≥101, mark 100 mm, extrude at increasing speeds (F = mm/s × 60), stop when output drops below ~100 mm (he tolerates <2–3 %), convert (1.75 mm: × 2.4), confirm with 200–300 mm, choose slightly lower; speed = flow / layer height / line width — [Ellis: Max volumetric flow](https://ellis3dp.com/Print-Tuning-Guide/articles/determining_max_volumetric_flow_rate.html)
- Ellis typical values, 0.4 mm brass: V6/Revo 11; Dragonfly BMO 13; Dragon SF 15; Mosquito 20; Dragon HF/Rapido HF 24; Mosquito Magnum 30; Rapido UHF 30 mm³/s (author warns real performance may be lower) — [Ellis](https://ellis3dp.com/Print-Tuning-Guide/articles/determining_max_volumetric_flow_rate.html)
- CNC Kitchen (weighing): extrude 0.5 m at fixed rate onto bed after a 20 mm prime, step 3 mm³/s from 3; weigh piles vs expected mass; at 9 mm³/s ≈3 % under-extrusion, skipping from 15 mm³/s; V6 + Bondtech ≈10–15 mm³/s at 215 °C; raising temperature helps; hardened steel nozzle differs only below ~200 °C — [CNC Kitchen: Flow rate benchmarking](https://www.cnckitchen.com/blog/flow-rate-benchmarking-of-a-hotend)
- Ellis notes CNC Kitchen's method needs a milligram scale and possibly a temporary increase of Klipper `max_extrude_cross_section` (default 4.0 × nozzle²) — [Ellis](https://ellis3dp.com/Print-Tuning-Guide/articles/determining_max_volumetric_flow_rate.html); [Klipper Config Reference](https://www.klipper3d.org/Config_Reference.html)
- Slicer support: PrusaSlicer per-filament limit; SuperSlicer print-profile default + per-filament override; Cura has no built-in volumetric limit — [Ellis](https://ellis3dp.com/Print-Tuning-Guide/articles/determining_max_volumetric_flow_rate.html)
- Hackaday: objectively defining max flow is hard; common practice is visual last-acceptable-layer judgement — [Hackaday](https://hackaday.com/tag/high-flow-nozzle)

### Inferences
- Setting names (prior knowledge): PrusaSlicer "Max volumetric speed" (`filament_max_volumetric_speed`); Orca/Bambu "Max volumetric speed" (+ Orca "Max external volumetric speed" per the Orca page); Cura none native.
- **Scan feasibility: PARTLY → YES with a redesigned test.** Orca's markers are optical: "gloss lost" and "walls deform" — reflectance and surface relief, both what photometric stereo captures, but on a vertical wall of a tower (scan it lying on its side: a cylinder/curved wall won't lie flat; a flat-walled test would). A scan-friendly redesign: a single-layer or few-layer flat strip set printed at increasing flow (speed); measure line width shrinkage/gaps and surface texture along the ramp top-down. Weighing (CNC Kitchen) is not a scan quantity but cheap to add (kitchen scale ±0.01 g) as an auxiliary sensor.

### Gaps
- No primary source for "max external volumetric speed" adoption outside Orca.
- No data found on how much brand/colour changes max flow quantitatively (Orca only says "significantly").

## 7. Cooling / part-fan calibration (overhangs, bridges)

### Takeaway
Least standardized extrusion calibration: community fan towers step fan speed (e.g. 10 % per band) with bridges and overhang angles per band; slicers offer separate overhang/bridge fan settings. No authoritative guide with numeric targets was found in this pass.

### Cited Findings
- Printables fan/bridging tower: steps fan in 10 % increments with bridge spans and overhang angles per level; slicer fan values must be zeroed or custom G-code won't hold — [Printables: fan bridging tower](https://www.printables.com/model/88112-fan-bridging-tower)
- SV08 case: fan stepped 100 %→0 % via inserted M106; problem was printing too slowly so fan had no effect on circle/bridge — [Printables: cooling tower](https://www.printables.com/model/1182137-cooling-tower)
- MakerWorld progressive overhang test 10°–80° to compare cooling effectiveness — [3dgo mirror of MakerWorld model](https://3dgo.app/models/makerworld/2237796)
- Ellis EM test fan guidance: ~50 % with 5015 fan, ~80 % with 4020 — [Ellis EM](https://ellis3dp.com/Print-Tuning-Guide/articles/extrusion_multiplier.html); "Never use cooling for ABS" holds for open printers but warm enclosures may need significant cooling — [Ellis Misconceptions](https://ellis3dp.com/Print-Tuning-Guide/articles/misconceptions.html)
- Teaching Tech profile uses 100 % fan for bridging; higher temperatures can outrun part cooling — [Teaching Tech](https://teachingtechyt.github.io/calibration.html)
- Orca temp tower includes overhang/bridging judgement — [Orca temp calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/temp_calib)

### Inferences
- Setting names (prior knowledge): Orca/Bambu "Fan speed" min/max, "Overhang fan speed/threshold", "Bridge fan speed" (`overhang_fan_speed`, etc.), "Slow down for better layer cooling", "Layer time"; PrusaSlicer "Cooling" (min/max fan, "Bridges fan speed", "Overhangs fan speed" by overhang %, "Slow down if layer print time is below"); Cura "Fan Speed", "Bridge Fan Speed", "Minimum Layer Time"; firmware M106.
- **Scan feasibility: PARTLY.** Overhang quality (curl-up of edges, drooping) is mostly a Z quantity, but scanned from below (overhang face down on glass) photometric relief of the underside shows line sag/separation and roughness well; bridge underside texture (strands separating vs smooth) is a classic visual judgement that a scan of the underside captures. Absolute droop depth: NO (relative relief only within ~2 mm).

### Gaps
- No Ellis/Orca/Klipper primary page on fan calibration retrieved; Teaching Tech page has no dedicated fan test. Typical bridge/overhang fan targets per material remain unsourced.

## 8. Extrusion width / line width; infill-perimeter overlap; over/under-extrusion symptoms

### Takeaway
Slic3r-family slicers model a bead as a rectangle with semicircular ends; adjacent lines are spaced at width − layer_height × (1 − π/4), so "two walls" are thinner than 2 × width. Defaults: external perimeter ≈1.05 × nozzle, others up to ~1.7× nozzle (Slic3r legacy); Ellis uses 100 % of nozzle for top surfaces in EM tests. Overlap settings (infill/wall, skin/wall) fix wall-to-fill gaps without changing global flow.

### Cited Findings
- Slic3r flow math: bead = rectangle + semicircular ends; spacing = extrusion_width − layer_height × (1 − π/4); bridges are round with diameter = nozzle, E = (d/2)² × π, paths tangent; external perimeters default 1.05 × nozzle; other widths capped at 1.7 × nozzle — [Slic3r manual: Flow math](https://manual.slic3r.org/advanced/flow-math)
- Two 0.4 mm perimeters at 0.2 mm layer ≈ 0.757 mm; SuperSlicer lets you set spacing instead of width so two walls equal a clean multiple — [Ellis Misconceptions](https://ellis3dp.com/Print-Tuning-Guide/articles/misconceptions.html)
- EM test uses top line width 100 % of nozzle because it shows EM differences best — [Ellis EM](https://ellis3dp.com/Print-Tuning-Guide/articles/extrusion_multiplier.html)
- Cura defaults seen in a profile: Infill Overlap Percentage 10 %, Skin Overlap Percentage 5 %; skin overlap = walls-to-top-skin join, infill overlap = walls-to-infill join; walls take precedence over skin — [SimplyPrint Cura settings / Ultimaker community, via search snippets](https://community.ultimaker.com/topic/21942-difference-between-skin-shell-and-walls/)
- Symptoms: under-extrusion = gaps, weak layers; over-extrusion = excess material, rough surfaces, dimensional errors — [Orca flow ratio](https://github.com/OrcaSlicer/OrcaSlicer/wiki/flow_ratio_calib); PA-related symptoms (bulge/gap at corners and line ends) can mimic flow problems locally — [Ellis PA intro](https://ellis3dp.com/Print-Tuning-Guide/articles/pressure_linear_advance/introduction.html)
- Flow model is "good enough" but ignores many variables, so EM must be tuned empirically — [Ellis Misconceptions](https://ellis3dp.com/Print-Tuning-Guide/articles/misconceptions.html)

### Inferences
- Setting names (prior knowledge, unverified): PrusaSlicer "Infill/perimeters overlap" (`infill_overlap`), extrusion widths per feature; Orca "Infill/Wall overlap", "Top/Bottom solid infill/wall overlap", line widths per feature; Cura "Line Width" family, "Infill Overlap Percentage", "Skin Overlap Percentage".
- Diagnostic pattern for a scan classifier: uniform gaps across whole top surface → flow low; gaps only along wall-to-fill boundary → overlap setting; gaps/bulges at line ends and corners only → PA; ridges and rough top with pushed-up material at edges → flow high.
- **Scan feasibility: YES.** Line pitch and gap/overlap are XY + micro-relief features at the 0.1–0.5 mm scale, well within 21 µm sampling. Boundary gaps between perimeters and infill are visible top-down. Line width of a single isolated bead is directly measurable from the outline.

### Gaps
- PrusaSlicer/Orca current default overlap percentages not verified in this pass.

## 9. Material shrinkage compensation vs XY compensation

### Takeaway
Shrinkage is a per-filament scale percentage (thermal contraction, e.g. ABS ~0.5–1 %, Ellis uses 100–101 % for ABS); XY contour/hole compensation is a per-printer/process offset in mm (bead squish, hole undersize). Calibrate EM first, then shrinkage (scale), then mm offsets. Hole undersize depends on hole size, so a single offset is imperfect.

### Cited Findings
- Ellis: after EM, use shrinkage compensation (~100–101 % XY for ABS); measure flat edges, not bulges or seams — [Ellis EM](https://ellis3dp.com/Print-Tuning-Guide/articles/extrusion_multiplier.html)
- Orca: XY hole compensation modifies toolpaths of closed holes per layer, value in mm on radius; XY contour compensation adjusts external dimensions — [Kingroon: Orca hole compensation](https://kingroon.com/blogs/3d-print-101/understanding-orca-slicer-hole-compensation); [Orca wiki: quality precision](https://www.orcaslicer.com/wiki/print_settings/quality/quality_settings_precision.html)
- Orca Shrinkage lives in the filament profile (percentage); forum users: works well for external dimensions; mm XY compensation is "mostly useless for a general setting"; calibrate shrinkage first, then hole/contour compensation; hole compensation misses holes with a slit to the outer contour and also alters rectangular holes that need none; hole shrinkage depends on hole size; Orca's calculator assumes equal X and Y scale — [Bambu forum: X-Y hole compensation](https://forum.bambulab.com/t/x-y-hole-compensation-undersized-round-holes-and-outer-diameters/169100); [Bambu forum: holes smaller than designed](https://forum.bambulab.com/t/did-you-know-printed-holes-can-come-out-smaller-than-designed/261780) (search snippets)
- One user reports shrinkage very consistent across spools, colours and manufacturers (for a given material) — [Bambu forum, via search snippet](https://forum.bambulab.com/t/dimensionally-inaccurate-parts-being-produced-by-x1c/47984?page=12)
- Bambu wiki has a "3D prints shrinkage" article — [Bambu wiki](https://wiki.bambulab.com/en/knowledge-sharing/3d-prints-shrinkage) (not fetched, 402)
- Orca "Tolerance" calibration is last, after all others — [Orca Calibration Guide](https://github.com/OrcaSlicer/OrcaSlicer/wiki/calibration_guide)

### Inferences
- Setting names (prior knowledge, unverified): Orca filament "Shrinkage (XY)" and "Shrinkage (Z)"; PrusaSlicer filament "Shrinkage compensation" XY/Z (2.8+); Cura "Scaling Factor Shrinkage Compensation" (material); process-level PrusaSlicer "XY Size Compensation", Cura "Horizontal Expansion"/"Hole Horizontal Expansion", Orca "X-Y hole/contour compensation"; Klipper has `[skew_correction]` for axis skew (a different, mechanical correction).
- Separation principle for TrueToSize: scale error grows with part size (fit slope of measured vs nominal across features of different size → shrinkage %), constant offset (intercept) → bead-squish/contour compensation; hole error as a function of hole diameter → hole compensation curve. A single scan of a plate with features of many sizes can fit all three.
- **Scan feasibility: YES (core strength).** XY outlines and hole positions/diameters at 21 µm pixel are exactly what's needed; 0.5 % shrinkage on 100 mm = 0.5 mm = ~24 px. Caveat: absolute scale accuracy of the scanner must be calibrated against a reference artefact (glass scale or printed-on-glass target), and only the contact layer/footprint vs the top envelope must be distinguished (elephant's foot inflates the footprint; photometric relief can separate the first-layer flare from the wall line).

### Gaps
- Typical shrinkage % per material (PLA/PETG/ABS/ASA/PA) not retrieved from a primary source in this pass.
- Flatbed scanner geometric accuracy (scale linearity across the bed, along-carriage error) unverified — critical for absolute shrinkage measurement.
