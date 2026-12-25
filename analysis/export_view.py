#!/usr/bin/env python3
"""Write the relief and the line scores as files for viewer/index.html.

    python export_view.py SCANS_DIR PLAN.json VIEWER_DATA_DIR

height.png  height, (mm + 1) * 32000 as a 16-bit number split over red (high) and green (low), 0.1 mm grid
slope.png   red, green: slope along x and y, (s + 1) * 127.5; blue: brightness of the scans; 0.05 mm grid
plate.json  size, outline, bands and scored lines
"""
import csv
import json
import sys
from pathlib import Path

import cv2
import numpy as np

from register import PAD, PX, frame_size, to_px

SHIFT = 0.34  # mm, the plate against the hand-read corners, found by score_lines.py


def main():
    folder, plan, out = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()), Path(sys.argv[3])
    z = np.load(folder / "relief.npz")
    h, grey = z["height"], z["grey"]
    x0, x1, y0, y1 = frame_size(plan)
    size = (x1 - x0 + 2 * PAD, y1 - y0 + 2 * PAD)
    gaps = []  # bare base between the bands is height zero
    for b in plan["blocks"]:
        for q in b["bands"][:-1]:
            c = to_px(plan, [q["x"][0] + 8, q["x"][1] - 8], [0, 0])[0].astype(int)
            r = sorted(int(v) for v in to_px(plan, [0, 0], [q["y"][1] + 0.35 + SHIFT, q["y"][1] + 0.65 + SHIFT])[1])
            gaps.append(np.median(h[r[0]:r[1], c[0]:c[1]]))
    h = h - np.median(gaps)
    at = lambda a, step: cv2.resize(a, tuple(int(round(s / step)) for s in size), interpolation=cv2.INTER_AREA)
    n = np.clip((at(h, 0.1) + 1) * 32000, 0, 65535).astype(np.uint16)
    cv2.imwrite(str(out / "height.png"), np.dstack([np.zeros(n.shape, np.uint8), (n & 255).astype(np.uint8), (n >> 8).astype(np.uint8)]), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    s = [at(np.gradient(h, axis=1) * PX, 0.05), at(-np.gradient(h, axis=0) * PX, 0.05)]
    g = at(grey, 0.05)
    byte = lambda a: np.clip(a, 0, 255).round().astype(np.uint8)
    cv2.imwrite(str(out / "slope.png"), np.dstack([byte(g / np.percentile(g, 99.5) * 230), byte((s[1] + 1) * 127.5), byte((s[0] + 1) * 127.5)]), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    rows = list(csv.DictReader(open(folder / "lines.csv")))
    bands = []
    for b in plan["blocks"]:
        for q in b["bands"]:
            bad = [round(100 * float(r["bad"])) for r in rows if int(r["temp"]) == b["temp"] and float(r["flow"]) == q["flow_mm3_s"]]
            bands.append({"temp": b["temp"], "flow": q["flow_mm3_s"], "x": [round(v - x0, 2) for v in q["x"]],
                          "y": [round(v - y0 + SHIFT, 2) for v in q["y"]], "bad": bad})
    (out / "plate.json").write_text(json.dumps({
        "size": [round(x1 - x0, 2), round(y1 - y0, 2)], "pad": PAD, "layer": plan["layer"], "pitch": plan["line_pitch"], "width": plan["width"],
        "outline": [[round(x - x0, 2), round(y - y0, 2)] for x, y in plan["plate_polygon"]], "bands": bands}))
    print("height p1/p50/p99 mm", np.percentile(h[::7, ::7], [1, 50, 99]).round(3), {f.name: f.stat().st_size // 1024 for f in out.iterdir()})


if __name__ == "__main__":
    main()
