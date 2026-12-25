#!/usr/bin/env python3
"""Score every printed line of the temperature x flow plate from the registered scans.

Uses the two scans whose light runs along the lines (90 and 270 degrees). There a sound line is an
even grey, while a missing or starved line shows the ribs of the base, or beads and dark gaps. So
the measure is how much the brightness changes along the line, relative to its mean.
The threshold sits between the strips of bare base beside the bands and the best printed lines.

    python score_lines.py SCANS_DIR PLAN.json PLATE.gcode      writes SCANS_DIR/lines.csv
"""
import csv
import json
import re
import sys
from pathlib import Path

import cv2
import numpy as np

from register import PX, to_px


def filament_at_lines(gcode):
    """Net filament position, mm, at the start and the end of each band line, in print order."""
    out, e, x, band = [], 0.0, None, False
    for l in open(gcode, encoding="ascii"):
        if l.startswith(";"):
            band = l.startswith(";BAND")
            continue
        m = re.match(r"G[01] (.*)", l.split(";")[0])
        if not m:
            band = band and not l.startswith("SET_")
            continue
        p = {k: float(v) for k, v in re.findall(r"([XYZEF])(-?[\d.]+)", m[1])}
        start = e
        e += p.get("E", 0.0)
        if band and p.get("E", 0) > 0 and "X" in p and abs(p["X"] - x) > 5:
            out.append((start, e))
        x = p.get("X", x)
    return out


def main():
    folder, plan = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
    z = np.load(folder / "registered.npz")
    sd = []
    for k in ("090", "270"):
        a = z["r" + k].astype(np.float32)
        a = cv2.GaussianBlur(a, (0, 0), 1.0)
        n = (int(1.5 * PX) | 1, 1)  # 1.5 mm along the line: three ribs of the base
        m = cv2.blur(a, n)
        sd.append(np.sqrt(np.maximum(cv2.blur(a * a, n) - m * m, 0)) / m)
    rough = np.mean(sd, 0)
    pitch, w = plan["line_pitch"], plan["width"]
    n_lines = round((plan["blocks"][0]["bands"][0]["y"][1] - plan["blocks"][0]["bands"][0]["y"][0] - w) / pitch) + 1

    def track(x, y, dy):
        """Roughness along one line, median over the middle 0.2 mm of its width."""
        (c0, c1), r = to_px(plan, x, [0, 0])[0], to_px(plan, 0, y + dy)[1]
        rows = np.round(np.arange(r - 0.1 * PX, r + 0.1 * PX + 1)).astype(int)
        return np.median(rough[rows, int(c0):int(c1)], axis=0)

    bands = [(b["temp"], q) for b in plan["blocks"] for q in b["bands"]]
    line_ys = lambda q: q["y"][0] + w / 2 + pitch * np.arange(n_lines)
    # the corners were read by hand: find the shift in y at which the slowest bands look best
    dys = np.arange(-0.6, 0.61, 0.02)
    slow = [q for _, q in bands if q["flow_mm3_s"] <= 6]
    cost = [np.mean([track(q["score_x"], y, d).mean() for q in slow for y in line_ys(q)]) for d in dys]
    dy = dys[int(np.argmin(cost))]
    good = np.concatenate([track(q["score_x"], y, dy) for q in slow for y in line_ys(q)[2:-2]])
    bare = np.concatenate([track(q["score_x"], q["y"][1] + 0.5, dy) for _, q in bands[:-1] if q is not bands[-1][1]])
    limit = float(np.sqrt(np.median(good) * np.median(bare)))
    print(f"shift in y {dy:+.2f} mm; roughness: sound line {np.median(good):.4f}, bare base {np.median(bare):.4f}, limit {limit:.4f}")

    e = filament_at_lines(sys.argv[3])
    assert len(e) == len(bands) * n_lines, (len(e), len(bands), n_lines)
    rows = []
    for i, (temp, q) in enumerate(bands):
        for k, y in enumerate(line_ys(q)):
            t = track(q["score_x"], y, dy)
            rows.append({"temp": temp, "flow": q["flow_mm3_s"], "line": k, "bad": round(float((t > limit).mean()), 3),
                         "rough": round(float(t.mean()), 5), "e_mid": round(sum(e[i * n_lines + k]) / 2, 2)})
    with open(folder / "lines.csv", "w", newline="") as f:
        c = csv.DictWriter(f, rows[0].keys())
        c.writeheader()
        c.writerows(rows)

    flows = sorted({r["flow"] for r in rows})
    temps = sorted({r["temp"] for r in rows})
    print("bad share of line length, %, all lines / without the first 4")
    print("temp  " + "".join(f"{f:>10g}" for f in flows))
    for t in temps:
        cell = lambda f, s: 100 * np.mean([r["bad"] for r in rows if r["temp"] == t and r["flow"] == f and r["line"] >= s])
        print(f"{t}   " + "".join(f"{cell(f, 0):6.0f}/{cell(f, 4):<3.0f}" for f in flows))
    print("bad share of each line, % (rows: temp, flow; columns: line 1..n in print order)")
    for t in temps:
        for f in flows:
            print(f"{t} {f:>4g} " + "".join(f"{100 * r['bad']:4.0f}" for r in rows if r["temp"] == t and r["flow"] == f))


if __name__ == "__main__":
    main()
