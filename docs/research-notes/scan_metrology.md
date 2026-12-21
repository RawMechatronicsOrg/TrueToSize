# Measuring printed parts with scanners and vision: prior art for TrueToSize

Scope: what is known about (1) flatbed scanners as 2D metrology instruments, (2) photometric stereo (PS) on flatbed scanners, (3) optical surface measurement of FDM parts, (4) vision-based monitoring and closed-loop correction, (5) estimating printer parameters from the measured part (the inverse problem), and (6) texture metrics for scoring tiles automatically.
Researcher notes, 2026-12-21. Some full texts were behind paywalls or bot checks (ResearchGate, Springer, one PMC page). Where a figure comes only from a search-engine summary and not from the paper itself, the note says so.

## 1. Flatbed scanners as metrology instruments (XY accuracy, distortion, depth of field)

### Takeaway
A consumer CIS flatbed repeats to about 1–2 µm. Without correction its absolute geometry is off by tens to hundreds of µm: there are steps at the joints between CIS sensor chips, and the carriage axis drifts. A dense local (non-parametric) distortion map fitted to a precision dot grid fixes most of this. A single global affine or scale model does not. The best peer-reviewed result on FFF layers comes from a CIS scanner (Epson V39) with local correction, checked against a CMM. CIS depth of field is a fraction of a millimetre, so only features lying on the glass are sharp.

### Cited Findings
- **Blanco, Fernández, Noriega, Álvarez, Valiño (Univ. Oviedo), "Layer Contour Verification in Additive Manufacturing by Means of Commercial Flatbed Scanners", *Sensors* 2020, 20(1):1.** This is the most directly relevant paper. The scanner was an Epson Perfection V39 (CIS, up to 4800 dpi). The target was an Edmund Optics 62-952 dot grid: 201×201 dots, 0.25 mm pitch ±0.001 mm, 50×50 mm. — [MDPI Sensors](https://www.mdpi.com/1424-8220/20/1/1)
  - Uncorrected errors: a step of about −50 µm at the CIS sensor gaps, about −84 µm of drift accumulated along a row, and +179 µm of drift at the end of the first column along the scan axis. — [MDPI Sensors](https://www.mdpi.com/1424-8220/20/1/1)
  - Repeatability over 10 scans: mean SD 1.7 µm along the sensor axis and 1.2 µm along the scan axis. — [MDPI Sensors](https://www.mdpi.com/1424-8220/20/1/1)
  - Global Distortion Adjustment (GDA, after De Vicente/Majarena: non-orthogonal axes, unequal scales) left a peak at the gaps and a "fan" distortion across columns. Local Distortion Adjustment (LDA: separate X and Y maps by Delaunay triangulation and linear interpolation, 2,601 nodes) cut the mean row deviation to about −0.06 µm but left a +44 µm peak near one gap. The authors conclude that "GDA should not be used for CIS-type flatbed scanner adjustment". — [MDPI Sensors](https://www.mdpi.com/1424-8220/20/1/1)
  - Resolution matters. Between 4800 and 600 dpi the geometry changed by up to 5 µm along the sensor axis and up to 16 µm at the far end of the scan axis, so the map must be refitted for each dpi. — [MDPI Sensors](https://www.mdpi.com/1424-8220/20/1/1)
  - FFF validation: PLA inverted frusta of Ø20/30/40 mm (BCN3D Sigma, 0.1 mm layers) were placed top-down on the glass at 2400 dpi. Contours were found with Canny edge detection and compared with a CMM (DEA Global Image, 360 points). LDA came closest to the CMM; GDA's mean radial deviation was about 46 %, 189 % and 300 % worse than LDA's on the three parts. Stated limits: offline only, the precise target covers a small area (the whole bed is not mapped), and a "ghostly" lower-layer feature disturbed the contour on one part. — [MDPI Sensors](https://www.mdpi.com/1424-8220/20/1/1)
- **De Vicente et al., "A model to transform a commercial flatbed scanner into a two-coordinates measuring machine", *Measurement* 73 (2015) 304–312.** Two steps: a self-calibration that removes the scanner's geometric errors, then a final calibration (a steel-ball artifact is mentioned), with a GUM uncertainty analysis. The full text was not available, so its uncertainty figures are not confirmed here. — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0263224115002948); summary from [ResearchGate](https://www.researchgate.net/publication/278674638_A_model_to_transform_a_commercial_flatbed_scanner_into_a_two-coordinates_measuring_machine)
- **Divis, Mair, Corney (Univ. Strathclyde), "Desktop Scanner Metrology" (MVMP 2015 / Strathprints).** An unmodified Epson Perfection 350 measured to ±0.19 mm (1 SD). It was ±0.45 mm when the object's distance from the glass and its size interacted. The dominant errors were the shadow the lamp casts behind the part, reflections, and edges blurred out of the focus field. After modification (a diffuser on the platen, and a parallel-beam CCFL lamp moved above the part), the error fell to ±0.1 mm, and to ±0.05 mm on 5 and 10 mm slip gauges. Longitudinal distortion is put down to uneven speed or misalignment of the carriage, lateral distortion to imperfections of the lenses. — [Strathprints PDF](https://strathprints.strath.ac.uk/51140/1/Divis_etal_MVMP2015_Desktop_scanner_metrology.pdf)
- **Kangasrääsiö & Hemming, "Calibration of a flatbed scanner for traceable paper area measurement", *Meas. Sci. Technol.* 20 (2009) 107003.** Relative uncertainty of area below 0.1 % (95 %). — [ResearchGate](https://www.researchgate.net/publication/245336325_Calibration_of_a_Flatbed_Scanner_for_Traceable_Paper_Area_Measurement); [OSTI](https://www.osti.gov/etdeweb/biblio/22180909)
- **Jones, Callahan, Bruce (2012), J. Technol. Manag. Appl. Eng. 28.** Flatbed scanners "can measure objects with sufficient accuracy and precision if the sources of measurement variation are quantified and minimized". The variation sources studied were position on the platen and scan resolution. — [Semantic Scholar](https://www.semanticscholar.org/paper/Dimensional-Measurement-Variation-of-Scanned-Using-Jones-Callahan/39b57961939feefc0ad4fc8b1dbdb4d1b2cf0200)
- **Ogrizović et al., IMEKO World Congress 2015.** Calibrating line scales on a standard flatbed scanner. Accuracy depends on the scanner's characteristics and on where the sensor is positioned. — [IMEKO PDF](https://www.imeko.org/publications/wc-2015/IMEKO-WC-2015-TC14-307.pdf)
- **Hobby project (not peer-reviewed), midorino555/flatbed-scanner-calibration.** On a consumer scanner a dot grid on A3 showed 1.2 mm worst-case and 0.37 mm mean error. After the distortion model the residual was about 0.038 mm mean, but that figure is measured on the same grid used for fitting, as the author warns. — [GitHub](https://github.com/midorino555/flatbed-scanner-calibration)
- Blanco et al. also list earlier flatbed metrology work: Seywald 1996 (geometric accuracy), Kee & Ratman 2009 (fine wire diameter), Poliakow 2007 (scale rulers), Wyatt & Nave 2017 (periodic errors in plate digitisation, *Appl. Opt.* 56:3744), Kim et al. 2015 (MFP carriage motion, SPIE 9396), and Majarena et al. 2017 (error compensation for 3D printers, *Procedia Manuf.* 13:864). — [MDPI Sensors](https://www.mdpi.com/1424-8220/20/1/1)
- **Optics: CIS vs CCD.**
  - CIS modules have "greatly limited" depth of field compared with CCD flatbeds. — [Wikipedia: Contact image sensor](https://en.wikipedia.org/wiki/Contact_image_sensor)
  - In practice, a CIS flatbed has essentially no depth of field above the glass. — [ScanTips](https://scantips.com/chap3c.html)
  - A 2000 patent (Mitsubishi era) gives about 0.3 mm depth of field for an early CIS module. — [US6111244](https://patents.google.com/patent/US6111244)
  - Industrial CIS lines advertise depth of field more than 3.6× that of earlier products. — [Mitsubishi Electric CIS](https://www.mitsubishielectric.com/bu/contact_image/general/lineup/cxf-series.html)
  - Pintus et al. measured the usable depth of unmodified HP CCD scanners at about 1 cm. — [Pintus 2009, VISAPP](https://www.scitepress.org/Papers/2009/17895/17895.pdf)
  - CCD flatbeds project orthographically along the carriage (y) but in perspective across it (x). Schubert (2000) used this to get stereoscopic pairs. — cited in [Pintus 2009](https://www.scitepress.org/Papers/2009/17895/17895.pdf)
- **Reference instruments for comparison.**
  - Structured-light scanning of a PLA part against a CMM reported an average form error of 0.010 mm. Taken from a search summary of Jadayel et al. 2024; not checked against the full text. — [Polytechnique Montréal PDF](https://publications.polymtl.ca/54043/1/2024_Jadayel_Structuredlight_scanning_performance_offline_inprocess.pdf)
  - An MDPI 2024 paper estimates measurement uncertainty for calipers, a 3D scanner and a CMM on FFF parts. — [MDPI Appl. Sci. 14(8):3506](https://www.mdpi.com/2076-3417/14/8/3506)

### Inferences
- At 1200 dpi (21.2 µm pixel), the repeatability (about 1–2 µm) is far better than the uncorrected absolute accuracy. TrueToSize's XY error budget is therefore set by the distortion map, not by noise.
- The affine fit of holes to CAD that TrueToSize uses corresponds to the global (GDA/TSA) class of model. On CIS scanners, Blanco et al. found that class leaves the steps between chips (about 50 µm) and the fan distortion uncorrected.
- Recommendation: fit a dense local X/Y correction map per dpi from a precise dot-grid or checkerboard target, before the CAD affine fit. If one is not available, place the tile in the same spot every time and use a printed or etched reference.
- A CIS scanner is close to telecentric in practice: it images 1:1 through a rod-lens array. That suits XY metrology of features lying on the glass. It is bad for anything raised: a tile's top surface or edges more than about 0.3 mm above the glass will blur. This is consistent with the DOF sources above, but no source states it for the user's own scanner.
- The FFF tile should be scanned face-down on the glass, as Blanco et al. did, so the feature being measured lies in the focal plane.

### Gaps
- The full uncertainty figures of De Vicente 2015 were not retrieved.
- No source gives a measured depth of field for a modern consumer 1200 dpi CIS scanner (Canon LiDE or Epson V39 class). It should be measured with a stepped target.
- No paper was found that quantifies scanner thermal drift or warm-up effects on geometry.

## 2. Photometric stereo on flatbed scanners

### Takeaway
"Rotate the object 90° between scans to get four light directions" is established prior art from 2008–2014. It comes from Brown et al. 2008 (fresco fragments), Pintus/Malzbender et al. at HP (VISAPP 2009; Springer 2010, "4- and 2-source PS"), and Pan & Skala (2013), followed by Skala/Pan/Nedved 2014 (flatbed scan → 3D-printed replica). It is now an open-source tool (LUMEN-PS, 2026, hobby or individual project). Everyone reports the same weak points:
- the scans must be registered to sub-pixel accuracy;
- the warp of the scanner geometry must be corrected;
- the lamp's direction must be calibrated;
- the model assumes a Lambertian surface;
- integrated height drifts at low frequencies;
- usable depth is very small.
None of these works reports absolute height accuracy in µm.

### Cited Findings
- **Pintus, Malzbender, Wang, Bergman, Nachlieli, Ruckenstein (HP Labs / CRS4), "Photo Repair and 3D Structure from Flatbed Scanners", VISAPP 2009.**
  - Flatbed scanners often have two lamps, one on either side of the scan line. Driving them separately gives two light directions per scan, and turning the object about 90° gives four. They used a modified HP Scanjet 4890 and later the HP ScanJet G4050, which controls each lamp in software. — [VISAPP 2009 PDF](https://www.scitepress.org/Papers/2009/17895/17895.pdf)
  - Their SIRPH algorithm (Simultaneous Registration and PHotometric stereo) solves for the unknown rotation and translation (x, y, θ) at the same time as the normals. It minimises the error in predicting the fourth image from the other three under a Lambertian model. — [VISAPP 2009 PDF](https://www.scitepress.org/Papers/2009/17895/17895.pdf)
  - Their stated limits: usable depth about 1 cm with unmodified scanners; a geometric warp must be applied to rectify the raw scanner data to sub-pixel accuracy before registration; normals integrated into geometry suffer "low-frequency warping" and mishandle discontinuities. — [VISAPP 2009 PDF](https://www.scitepress.org/Papers/2009/17895/17895.pdf)
  - The extended Springer 2010 version adds 4-source and 2-source PS. — [CRS4 publications](https://publications.crs4.it/pubdocs/2010/PMWBNR10)
- **Brown, Toler-Franklin, Nehab, Burns, Dobkin, Vlachopoulos, Doumas et al., 2008.** Acquisition of wall-painting (fresco) fragments: a 3D scanner plus normals from a flatbed scanner built from rotated scans. The normals were more faithful than those from the 3D scanner. — cited in [Pintus 2009](https://www.scitepress.org/Papers/2009/17895/17895.pdf) and in [Pan & Skala 2013 via repository](https://otik.uk.zcu.cz/bitstream/11025/11320/1/Skala_2013_NormalMapAcquisition.pdf)
- **Pan & Skala, "Normal Map Acquisition of Nearly Flat Objects Using a Flatbed Scanner", ICVRV 2013 (DOI 10.1109/ICVRV.2013.19).** An unmodified scanner, with a clamp holding a planar checkerboard. Four scans with the object turned by hand by about 90°, registered on sub-pixel checkerboard corners. Normals by linear least squares. Targets were nearly flat objects such as seals and coins. — [UWB repository](https://otik.uk.zcu.cz/bitstream/11025/11320/1/Skala_2013_NormalMapAcquisition.pdf) (PDF host unreachable during this research; details are from the search-indexed abstract)
- **Skala, Pan, Nedved, "Making 3D Replicas Using a Flatbed Scanner and a 3D Printer", ICCSA 2014, LNCS.** From the flatbed normal map to height, then printed as a replica. The paywalled text was not read. — [Springer](https://link.springer.com/chapter/10.1007/978-3-319-09153-2_6)
- **HP patents.** US8054500 / US20080084589, "Acquiring three-dimensional structure using two-dimensional scanner": images under different lighting are registered so that each pixel refers to the same physical point before the solve. — [Google Patents](https://patents.google.com/patent/US8054500)
- **LUMEN-PS (GitHub user Samukashvili; MIT licence; sample sessions dated 2026; not peer-reviewed).**
  - Capture: scans at 0/90/180/270°. sRGB gamma is undone and an optional blank-card flat field divided out.
  - Registration: ArUco markers, or ECC plus ORB/RANSAC, then non-rigid DIS optical flow computed on a proxy image that does not depend on lighting.
  - Solve: robust per-pixel I = ρ(N·L) that drops the brightest observation (against glints). Lamp elevation comes from calibration cards of corrugated cardboard, or is self-calibrated from re-render residuals. Height by Frankot–Chellappa FFT, with no calibrated physical scale.
  - Reported evidence: re-render residuals only, about 0.007–0.013 in normalised linear intensity. Hand-placed rotations measured 0.5–2° off nominal.
  - Stated limits: mostly diffuse subjects with shallow relief; glossy, transparent or deep objects break it; height is sensitive to low-frequency drift; the lamp side has a 180° ambiguity; tested on only one scanner (HP LaserJet M1132 MFP, 8 bits per channel).
  — [GitHub LUMEN-PS](https://github.com/Samukashvili/LUMEN-PS); [author page](https://samukashvili.ge/products/lumen-ps.html)
- **Student/art practice.** CMU IDeATe "Flatbed 3D scanning" student projects (2024) use the same idea. These are not research. — [CMU course blog](https://courses.ideate.cmu.edu/60-461/f2024/12/17/flatbed-3d-scanning-2/2706/index.html)
- **Translucency and plastics.**
  - Subsurface scattering blurs the normals that classic PS recovers. The blur can be modelled as convolution with a scattering kernel and partly undone by (blind) deconvolution. — [Dong, Moore, Zhang, Peers, CVPR 2014](https://openaccess.thecvf.com/content_cvpr_2014/papers/Dong_Scattering_Parameters_and_2014_CVPR_paper.pdf); [Inoshita et al., ECCV 2014](https://omilab.naist.jp/papers/ECCV2014-SND.pdf)
  - Moore et al. (CGI 2013) simulate how scattering albedo, refractive index and single scattering affect PS accuracy. — [Moore CGI 2013](https://www.cs.wm.edu/~ppeers/publications/Moore2013ESE/Moore_CGI2013.pdf)
  - DiLiGenRT (CVPR 2024) is a PS benchmark with quantified roughness and translucency, usable to test robustness to plastic-like materials. — [CVPR 2024](https://openaccess.thecvf.com/content/CVPR2024/papers/Guo_DiLiGenRT_A_Photometric_Stereo_Dataset_with_Quantified_Roughness_and_Translucency_CVPR_2024_paper.pdf)
- **Highlights and shadows.** Barsky & Petrou's 4-source PS (IEEE TPAMI 25(10), 2003) handles highlights and shadows by using the fourth image as redundancy. This is the basis of Pintus's method. — cited in [Pintus 2009](https://www.scitepress.org/Papers/2009/17895/17895.pdf)

### Inferences
- Novelty for TrueToSize: as far as these sources show, flatbed PS has been used on documents, photos, fossils, frescoes, coins, leaves and PCBs, and never as a measuring instrument for FDM calibration tiles. No paper found validates flatbed-PS height against a reference (profilometer or CMM) in µm. TrueToSize would have to do that validation itself, for example against a dial indicator, a stepped gauge, or tiles printed with known layer heights.
- Physical limits that apply directly to TrueToSize:
  - CIS depth of field is a fraction of a millimetre (section 1), so PS relief is only usable within about the first 0.2–0.5 mm above the glass. A face-down tile shows the bed-side or top surface, not a tall object.
  - A flatbed lamp is a line source, near-field, at a fixed elevation. Treating it as a distant point light is an approximation. Pan & Skala and LUMEN-PS calibrate elevation empirically; nobody in these sources models the line source exactly.
  - With only 4 azimuths at one elevation the solve is well posed but poorly conditioned in the z component of the normal, so height is weakest at low frequencies. This matches the drift warnings of Pintus and LUMEN-PS.
  - PLA and PETG are translucent, especially light or natural colours, so normals will be blurred. Opaque, matte, dark filament (or a matte coating spray) should be the reference material for the measurement tiles.
- Frankot–Chellappa gives relative height up to a low-frequency trend. Layer-line amplitude and the period of periodic defects are more trustworthy outputs than absolute flatness or total thickness. Absolute Z should come from somewhere else: calipers, a known step, or a focus measure.

### Gaps
- No source gives the lamp elevation angle of consumer CIS scanners. It must be calibrated, for example with a sphere array or a ridged card as LUMEN-PS does.
- The Pan & Skala and Skala et al. full texts (quantitative results) were not retrieved.
- No study of interreflection inside concave features (holes, gaps between extrusions) on a flatbed was found.

## 3. Optical surface measurement of FDM parts (layer lines, roughness, defects)

### Takeaway
FDM roughness is dominated by layer height and by surface angle (the staircase effect). Stylus Ra/Rz follows geometric filament-profile models up to about 80°. The print-path periodicity shows up clearly in the Fourier spectrum of optical profilometry, and the amplitudes of the fundamental "road" frequencies even correlate with tensile strength. PS has been used for defect detection on metal parts, but no paper was found that applies PS specifically to FDM layer topography. Laser profilometry is the established in-situ method for FDM top surfaces (for example Bambu's lidar).

### Cited Findings
- **Buj-Corral, Domínguez-Fernández, Durán-Llucià, *Materials* 12(23):3834 (2019).**
  - PLA cylinders, 0.25 mm layers, 0.4 mm nozzle, build angles 5–85°, measured with a Taylor Hobson Talysurf 2 stylus, Gaussian cut-offs of 8 and 2.5 mm (ISO 4288).
  - Rz rises from 161 µm at 50° to 237 µm at 80° (Table 2). Ra rises with angle.
  - A geometric model (filament cross-sections, plus the stylus tip) matches the measured Ra up to about 80°. Near 90° the measured Ra falls off gradually while the model drops to zero.
  — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC6926983/)
- Another PLA study (PMC6120050) reported layer height and wall thickness as the dominant roughness factors, with print speed, temperature and path showing no clear influence. Taken from a search summary; the full text was not read. — [PMC6120050](https://pmc.ncbi.nlm.nih.gov/articles/PMC6120050)
- **Harbinson, Yost, Vogt (Penn State), "Surface Topology as Non-Destructive Proxy for Tensile Strength of Plastic Parts from Filament-based Material Extrusion" (NSF PAR accepted manuscript).**
  - ABS tensile bars at 0.2/0.25/0.3 mm layers. Top surface imaged with a Zeta-20 optical profiler. Line profiles taken every 20 µm across the road direction and converted with an FFT into single-sided amplitude spectra.
  - The amplitudes of the two fundamental waves of the road pattern (about 400 and 800 µm wavelength) track the scatter of tensile strength between replicates. A calibration curve is needed.
  — [NSF PAR](https://par.nsf.gov/servlets/purl/10463691)
- **Photometric stereo for manufacturing defects (not FDM).**
  - Saiz et al. (Sensors 2022): PS plus a deep segmentation network for defects on steel components. Defects show up as perturbations of the surface gradients. — [PMC8838491](https://pmc.ncbi.nlm.nih.gov/articles/PMC8838491/)
  - PS plus CNN for metal parts, using several illuminations to suppress highlights. — [PMC9655976](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9655976/)
  - Model-driven PS for in-process inspection of non-diffuse curved surfaces. — [CIRP Annals (ScienceDirect)](https://www.sciencedirect.com/science/article/abs/pii/S0007850619300393)
- **A 3D-printed object as ground truth for PS.** Bylow et al. 2019 combine depth fusion with PS and evaluate on a 3D-printed model with ground truth. — [TUM PDF](https://cvai.cit.tum.de/_media/spezial/bib/bylow2019combining.pdf)
- **Laser profiling of FDM layers.** A dataset paper uses a laser profiler above an FDM printer that captures the top surface after each layer as a depth map, to find in-plane anomalies. This attribution is from a search summary. — [PMC8801377](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8801377/)
- Rana & Fayazbakhsh (2025) review in-process laser scanning for under- and over-extrusion. Lishchenko et al. compared scanned top surfaces with a layer simulation to locate overfill and underfill. — [TMU PDF](https://www.torontomu.ca/content/dam/frames/publications/Rana_Fayazbakhsh_2025.pdf)
- **Commercial closed loop by laser profilometry: Bambu Lab X1 "Micro Lidar".**
  - The printer prints calibration lines and scans them with the lidar for automatic dynamic-flow (pressure-advance) calibration. — [Bambu wiki: PA calibration](https://wiki.bambulab.com/en/software/bambu-studio/calibration_pa)
  - The lidar also inspects the first layer. — [Bambu wiki: X1 intro](https://wiki.bambulab.com/x1/manual/intro-x1)
  - Users report that it calibrated only pressure advance, not flow rate, at least at first. Later firmware lists "absolute flow calibration". It is unreliable on textured plates. — [Bambu forum](https://forum.bambulab.com/t/is-lidar-a-gimmick/578?page=2); [firmware history](https://wiki.bambulab.com/en/x1/manual/X1-X1C-firmware-release-history)

### Inferences
- The Bambu lidar is the closest commercial analogue of TrueToSize's loop: print a test pattern, measure the relief optically, and set the PA or flow value. TrueToSize differs in doing it offline, with a flatbed, over a whole tile and at higher lateral resolution.
- At 21 µm per pixel, a 0.4 mm road period is about 19 pixels and a 0.2 mm layer about 9.5 pixels. Harbinson's FFT method (amplitudes of the fundamental road frequencies) can be resolved by a 1200 dpi scan, provided the PS relief is good enough.
- Ra or Rz from stylus measurement are not directly comparable to PS-derived relief: PS low-pass filters the surface and has no absolute height scale. Comparisons across sessions should use relative or spectral metrics.

### Gaps
- No peer-reviewed application of PS (flatbed or camera) to FDM layer topography or extrusion uniformity was found. This is a novelty claim to check further, for example with a search for "shape from shading 3D printing" or "RTI 3D print".
- No source gave numbers for focus-variation or confocal Sa on FDM surfaces.

## 4. Vision-based print-quality monitoring and closed-loop correction

### Takeaway
The flagship is CAXTON: Brion & Pattinson, *Nature Communications* 13:4654 (2022). A nozzle camera feeds one multi-head CNN that predicts the state of flow, speed, Z offset and temperature (each low, good or high) and corrects them during the print. Test-set accuracy is 84 %. Reviews (Fu et al. 2021; Progress in AM 2021) catalogue camera, IR, acoustic and laser monitoring. Layer-wise image comparison to G-code or a reference exists (Petsiuk & Pearce 2020). Texture-based detection of over- and under-extrusion exists (Caltanissetta, Bertoli, Colosimo 2024).

### Cited Findings
- **CAXTON: Brion & Pattinson, "Generalisable 3D printing error detection and correction via multi-head neural networks", *Nat. Commun.* 2022.**
  - Data: 1,272,273 images, 946,283 after cleaning, from 192 prints on 8 Creality CR-20 Pro printers, each with a Logitech C270 webcam on a Raspberry Pi 4.
  - Labels: four parameters (flow rate, lateral speed, Z offset, hotend temperature), each low, good or high, giving 81 classes. Labels come automatically from the known parameter offsets.
  - Test accuracy: 84.3 % overall; flow 87.1 %, speed 86.4 %, Z offset 85.5 %, temperature 78.3 %.
  - Loop: 2.5 Hz images, 320→224 px crop around the nozzle, decisions by the mode of recent predictions, toolpath split into 1 mm segments; effects visible within about 6 s.
  - Generalised to a Lulzbot Taz 6 (0.6 mm nozzle) and to direct ink writing.
  - Limits: trained on PLA only; weak on small Z changes; no mechanical faults (skipped steps, belts), no warping; can oscillate or overshoot.
  — [PMC9378646](https://pmc.ncbi.nlm.nih.gov/articles/PMC9378646); secondary summary at [Matta](https://matta.ai/research/generalisable-3d-printing-error-detection-and-correction)
- **Reviews.**
  - Fu et al., "In situ monitoring for fused filament fabrication process: a review", *Additive Manufacturing* 38:101749 (2021): cameras, acoustic emission, accelerometers and IR, mostly paired with image analysis or machine learning. — [USC page](https://research.cec.sc.edu/yuan/publications/situ-monitoring-fused-filament-fabrication-process-review)
  - A systematic review of process monitoring for material extrusion. — [Prog. Addit. Manuf. 2021, s40964-021-00192-4](https://link.springer.com/doi/10.1007/s40964-021-00192-4)
  - A maturity assessment of FDM monitoring and mitigation. — [Int J Adv Manuf Technol 2024, s00170-024-13630-8](https://link.springer.com/article/10.1007/s00170-024-13630-8)
  - A review of thermal imaging, image recognition, optical scanning and their integration into control systems. — [MDPI 2813-4648/3/3/21](https://www.mdpi.com/2813-4648/3/3/21)
- **Petsiuk & Pearce, "Open source computer vision-based layer-wise 3D printing analysis", *Additive Manufacturing* (2020), DOI 10.1016/j.addma.2020.101473 (arXiv 2003.05660).**
  - Side view to check height, then top view to match the outer contour (multi-template matching plus ICP).
  - Inner texture assessed with spatial-frequency filters, Gaussian mixture models and hierarchical clustering.
  - Under 1 minute per layer.
  — [arXiv](https://arxiv.org/abs/2003.05660)
  - The paper cites the GLCM texture-based quality assessment of Fastowicz & Okarma. — [arXiv](https://arxiv.org/abs/2003.05660)
- **Caltanissetta, Bertoli, Colosimo, IISE Transactions 56(10):1070–1084 (2024).** Layer-wise monitoring of the infill texture with random forests and clustering, aimed at detecting over- and under-extrusion. The method is adapted from textile inspection; data are on figshare. — [POLIMI repository](https://re.public.polimi.it/handle/11311/1253460); [IDEAS](https://ideas.repec.org/a/taf/uiiexx/v56y2024i10p1070-1084.html)
- **Optical camera plus IR thermography for real-time defect detection in FFF (Additive Manufacturing 67, 2023, 103483).** Point and line voids are deliberately written into the G-code and detected against a baseline. Attribution and volume are from a search summary. — [NSF PAR 10451119](https://par.nsf.gov/servlets/purl/10451119)
- **Patent US10421267.** Monitoring devices, including imaging, detect defects and modify the FFF tool path. — [USPTO PDF](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10421267)
- **Okwudire (Univ. Michigan): filtered B-splines (FBS).** A feed-forward method that uses a model of the machine's dynamics to cut vibration-induced waviness and ringing on desktop and delta printers. It was commercialised through Ulendo. It is model-based control, not vision, but it targets the same ringing defect that tiles measure. — [arXiv 2209.06791](https://arxiv.org/pdf/2209.06791); [UMich news 2017](https://news.engin.umich.edu/2017/10/3d-printing-gets-a-turbo-boost-from-u-m-technology)

### Inferences
- CAXTON shows that flow, speed, Z offset and temperature leave learnable visual signatures. Its output is only coarse (low, good or high), though, and it works on the nozzle region during printing. TrueToSize's offline, metrology-grade scan of a dedicated tile would give continuous estimates of the same quantities at much higher resolution, but only between prints.
- None of the systems surveyed uses a flatbed scanner, PS relief, or closes the loop on dimensional accuracy (XY shrink or hole compensation). That combination appears open.

### Gaps
- The CAXTON reference to earlier single-geometry flow correction (its ref. 49) was cut off and not identified.
- No published head-to-head comparison of camera-texture against laser-profile detection of extrusion faults was found.

## 5. Estimating printer parameters from measured geometry or texture (inverse problem)

### Takeaway
The inverse direction (from the measured part to the parameter values) is thinly covered. Classifiers exist for orientation, layer thickness, infill, extrusion width and even printer identity. A Bayesian inverse estimate of temperature and speed from porosity exists. CAXTON (above) is the strongest example. No paper was found that regresses the flow multiplier, pressure advance or XY shrink directly from scanned geometry of a test coupon. The industrial analogue is Bambu's lidar line scan.

### Cited Findings
- Reverse engineering of FDM parameters with machine learning: part orientation, layer thickness and infill density classified from images derived from mechanical response (fibre-reinforced FDM). — [MDPI JMMP 10(4):122](https://www.mdpi.com/2504-4494/10/4/122)
- Owen Davis Smith, "FFF Process Parameter Identification with Machine Learning Models" (Mississippi State, honours thesis). Random forest and MLP classifiers on in-situ layer images predict infill orientation and extrusion width. A small study. — [MSU Scholars Junction](https://scholarsjunction.msstate.edu/honorstheses/150/)
- Identifying which machine made a part from photographs with deep learning. The authors note earlier work used few parts on desktop printers. — [ResearchGate](https://www.researchgate.net/publication/391844210_Additive_manufacturing_source_identification_from_photographs_using_deep_learning)
- Information fusion and machine learning for inverse sensitivity analysis: nozzle temperature and speed inferred from porosity plus simulation. A preprint. — [arXiv 2608.17248](https://arxiv.org/pdf/2608.17248)
- A CNN on CT images of FDM cubes separates usable from defective specimens with over 97 % accuracy (about 2,200 images). This is quality classification, not parameter estimation. — [PMC12525203](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12525203/)
- Under-extrusion signatures: the widths of rasters and contours and the gaps between rasters serve as indicators for each defect class (from a search summary of the Rana & Fayazbakhsh 2025 review). — [TMU PDF](https://www.torontomu.ca/content/dam/frames/publications/Rana_Fayazbakhsh_2025.pdf)
- Bambu X1: the lidar measures the width and consistency of the lines in a test pattern and computes a flow or PA value. This is the only production example found of geometry → parameter on a test print. — [Bambu wiki](https://wiki.bambulab.com/en/software/bambu-studio/calibration_pa)

### Inferences
- For TrueToSize the strongest approach is physics-based, not learned. Measured road width and gap width give extrusion volume (flow). Relief at line ends and corners gives PA. Hole and peg sizes after affine registration give XY compensation. Spectral peaks give ringing frequency and Z-wobble. This avoids the large training sets CAXTON needed. Machine learning could later be added for residuals.

### Gaps
- No paper was found that directly estimates the flow multiplier or PA coefficient from a 2D or 2.5D scan of a printed coupon. Either the topic is unpublished, or it lives in hobby or commercial firmware.

## 6. Texture and roughness metrics for scoring tiles automatically

### Takeaway
Standard parameters exist for both profile and areal roughness (ISO 4287 Ra/Rz; ISO 25178 Sa/Sq, plus the spatial parameters Sal/Str/Std). The standard also defines the Fourier operator used for spectral analysis. Periodicity (layer pitch, road pitch, ringing, Z-wobble) is best read from FFT or PSD peaks, as Harbinson/Vogt did, and from autocorrelation (Sal). Texture classifiers (GLCM, random forests on texture) have been used for over- and under-extrusion. No published, validated quantitative ringing metric from scanned or photographed prints was found: practice is visual reading of ringing towers.

### Cited Findings
- ISO 25178 areal parameters:
  - Sa is robust to outliers but is only an overall height measure.
  - The spatial parameters (Sal, autocorrelation length; Str, texture aspect ratio; Std, texture direction) describe periodicity and direction.
  - The draft ISO/DIS 25178-2 defines a Fourier transformation operator for scale-limited surfaces.
  — [Wikipedia: ISO 25178](https://en.wikipedia.org/wiki/ISO_25178); [ISO/DIS 25178-2 sample](https://cdn.standards.iteh.ai/samples/74591/7cb600603f374e8b833dcee615395c2e/ISO-DIS-25178-2.pdf)
- Instrument standards:
  - ISO 25178-606 covers focus-variation instruments (2015 edition, replaced by a 2026 EN ISO edition). — [ISO 25178-606](https://www.iso.org/standard/59716.html); [EN ISO 25178-606:2026](https://standards.iteh.ai/catalog/standards/cen/c6e8d75f-e93a-4ede-bf7a-64607858844f/en-iso-25178-606-2026)
  - Part 607 (confocal) is reported as under development. — [Wikipedia: ISO 25178](https://en.wikipedia.org/wiki/ISO_25178)
  - ISO 25178-70 defines material measures (calibration artifacts), including periodic sinusoidal profiles where RSm equals the period. This is useful for checking a pipeline's spectral response. — [ISO 25178-70 sample](https://cdn.standards.iteh.ai/samples/57688/98830888eed546339355ba4c09ce5856/ISO-25178-70-2014.pdf)
- Spectral analysis of FDM: the amplitudes of the road fundamentals at about 400 µm and 800 µm, read from FFT amplitude spectra, served as a non-destructive proxy. — [Harbinson, Yost, Vogt (NSF PAR)](https://par.nsf.gov/servlets/purl/10463691)
- Profile roughness of FDM walls depends on the cut-off choice (2.5 or 8 mm Gaussian, ISO 4288). — [Buj-Corral 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6926983/)
- Texture-based anomaly detection:
  - Spatial-frequency filters plus GMM and clustering. — [Petsiuk & Pearce 2020](https://arxiv.org/abs/2003.05660)
  - GLCM features (Fastowicz & Okarma). — cited in [Petsiuk & Pearce 2020](https://arxiv.org/abs/2003.05660)
  - Random forests plus clustering on infill texture, aimed at over- and under-extrusion. — [Caltanissetta et al. 2024](https://re.public.polimi.it/handle/11311/1253460)
- Ringing:
  - Common practice is ringing towers printed with input shaping off, then towers at shaper frequencies stepped through 20–80 Hz. Ghosting gets worse at lower ringing frequency and higher acceleration. — [Duet3D docs](https://docs.duet3d.com/User_manual/Tuning/Input_shaping)
  - No study scoring ringing quantitatively from images was found. A blog claim of a 70–95 % reduction in ringing amplitude has no stated method, so it is unreliable. — [DEV Community](https://dev.to/johalputt/input-shaping-how-to-optimize-for-better-prints-136b)

### Inferences
Candidate automatic scores for tiles, derived from the sources above (not validated in the literature for flatbed PS):
- **Ringing:** the spatial-frequency peak right after a sharp corner. Its wavelength times print speed gives the resonant frequency in Hz (f = v/λ). Its decay length gives the damping.
- **Z-wobble or banding:** a PSD peak along Z on a side wall at the leadscrew pitch (for example 8 mm or 2 mm). Note that a vertical wall lies on the glass only if the tile is printed lying on its side or sectioned.
- **Flow:** the fill fraction of top surfaces (gaps between roads, from albedo or relief), and road width compared with nominal.
- **Layer and road periodicity:** the amplitudes of the fundamentals at the road pitch, as in Harbinson.
- **Overall roughness:** Sq or Sa on detrended PS height, used relatively only, because the PS scale is uncalibrated.
Use high-pass or band-pass filtering before computing roughness metrics, to remove the low-frequency drift of Frankot–Chellappa integration.

### Gaps
- No source validated PSD or ISO 25178 parameters computed from photometric-stereo height maps against a reference instrument on FDM surfaces.
- No standard metric for ringing or ghosting amplitude from images was found.
- Sal, Str and Std values for FDM surfaces were not found in the literature retrieved.
