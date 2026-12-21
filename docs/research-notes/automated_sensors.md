# Automated and closed-loop calibration of FDM printers: built-in sensors, cameras, software (prior art, state as of Dec 2026)

Scope: what already exists for TrueToSize to position against: commercial firmware features (Bambu, Prusa, Creality, Snapmaker), Klipper add-ons, open-source camera/sensor projects, academic closed-loop work. For each: what it calibrates, the sensor and principle, accuracy claims and independent checks, limits, availability.

Method note: about 20 searches/fetches. Bambu's wiki pages (wiki.bambulab.com) answered HTTP 402 to the fetcher, so Bambu wiki facts below come from search-result extracts of those pages, not full reads. Items marked **[vendor claim]** are marketing or documentation figures with no independent measurement found. Items marked **[anecdotal]** are single forum users.

---

## Q1. Bambu Lab: what does each printer calibrate automatically, with which sensor, and how good is it?

### Takeaway
Bambu automates **pressure advance ("Flow Dynamics", K-value)** on every current line, but with different sensors: Micro Lidar scan of printed lines on the X1, extrusion-force sensing via the toolhead eddy-current sensor at the purge wiper on the A1/H2 series (H2D also uses extruder servo force). **Automatic flow-rate (extrusion multiplier) calibration exists only on Lidar machines (X1)** and is restricted by filament finish. **Dimensional/motion accuracy** is calibrated on H2-series with an optional camera-read "Vision Encoder" plate (<50 µm claim). Bambu itself reports ~10 % jitter in Flow Dynamics results; no controlled independent accuracy study found. Nothing Bambu does measures the **finished part's dimensions** and feeds them back — that gap is exactly TrueToSize's niche.

### Cited Findings
**Flow Dynamics (PA) on X1 — Micro Lidar**
- The X1 Micro Lidar flow-rate calibration scans printed lines to measure the actual extruded volume. — [Bambu wiki: Flowrate calibration by Micro Lidar](https://wiki.bambulab.com/en/knowledge-sharing/flowrate-calibration-by-microlidar) (via search extract)
- Limits stated by Bambu: filaments with reflective finishes (sparkle, marble, metal, silk PLA) can interfere with measurement; transparent/semi-transparent filaments are not supported. — [same](https://wiki.bambulab.com/en/knowledge-sharing/flowrate-calibration-by-microlidar)
- Bambu's own wiki states Flow Dynamics calibration results have "about 10% jitter in our test" and the root cause is still under investigation. — [Bambu wiki: Flow Dynamics (PA) calibration](https://wiki.bambulab.com/en/software/bambu-studio/calibration_pa) (via search extract)
- Early forum report: Bambu confirmed Lidar calibration did NOT calibrate flow rate, only PA (K) — later superseded by the flow-rate feature, shows the scope changed over time. — [Bambu forum: Is LiDAR a gimmick?](https://forum.bambulab.com/t/is-lidar-a-gimmick/578?page=2) [anecdotal]
- User reports: calibration fails with "Result could not be saved" despite current firmware; some find manual calibration better; Lidar reportedly does not work properly on the textured plate. — [Bambu forum: Persistent Flow Calibration Failure X1C](https://forum.bambulab.com/t/troubleshooting-persistent-flow-calibration-failure-x1c/173011); [X1C wildly inaccurate or failed auto calibration?](https://forum.bambulab.com/t/x1c-wildly-inaccurate-or-failed-auto-calibration/187585) [anecdotal]
- Older long-running thread on dimensionally inaccurate X1C parts shows that auto calibrations do not address part dimensions (XY scale / shrinkage). — [Bambu forum: Dimensionally Inaccurate Parts Being Produced by X1C](https://forum.bambulab.com/t/dimensionally-inaccurate-parts-being-produced-by-x1c/47984?page=10)
- X1 first-layer/bed: a Bambu forum guide says X1 uses laser distance measurement and force sensors to auto-level the bed and set Z offset; Lidar is also used to scan the flow test line for K. I did not find an authoritative description of Lidar "first layer inspection" accuracy. — [Bambu forum: The critical 0.1 mm](https://forum.bambulab.com/t/it-s-the-invisible-errors-that-matter-most-that-critical-0-1mm/159977)

**Flow Dynamics on A1 / H2D — extrusion force via eddy current**
- A1 and H2D move the toolhead to the purge wiper, purge, and use the toolhead's eddy-current sensor to detect extrusion force, then compute K. A1 supports auto Flow Dynamics only from firmware 01.04.00.00. — [Bambu wiki calibration_pa](https://wiki.bambulab.com/en/software/bambu-studio/calibration_pa) (via search extract); [UNBC Sparklab A1 extrusion calibration guide](https://sparklab.unbc.ca/?p=682)
- An A1 owner saw almost a twofold difference between the sensor-based K and manually determined K; another calls it "a ballpark". — [Bambu forum: Flow Dynamics and Extrusion Multiplier on the A1](https://forum.bambulab.com/t/questions-about-flow-dynamics-and-extrusion-multiplier-on-the-a1/47642); [Community Tech Talk: Deep Dive into Auto Flow Dynamics Calibration](https://forum.bambulab.com/t/community-tech-talk-deep-dive-into-auto-flow-dynamics-calibration/225453/16) [anecdotal]
- H2D: forum discussion says it combines extruder servo-motor force (force needed to push filament) with high-resolution eddy-current sensing at the nozzle. — [Bambu forum: K-Factor Value on H2D](https://forum.bambulab.com/t/k-factor-value-on-h2d/180258) [anecdotal/secondary]
- A Hackaday commenter states A1, H2 series and P2S use eddy-current sensors for PA calibration. — [Hackaday 2026-03-24 comments](https://hackaday.com/2026/03/24/direct-pressure-advance-measurement-for-fast-calibration) [anecdotal]
- H2D has **no** auto flow-rate (extrusion multiplier) calibration and no Lidar; flow rate must be calibrated manually. — [Bambu forum: Auto flow rate calibration is gone?](https://forum.bambulab.com/t/auto-flow-rate-calibration-is-gone/161297) [anecdotal, but consistent with Bambu product pages]
- P1 series lacks A1-style auto flow calibration (users asking for it). — [Bambu forum: Will the P1S ever get A1 flow calibration?](https://forum.bambulab.com/t/will-the-p1s-ever-get-a1-flow-calibration/50827)

**H2D dual-nozzle offset, nozzle camera, motion accuracy**
- H2D: "proprietary dual-nozzle calibration" auto-handles X/Y offset between the two nozzles, contactless via eddy current. — [Bambu blog: H2D launch](https://blog.bambulab.com/bambu-lab-launches-h2d-to-rethink-personal-manufacturing); [Bambu H2D page](https://bambulab.com/en-eu/h2d) [vendor claim]
- A non-conductive nozzle tip cannot be detected by the eddy sensor; manual offset calibration needed then. — [Bambu forum: Nozzle Identity Issues?](https://forum.bambulab.com/t/nozzle-identity-issues/169871?page=3) [anecdotal]
- H2D nozzle (macro) camera with AI detects material accumulation, nozzle clumping, air printing, spaghetti — a failure detector, not a calibration measurement; users report nozzle-type misidentification under poor lighting. — [Bambu H2D page](https://bambulab.com/en-eu/h2d); [Nozzle Identity Issues?](https://forum.bambulab.com/t/nozzle-identity-issues/169871?page=3)
- Sensor count: Bambu page says quad cameras + 36 sensors; MatterHackers says 15 smart sensors (likely outdated/typo). — [Bambu H2D](https://bambulab.com/en-eu/h2d); [MatterHackers H2D](https://www.matterhackers.com/store/l/bambu-lab-h2d-3d-printer)
- **Vision Encoder** (sold separately): plate with ~10⁴ encoded markers, read optically at 5 µm resolution; claims motion accuracy <50 µm across the workspace. — [Bambu store: Vision Encoder](https://asia.store.bambulab.com/collections/accessories/products/vision-encoder); [GigaParts listing](https://www.gigaparts.com/vision-encoder-for-h2d.html) [vendor claim]
- Bambu recommends running motion-accuracy calibration every two weeks; transport degrades effectiveness. — [Bambu wiki: H2 motion accuracy](https://wiki.bambulab.com/en/h2/manual/motion-accuracy) (via search extract)
- User results: avg correction 156 µm (max 301 µm), another 119 µm avg / 247 µm max; one user saw no visible change on a Benchy, and shrinkage compensation got better in Y but slightly worse in X. — [Bambu forum: Did the high precision calibrations make a difference?](https://forum.bambulab.com/t/did-the-high-precision-calibrations-make-a-difference/161703/1); [page 2](https://forum.bambulab.com/t/did-the-high-precision-calibrations-make-a-difference/161703?page=2) [anecdotal]
- Users note encoder calibration runs at ambient, while prints run hot — thermal state may matter. — [Bambu forum: Understanding the visual encoder calibration results](https://forum.bambulab.com/t/understanding-the-visual-encoder-calibration-results/167511) [anecdotal]

### Inferences
- Bambu's Vision Encoder calibrates **machine kinematics** (where the nozzle goes), not **part outcome** (what size the printed part ends up after shrinkage, elephant foot, over-extrusion, hole shrink). The forum's mixed X/Y shrinkage results suggest a residual part-level error that only measuring printed parts can close — TrueToSize's measured-part loop is complementary.
- All automatic PA methods (Lidar, force) are proxies of extrusion dynamics; Bambu admits ~10 % jitter. A flatbed scan of printed PA/flow patterns at 1200 dpi (~21 µm/pixel) could act as an independent reference to validate these sensors.

### Gaps
- No controlled independent (press/lab) accuracy study of Bambu Lidar or eddy Flow Dynamics vs. manual tower found.
- Couldn't verify details of H2S/P2S/H2C calibration features (sensor lists, auto flow rate) — Bambu wiki blocked fetch.
- No source found for "automatic vibration compensation" mechanism details (Bambu accelerometer-based resonance compensation) in this pass.

---

## Q2. Prusa (MK4/MK4S, Core One, XL): load cell, input shaper, tool offsets, PA

### Takeaway
Prusa's Nextruder uses a **load cell** for nozzle-contact Z probing (MK4/S, Core One/L, XL); input shaper is **factory pre-tuned** with an optional accelerometer calibration; XL measures **tool offsets by touching a calibration pin** with each nozzle (load-cell contact), verified by a manual G-code test. Prusa firmware does not (as of found sources) ship automatic PA or flow calibration, but CNC Kitchen's open-source **PrusaPATuner** derives PA from the Nextruder load cell on stock firmware.

### Cited Findings
- Core One/+, Core One L, MK4/S use a load cell that detects nozzle contact with the sheet; dedicated error codes per model (#31523 Core One, #35223 Core One L, #26523 MK4S, #13523 MK4). — [Prusa help: Loadcell not calibrated](https://help.prusa3d.com/article/loadcell-not-calibrated-31523-core-one-35223-core-one-l-26523-mk4s-13523-mk4-27523-mk3-9s-21523-mk3-9_405717?product=mk4); [Prusa help: Loadcell](https://help.prusa3d.com/article/loadcell-mk4-s-mk3-9-xl_401253)
- Input shaper calibration uses an accelerometer (Settings → Hardware → Input Shaper → Calibration); Prusa says IS is pre-calibrated from the factory so calibration is usually unnecessary on stock printers. — [Prusa help: Accelerometer](https://help.prusa3d.com/article/accelerometer-core-one-mk4-s-mk3-9-s_729349)
- XL tool-offset: automatic XY probing against a calibration pin; aborts with #17105 "XY probing failed due to the low measurement stability" if readings aren't repeatable; fixes: secure clean pin, tight dock, seated nozzle, filament unloaded; nearby printer vibrations can cause failure. — [Prusa help: XY probe unstable #17105](https://help.prusa3d.com/article/xy-probe-unstable-17105-xl_470926?product=xl)
- Offsets out of range → #17104 (loose hotend set screw, dock calibration). — [Prusa help: Tool offset out of bounds #17104](https://help.prusa3d.com/article/tool-offset-out-of-bounds-17104-xl_506330?product=xl)
- XL manual multi-tool calibration G-code verifies/fine-tunes automatic result, range ±1 mm; recommended after nozzle crash or custom nozzle. — [Prusa help: Multi-tool manual calibration (XL)](https://help.prusa3d.com/article/multi-tool-manual-calibration-xl_470560?product=xl)
- User observation: different parts of the nozzle touch the pin; nozzle wear may drift the pin calibration. — [Prusa forum: XL Z-calibration question](https://forum.prusa3d.com/forum/original-prusa-xl-tool-changer-hardware-firmware-and-software-help/z-calibration-question) [anecdotal]
- CNC Kitchen (Stefan Hermann) correlated Nextruder load-cell readings with extrusion-rate changes and K-values; released **PrusaPATuner** (github.com/CNCKitchen/PrusaPATuner) working with stock firmware; work in progress, no quantified accuracy. — [Hackaday 2026-07-19: Automated PA using a bed-leveling sensor](https://hackaday.com/2026/07/19/automated-pressure-advance-using-a-bed-leveling-sensor/); [Hackster: Nextruder's built-in sensor can handle PA calibration](https://www.hackster.io/news/the-prusa-nextruder-s-built-in-sensor-can-handle-pressure-advance-calibration-7d90796e2bc2)

### Inferences
- Prusa's automation is about machine setup (Z, offsets, resonance), not part dimensions; Prusa offers no automated flow/XY-size calibration.

### Gaps
- No published Prusa figure for XL pin-probe repeatability (µm).
- Not confirmed whether 2026 Prusa firmware added native auto-PA from the load cell.

---

## Q3. Klipper ecosystem: resonance, probes, twist, offsets, belts

### Takeaway
Klipper offers mature **machine-level** automated calibrations: accelerometer input shaping (SHAPER_CALIBRATE; Shake&Tune adds belt-comparison and axis graphs), eddy-current probes (Beacon, Cartographer, BTT Eddy; mainline `Eddy_Probe` with thermal drift compensation and a "tap" mode), axis twist compensation, and camera toolhead alignment for toolchangers (kTAMV, Axiscope, CXC hardware). None measure printed-part dimensions. Accuracy numbers are mostly vendor claims.

### Cited Findings
- Klipper eddy probes are temperature-sensitive; a coil temperature sensor enables software drift compensation; calibrate and probe at consistent temperature; **"tap" mode does not have the thermal drift issues**, scan mode does. — [Klipper docs: Eddy Probe](https://www.klipper3d.org/Eddy_Probe.html)
- Example drift table discussion. — [Klipper Discourse: Eddy probe and temperature drift calibration](https://klipper.discourse.group/t/eddy-probe-and-temperature-drift-calibration/24025)
- Community report: PROBE_ACCURACY range typically ≤0.05 mm over 50 samples for eddy probes (generic, not brand-specific). — [Klipper Discourse: Eddy probe variance issues](https://klipper.discourse.group/t/eddy-probe-variance-issues/25025) [anecdotal]
- Beacon claims 0.5 µm resolution, 1 kHz sampling; "low thermal drift – minimized by design, active compensation". — [All3DP: Beacon Contact announced](https://all3dp.com/4/beacon-announces-beacon-contact-3d-printer-probing-system/); [Hackaday 2023: fast scanning bed leveling](https://hackaday.com/2023/04/06/fast-scanning-bed-leveling); [Beacon listing (shop.app)](https://shop.app/products/8644697358424/beacon-probe-eddy-current-surface-scanner-for-3d-printers) [vendor claim]
- Beacon Contact docs describe contact mode via settings (e.g. contact_sensitivity), no repeatability figure published. — [Beacon docs: Contact](https://docs.beacon3d.com/contact/); [RatOS: Beacon Contact](https://os.ratrig.com/docs/configuration/beacon_contact)
- Cartographer V4 vs Beacon H comparison (retailer blog). — [DREMC: Cartographer V4 vs Beacon H](https://store.dremc.com.au/blogs/news/cartographer-v4-vs-beacon-h-3d-printer-eddy-probes) [retailer, not independent]
- BTT Eddy community fixes. — [Klipper Discourse: Make BTT Eddy great again](https://klipper.discourse.group/t/make-btt-eddy-great-again/25139); [krautech btt-eddy-guide](https://github.com/krautech/btt-eddy-guide)
- Axis twist compensation: corrects probe readings skewed by X-rail twist; `AXIS_TWIST_COMPENSATION_CALIBRATE` (AXIS=Y for Y); bed/nozzle temperature and nozzle size don't seem to affect it. — [Klipper docs: Axis Twist Compensation](https://www.klipper3d.org/Axis_Twist_Compensation.html)
- Shake&Tune (Klippain module): macros measuring belts and X/Y axis behaviour, main purpose input-shaper calibration (incl. belt-path comparison graphs). — [GitHub: Frix-x/klippain-shaketune](https://github.com/frix-x/klippain-shaketune)
- Auto Z offset for Klicky/endstop setups: klipper_z_calibration. — [GitHub: julianschill/klipper_z_calibration](https://github.com/julianschill/klipper_z_calibration)
- Toolchanger XY alignment: **kTAMV** uses an upward-facing camera to find nozzles and compute XY offsets inside Klipper; users report occasional failed detection (dirty or dark nozzles), lighting/focus sensitive. — [GitHub: TypQxQ/kTAMV](https://github.com/TypQxQ/kTAMV); [StealthChanger wiki: Calibration](https://github.com/DraftShift/StealthChanger/wiki/Calibration)
- **Axiscope**: camera-assisted manual XY alignment UI for the Klipper Tool Changer plugin. — [Axiscope (mirror)](https://gh.r-mj.com/nic335/Axiscope)
- StealthChanger docs list CXC (Ember Prototypes), DIY OV9726 module or USB microscope as cameras; claim camera approaches beat manual, no error figures. Nudge (contact pin probe) is linked but not described in found sources. — [StealthChanger wiki: Calibration](https://github.com/DraftShift/StealthChanger/wiki/Calibration)
- Original TAMV (Duet/Jubilee) machine-vision nozzle alignment. — [3DPrint.com: Machine vision for nozzle alignment](https://3dprint.com/269087/using-machine-vision-to-automate-nozzle-alignment-of-multitool-3d-printers/); [Jubilee wiki: TAMV](https://jubilee3d.com/index.php?title=TAMV)

### Inferences
- Toolchanger camera alignment (kTAMV/CXC) is the closest Klipper analog to "vision-measured correction", but it measures nozzle positions, not prints.

### Gaps
- No independent measured accuracy found for kTAMV, CXC, Nudge, Axiscope, Beacon Contact, or Cartographer touch.
- Did not fetch Klipper Measuring_Resonances docs; SHAPER_CALIBRATE details (ADXL345/LIS2DW, resonance tester) not cited from primary source here.
- No Klipper belt-tension automation tool beyond Shake&Tune's belt graphs found.

---

## Q4. Creality, Snapmaker, others (Anycubic, Elegoo)

### Takeaway
Creality K2 Plus/Pro use a **nozzle-adjacent camera + laser** to scan a printed flow/PA pattern (Lidar-like), a strain gauge for leveling, optical sensors for Z tilt, and auto belt tension. Snapmaker U1 (Klipper, 4-toolhead changer) auto-calibrates XYZ toolhead offsets to a claimed 0.04 mm, and its extruder has a load cell used for PA sensing. Anycubic/Elegoo not covered in this pass.

### Cited Findings
- K2 Plus has two cameras: one near the nozzle used for flow rate and PA calibration, one on the front frame for monitoring/failure detection. — [Creality forum: K2 Plus CFS FAQ](https://forum.creality.com/t/creality-k2-plus-cfs-frequently-asked-questions-you-should-know/21698)
- Flow calibration: prints a pattern, scans it with the laser, picks the best pattern to set parameters (Creality Print 4.3+ / OrcaSlicer); on failure check camera lens, falls back to defaults. — [Creality wiki AC0516](https://wiki.creality.com/en/printers-general-documents/AC0516); [Creality wiki AC0124](https://wiki.creality.com/en/printers-general-documents/AC0124)
- K2 Plus: strain gauge in printhead for auto leveling; two optical distance sensors on Z for tilt; belt auto tension calibration. — [Creality wiki: belt auto tension calibration](https://wiki.creality.com/en/k2-flagship-series/k2-plus/belt-auto-tension-calibration); [Creality K2 series page](https://www.creality.com/products/k2-series)
- Conflict: Creality's K2 Plus CFS spec page lists "AI Camera for Calibration: None", contradicting forum/wiki. — [Creality support: K2 Plus CFS Combo](https://www.creality.com/support/creality-k2-plus-cfs-combo?utm=official-website); contradicted by [Creality forum FAQ](https://forum.creality.com/t/creality-k2-plus-cfs-frequently-asked-questions-you-should-know/21698)
- K2 Pro announced with dual AI cameras. — [Tom's Hardware: Creality K2 Pro](https://www.tomshardware.com/3d-printing/creality-announces-the-usd1-200-k2-pro-3d-printer-complete-with-dual-ai-cameras-smart-bed-leveling-and-support-for-up-to-16-filaments-via-a-cfs)
- K1 Max AI features (Lidar/camera) doc. — [Creality wiki: K1 Max AI feature description](https://wiki.creality.com/en/k1-flagship-series/k1-max/quick-start-guide/ai-feature-description)
- Snapmaker U1: automatic XYZ offset alignment between toolheads "within 0.04 mm"; routine ~20 min unattended at first power-up; residue on nozzle changes "effective trigger height" (suggests contact probing). Spec sheet lists "Automatic Toolhead Offset Calibration" and "Coordinate Measuring Calibration". — [Snapmaker U1 page](https://www.snapmaker.com/en-US/snapmaker-u1); [Snapmaker wiki: multi-color misalignment](https://wiki.snapmaker.com/en/snapmaker_u1/troubleshooting/multi-color_misalignment); [3D Printing Industry: U1](https://3dprintingindustry.com/news/snapmaker-u1-brings-purge-free-four-toolhead-printing-to-the-desktop-for-under-900-257284/); [U1 specs](https://www.snapmaker.com/snapmaker-u1/specs) [vendor claim]
- Snapmaker U1 runs open-source Klipper; its extruder contains a load cell, which inspired load-cell PA work. — [Hackaday 2026-07-19](https://hackaday.com/2026/07/19/automated-pressure-advance-using-a-bed-leveling-sensor/)
- U1 chamber camera (2 MP) is for remote view and AI failure detection, not calibration. — [Snapmaker U1 page](https://www.snapmaker.com/en-GB/snapmaker-u1)

### Gaps
- Anycubic (Kobra S1/3 "auto flow"), Elegoo (Centauri Carbon) features not researched in this pass.
- Snapmaker J1 XY-offset camera calibration not verified.
- No independent accuracy data for Creality camera/laser flow calibration.

---

## Q5. Open-source and research camera/sensor tools for PA/flow and failure detection

### Takeaway
The open-source landscape has several **auto-PA** projects using either a cheap camera (PressureAdvanceCamera, Rubedo laser triangulation) or a hotend force/strain sensor (bd_pressure, PrusaPATuner). Academia has **closed-loop vision control** (CAXTON, Nature Comms 2022) and **one-shot camera extrusion optimization** (ETH Zurich 2025, phone camera + checkerboard, ~0.03–0.07 mm width RMSE). Failure-detection AI (Obico) is detection, not calibration. None found closes the loop on **final part XY dimensions/holes/relief via flatbed scanning**.

### Cited Findings
- **PressureAdvanceCamera** (undingen / Marius Wachtler), GPL-3.0, Klipper: €5–6 USB endoscope on the print head, prints test pattern, measures line thickness after background removal, picks optimal PA. — [GitHub mirror: undingen/PressureAdvanceCamera](https://gh.r-mj.com/undingen/PressureAdvanceCamera); [Hackaday 2025-03-21](https://hackaday.com/2025/03/21/cheap-endoscopic-camera-helps-automate-pressure-advance-calibration)
- **Rubedo** (Mike Abbott): laser line + toolhead camera triangulation, OpenCV finds bulges/thinning in test lines for PA. — [Hackaday 2023-05-06](https://hackaday.com/2023/05/06/laser-triangulation-makes-3d-printer-pressure-advance-tuning-easier)
- **bd_pressure** (Mark Niu): strain gauge on top of heatbreak ≈ hotend pressure; purge-style extrusion; PA in <90 s vs >7 min for test print; less filament; Klipper; no accuracy figures. — [Hackaday 2026-03-24](https://hackaday.com/2026/03/24/direct-pressure-advance-measurement-for-fast-calibration); [GitHub: markniu/bd_pressure](https://github.com/markniu/bd_pressure); [Hackster: Mark Yu's E3D/Voron add-on](https://www.hackster.io/news/mark-yu-s-e3d-voron-3d-printer-add-on-automates-the-tricky-process-of-pressure-advance-calibration-76588c83fb45)
- **PrusaPATuner** (CNC Kitchen): load-cell PA on Prusa, stock firmware. — [Hackaday 2026-07-19](https://hackaday.com/2026/07/19/automated-pressure-advance-using-a-bed-leveling-sensor/)
- Duet community: hotend-pressure-based auto PA discussions. — [Duet forum: Auto PA tuning by hotend pressure](https://forum.duet3d.com/post/338675)
- **CAXTON** (Brion & Pattinson, Cambridge, Nature Communications 13:4654, 2022): webcams at the nozzle + multi-head CNN, auto-labelled by deviation from optimal parameters; real-time detection and correction of flow rate, lateral speed, Z offset, hotend temperature; fleet learning across printers. — [PMC: Generalisable 3D printing error detection and correction via multi-head neural networks](https://pmc.ncbi.nlm.nih.gov/articles/PMC9378646); [Cambridge repository](https://www.repository.cam.ac.uk/handle/1810/339806); commercialised as [Matta](https://matta.ai/research/generalisable-3d-printing-error-detection-and-correction)
- **One-Shot Camera-Based Extrusion Optimization** (Lin, Guidetti, Nagel, Balta, Lygeros; ETH Zurich / Inspire AG; arXiv 2512.24905, Dec 2025): phone (108 MP) photographs printed lines on a bed with printed checkerboard (homography, px→mm); identifies width coefficient and expansion/shrink time constants and corner over-extrusion; constrained least squares writes per-segment E into G-code; width-measurement RMSE vs microscope 0.044 mm (sharp) / 0.069 mm (blurred); step-tracking RMSE 0.166→0.050 mm; corner max deviation −46 %; Ra −37–51 %; ~4× faster printing at comparable quality; Ender-3 V2; no code release mentioned. — [arXiv 2512.24905](https://arxiv.org/html/2512.24905v1)
- The same paper's related work lists model-based feedforward (Wu, Okwudire 2021/2023), ILC (Hoelzle 2008; Balta, Tilbury & Barton 2024), vision feedback (Cheng & Jafari 2008; Rojas 2024; Farjam 2024), force control (Guidetti 2024). — [arXiv 2512.24905](https://arxiv.org/html/2512.24905v1)
- **Obico** (formerly The Spaghetti Detective, 2020): fully open source (plugin, backend, model), self-hostable; vendor claims 80M+ print hours watched, 800k+ failures caught; no independent false-positive rate; lighting dominates false positives. — [Obico: how AI failure detection works](https://www.obico.io/blog/how-obico-ai-failure-detection-works/); [NVIDIA Jetson project page](https://developer.nvidia.com/embedded/community/jetson-projects/spaghetti_detective) [vendor claim]

### Inferences
- Camera-on-printer approaches are limited by resolution/perspective/lighting (ETH needed a 108 MP phone + checkerboard to reach ~0.04 mm). A 1200 dpi flatbed (~21 µm/px, orthographic, fixed lighting) is a strong, cheap metrology alternative for 2D outlines — a defensible differentiator for TrueToSize.

### Gaps
- No found open-source project that scans finished test parts (flatbed or otherwise) to compute XY scale / shrinkage / hole compensation / flow automatically. Searched implicitly via camera-calibration queries; a targeted search ("flatbed scanner 3D print dimensional accuracy calibration") was not run in this pass — recommended for the report writer to flag as unverified.
- OctoPrint plugins for camera PA/flow not specifically found.

---

## Q6. Filament diameter sensors and closed-loop extrusion

### Takeaway
Klipper supports inline filament width sensors (Hall-effect, TSL1401CL optical) that adjust the extrusion multiplier in real time from measured diameter — a true but narrow closed loop (input diameter only, not output geometry). Community uses them often only as runout switches because accuracy is insufficient.

### Cited Findings
- Hall filament width sensor: two linear Hall sensors on opposite sides; host module adjusts extrusion multiplier; ENABLE/DISABLE_FILAMENT_WIDTH_COMPENSATION (disable resets to 100 %). — [Klipper docs: Hall Filament Width Sensor (mirror)](https://www.git.208concepts.com/3D-printing/klipper/raw/commit/8a2bfb5c9bd24de1895a794c30e6437ced18a55e/docs/Hall_Filament_Width_Sensor.md)
- TSL1401CL optical width sensor; max_difference 0.2 mm beyond which multiplier resets to 100 %. — [Klipper docs: TSL1401CL Filament Width Sensor (mirror)](https://gitea.escpe.net/escapegamesystem/klipper/src/commit/917fd51057da6f3afd2260990012b6566156c61e/docs/TSL1401CL_Filament_Width_Sensor.md)
- Klipper issue discussing width-sensor flow compensation. — [Klipper issue #2610](https://github.com/Klipper3d/klipper/issues/2610)
- Some users run it only as runout sensor where width accuracy is insufficient for flow compensation. — [Klipper docs Hall sensor (mirror)](https://www.git.208concepts.com/3D-printing/klipper/raw/commit/8a2bfb5c9bd24de1895a794c30e6437ced18a55e/docs/Hall_Filament_Width_Sensor.md)

### Gaps
- No quantitative data on how much width compensation improves part dimensions.
- Bambu/Prusa/Creality filament-diameter sensing not found.

---

## Summary table (for the report writer)

| System | Calibrates | Sensor / principle | Prints/moves | Accuracy evidence | Open? |
|---|---|---|---|---|---|
| Bambu X1 Lidar | PA (K), flow rate | Micro Lidar scans printed lines | test lines on plate | Bambu: ~10 % jitter; forum mixed | No |
| Bambu A1/H2/P2S | PA (K) | eddy current senses extrusion force at purge (H2D + servo force) | purge at wiper | A1 user: up to ~2× vs manual | No |
| Bambu H2D Vision Encoder | XY motion accuracy | camera reads 10⁴-marker plate, 5 µm res | toolhead over plate | claim <50 µm; users 119–156 µm avg corrections | No, accessory |
| Bambu H2D dual nozzle | XY nozzle offset | eddy current, contactless | nozzle over sensor | vendor only | No |
| Prusa MK4/Core One | Z (load cell), IS | load cell, accelerometer | probing, shaking | factory IS; no µm figures | firmware open |
| Prusa XL | tool XY/Z offsets | nozzle-on-pin contact via load cell | probing | aborts if unstable; ±1 mm manual check | firmware open |
| PrusaPATuner | PA | Nextruder load cell | extrusion | none quantified | Yes |
| Creality K2 Plus/Pro | flow, PA | nozzle camera + laser scan of pattern | pattern | none | No |
| Snapmaker U1 | XYZ tool offsets, PA | probing (likely load cell) | probing | claim 0.04 mm | Klipper-based |
| Klipper Eddy/Beacon/Cartographer | bed mesh, Z, tap | eddy current, contact | scanning | 0.5 µm "resolution" claim | partly |
| Klipper SHAPER / Shake&Tune | input shaping, belts | accelerometer | resonance sweeps | — | Yes |
| Klipper axis twist | probe X-twist | probe vs nozzle | probing | — | Yes |
| kTAMV / Axiscope / CXC | toolchanger XY offset | upward camera | nozzle over camera | none; detection failures reported | Yes / HW |
| PressureAdvanceCamera | PA | €5 endoscope, line width | test pattern | none | GPL-3.0 |
| Rubedo | PA | laser line triangulation | test lines | none | ? |
| bd_pressure | PA | heatbreak strain gauge | purge | <90 s vs >7 min | Yes |
| CAXTON (research) | real-time flow/speed/Z/temp | webcam + CNN | in-print | published paper | research |
| ETH one-shot (research) | extrusion width dynamics, corners | phone camera + checkerboard | 2 test prints | 0.03–0.07 mm width RMSE | no code mentioned |
| Obico | failure detection | webcam AI | — | vendor only | Yes |
| Klipper width sensors | extrusion multiplier | Hall / optical diameter | inline | none | Yes |
