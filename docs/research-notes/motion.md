# Motion and dynamics calibrations of FDM printers (for the TrueToSize almanac)

Scope: input shaping (accelerometer and print-based), ringing diagnosis, max accel/speed, cornering (SCV / junction deviation / jerk), VFA, seam/scarf (brief), belt/pulley periodic artifacts, extruder banding. Each section ends with a scan-measurability verdict for the TrueToSize loop (flatbed 1200 dpi, ~21 µm pixel, photometric-stereo relief for wavelengths below ~2 mm, accurate XY outlines; no absolute Z; side walls scanned by laying the part on its side). Verdicts and all numeric worked examples are my inferences unless a source is attached. Researched 2026-12-21.

---

## 1. Resonance compensation (input shaping): accelerometer-based calibration

### Takeaway
Every major firmware now ships input shaping; Klipper, Prusa Buddy, Bambu and RRF can tune it from an accelerometer sweep (PSD peaks -> shaper type + frequency + suggested max_accel), Marlin's built-in M593 is ZV-only and print-tuned. Accelerometer tuning measures the toolhead/bed vibration directly and is the preferred modern route; a print is still needed to judge smoothing.

### Cited Findings
**Klipper (reference implementation)**
- Purpose: input shaping is an open-loop technique that reduces ringing (echoing, ghosting, rippling) caused by vibration on rapid direction changes; the docs say to fix mechanical causes (rigidity, belt tension, alignment, moving mass) first — [Klipper Resonance_Compensation](https://www.klipper3d.org/Resonance_Compensation.html)
- Supported sensors: ADXL345 (SPI only; "I2C has too low throughput and will not work"), MPU-9250/9255/6515/6050/6500/ICM20948 (I2C 400 kbit/s), LIS2DW and LIS3DH (SPI or I2C). MPU chips reported as `mpu-unknown` are "probably refurbished" — [Klipper Measuring_Resonances](https://www.klipper3d.org/Measuring_Resonances.html)
- Commands: `ACCELEROMETER_QUERY`; `MEASURE_AXES_NOISE` (normal ~1–100; ≥1000 indicates sensor/power/fan trouble); `TEST_RESONANCES AXIS=X|Y|Z` (disables input shaping during the run); `SHAPER_CALIBRATE [AXIS=]` then `SAVE_CONFIG` — [Klipper Measuring_Resonances](https://www.klipper3d.org/Measuring_Resonances.html)
- `[resonance_tester]` defaults: `min_freq` 5 Hz, `max_freq` 135 Hz, `accel_per_hz` 60 (test accel = accel_per_hz × f), `hz_per_sec` 1.0, `sweeping_accel` 400 mm/s², `sweeping_period` 1.2 s (0 disables slow sweeping), `max_smoothing` no default; Z variants `max_freq_z` 100, `accel_per_hz_z` 15, `sweeping_accel_z` 50 — [Klipper Config_Reference](https://www.klipper3d.org/Config_Reference.html). Conflict: the Measuring_Resonances page still says `accel_per_hz` default "75" — [Measuring_Resonances](https://www.klipper3d.org/Measuring_Resonances.html); Config_Changes 20241203 says the test now includes slow sweeping moves and that `sweeping_period: 0` + `accel_per_hz: 75` restores the old behaviour, needing ~±30 mm XY clearance — [Klipper Config_Changes](https://www.klipper3d.org/Config_Changes.html)
- Output per shaper (zv, mzv, ei, 2hump_ei, 3hump_ei): fitted frequency, remaining "vibrations" %, "smoothing ~=" score, suggested max_accel; e.g. "Recommended shaper is mzv @ 34.6 Hz". The suggested max_accel is "only a theoretical maximum"; `SAVE_CONFIG` does not update `max_accel`. `--max_smoothing=0.2` (or `max_smoothing` in `[resonance_tester]`) caps the smoothing score. Keep `square_corner_velocity` at 5.0 (SHAPER_CALIBRATE reads it; smoothing depends on max_accel and SCV) — [Measuring_Resonances](https://www.klipper3d.org/Measuring_Resonances.html)
- Mounting: rigidly on the moving part (toolhead/extruder, some prefer nozzle); on bed-slingers measure X on the toolhead and Y on the bed, or two sensors via `accel_chip_x`/`accel_chip_y`; electrically isolate the sensor from the frame (ground loops) — [Measuring_Resonances](https://www.klipper3d.org/Measuring_Resonances.html)
- Pitfalls listed: running/noisy fans, non-rigid mounting, loose belts, binding, dirty rails/V-wheels; cross-axis effects (handled via multi-input calibration); avoid frequent auto-calibration because prolonged vibration near resonance wears parts and loosens fasteners — [Measuring_Resonances](https://www.klipper3d.org/Measuring_Resonances.html)
- Belt checks on CoreXY: `TEST_RESONANCES AXIS=1,1 OUTPUT=raw_data` and `AXIS=1,-1`, compare with `graph_accelerometer.py -c` — [Measuring_Resonances](https://www.klipper3d.org/Measuring_Resonances.html)
- Z shaping is possible (e.g. `shaper_type_z: mzv`, `shaper_freq_z: 42.6`); if Z can't be measured, `3hump_ei` @ 65 Hz is suggested as all-round — [Measuring_Resonances](https://www.klipper3d.org/Measuring_Resonances.html)
- 20250916: definitions of EI, 2HUMP_EI, 3HUMP_EI were updated; recalibration recommended — [Klipper Config_Changes](https://www.klipper3d.org/Config_Changes.html)
- Input shaping itself has essentially no effect on print time; only `max_accel` changes it — [Resonance_Compensation](https://www.klipper3d.org/Resonance_Compensation.html)

**Shake&Tune (Klipper add-on, Frix-x)**
- Macros: `AXES_MAP_CALIBRATION` (sensor sanity + `axes_map`), `COMPARE_BELTS_RESPONSES` (differential belt resonance graph for CoreXY/CoreXZ tension/path), `AXES_SHAPER_CALIBRATION` (shaper graphs), `CREATE_VIBRATIONS_PROFILE` (vibration vs speed and direction, for VFA-prone ranges), `EXCITATE_AXIS_AT_FREQ` (hold one frequency to find what resonates). Workflow: belt graphs should "look decent" before input shaping; "Trust your printer and your print results more than chasing ideal graphs!" — [Shake&Tune docs](https://github.com/Frix-x/klippain-shaketune/blob/main/docs/README.md). Repo is active, GPL-3.0, ~1.2k stars, not archived — [klippain-shaketune](https://github.com/Frix-x/klippain-shaketune)

**Prusa (Buddy firmware)**
- Input Shaper since FW 5.0.0 (MK4) and 5.1.0 (MINI/+, XL); also CORE One/+, CORE One L/+, MK4S, MK3.9/S, MK3.5/S. Not compatible with crash detection — [Prusa KB Input Shaper](https://help.prusa3d.com/article/input-shaper-core-one-mk4-s-mk3-9-s-mk3-5-s-xl-mini_451816)
- `M593` in Prusa FW: `D` damping (default 0.1), `F` frequency (default 0 = off), `T` type 0=ZV, 1=ZVD, 2=MZV, 3=EI, 4=2HUMP_EI, 5=3HUMP_EI (default 0), `R` vibration reduction for types 3–5 (default 20), `X`/`Y` axis select — [Prusa KB](https://help.prusa3d.com/article/input-shaper-core-one-mk4-s-mk3-9-s-mk3-5-s-xl-mini_451816)
- Calibration with an optional external accelerometer; CORE One L and XL have an integrated, factory pre-calibrated accelerometer. PrusaSlicer moved non-IS profiles to "Legacy"; IS profiles come as "Structural" and "Speed" — [Prusa KB](https://help.prusa3d.com/article/input-shaper-core-one-mk4-s-mk3-9-s-mk3-5-s-xl-mini_451816)
- Prusa support (in comments) says a significantly heavier print head impacts IS settings; a forum post claims the bed-mass-dependent frequency is recalculated per layer (unverified forum claim) — [Prusa KB search result](https://help.prusa3d.com/article/input-shaper-mk4-s-mk3-9-s-mk3-5-s-xl-mini_451816)

**Bambu Lab**
- Official wiki lists automatic calibration items: vibration compensation, motor noise cancellation, auto bed levelling — [Bambu wiki printer calibration](https://wiki.bambulab.com/en/general/printer-calibration) (page content seen only via search snippet; direct fetch returned HTTP 402)
- Bambu belt-tension page: a loose belt reduces the measured stiffness k and frequency f, which affects vibration compensation — [Bambu wiki belt tension](https://wiki.bambulab.com/en/x1/maintenance/belt-tension)
- Motor noise cancellation is a separate calibration, first on A1 mini, later X1/P1; Bambu claims it also reduces vibration and improves outer wall quality — [All3DP](https://all3dp.com/4/bambu-labs-latest-update-brings-motor-noise-cancellation-to-the-x1-p1-series/)
- Anecdotal: A1 users report ringing reappearing as the bed load grows (calibration done with empty bed) — [Bambu forum](https://forum.bambulab.com/t/quality-degrading-as-bed-is-filling-up-product-request/83060)

**RepRapFirmware (Duet)**
- RRF 3.4.0rc2 added ZVD, ZVDD, ZVDDD, EI2, EI3, MZV; earlier releases had only DAA (Dynamic Acceleration Adjustment), which cancels one frequency at a time and needs precise tuning; devs said DAA may be removed — [RRF 3.4.0rc2 announcement](https://groups.google.com/g/openpnp/c/5SJMYX110p0/m/Qbem39snAgAJ), [Duet forum](https://forum.duet3d.com/post/274901)
- Syntax (RRF ≥3.3): `M593 P"zvd" F37.25 S0.16` (P type, F frequency, S damping); ≤3.2: `M593 F…` — [OrcaSlicer input shaping wiki](https://github.com/OrcaSlicer/OrcaSlicer/wiki/input_shaping_calib). For most shapers F is the centre frequency; MZV is not centred on it — [Duet forum](https://forum.duet3d.com/post/274901)
- Accelerometer tuning via the DWC Input Shaping plugin (from DWC 3.4); some Toolboard 1LC revisions have an embedded accelerometer; RRF does not support per-axis shaper configs — [Duet Input shaping plugin](https://docs.duet3d.com/User_manual/Tuning/Input_shaping_plugin), [search summary of Duet forum](https://forum.duet3d.com/post/277884)

**Marlin**
- `M593` = "ZV Input Shaping": `D` damping (zeta), `F` frequency, `X/Y/Z` axes, `F0` disables; added in 2.1.2, Z in 2.1.3; no accelerometer tuning — [Marlin M593](https://marlinfw.org/docs/gcode/M593.html)
- Fixed-Time Motion (FT_MOTION, `M493`), contributed by Ulendo as an additional planner: modes 0 standard / 1 fixed-time; shapers ZV (10), ZVD (11), EI (12), 2HEI (13); example `M493 S11 D0 P1 K0.18`; Cartesian and Core kinematics; can coexist with the built-in ZV shaper but settings are not shared (mirror of Marlin docs) — [M493 mirror](https://git.polymech.info/osr-plastic/flexi-bot/src/branch/v0.3/docs/marlin/_gcode/M493.md). Bug reports: grinding / endstops ignored with FT_MOTION enabled — [Marlin issue 26474](https://www.github.com/MarlinFirmware/Marlin/issues/26474)

**Beyond classic input shaping**
- Kalico (Klipper fork) has "smooth" shapers: smooth_zv, smooth_mzv, smooth_ei, smooth_2hump_ei, smooth_zvd_ei, smooth_si, set via `smoother_freq_x/y` — [Kalico Config Reference Bleeding Edge](https://docs.kalico.gg/Config_Reference_Bleeding_Edge.html)
- Okwudire's filtered B-splines (FBS): model-inversion feedforward; on a delta printer with position-varying dynamics FBS cut vibration >20% vs a single-position LTI baseline and reduced computation up to 23× vs exact LPV — [arXiv 2209.06791](https://arxiv.org/abs/2209.06791); 2017 desktop-printer work reported "significant reductions in vibration-induced surface waviness and registration errors" without productivity loss — [HKUST research portal](https://researchportal.hkust.edu.hk/en/publications/software-based-compensation-of-vibration-induced-errors-of-a-comm/); an H-frame racking-compensating FBS variant gave 43% better shape accuracy than standard FBS — [arXiv 2105.09878](https://arxiv.org/abs/2105.09878v1). Ulendo commercialised FBS-based compensation — [Wikipedia: Chinedum Okwudire](https://en.wikipedia.org/wiki/Chinedum_Okwudire); Ulendo positions its "VC" as "inverted" commands vs input shaping's "delayed" commands (vendor material) — [Ulendo PDF](https://www.ulendo.io/s/Input-Shaping-vs-Ulendo-VC.pdf)

### Inferences
- Accelerometer calibration measures the cause (toolhead/bed acceleration response); a TrueToSize scan measures the effect on plastic. The two are complementary: scan cannot replace the PSD (no access to >~100 Hz content, cross-axis peaks), but it is the only one that sees smoothing/rounding and actual surface amplitude.
- Scan-measurability: **No** for the accelerometer procedure itself; **Partly/Yes** for validating its result (see §3: ringing residue, corner rounding, smoothing gap).

### Gaps
- Bambu's algorithm, sensor hardware (IMU vs motor-current sensing) and per-model behaviour: no official technical documentation found; the official calibration page could not be fetched (HTTP 402).
- Prusa default shaper type/frequency per printer and the exact bed-mass compensation mechanism (forum hints only).
- Current official Duet input shaping page body could not be fetched (empty response); RRF details are from 2021–22 forum/announcement posts.
- Official Marlin M493 page not fetched; mode numbers come from a mirror.

---

## 2. Input shaping: test-print-based tuning, shaper types, damping, smoothing

### Takeaway
Without an accelerometer you print a ringing tower (acceleration sweep or frequency sweep), measure ripple spacing or pick the cleanest band, then choose the shortest shaper that suppresses it; damping is a second sweep. The trade-off is always vibration suppression vs smoothing (corner rounding), which caps usable max_accel.

### Cited Findings
**Klipper ringing tower**
- Slicing: 0.2–0.25 mm layers, 0 infill/top, 1–2 perimeters or vase mode with 1–2 mm base, external perimeters ~80–100 mm/s, minimum layer time ≤3 s, disable slicer "dynamic acceleration control", do not rotate the model (X/Y marks on its back) — [Resonance_Compensation](https://www.klipper3d.org/Resonance_Compensation.html)
- Before the test: SCV back to 5.0, `SET_VELOCITY_LIMIT MINIMUM_CRUISE_RATIO=0`, `SET_PRESSURE_ADVANCE ADVANCE=0`, `SET_INPUT_SHAPER SHAPER_FREQ_X=0 SHAPER_FREQ_Y=0`; then `TUNING_TOWER COMMAND=SET_VELOCITY_LIMIT PARAMETER=ACCEL START=1500 STEP_DELTA=500 STEP_HEIGHT=5` (1500 -> 7000 mm/s²) — [Resonance_Compensation](https://www.klipper3d.org/Resonance_Compensation.html)
- Choosing shaper: print with MZV; if no ringing keep MZV; else try EI (more smoothing). Table (default damping) — duration / ±range for 20× (5%) reduction / 10× (10%): ZV 0.5/f, N/A, ±5%; MZV 0.75/f, ±4%, −10…+15%; ZVD 1/f, ±15%, ±22%; EI 1/f, ±20%, ±25%; 2HUMP_EI 1.5/f, −40…+45%, −45…+50%; 3HUMP_EI 2/f, −50…+60%, −55…+65%. Smoothing order ZV < MZV < ZVD ≈ EI < 2HUMP_EI < 3HUMP_EI — [Resonance_Compensation](https://www.klipper3d.org/Resonance_Compensation.html)
- 2HUMP/3HUMP_EI target multiple resonances (e.g. 35 Hz + 60 Hz: EI@43.75 covers only to ~52.5 Hz; 2HUMP_EI@~58.3 covers to ~84.5 Hz). EI suits bed-slingers (Y mass grows, frequency drops) and deltas (position-varying frequency). At ≲25 Hz MZV may over-smooth; ZV smooths less but is sensitive to frequency error. Below ~20–25 Hz stiffen the printer / reduce mass first — [Resonance_Compensation](https://www.klipper3d.org/Resonance_Compensation.html)
- max_accel from the print: the acceleration where ringing is still acceptable vs the acceleration where smoothing becomes excessive (the test model has a 0.15 mm wall gap that widens with smoothing); use the lower (example: smoothing from 3500 -> max_accel 3000). If no gap appears even at high accel, PA may be off or flow too high — [Resonance_Compensation](https://www.klipper3d.org/Resonance_Compensation.html)
- Optional frequency fine-tuning with ZV: start = f×83/132, factor = f/66, `TUNING_TOWER COMMAND=SET_INPUT_SHAPER PARAMETER=SHAPER_FREQ_X START=start FACTOR=factor BAND=5`; new f = f×(39+5×band)/66 (45 Hz, band 4 -> 40.23 Hz) — [Resonance_Compensation](https://www.klipper3d.org/Resonance_Compensation.html)
- Damping ratio: "Klipper uses 0.1 value by default, which is a good all-round value"; tables approximately valid for ζ ≈ 0.075–0.15; hard to estimate without special equipment — [Resonance_Compensation](https://www.klipper3d.org/Resonance_Compensation.html); `shaper_type` default mzv; `damping_ratio_x` default 0.1 — [Config_Reference](https://www.klipper3d.org/Config_Reference.html)
- Unreliable measurement workaround: print tower 3× with 2HUMP_EI at 60/50/40 Hz, keep the highest that helps, then compare with EI at 50/40/33 Hz respectively — [Resonance_Compensation](https://www.klipper3d.org/Resonance_Compensation.html)

**OrcaSlicer input-shaping calibration (frequency + damping towers)**
- Prereqs: opaque high-gloss filament; accel high enough to provoke ringing (e.g. 20000 mm/s²), speed e.g. 200 mm/s; fastest accel/speed/jerk without step loss; avoid filaments <10 mm³/s max volumetric speed; use built-in accelerometer if present — [Orca wiki input_shaping_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/input_shaping_calib)
- Frequency test: "Ringing Tower" (recommended) or "Fast Tower"; choose shaper type; range default 15–110 Hz; damping 0.1–0.2 to start (0 = firmware default); measure X/Y heights of the cleanest zone and read Hz from the model. Damping test: print with found frequencies, read damping at measured height. Save via firmware commands (Klipper `SET_INPUT_SHAPER SHAPER_TYPE=MZV SHAPER_FREQ_X=37.25 DAMPING_RATIO_X=0.16 …`, Marlin `M593 X F37.25 D0.16` + `M500`, RRF `M593 P"ZVD" F37.25 S0.16`) or Printer settings -> Motion ability -> Resonance Compensation — [Orca wiki](https://github.com/OrcaSlicer/OrcaSlicer/wiki/input_shaping_calib)
- Orca lists Fixed-Time Motion only for Marlin 2 (>2.1.3); not all shaper types exist in every firmware — [Orca Motion Ability](https://www.orcaslicer.com/wiki/printer_settings/motion%20ability/printer_motion_ability)

**Marlin print-based tuning**
- Zigzag frequency-sweep pattern from the Input Shaping Calibration Tool: halve the distance (mm) where the pattern changes to get Hz (62 mm -> 31 Hz), `M593 X F31`, `M500`; damping pass increments zeta 0.05 per pass (7th pass -> 0.35). Alternative: ringing tower with layer-change macro sweeping 15–60 Hz, Hz = 15 + 45×(z/0.2 − 2)/297 (20 mm -> ~29.84 Hz); rotate 45° on CoreXY to isolate A/B; during the sweep shaping is off and accel/jerk set very high — [Marlin M593](https://marlinfw.org/docs/gcode/M593.html)

### Inferences
- The tower's readout (band height -> parameter) is exactly the kind of thing TrueToSize can automate: lay the tower on its side, scan the X-face and Y-face, compute per-band ripple energy after each notch/corner, pick the minimum. This replaces subjective "best-looking band".
- Smoothing is measurable in XY: the Klipper 0.15 mm slit is ~7 px at 21 µm; its apparent width per band, or the corner radius of a top-down outline per acceleration band, gives a direct smoothing curve. Scan-measurability: **Yes** (frequency band selection, damping band selection, smoothing gap/corner radius), with the caveat in §3 about ripple wavelength vs the 2 mm photometric limit.
- Damping can in principle be estimated directly from one scanned ringing train (log decrement, §3), which no current print-based workflow does.

### Gaps
- No source quantifies how much corner rounding (µm) a given smoothing score produces; would need experiment.

---

## 3. Ringing / ghosting diagnosis and measuring ringing frequency from a print

### Takeaway
Ringing = decaying ripples on a wall after a corner or notch; frequency f = V·N/D from ripple spacing at known wall speed. Typical printer resonances 20–100 Hz give ripple wavelengths ~1–5 mm at 80–100 mm/s, which a 21 µm scanner resolves easily in XY, but the 2 mm photometric-relief limit means the test should be printed slower to put the wavelength in the ~0.5–1.5 mm band.

### Cited Findings
- Measurement: skip the first 1–2 oscillations, mark N oscillations, measure distance D (calipers/ruler), f = V×N/D with V the outer perimeter speed. Example: 6 oscillations, 100 mm/s, 12.14 mm -> 49.4 Hz — [Klipper Resonance_Compensation](https://www.klipper3d.org/Resonance_Compensation.html)
- If ripples don't follow the notch pattern the cause is likely mechanical or extruder, not ringing; unstable spacing suggests multiple resonances on one axis; frequency varies with position and Z (deltas), drops with growing bed mass on bed-slingers, drifts as belts loosen — [Resonance_Compensation](https://www.klipper3d.org/Resonance_Compensation.html)
- Ringing amplitude reduction and roughness improvement from active vibration control were reported on FFF coupons (Applied Sciences study via news report; percentages not given in the report) — [Fabbaloo](https://www.fabbaloo.com/news/active-vibration-control-sharpens-fff-surface-quality)
- Log decrement: δ = (1/n)·ln(x(t)/x(t+nT)), ζ = δ/√(4π²+δ²); valid for underdamped, loses precision above ζ ≈ 0.5 — [Wikipedia: Logarithmic decrement](https://en.wikipedia.org/wiki/Logarithmic_decrement)

### Inferences
- Wavelength on the wall λ = V/f. At V = 100 mm/s: 20 Hz -> 5 mm, 50 Hz -> 2 mm, 100 Hz -> 1 mm. For photometric-stereo relief (<~2 mm), print the ringing sample at V ≈ f_expected × 1 mm, e.g. 40–60 mm/s for 40–60 Hz printers. Because ringing is excited by the accel/decel steps, not by cruise speed, lowering V does not kill the signal provided acceleration stays high.
- Amplitude scale (single-DOF estimate): residual toolhead deflection after an acceleration step ≈ a/ω². a = 5000 mm/s², f = 40 Hz -> ~79 µm; f = 60 Hz -> ~35 µm. The printed wall shows a filtered fraction of that (melt/nozzle smoothing). Peak slope of a ripple of amplitude A and wavelength λ is 2πA/λ (e.g. 20 µm at 2 mm -> ~3.6°), which should be within reach of photometric normals.
- Test-design pitfall: if the acceleration ramp duration V/a equals an integer number of resonance periods, the two acceleration edges cancel (this is the ZV principle) and ringing vanishes for that band. E.g. V = 100, a = 5000 -> 20 ms = one period at 50 Hz. Vary V or a so this cannot hide the resonance.
- With ζ = 0.1 the amplitude ratio per cycle is ≈ e^(−2πζ/√(1−ζ²)) ≈ 0.53, so only ~4–5 ripples rise above 5% of the first: the scanner must capture the first ~10 mm after each corner at high resolution.
- Automatic pipeline: scan wall face -> height/normal profile along the print direction from each corner -> FFT / fit of a damped sinusoid -> f = V/λ, ζ from the decrement, amplitude per acceleration band -> shaper choice and max_accel. Using both X-face and Y-face gives per-axis values; a 45° face on CoreXY isolates A/B motors (per Marlin's 45° rotation advice above).
- Scan-measurability: **Yes** — the strongest candidate in this whole list (fixed-geometry, decaying, corner-locked signal with known V).

### Gaps
- No primary source found with measured ringing amplitudes (µm) on printed walls versus acceleration; needs TrueToSize's own data.
- Photometric-stereo sensitivity (minimum detectable slope) for this scanner is not established in sources here.

---

## 4. Max acceleration and max speed tests (Klipper TEST_SPEED, Ellis), stepper drivers/current

### Takeaway
Max accel/speed are found by stress-testing for skipped steps (TEST_SPEED compares stepper microstep positions at homing before/after a pattern), then backing off ~15%; the usable quality max_accel is usually lower and comes from the shaper smoothing limit (§2).

### Cited Findings
- TEST_SPEED (Klipper only): homes, QGL if needed, runs a pattern at given SPEED/ACCEL, re-homes; skipping detected by comparing X/Y stepper microstep positions between the two homings. Params: SPEED (default max_velocity), ACCEL (default max_accel), ITERATIONS 5, BOUND 20 mm, SMALLPATTERNSIZE 20 mm; overrides config limits — [Ellis Print Tuning Guide](https://ellis3dp.com/Print-Tuning-Guide/articles/determining_max_speeds_accels.html)
- Procedure: heat-soak enclosed printers; `TEST_SPEED ACCEL=5000 ITERATIONS=2`, raise until skipping, back off; confirm with ITERATIONS=50; save ~15% lower ("a maximum found through synthetic tests… can skip during actual prints"). Max speed: compute the theoretical reachable speed with an acceleration calculator over the test distance (300 mm bed, 3500 mm/s² -> 260 mm -> just over 900 mm/s), test up to that, then −15% — [Ellis](https://ellis3dp.com/Print-Tuning-Guide/articles/determining_max_speeds_accels.html)
- Skip criteria: major = shudder/loud noise; minor = microstep difference > one full step (32 at 32 microsteps); Hall-effect endstops may need a few full steps tolerance (drift with temperature) — [Ellis](https://ellis3dp.com/Print-Tuning-Guide/articles/determining_max_speeds_accels.html)
- Hardware notes: higher current can help but don't push too high; 1.8° motors reach higher speeds/accels than 0.9° (examples ~450 mm/s for 2 A 0.9° LDO vs ~800–1000 mm/s for 2 A 1.8° OMC); higher supply voltage (24 V vs 12 V) helps; re-tune max accel after input shaper; speed and accel trade off; results are "way higher than is reasonable to daily drive" — [Ellis](https://ellis3dp.com/Print-Tuning-Guide/articles/determining_max_speeds_accels.html)
- Klipper `max_velocity`, `max_accel` must be specified (no default) — [Config_Reference](https://www.klipper3d.org/Config_Reference.html)
- `minimum_cruise_ratio` (default 0.5; 0 disables) forces short moves to cruise for a minimum share of their distance, reducing zig-zag vibration; it lowers the top speed of short moves but not their acceleration — [Config_Reference](https://www.klipper3d.org/Config_Reference.html), [Kinematics](https://www.klipper3d.org/Kinematics.html). It replaced `max_accel_to_decel` (deprecated 20240313, removed 20250811) — [Config_Changes](https://www.klipper3d.org/Config_Changes.html). In code: `mcr_pseudo_accel = max_accel × (1 − minimum_cruise_ratio)` — [klipper toolhead.py](https://github.com/Klipper3d/klipper/blob/master/klippy/toolhead.py)

### Inferences
- TEST_SPEED's signal is lost steps, i.e. a position offset. A printed sample shows lost steps as a layer shift: a step change in XY of the wall between layers. Scanned side wall -> layer-shift detector with ~21 µm resolution, ~0.2 mm = one full step on a 20T/1.8° axis. Scan-measurability: **Partly** — catches gross skipping (layer shift) if it occurs in the sample, but a stress test that intentionally prints near the limit risks the part; the endstop-microstep method is cheaper and more sensitive. Useful as a pass/fail check on a speed/accel ladder sample.
- Outdated: `max_accel_to_decel` / `ACCEL_TO_DECEL` (Klipper), guides that still set it should be treated as pre-2024.

### Gaps
- No authoritative numbers for stepper current tuning per motor; covered by Ellis' separate motor current article (not fetched).

---

## 5. Cornering: square corner velocity (Klipper), junction deviation and classic jerk (Marlin), M566 (RRF)

### Takeaway
All cornering limits decide how much speed is kept through a direction change; higher values excite more ringing and (with shaping) more smoothing. Klipper's SCV is internally a junction-deviation model; default 5 mm/s and the docs advise keeping it there while tuning shaping.

### Cited Findings
- Klipper: `square_corner_velocity` default 5.0 mm/s, the max speed through a 90° corner; 0 = stop at every corner — [Config_Reference](https://www.klipper3d.org/Config_Reference.html). Junction speed for other angles derived from it via "approximated centripetal acceleration"; trapezoid generator with look-ahead, `end_v² = start_v² + 2·accel·d` — [Kinematics](https://www.klipper3d.org/Kinematics.html)
- Klipper source: `junction_deviation = scv² × (√2 − 1) / max_accel`; for corner angle θ between moves, `R_jd = sin(θ/2)/(1 − sin(θ/2))`, `v_junction² = R_jd × junction_deviation × accel` (also capped by a centripetal limit `0.25·Δv²·tan(θ/2)` of each move) — [klipper toolhead.py](https://github.com/Klipper3d/klipper/blob/master/klippy/toolhead.py)
- Klipper docs: do not raise SCV when tuning shaping (it increases smoothing); keep 5.0 when running SHAPER_CALIBRATE — [Resonance_Compensation](https://www.klipper3d.org/Resonance_Compensation.html), [Measuring_Resonances](https://www.klipper3d.org/Measuring_Resonances.html)
- Orca cornering test: detects firmware (Klipper SCV; Marlin 2 JD if "Maximum Junction Deviation" > 0 else classic jerk; Marlin legacy jerk; RRF M566). Marlin 2 accepts JD only 0.01–0.3 mm; LIMITED_JERK_EDITING caps classic jerk (default 2× firmware default). Typical ranges: JD 0–0.3 mm, jerk 1–20+ mm/s. Procedure: wide sweep tower, find height where corners lose sharpness, narrow second tower (Ringing Tower model). Commands: `SET_VELOCITY_LIMIT SQUARE_CORNER_VELOCITY=5.0`; Marlin `M205 J0.012`/`M500` (or `JUNCTION_DEVIATION_MM`, CLASSIC_JERK disabled); classic `M205 X10 Y10`; RRF `M566 X3000 Y3000` in mm/min (×60) — [Orca cornering_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/cornering_calib)
- Jerk ≈ JD conversion: JD = 0.4 × Jerk² / Accel; jerk is "the maximum speed change (in mm/s) the printer can make instantly"; lower outer-wall jerk reduces ringing — [Orca jerk settings](https://www.orcaslicer.com/wiki/print_settings/speed/speed_settings_jerk_xy.html)
- Classic jerk in Marlin 2 is deprecated in favour of junction deviation — [Orca cornering_calib (search summary)](https://www.orcaslicer.com/wiki/calibration/cornering_calib)
- Duet forum users note high jerk helps curved paths but hurts sharp corners — [Duet forum](https://forum.duet3d.com/post/345258)

### Inferences
- Equivalences: for Klipper, scv = √(JD·max_accel/(√2−1)); e.g. max_accel 5000, scv 5 -> JD ≈ 0.0021 mm; Marlin's common 0.013 mm at 3000 mm/s² corresponds to scv ≈ √(0.013·3000/0.414) ≈ 9.7 mm/s. Because Klipper's JD is fixed from max_accel but multiplied by each move's own accel, lowering outer-wall accel in the slicer also lowers corner speed.
- Scan-measurability: **Yes** — corner overshoot/bulge and corner rounding are XY outline features (top-down outline of the top layers, or the corner region of a side scan), plus post-corner ringing amplitude (§3). A cornering tower scanned on its side gives per-band corner sharpness; combine with ringing amplitude to find the knee.
- Corner bulges also depend on pressure advance; cornering calibration should follow PA calibration (other researcher's scope).

### Gaps
- Exact Marlin JD formula from planner source not fetched (Klipper's is Grbl-derived and verified above).

---

## 6. Vertical fine artifacts (VFA) and Orca VFA test

### Takeaway
VFA are fine vertical lines on walls printed at constant speed; input shaping does not fix them. Sources split them into (a) speed-dependent motor/frame resonance bands (avoid speeds) and (b) position-locked ~2 mm belt/pulley/stepper patterns. A scanner can separate these by measuring the period at several speeds.

### Cited Findings
- Orca VFA test: tower with walls at various angles printed at increasing speed, e.g. 20–200 mm/s in 10 mm/s steps; auto-scaled to nozzle (each speed block 25 layers); auto-limits to max volumetric speed. Read speeds where the surface becomes smoother/rougher; remedy: enter problem ranges in the printer profile's "Resonance Avoidance Speed Range". Names MRR (Motor Resonance Rippling) as the main VFA subtype; also mechanical vibration, motors/belts/pulleys, jerk/JD — [Orca vfa_calib](https://github.com/OrcaSlicer/OrcaSlicer/wiki/vfa_calib)
- Klipper dev discussion: strong resonances "at velocities around 90-105 mm/sec" (also a range near 15 mm/s); "2mm defects (from GT2 belts and pulleys)"; "belt or pulley create some tiny irregularities in the motion that are then amplified by several times due to resonances"; "Input shaper does not affect constant speed motion and therefore will have no effect on VFA or 2mm defects"; 0.9° motors reduced VFA for some users; TMC sine-table tuning was unsuccessful; forbidden-velocity firmware proposal not implemented; Kevin O'Connor called altering g-code to avoid velocities "kinda fragile" — [Klipper discourse](https://klipper.discourse.group/t/proposal-forbidden-velocities-for-printer-steppers/3995)
- Shake&Tune `CREATE_VIBRATIONS_PROFILE`: circle of SIZE 100 mm, speed swept to MAX_SPEED 200 mm/s in 2 mm/s steps (ACCEL 3000), energy vs speed and direction; green zones = recommended speeds; suggests 45°/135° (CoreXY) or 0°/90° (Cartesian) as low-vibration orientations; run after standard input shaping; for drivers, TMC Autotune (experimental) or oscilloscope tuning per Trinamic AN001/002/003/009/015/021; Klipper default TMC TBL 2, TOFF 3, HEND 0, HSTRT 5 — [Shake&Tune vibrations profile](https://github.com/Frix-x/klippain-shaketune/blob/main/docs/macros/create_vibrations_profile.md)
- Secondary/blog claims (lower confidence): overtightened belts as the "canonical ~2 mm VFA cause"; generic GT2 belts with pitch variation; stepper detent/cogging harmonics transmitted through belts — [3dprintbook](https://3dprintbook.com/blog/vfa-troubleshooting-corexy-belt-tension/), [Wevolver](https://www.wevolver.com/article/3d-printing-vfa-vertical-fine-artifacts-and-how-to-control-them)
- Stepper microstep error is periodic with the current waveform (one electrical cycle = 4 full steps on a 2-phase motor; patents note periodic positional error can create moiré/"beating" in imaging); practical microstep accuracy ≈ 1/4-step regardless of 1/16 or 1/256 setting — [Hackaday](https://hackaday.com/2016/08/29/how-accurate-is-microstepping-really/), [US patent 6013998](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6013998), [3dp-ideas thread](https://groups.google.com/g/3dp-ideas/c/qqTGMIFCKpU)

### Inferences
- Diagnostic rule TrueToSize can automate: print identical straight walls at 3+ speeds and measure the dominant period λ on each.
  - λ ∝ V (constant temporal frequency f = V/λ) -> resonance (motor/frame) -> avoid speed band / driver tuning.
  - λ constant in mm regardless of V -> position-locked mechanics: 2.0 mm = GT2 tooth; 40 mm = one revolution of a 20T pulley (eccentric pulley/shaft); 0.2 mm = one full step (1.8°, 20T); 0.8 mm = electrical cycle (4 full steps, 1.8°); 0.1/0.4 mm for 0.9° motors; 32 mm / 0.16 mm for 16T pulleys.
  - λ changes with line width × layer height but not V -> extruder (§9).
- CoreXY: a pure X or Y move rotates both motors by the move length, so periods along X/Y are as above; on a 45° diagonal only one motor turns and the belt moves √2 × path length, so a belt-pitch artifact appears at 2/√2 ≈ 1.41 mm. Printing a polygon (0°, 45°, 90°) and comparing periods identifies which motor/belt.
- Resolution: 0.2 mm = ~10 px, 0.8 mm = ~38 px, 2 mm = ~95 px at 21 µm; full-step 0.2 mm patterns are near the limit where line spacing (layer lines are horizontal, these are vertical) and nozzle smoothing dominate.
- Scan-measurability: **Yes** for period (spatial frequency) of 0.4–2 mm VFAs on a side-laid wall; **partly** for 0.2 mm full-step ripple (amplitude likely a few µm); **partly/no** for 40 mm pulley-revolution waviness (beyond the ~2 mm photometric limit; would need XY outline straightness from a top-down scan of a long thin wall instead, which is feasible since 40 mm waviness is a low-frequency outline deviation).

### Gaps
- No primary measurement of VFA amplitudes or of the claimed overtightened-belt mechanism; the 2 mm attribution is from community/dev discussion, not controlled studies.
- No source found tying a 4-full-step (0.8 mm) period to printed walls specifically; the electrical-cycle period is from motor/imaging literature.

---

## 7. Seam placement and scarf seam (brief)

### Takeaway
Seam calibration is a slicer-side tuning of where loops start/end and how (scarf joint length, speed, flow); it produces a local bump or gap on the wall that is visible and measurable as a localized relief feature.

### Cited Findings
- Orca scarf joint types: None (default), Contour (outer walls), Contour and hole; Conditional scarf joint (only on smooth curves); "Scarf around entire wall" usually off; not applied on first layer, spiral vase, belt printers; needs tuning of length, speed and flow (`scarf_joint_flow_ratio`) — [Orca seam settings](https://www.orcaslicer.com/wiki/print_settings/quality/quality_settings_seam)
- Community guide: enable Conditional Scarf Joint, tune threshold angle, slow inner walls; "don't expect perfectly invisible seams" — [Printables "Better Seams"](https://printables.com/model/783313-better-seams-an-orca-slicer-guide-to-using-scarf-s)
- Prusa test idea: print the same short cylinder with scarf off and on, compare under side lighting — [Prusa seam position](https://help.prusa3d.com/article/seam-position_151069)
- Placement modes Aligned / Random; Wipe on Loops reduces blobs — [Obico](https://www.obico.io/blog/orcaslicer-seam-settings/)

### Inferences
- Scan-measurability: **Yes** — a cylinder scanned on its side (rolled to the seam line) shows seam bump/gap height profile and width; photometric relief is well suited to a <2 mm wide local feature. Seam quality also depends on PA and retraction/wipe (other calibrations), so it belongs late in the order.

### Gaps
- No quantitative seam metric or target values in sources.

---

## 8. Belt and pulley periodic artifacts (salmon skin, moiré, 2 mm / 40 mm signatures)

### Takeaway
Belt/pulley/stepper geometry creates position-locked periodic textures: 2 mm (GT2 tooth), 40 mm (20T pulley revolution), 0.2 mm (full step), 0.8 mm (electrical cycle). "Salmon skin"/moiré is the classic name for stepper-driver microstep non-linearity, mostly an issue of old drivers (DRV8825), largely solved by TMC drivers.

### Cited Findings
- GT2 pitch 2 mm; 20T pulley -> 40 mm travel per revolution; 1.8° = 200 full steps/rev -> 0.2 mm per full step (5 full steps/mm; 80 steps/mm at 16 µsteps); 20T pitch diameter ≈ 12.73 mm — [Orinovate GT2 guide](https://quote.orinovate.com/library/en/learn/gt2-pulley-guide), [ServoCity](https://www.servocity.com/2mm-pitch-gt2-pinion-timing-pulley-1-4-bore-20-tooth/)
- Salmon skin: attributed to uneven microstepping/motor vibration; TL smoothers aimed mainly at DRV8825 stepped output; TMC2209 makes them largely unnecessary; a look-alike cause is infill showing through thin walls (add walls / infill overlap) — [Hackaday on TL smoothers](https://hackaday.com/2019/10/16/using-tl-smoothers-for-better-3d-prints), [3DPrinterly](https://3dprinterly.com/6-ways-how-to-fix-salmon-skin-zebra-stripes-moire-in-3d-prints/), [3DSourced](https://www.3dsourced.com/guides/3d-print-salmon-skin/)
- Driver current-decay errors at low microstep currents produce a small ripple visible on perimeters, especially at very low speeds — [3dp-ideas "Steppers are complicated"](https://groups.google.com/g/3dp-ideas/c/qqTGMIFCKpU)
- GT2 belt teeth vs pulley: forum dispute whether "2mm defects" are belt-teeth (belts run smooth-side on idlers, teeth only on the motor pulley) — [Klipper discourse](https://klipper.discourse.group/t/proposal-forbidden-velocities-for-printer-steppers/3995)
- Bambu: loose belt lowers k and resonance f, affecting vibration compensation — [Bambu belt tension](https://wiki.bambulab.com/en/x1/maintenance/belt-tension); belt tension mismatch on CoreXY is checked with Shake&Tune `COMPARE_BELTS_RESPONSES` — [Shake&Tune](https://github.com/Frix-x/klippain-shaketune/blob/main/docs/README.md)

### Inferences
- Signatures in the wall: fixed spatial period independent of speed (see §6 rule); a pulley eccentricity produces 40 mm-period waviness of the wall plane (low amplitude, long wavelength), visible in a top-down outline of a long straight wall rather than in photometric relief. Belt-tooth and step-related patterns are short-period textures for the side-wall relief scan.
- Also relevant to dimensional accuracy (TrueToSize's core): pulley eccentricity and belt pitch error are periodic XY position errors, so hole-position grids scanned top-down (accurate XY) can reveal a 40 mm periodic residual after removing linear scale — a direct link between "motion" artifacts and "true-to-size".
- Scan-measurability: **Yes** for 0.8–2 mm textures; **partly** for 0.2 mm; **yes, via XY outline/hole grid** for 40 mm periodicity (not via relief).

### Gaps
- No controlled data on amplitude of 2 mm or 40 mm patterns; the "overtightened belt" theory comes from blogs.

---

## 9. Extruder-gear periodic artifacts (extruder banding)

### Takeaway
Periodic extrusion-width variation from the extruder drivetrain (drive gear eccentricity, gear-tooth cogging under high idler pressure, set-screw contact) shows as bands whose spacing scales with the filament fed per revolution and the line cross-section, not with print speed or axis — which is the diagnostic.

### Cited Findings
- Banding synchronous with gear rotation points to the drive gear / set screw; one user's set screw hit the 608 bearing once per revolution; suggestion: watch the hobbed gear for wobble during fixed-length extrusion — [Prusa forum](https://forum.prusa3d.com/forum/original-prusa-i3-mk3s-mk3-how-do-i-print-this-printing-help/having-cyclic-underextrusion-suspect-bontech-gear-malfunction), [Makerforums](https://forum.makerforums.info/t/what-could-cause-this-regular-drop-in-extrusion-rate-im-running-pla-at-200c/49055)
- Duet forum: "wood grain" attributed to cogging of straight-cut dual-drive gears when the idler is clamped too hard; test = trapezoid sweep stepping idler pressure half a turn per 1 cm; long Bowden (140/750 mm) masks it; motion artifacts depend on axis, extrusion ones don't; candidate periods "17 teeth, 9 needles or just a wobbling gear" — [Duet forum](https://forum.duet3d.com/post/240622)
- Rule from Duet thread: if the pattern changes frequency/pitch angle with extrusion settings it is the extruder; otherwise motion — [Duet forum](https://forum.duet3d.com/post/65675); changing extrusion multiplier shifted the banding angle — [Hubs talk](https://hubs.com/talk/t/diagonal-ripples-using-a-reprap/1606/47)
- A ~6.3 mm period was judged too small for hobbed-gear tooth spacing in one case — [Duet forum](https://forum.duet3d.com/post/240756)

### Inferences
- Wall period of an extruder-locked defect: P_wall = L_fil × A_fil / A_line, where L_fil is filament length per gear revolution (π × effective drive diameter) divided by the event count per revolution (teeth, needles, 1 for eccentricity), A_fil = π·d²/4 (2.405 mm² for 1.75 mm) and A_line ≈ (w−h)·h + π·h²/4 (Slic3r-style stadium; 0.45×0.2 -> ~0.081 mm²). Example, assumed 7.5 mm effective gear diameter: L_fil ≈ 23.6 mm -> ~700 mm of wall per gear revolution; with a 3:1 reduction, one motor revolution ≈ 233 mm of wall and one motor full step ≈ 1.2 mm of wall. Gear-tooth events (e.g. 17 teeth) would sit at ~40 mm. These numbers are illustrative; real values need the extruder's rotation_distance.
- TrueToSize test: two walls at the same speed but different line width or layer height; extruder periods shift by the A_line ratio, motion periods don't. Speed changes leave both unchanged (unless resonance).
- Scan-measurability: **Partly** — band period and relative width modulation are visible on the side wall (and as width variation of a single-wall top outline), but many extruder periods (tens to hundreds of mm) exceed the 2 mm photometric relief band; those must be read as low-frequency wall-thickness/outline variation, which a top-down scan of a single-wall part can provide (XY outline both faces -> local width).

### Gaps
- No primary source gives drive-gear effective diameters or a published formula for the wall period; the formula above is derived (volume conservation).

---

## 10. Order, dependencies, outdated practice, and scan-measurability summary

### Takeaway
Mechanics first (belts, rigidity), then input shaping (accelerometer or tower), then max accel with smoothing limit, then cornering, then speed bands for VFA; PA and flow (other researchers) interleave before cornering/seam. Re-run shaping after mass/belt changes. For TrueToSize the scan is strongest on corner-locked ringing, smoothing/corner rounding, VFA periods and seams.

### Cited Findings
- Fix mechanical causes before shaping; re-measure after toolhead mass, belt tension, frame or bed changes; frequencies drift as belts loosen — [Resonance_Compensation](https://www.klipper3d.org/Resonance_Compensation.html)
- Belt comparison graphs should look decent before input shaping; vibrations profile (VFA speeds) after standard shaping — [Shake&Tune docs](https://github.com/Frix-x/klippain-shaketune/blob/main/docs/README.md), [vibrations profile](https://github.com/Frix-x/klippain-shaketune/blob/main/docs/macros/create_vibrations_profile.md)
- Re-tune max accel after input shaper — [Ellis](https://ellis3dp.com/Print-Tuning-Guide/articles/determining_max_speeds_accels.html)
- Shaper tower: PA = 0, MCR = 0, SCV = 5 during the test — [Resonance_Compensation](https://www.klipper3d.org/Resonance_Compensation.html)
- Orca's calibration guide documents a suggested order of its tests (not fetched in detail) — [Orca wiki](https://github.com/OrcaSlicer/OrcaSlicer/wiki/calibration_guide)
- Outdated: Klipper `max_accel_to_decel` (deprecated 2024-03-13, removed 2025-08-11); old EI/2HUMP/3HUMP definitions (changed 2025-09-16, recalibrate); resonance test without sweeping moves (pre-2024-12-03) — [Config_Changes](https://www.klipper3d.org/Config_Changes.html); RRF DAA superseded by shapers since 3.4 — [RRF 3.4.0rc2](https://groups.google.com/g/openpnp/c/5SJMYX110p0/m/Qbem39snAgAJ); Marlin classic jerk deprecated in favour of JD — [Orca cornering](https://www.orcaslicer.com/wiki/calibration/cornering_calib); TL smoothers obsolete with TMC drivers — [3DPrinterly](https://3dprinterly.com/6-ways-how-to-fix-salmon-skin-zebra-stripes-moire-in-3d-prints/)

### Inferences
Summary table (verdicts are inferences):

| Calibration | What the scan sees | Verdict |
|---|---|---|
| Input shaper frequency/type (tower) | ripple λ after corners -> f = V/λ; per-band ripple energy | Yes (print at V ≈ f×1 mm to keep λ < 2 mm) |
| Damping ratio | decay of successive ripple amplitudes (log decrement) | Yes/partly (needs ≥3 resolvable ripples) |
| Smoothing / max_accel | 0.15 mm slit width, corner radius in top-down outline | Yes |
| Max accel/speed (skips) | layer shifts | Partly (pass/fail only) |
| SCV / JD / jerk | corner bulge/rounding + post-corner ringing | Yes |
| VFA (resonance bands) | period ∝ speed across a speed ladder | Yes |
| Belt/pulley/stepper geometry | fixed-mm periods 0.2/0.8/2/40 mm | Yes for 0.8–2 mm; partly 0.2 mm; 40 mm via XY outline |
| Seam/scarf | local bump/gap profile | Yes |
| Extruder banding | period scales with line cross-section | Partly (long periods via width/outline) |
| Accelerometer PSD itself | — | No |

- A single TrueToSize "motion coupon" could combine: notched square tower with acceleration bands (ringing + smoothing slit), the same at 45° (CoreXY A/B), a straight-wall speed ladder (VFA), and two line-width variants (extruder discrimination), all scanned on their sides plus one top-down outline scan.

### Gaps
- Real ripple amplitudes, photometric-stereo detection thresholds and the relation between toolhead vibration amplitude and wall relief amplitude are not available from literature found here; they must be measured by TrueToSize itself.
