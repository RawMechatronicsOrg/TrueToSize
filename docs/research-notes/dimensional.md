# Dimensional accuracy and geometry calibration of FDM printers (for TrueToSize)

Scope: outer and inner XY size, scale against offset, holes and polyholes, material shrinkage, skew, elephant foot,
fit and tolerance tests, corner bulging and rounding, Z accuracy, warping, and the standards and papers behind them.
Each section ends with how much of it a 1200 dpi flatbed scan (about 21 µm per pixel, accurate XY outline, relative
relief only) can measure.

Research ran on 2026-12-21. About 25 tool calls. Some sources could not be read and are listed under Gaps: the
Printables pages (HTTP 403), the Bambu wiki (HTTP 402), and the paywalled text of ISO/ASTM 52902.

## 1. Outer dimension accuracy: scale against offset, and why the 20 mm cube is a poor test

### Takeaway
Printed XY error has two parts:
- a **proportional (scale)** part: machine steps or belts plus material shrinkage, about 0.3–0.7 % depending on the material;
- a **constant (offset)** part: line width, the slicer's path offset and extrusion, about −0.1 mm in one recent CMM study.

One small cube cannot tell the two apart. Several sizes, or averaging inside and outside measurements, can.

### Cited findings
- **Why cubes fail.**
  - Elephant foot and bulged corners distort the faces you measure, and the outer size swings with over- or
    under-extrusion.
  - A 0.1 mm caliper error on a 20 mm cube is 0.5 %.
  - A cube cannot show skew, which is why a box and its lid fail to fit even when every edge measures right.
  - CNC Kitchen still uses cubes to judge print quality (extrusion consistency, pressure advance, overhangs), but not
    for dimensional tuning.
  - Source: [CNC Kitchen – Calibration Cubes are BAD](https://www.cnckitchen.com/blog/calibration-cubes-are-bad-this-is-how-you-calibrate-your-3d-printer)
- **CaliFlower method (CNC Kitchen / Vector 3D).**
  - Tune the filament first: temperature, flow, retraction, pressure advance.
  - Print the CaliFlower: nominal sizes 100 mm and 50 mm, about an hour of printing.
  - Measure ten reference dimensions three times each, with a caliper that has a thumbwheel.
  - Each dimension has an outer and an inner face. Over-extrusion makes the outside larger and the inside smaller, so
    averaging the two "cancels over- and under-extrusion completely".
  - A spreadsheet computes the X and Y scale error and the skew from the diagonals.
  - Source: [CNC Kitchen](https://www.cnckitchen.com/blog/calibration-cubes-are-bad-this-is-how-you-calibrate-your-3d-printer)
- **Example magnitudes (CNC Kitchen).**
  - An uncalibrated RatRig V-Core 3 printed 0.3–0.4 % undersize, with 0.4° of skew.
  - Every printer tested printed undersize, and the X and Y errors were not always equal; uneven belt tension is
    suspected but not confirmed.
  - Most printers had skew under 0.1°. The Snapmaker J1S had more than 0.3°. A pre-production A1 Mini had 0.55°,
    about 1.7 mm across the bed.
  - One correction cycle typically cuts machine error by about ten times. Under 0.1 mm is "usually good enough".
  - Source: [CNC Kitchen](https://www.cnckitchen.com/blog/calibration-cubes-are-bad-this-is-how-you-calibrate-your-3d-printer)
- **CaliFlower product.**
  - Vector 3D's CaliFlower MK1 is an STL plus a spreadsheet calculator for scale and skew. The listing was updated in
    January 2026 and points to a newer version.
  - A forum post says the newer version costs 10 USD a year. This is unverified.
  - The Calilantern Mk2 is an STL with a web calculator for scale and skew.
  - Sources: [Printables CaliFlower MK1](https://www.printables.com/model/682023-califlower-calibration-stl-calculator-mk1),
    [Calilantern Mk2](https://shop.app/products/10117855019346/calilantern-calibration-tool-mk2),
    [Bambu forum thread](https://forum.bambulab.com/t/anyone-used-a-califlower-or-calilatern-for-calibration/187541)
- **Open alternatives.**
  - Calistar: a parametric, open-source scale and skew tool written in CadQuery
    ([Printables](https://www.printables.com/model/778188-calistar-parametric-open-source-alternative-to-cal)).
  - "Calibration Bro": a free alternative to the CaliFlower and Calilantern
    ([Printables](https://www.printables.com/model/164261-calibration-bro-califlower-calilantern-calibration)).
  - One Voron user got two different skew values from the web calculator and from the Excel sheet with the same
    measurements ([Voron forum](https://forum.vorondesign.com/threads/skew-correction-calculation-and-correction-via-software-calistar-califlower.2049)).
- **CNC Kitchen does not separate scale from offset.**
  - The article fits no line across several sizes. Averaging the inside and outside cancels the extrusion-width offset
    instead of estimating it.
  - Holes are mentioned only in an anecdote.
  - Source: [CNC Kitchen](https://www.cnckitchen.com/blog/calibration-cubes-are-bad-this-is-how-you-calibrate-your-3d-printer)
- **euspen 2026 CMM study: offset, then scale, then per-feature correction.**
  - Setup: Bambu Lab X1 Carbon, PLA Basic, 0.4 mm nozzle, 0.2 mm layers, enclosed chamber.
  - Sample: thin-walled rings 5 mm tall with 0.8 mm walls, at nominal sizes 5, 10, 15, 20 and 25 mm, 100 prints of
    each size. Each part was printed alone to avoid heat from neighbouring parts.
  - Measurement: a caliper first (U95 = 0.014 mm), then a CMM (U95 = 0.0017 mm), 10 repeats each.
  - Before correction, every XY dimension was undersize by about −0.12 mm across the whole size range. The spread was
    small (std 0.03–0.04 mm).
  - The authors attribute the bias to thermal shrinkage, slicer path generation and extrusion width.
  - They corrected iteratively with "offset + scale + feature-specific corrections", a model they say handles "both
    fixed and proportional error components".
  - After correction the spread fell to a std of 1–4 µm, and thin walls and Z height met IT7.
  - Before correction, the paper puts typical desktop FDM accuracy at ±0.1–0.3 mm, about IT11–IT14.
  - Source: [Byczuk, Rucki et al., euspen ICE 2026](https://www.euspen.eu/knowledge-base/ICE26126.pdf)
- **Error grows with size.**
  - Lieneke, Knoop and Dao each found that dimensional deviation grows with nominal length.
  - Parmar and Sood found that length and width accuracy is "very much affected by shrinkage", while thickness depends
    mainly on layer thickness.
  - Source: the literature review in [Knoop & Schoeppner, SFF 2017](https://utw10945.utweb.utexas.edu/sites/default/files/2017/Manuscripts/GeometricalAccuracyofHolesandCylindersManufa.pdf)
- **Line width is not a multiple of the nominal width.**
  - In Slic3r-family slicers, spacing = extrusion_width − layer_height × (1 − π/4).
  - Two perimeters at 0.4 mm width and 0.2 mm layers measure about 0.757 mm, not 0.8 mm.
  - Wall measurements "basically always" read a little large, because of layer wobble.
  - Ellis prefers tuning flow for a good top surface and then fixing size with shrinkage compensation and horizontal
    expansion, not with the extrusion multiplier.
  - Source: [Ellis' Print Tuning Guide – Misconceptions](https://ellis3dp.com/Print-Tuning-Guide/articles/misconceptions.html)
- **Orca "Precise wall".** With inner/outer wall order, it sets the overlap between the outer wall and the wall next to
  it to zero. Slic3r-style flow assumes oval beads that overlap, which pushes the outer wall outward. Source:
  [OrcaSlicer wiki – precision](https://github.com/SoftFever/OrcaSlicer/wiki/quality_settings_precision)

### Inferences
- **Model.** Fit a line for each axis and each feature type:
  - outer dimension: L_meas ≈ s·L_nom + 2·δ_out;
  - inner dimension: L_meas ≈ s·L_nom − 2·δ_in.
  - The slope gives the scale (shrinkage and steps), which goes into the slicer's shrinkage or scale setting.
  - The intercept gives the offset, which goes into contour or hole compensation.
  - At least 3–5 sizes over 10–150 mm are needed. A pair of nested inner and outer features cancels the extrusion
    offset, the CaliFlower idea.
  - The euspen result (a constant −0.12 mm from 5 to 25 mm) is almost pure offset. CNC Kitchen's 0.3–0.4 % on a
    100 mm part is mostly scale. Both appear on real machines, so regression is needed to tell them apart.
- **Flatbed scan.** This item suits a flatbed scan very well.
  - A 2D outline at 21 µm per pixel gives every outer and inner edge of a planar flower, star or comb artifact at once,
    with no caliper pressure or jaw-parallelism error.
  - Edge fitting over hundreds of pixels gives sub-pixel precision.
  - Skew, X/Y scale and the offset all come from one scan.
  - The scanner needs checking itself. Scanners can carry their own scale error, and that error can differ between
    the CCD direction and the carriage direction. Calibrate them with a reference: a glass scale or a printed and
    certified grid.
  - Lighting must be controlled, because the top-layer edge and the widest bulge of the walls can project differently.
  - Unverified: a contact image sensor (CIS) scanner has a very short depth of field, which helps by imaging the
    footprint at the glass.

### Gaps
- "YACS — Yet Another Calibration Sprite" was not found.
  - The nearest match is "YACS (Yet Another Calibration Square)", Printables model 275910
    ([link](https://printables.com/model/275910-yacs-yet-another-calibration-square)).
  - The page returned HTTP 403, so its geometry and method are unconfirmed.
- "Vector 3D's test" beyond the CaliFlower and Calilantern: no details found.
- A public multi-size regression tool for desktop users was not found. The "Calibrating core XY printers for
  dimensional accuracy" model ([Printables 556196](https://printables.com/model/556196-calibrating-core-xy-printers-for-dimensional-accur))
  and Bambu forum threads ([Dimensional Accuracy Calibration](https://forum.bambulab.com/t/dimensional-accuracy-calibration/112292/13))
  exist but were not read.

## 2. Hole and inner diameter compensation; polyholes; small holes printing small

### Takeaway
Holes print undersize, worst below about 20 mm. Four effects add up:
- **faceting:** the polygon's vertices sit on the circle and its flat sides inside it;
- **arc shrinkage:** a bent bead leaves too much plastic on the inside of the curve;
- **corner cutting:** the filament is dragged inward on curves;
- **shrinkage of the surrounding material.**

The fixes are: hole-only XY offsets (Orca X-Y hole compensation, Cura Hole Horizontal Expansion, PrusaSlicer and
SuperSlicer hole compensation), polyholes, and a finer STL.

### Cited findings
- **Nophead's four effects.** Sources: [HydraRaptor – Polyholes (2011)](https://hydraraptor.blogspot.com/2011/02/polyholes.html)
  1. Faceting: the size drops by a factor of cos(π/n). 10 vertices cut the error to 5 %, 22 vertices to 1 %.
  2. Pauses on short segments, which let extra filament ooze out.
  3. Arc shrinkage: bending a strip leaves too much plastic inside and too little outside.
  4. Corner cutting: the filament takes a short cut round curves. Nophead considers this the dominant effect.
- **Polyhole rule.**
  - n = max(round(2·d), 3) sides, circumscribed radius r = (d/2)/cos(180°/n).
  - Tested from 1 to 10 mm with drill shanks: every drill above 1 mm fitted. Large drills fitted snugly, small ones a
    little loosely.
  - Source: [HydraRaptor](https://hydraraptor.blogspot.com/2011/02/polyholes.html)
- **Orca "Convert holes to polyholes".**
  - Converts only convex holes with more than 8 points that span at least two layers.
  - Options: detection margin, "polyhole twist" (rotates the polygon through 5 orientations, repeating every 5 layers),
    and a maximum edge count, default 50, which the docs estimate at about 2 × the diameter in mm for a 0.4 mm nozzle.
  - Source: [OrcaSlicer wiki – precision](https://github.com/SoftFever/OrcaSlicer/wiki/quality_settings_precision)
- **Orca "X-Y hole compensation".**
  - "Positive values make holes bigger, negative values make holes smaller."
  - "X-Y contour compensation" does the same for outer contours.
  - The docs say to find both values with the Calibration Guide and Tolerance Calibration.
  - Source: [OrcaSlicer wiki – precision](https://github.com/SoftFever/OrcaSlicer/wiki/quality_settings_precision)
  - A third-party guide says hole compensation is a radius value, and advises calibrating shrinkage first and hole and
    contour compensation second ([Kingroon blog](https://kingroon.com/blogs/3d-print-101/understanding-orca-slicer-hole-compensation)).
    This is a secondary source.
- **Cura "Hole Horizontal Expansion".**
  - Adds an XY offset to every hole on every layer and leaves outside walls alone.
  - Cura treats any wall wholly inside an outside wall as a hole, so the setting can also affect features that are not
    holes.
  - A newer "HHE Maximum Diameter" option leaves larger holes out.
  - Sources: [All3DP](https://all3dp.com/2/cura-horizontal-expansion-explained/),
    [UltiMaker community – what is a hole](https://community.ultimaker.com/topic/43862-what-is-a-hole/),
    [UltiMaker community – hole sizes](https://community.ultimaker.com/topic/42969-issues-with-hole-sizes/).
    These are community sources, not UltiMaker's docs.
- **SuperSlicer.** Its changelog lists "xy hole compensation (only for convex holes)" and "convert circular hole to
  polyhole (polygon selected from hole diameter & extrusion width)". Source:
  [SuperSlicer wiki](https://github.com/supermerill/SuperSlicer/wiki/Calibration-tests:-dimension)
- **CMM study of holes (Knoop & Schoeppner, Paderborn, SFF 2017).**
  - Setup: Stratasys Fortus 400mc, ABS-M30, 0.1778 mm layers, holes and cylinders from 3 to 80 mm, measured with a
    CMM scanning probe.
  - Holes up to 18 mm were undersize in every orientation, and measured diameters rose with nominal size (rising trend
    lines).
  - Cylinders in the XY plane were "almost exclusively" undersize, and the error shrank as the diameter grew.
  - Roundness was about 0.1 mm for flat holes up to 30 mm and up to 0.17 mm at 80 mm. Holes built upright along Z
    reached 0.28 mm, cylinders 0.32 mm.
  - The largest local deviation sits at the seam (weld line).
  - The deviation pattern round the hole follows the raster angle: where infill meets the contour, the hole is
    oversize, because shrinking infill pulls the wall outward. Elsewhere it is undersize.
  - A hollow cylinder with a 2 mm wall had a nearly constant inner-diameter deviation of about 0.03 mm (in the
    Z-built specimens), unlike a hole in a solid block. The surrounding volume matters.
  - Raising the shrink factor by +0.001 (1.0065) changed nothing below 10 mm diameter and helped from 18 mm up.
  - Source: [Knoop & Schoeppner 2017](https://utw10945.utweb.utexas.edu/sites/default/files/2017/Manuscripts/GeometricalAccuracyofHolesandCylindersManufa.pdf)
- **Industrial FDM cylinders (Sudin et al.).** On a Fortus 400mc in ABS, cylinders were less accurate than slots and
  often outside the maker's ±0.127 mm. Source: cited in [Knoop & Schoeppner](https://utw10945.utweb.utexas.edu/sites/default/files/2017/Manuscripts/GeometricalAccuracyofHolesandCylindersManufa.pdf)

### Inferences
- **Small holes are offset-dominated, large holes scale-dominated.** The Knoop data (the shrink factor does not touch
  small holes but affects holes of 18 mm and up) fits a constant negative radial offset plus a scale term. So a hole
  test needs a ladder of diameters, say 2, 3, 4, 5, 6, 8, 10, 15, 20, 30 mm, to fit:
  - the hole compensation (offset);
  - a possible extra term below about 5 mm, which a polyhole fixes;
  - and to check that the scale already found in section 1 holds.
- **Flatbed scan.** Measures this well.
  - Holes through a thin plate lying flat on the glass, backlit or on a contrasting background, give the full outline
    at the first layers.
  - From that come the least-squares diameter, the roundness, the position of the seam and a per-angle deviation
    profile, the same quantities Knoop got from a CMM scan.
  - Caveat: the scan shows the hole's narrowest section (often the elephant-foot layers at the glass, or the top
    layers when the part is flipped). Print the plate with elephant-foot compensation on, or measure from the top face,
    or chamfer the hole entrance.
  - Polyhole facets are visible, and the inscribed-circle diameter (what a pin sees) can be computed as well as the
    least-squares one.

### Gaps
- PrusaSlicer's own hole-compensation setting names (`hole_size_compensation`, `hole_to_polyhole`) and their behaviour
  were not confirmed from Prusa's docs. The Prusa article fetched for XY size compensation (ID 112308) was a different
  article.
- Cura's own UltiMaker docs for Hole Horizontal Expansion were not reached.

## 3. Material shrinkage compensation: ABS/ASA/PA/PC against PLA, and Z shrinkage

### Takeaway
Thermal shrinkage is a proportional (scale) error that depends on the material:
- PLA about 0.3–0.35 %;
- PETG about 0.4 %;
- ABS and ASA about 0.7 % (ABS 0.4–0.7 % in the literature).

Orca keeps per-filament Shrinkage (XY) and, according to its current tolerance page, Shrinkage (Z). Cura has scaling
factor shrinkage compensation. In other slicers you scale the part by hand.

### Cited findings
- **Shrink factors CNC Kitchen measured on a RatRig.** PLA about 0.35 %, PETG about 0.4 %, ABS and ASA about 0.7 %.
  - Skew belongs to the printer, not the material.
  - Scale has two parts: machine (steps/mm) and material (shrink factor). With only one material you can fold it into
    steps/mm; with several, use per-material shrinkage in Cura or OrcaSlicer.
  - Some PLA brands or firmware may already include compensation.
  - Source: [CNC Kitchen](https://www.cnckitchen.com/blog/calibration-cubes-are-bad-this-is-how-you-calibrate-your-3d-printer)
- **Literature value for ABS.** ABS is amorphous, so its shrinkage is low, 0.4–0.7 %. Stratasys Insight's default
  shrink factor in that study was about 1.0055 for X/Y, and the authors tried 1.0065 for XY and 1.0069 for Z. Source:
  [Knoop & Schoeppner](https://utw10945.utweb.utexas.edu/sites/default/files/2017/Manuscripts/GeometricalAccuracyofHolesandCylindersManufa.pdf)
- **Orca.** Filament settings hold Shrinkage (XY) and Shrinkage (Z). Process settings hold X-Y hole and contour
  compensation, Precise wall and Precise Z height. Source:
  [OrcaSlicer wiki – Tolerance calibration](https://www.orcaslicer.com/wiki/calibration/tolerance_calib)
  - Conflict: older community material says Orca had only XY shrinkage and assumed the same value for X and Y, and a
    Bambu forum user asked for separate XY and Z shrinkage settings. Sources:
    [search summary of the mirrored Orca tolerance doc](https://git.208concepts.com/3D-printing/OrcaSlicer/raw/commit/03d25c97b401e4f82d2354deb3d12fa64868f1a4/doc/calibration/tolerance-calib.md),
    [Bambu forum](https://forum.bambulab.com/t/compensation-x-y-z/1234).
  - The current Orca wiki lists Z, so Z shrinkage appears to have been added in a later version (inference).
- **Is Z shrinkage real?**
  - One view: the printer places each layer at the commanded height, so Z shrinkage is smaller. Source:
    [search summary, Orca tolerance doc mirror](https://git.208concepts.com/3D-printing/OrcaSlicer/raw/commit/03d25c97b401e4f82d2354deb3d12fa64868f1a4/doc/calibration/tolerance-calib.md)
  - Measured: a +0.05 mm Z overshoot on 5 mm rings (euspen 2026). Source:
    [euspen ICE26126](https://www.euspen.eu/knowledge-base/ICE26126.pdf)
- **Bambu Lab's shrinkage page.** It exists ([wiki.bambulab.com 3d-prints-shrinkage](https://wiki.bambulab.com/en/knowledge-sharing/3d-prints-shrinkage))
  but returned HTTP 402, so its table of values is unread.
- **Orca's tolerance test** is advised in PLA because it shrinks least. Source:
  [search summary](https://www.orcaslicer.com/wiki/calibration/tolerance_calib) (secondary).

### Inferences
- The shrink factor is the slope of the section 1 regression, measured once for each material. Machine scale (belts,
  steps) can be separated from material shrink by printing the same artifact in two materials. The skew stays the
  same across materials; the scales differ.
- Shrinkage does not spread evenly: Knoop found the deviation round a hole follows the raster direction. Infill
  pattern and density therefore matter, so the test plate's infill should match production prints.
- **Flatbed scan.** XY shrinkage is measurable directly from the scale of the outline. Z shrinkage is not measurable
  from a flat scan. It can be measured from a side profile (a part laid on its side, a step pyramid or a tall comb).

### Gaps
- No primary-source values for PA, PC or CF-filled materials (the Bambu wiki was blocked).
- Anisotropic XY shrinkage (along against across the dominant raster) has not been quantified for desktop FDM.

## 4. Skew (XY, XZ, YZ squareness)

### Takeaway
Skew comes from the machine: frame or gantry out of square. It is measured from the diagonals of a large square
(AC, BD) plus one side (AD), and corrected in firmware (Klipper `[skew_correction]`, Marlin M852, Prusa's automatic
skew) or mechanically. Typical values are under 0.1°, with bad cases at 0.3–0.55°.

### Cited findings
- **Klipper procedure.**
  - Square the frame mechanically first.
  - Print a calibration object for each plane (XY, XZ, YZ) with correction off (`SET_SKEW CLEAR=1`).
  - Measure AC, BD and AD (leave out the corner flats on AD), then e.g. `SET_SKEW XY=140.4,142.8,99.8`, then
    `SKEW_PROFILE SAVE=` and `SAVE_CONFIG`.
  - Verify with `CALC_MEASURED_SKEW`.
  - Apply the skew in start G-code after homing and purging; clear it in end G-code.
  - Correction can push moves past the X/Y limits.
  - Source: [Klipper docs – Skew Correction](https://www.klipper3d.org/Skew_Correction.html)
- **Magnitudes.** Most printers measured under 0.1°, the J1S over 0.3°, the pre-production A1 Mini 0.55° (about
  1.7 mm across the bed). The Prusa MK2 and MK3 have automatic skew calibration. Source:
  [CNC Kitchen](https://www.cnckitchen.com/blog/calibration-cubes-are-bad-this-is-how-you-calibrate-your-3d-printer)

### Inferences
- **Flatbed scan.** XY skew is ideal for a flatbed scan. The angle between two printed edges, fitted over 100+ mm,
  resolves about 0.01° (21 µm over 100 mm is about 0.012°). The scanner's own squareness between the CCD and carriage
  directions must be calibrated, or cancelled by scanning the part twice, rotated 90° the second time.
- XZ and YZ skew need side profiles: a tall square printed upright and laid on its side.

### Gaps
- The Marlin M852 and Prusa skew procedures were not fetched.

## 5. Elephant foot and first-layer flare

### Takeaway
The first layer is squished against a hot bed and comes out wider, by roughly 0.1–0.3 mm per side. The slicer shrinks
it back: PrusaSlicer's adaptive elephant foot compensation (about 0.2 mm for a 0.4 mm nozzle), Orca's tapered
compensation over N layers, Cura's Initial Layer Horizontal Expansion (`xy_offset_layer_0`).

### Cited findings
- **PrusaSlicer.**
  - The first layer is "squished against the heated print bed", so it comes out "a bit wider than it should be".
  - Official profiles turn compensation on. "Values around 0.2 mm usually work well" with a 0.4 mm nozzle.
  - Since 2.2 it detects thin first-layer lines and does not shrink them too far. Values set too high can detach the
    brim. 0 turns it off.
  - Source: [Prusa KB – Elephant foot compensation](https://help.prusa3d.com/article/elephant-foot-compensation_114487)
- **Orca.**
  - Shrinks the first layer by the set distance and tapers the shrink linearly over N layers (0.25 mm over 5 layers
    gives 100/80/60/40/20 %).
  - Applies only to objects printed directly on the plate, not on a raft. There is an option "Brim use EFC outline".
  - "Elephant Foot Compensation Density" (50–100 %, default 100 %, which means off) thins internal solid infill in the
    compensated layers.
  - The docs list the causes: weight, thermal expansion, a high bed temperature, poor leveling.
  - Source: [OrcaSlicer wiki – precision](https://github.com/SoftFever/OrcaSlicer/wiki/quality_settings_precision)
- **Cura.** Initial Layer Horizontal Expansion; a negative value removes elephant foot; one guide suggests half the
  line width as a start. Internal name `xy_offset_layer_0`. Sources:
  [All3DP](https://all3dp.com/2/cura-horizontal-expansion-explained/),
  [UltiMaker community](https://community.ultimaker.com/topic/27053-initial-first-layer-expansion-cura-40/)
- Elephant foot also distorts caliper readings on a cube. Source:
  [CNC Kitchen](https://www.cnckitchen.com/blog/calibration-cubes-are-bad-this-is-how-you-calibrate-your-3d-printer)

### Inferences
- **Flatbed scan.** Partly measurable, and well suited.
  - Bottom face down on the glass, the scan shows the first-layer outline. Flipped, or imaged from the top layer, it
    shows the nominal outline. The difference between the two outlines of the same part is the elephant foot per side.
  - A side-profile scan (part on its side) shows the flare's profile along Z directly, and with it the number of
    layers to taper over (Orca's N).
  - Depth of field and shadowing make the first-layer edge ambiguous in a top-face scan, so a scan of each face is
    cleaner.

### Gaps
- No controlled study found with elephant foot magnitudes against bed temperature, Z offset and material.

## 6. Tolerance, clearance and fit tests (press fit, slip fit, print-in-place)

### Takeaway
Fit tests check the combined outer offset and hole offset (plus shrink). Orca's built-in tolerance test is a plate with
six hex holes at 0.0/0.05/0.1/0.2/0.3/0.4 mm clearance and a hex tester (or a 6 mm Allen key). The result tunes X-Y
hole and contour compensation.

### Cited findings
- **Orca Tolerance Test.** In Prepare, right-click and choose "Add Handy Model". The test has 6 hex holes at
  0.0–0.4 mm clearance and a hex tester. Check the fit with a 6 mm Allen key or the printed tester, measure the holes
  and the tester with calipers, adjust X-Y hole and contour compensation, and repeat. Source:
  [OrcaSlicer wiki – Tolerance calibration](https://www.orcaslicer.com/wiki/calibration/tolerance_calib)
- **euspen 2026.** With iterative offset + scale + feature corrections, PLA rings on a Bambu X1C reached IT7, about
  ±6–11 µm for small features. Source: [euspen ICE26126](https://www.euspen.eu/knowledge-base/ICE26126.pdf)
- **Knoop.** How much material surrounds a hole changes its diameter, so a hole's clearance depends on context. Source:
  [Knoop & Schoeppner](https://utw10945.utweb.utexas.edu/sites/default/files/2017/Manuscripts/GeometricalAccuracyofHolesandCylindersManufa.pdf)

### Inferences
- Go/no-go tests are binary and coarse (0.05 mm steps). A measured outline of the pin and the hole is more informative.
  Section 1's regression plus a flatbed scan of both mating parts predicts clearance without a fit trial.
- **Flatbed scan.** Partly measurable.
  - The XY outlines of pin and hole give a predicted clearance.
  - Print-in-place gaps (two bodies printed together) appear in a scan as the gap width at the top or bottom layer,
    and backlighting shows through-gaps.
  - Fusion in the middle layers cannot be seen.

### Gaps
- No primary sources reached for CNC Kitchen's tolerance or print-in-place gap tests, or for the common "tolerance
  gauge" prints on Printables or MakerWorld (Printables blocked). Typical working clearances (often quoted as
  0.2–0.3 mm for print-in-place) are unverified here.

## 7. Overhang and bridging tests

### Takeaway
These are mainly about surface quality and sag, not XY size. Sag in Z under a bridge, and drooping or curling edges on
overhangs, set the minimum clearance for horizontal holes and print-in-place features.

### Cited findings
- Cubes and other prints remain useful for judging overhangs; they are not dimensional tests. Source:
  [CNC Kitchen](https://www.cnckitchen.com/blog/calibration-cubes-are-bad-this-is-how-you-calibrate-your-3d-printer)
- Horizontal holes along Z (built upright) are less round: 0.28 mm against about 0.1 mm for holes built flat. Support
  material adds local over- and undersize. Source:
  [Knoop & Schoeppner](https://utw10945.utweb.utexas.edu/sites/default/files/2017/Manuscripts/GeometricalAccuracyofHolesandCylindersManufa.pdf)
- "Yet Another Calibration Cube" (20 mm) includes a pillar with three bridges for checking print quality. Source:
  [Printables 483038](https://www.printables.com/model/483038-yet-another-calibration-cube) (from the search snippet only)

### Inferences
- **Flatbed scan.**
  - Overhang and bridge droop is a Z quantity, so it needs a side-profile scan: the part on its side, imaging the
    profile of the underside of a bridge or overhang.
  - Photometric stereo of the bridge underside gives relative relief (sag shape) but not its absolute depth.
  - Settings it informs: bridge flow and speed, fan, overhang speed, and the clearance offset for horizontal holes
    (teardrop holes).

### Gaps
- No primary-source quantitative overhang or bridge test (angles measured, sag in mm against settings) was reached in
  this pass. Orca's own calibration-guide overhang material was not fetched. This needs another pass, probably in the
  "quality and flow" research area.

## 8. Corner bulging and corner rounding

### Takeaway
Outer corners bulge because pressure in the melt keeps pushing plastic out as the head slows down. The fix is pressure
advance or linear advance, plus outer-wall acceleration, speed and jerk. Corner bulges inflate caliper readings of
outer size and spoil fits. Separately, the bead shape itself rounds convex corners.

### Cited findings
- **Cause and fix.** The bulge is melt-pressure lag at the slowest point of the path. The first fix is pressure advance
  calibration, then lower outer-wall acceleration and speed, coasting, outer-wall wipe. Too little advance gives a
  bulge; too much gives thin walls just before the turn. Source:
  [QIDI blog](https://qidi3d.com/blogs/news/fix-3d-print-bulging-corners) (vendor)
- **Effect on accuracy.** A bulged corner can enlarge the dimensional tolerance and spoil assembly. The cause is excess
  material at the vertex from too much pressure at the start and end points. Source:
  [Raise3D – Sharp Corner](https://www.raise3d.com/?p=41598) (vendor)
- **Pressure advance is not always enough.** A Duet user could not find a value that removed the bulge without causing
  other corner faults. Another got the biggest improvement from raising jerk. Source:
  [Duet3D forum](https://forum.duet3d.com/topic/30828/blv-mgn-cube-bulging-corners/2)
- Bulged corners distort cube measurements. Source:
  [CNC Kitchen](https://www.cnckitchen.com/blog/calibration-cubes-are-bad-this-is-how-you-calibrate-your-3d-printer)

### Inferences
- **Geometric rounding.** The outer perimeter's path runs about w/2 inside the outline, so a convex outer corner is
  printed as an arc of radius about w/2 (about 0.2 mm for a 0.4 mm bead). Inner (concave) corners tend to fill in.
  This follows from geometry and is not sourced. A flatbed outline can fit the corner radius and the overshoot per
  corner.
- **Flatbed scan.** Yes, measurable well.
  - At 21 µm per pixel, a 0.05–0.2 mm bulge shows clearly in the outline.
  - Fit lines to the straight edges and take the residual at the corners. That gives an objective pressure advance
    metric: bulge against dip at the corner.
  - Ideal for a closed-loop pressure advance tune, e.g. a star or polygon with corner angles from 30° to 150°.

### Gaps
- No peer-reviewed bulge magnitudes found. Vendor and forum sources only.

## 9. Z dimensional accuracy: layer quantisation, first-layer height, Z shrinkage

### Takeaway
Z errors come from:
- rounding heights to the layer grid;
- first-layer Z-offset (squish);
- shrinkage;
- sag at overhangs.

Measured overshoot: about +0.05 mm on 5 mm PLA rings. Orca has "Precise Z height" and Shrinkage (Z).

### Cited findings
- Z height overshoot of about +0.05 mm, attributed to layer thickness or first-layer calibration bias. After iterative
  correction, Z met IT7. Source: [euspen ICE26126](https://www.euspen.eu/knowledge-base/ICE26126.pdf)
- Part thickness (Z) depends mainly on layer thickness (Parmar and Sood, cited). Source:
  [Knoop & Schoeppner](https://utw10945.utweb.utexas.edu/sites/default/files/2017/Manuscripts/GeometricalAccuracyofHolesandCylindersManufa.pdf)
- Orca's process settings include "Precise Z height". Source:
  [OrcaSlicer wiki – Tolerance calibration](https://www.orcaslicer.com/wiki/calibration/tolerance_calib)
- Paper Z-offset only gives relative information. Source:
  [Ellis – Misconceptions](https://ellis3dp.com/Print-Tuning-Guide/articles/misconceptions.html)

### Inferences
- With fixed layers, Z can only land on h1 + k·h. A feature at 5.1 mm with 0.2 mm layers ends at 5.0 or 5.2. "Precise
  Z height" presumably adjusts the last layers to hit the nominal height; this was not confirmed in the docs.
- **Flatbed scan.** No for absolute Z on a flat scan. Yes from a side profile: lay a step pyramid or a comb of known
  heights on its side and measure the heights of the steps as XY distances. That gives the Z scale (shrinkage and Z
  steps) and the offset (first layer) by the same regression as section 1.

### Gaps
- What Orca's "Precise Z height" does was not confirmed.

## 10. Warping and curling: how it is measured

### Takeaway
There is no standard metric. Studies use corner or edge lift above a reference plane, Z deflection, a "curling factor",
or a diagonal method: one corner fixed to the bed, the height of the opposite corner measured.

### Cited findings
- **Metrics.** Lift of corners or edges, Z deflection, curling factors defined by each study; specimens differ from
  study to study. Source: [3DMag – warping](https://www.3dmag.com/3d-wikipedia/3d-print-warping-causes-and-fixes/)
  (secondary)
- **Diagonal-corner method.** A polypropylene patent fixes one corner and measures the height of the opposite corner,
  adapted from Spoerk et al. (Macromol. Mater. Eng. 2017). Source:
  [USPTO patent 12257767](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12257767)
- **Part length matters most.** In PLA on a TAZ 5, the longest dimension of the part drove warping distortion (width
  fixed at 40 mm). Source: [eScholarship](https://escholarship.org/content/qt4hz237sk/qt4hz237sk.pdf?t=rj86xw)
- **Armillotta et al.** model warpage of thin ABS plates analytically. Sources:
  [Brunel repository](https://bura.brunel.ac.uk/bitstream/2438/25747/1/FullText.pdf),
  [Polimi postprint](https://re.public.polimi.it/bitstream/11311/1048317/4/RCIM-2018%20postprint%20%281%29.pdf)
- **Review of warpage test methods.** Zerriouh et al., Macromol. Mater. Eng. 2025. Source:
  [UniGe IRIS](https://unige.iris.cineca.it/retrieve/f8561c43-cad4-49b9-8fae-98b96f2841c2/Zerriouh_MatEx_warpage_review_MacromolMaterEng_2025.pdf)
- ABS parts can have large shape errors from warping caused by shrinkage. Source:
  [search summary, Jurnal Teknologi](https://journals.utm.my/jurnalteknologi/article/download/19856/8528/86330)
  (not read directly)

### Inferences
- **Flatbed scan.** Partly measurable.
  - A warped plate on the glass touches it only along part of its footprint. Photometric stereo gives the relative
    curvature of the bottom face, and the focus or shadow falloff of a CIS scanner shows where the plate leaves the
    glass.
  - Absolute corner lift needs a side-profile scan (the plate on its edge) or feeler gauges.
  - Warping also distorts XY scans, because the projected outline shortens. Flatness should be checked before trusting
    XY values from large plates.

### Gaps
- No mm values for corner lift against material or bed temperature were extracted (papers not read in full).

## 11. Standards and metrology references

### Takeaway
ISO/ASTM 52902:2023 (2nd edition) defines benchmark test geometries for evaluating and calibrating AM systems, without
prescribing how to measure them. The NIST AM test artifact (Moylan et al., 2012–2014) is the main public reference
part. Academic FDM accuracy studies are many and do not agree with each other.

### Cited findings
- **ISO/ASTM 52902:2023.**
  - The second edition (August 2023) replaces the 2019 one.
  - Covers benchmark test geometries, each aimed at one or more performance metrics, with example test builds, for
    "AM system capability evaluation and AM system calibration".
  - Says which quantities to measure but not how to measure them, and sets no build procedure or machine settings.
  - Clause 7.2.1 is "Linear artefact". The full text is paywalled.
  - Sources: [ISO 79683](https://www.iso.org/standard/79683.html),
    [iTeh sample 2023](https://cdn.standards.iteh.ai/samples/79683/cc58c0ae8e694b5a9b1a1bb93e60812a/ISO-ASTM-52902-2023.pdf),
    [ANSI preview 2019](https://webstore.ansi.org/preview-pages/ISO/preview_ISO+ASTM+52902-2019.pdf)
- **NIST AM test artifact (Moylan).**
  - Features: straight features (paraxial and askew), parallel and perpendicular features, round features, concentric
    circles and arcs, fine features, 4 mm holes and pins, staircases, a ramp, a center hole.
  - Purpose: test form, orientation, size and location.
  - One trial, after the scale was adjusted, had pin and hole position deviations of 52 µm at most, 8 of 10 within
    25 µm.
  - NIST provides STL, AMF and STEP files and an inspection spreadsheet. NIST notes it is not an ASTM standard.
  - Sources: [NIST – Additive manufacturing test artifact](https://www.nist.gov/publications/additive-manufacturing-test-artifact),
    [Moylan NIST AM test artifact PDF](https://www.nist.gov/document/moylan-nist-am-test-artifactpdf),
    [Moylan SFF 2012](https://utw10945.utweb.utexas.edu/Manuscripts/2012/2012-69-Moylan.pdf),
    [NISTIR 7858 review of test artifacts](https://nvlpubs.nist.gov/nistpubs/ir/2012/nist.ir.7858.pdf)
- **Dataset.** 16 NIST artifacts printed in FDM and SLA, with the dimensional uncertainty of selected features
  measured. Source: [PMC8427264](https://pmc.ncbi.nlm.nih.gov/articles/PMC8427264)
- **Systematic review of FDM dimensional quality (127 studies).**
  - ABS and PLA made up 43 % and 36 % of the materials studied, on 79 different machines.
  - Methods and results were inconsistent across studies.
  - Source: [PMC9706623](https://pmc.ncbi.nlm.nih.gov/articles/PMC9706623)
- **Other reviews and studies.**
  - Equbal et al. 2024 (AIMS Materials Science) names layer thickness among the main accuracy parameters
    ([PDF](https://aimspress.com/aimspress-data/aimsmates/2024/5/PDF/matersci-11-05-046.pdf)).
  - A 2026 study on geometry and size effects on precision (Gebre, Univ. Trento) exists but was not read
    ([PDF](https://iris.unitn.it/retrieve/aaecc8a0-0420-472b-9a40-4d43d7df5e0b/Material%20Design%20%20%20Processing%20Communications%20-%202026%20-%20Gebre%20-%20Influence%20of%20Geometry%20and%20Size%20on%20Precision%20and%20Accuracy%20in.pdf)).
- **Fit and tolerance standards.** ISO 286-1 IT classes: uncalibrated desktop FDM sits around IT11–IT14; with
  calibration, IT7 was shown for PLA rings. Source: [euspen ICE26126](https://www.euspen.eu/knowledge-base/ICE26126.pdf)

### Inferences
- The NIST and ISO artifacts are built for CMM inspection and include 3D features (ramps, staircases) that a flatbed
  cannot measure directly. TrueToSize could follow their measurement logic (form, orientation, size, location) on a
  planar artifact: a "2.5D NIST plate" with pins and holes on concentric circles, straight edges in several directions,
  a ladder of sizes for regression, and a staircase laid on its side for Z.
- The 21 µm scanner pixel with sub-pixel edge fitting sits between a caliper (10 µm resolution, about 14 µm U95 in
  practice) and a CMM (about 2 µm). It is enough to reach the IT8–IT9 range on desktop parts, provided the scanner is
  calibrated against a reference.

### Gaps
- The full ISO/ASTM 52902 text (feature dimensions, pin and hole sizes) is not accessible.
- The numeric results of the PMC8427264 dataset and the PMC9706623 review were not extracted.

## Cross-cutting: recommended order and dependencies (from sources plus inference)

Steps 1, 3 and 4 below are sourced; the ordering as a whole is inference.

1. Tune the filament first: temperature, flow, retraction, pressure advance. Sources:
   [CNC Kitchen](https://www.cnckitchen.com/blog/calibration-cubes-are-bad-this-is-how-you-calibrate-your-3d-printer),
   [Ellis](https://ellis3dp.com/Print-Tuning-Guide/articles/misconceptions.html)
2. Skew, once per machine (independent of material).
3. Scale and shrinkage for each material (slope).
4. Contour and hole offsets (intercepts), after shrinkage. Sources:
   [Kingroon](https://kingroon.com/blogs/3d-print-101/understanding-orca-slicer-hole-compensation),
   [Orca](https://www.orcaslicer.com/wiki/calibration/tolerance_calib)
5. Elephant foot (first-layer outline against the nominal one).
6. Verify with a fit test.

Flow, the extrusion multiplier, is deliberately not used to correct size.

Flatbed measurability summary (inference):

| Item | Flatbed scan | Why |
|---|---|---|
| Outer size, scale and offset | yes | 2D outlines at 21 µm/px, sub-pixel edges |
| Holes, polyholes | yes | full outline, roundness, seam position |
| XY skew | yes | edge angles resolve about 0.01° over 100 mm |
| Corner bulge | yes | residual of fitted edges at the corners |
| Elephant foot | yes, two scans | first-layer outline against the top-layer outline |
| XY shrinkage | yes | slope across sizes, per material |
| Z, Z shrinkage, XZ and YZ skew | only from a side profile | the part must lie on its side |
| Fits | partly | predicted from outlines, not a functional check |
| Overhang and bridge sag | only from a side profile | relative only, from photometric stereo |
| Warping | partly | relative curvature; absolute lift needs a side view |
