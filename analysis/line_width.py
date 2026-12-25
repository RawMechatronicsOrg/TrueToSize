#!/usr/bin/env python3
"""Width along every line of the maximum flow test, from one scan with the lines along the carriage.

The nozzle sets the height of a line, so its width tells how much plastic came out. Widths are
turned into cross-sections (a rectangle with round sides) and compared with the G-code.

    python line_width.py SCANS_DIR PLAN.json GCODE      needs SCANS_DIR/plate.png (front edge down)
                                                        and frame.json (four frame corners, px)
"""
import json
import re
import sys
from pathlib import Path

import cv2
import numpy as np

MM = 1200 / 25.4
HALF = 0.62  # mm looked at on each side of a line; the next line is 1.4 mm away
FILAMENT_AREA = np.pi * 0.875 ** 2


def section(w, h):
    """Cross-section of a line; below the height it is taken as round."""
    return np.where(w > h, (w - h) * h + np.pi * h * h / 4, np.pi * w * w / 4)


def filament_starts(gcode):
    """Net filament position at the start of every test line, mm, and the length of one line's feed."""
    out, e, x, on = [], 0.0, None, False
    for l in open(gcode, encoding="ascii"):
        if l.startswith(";"):
            on = l.startswith(";LEVEL")
            continue
        m = re.match(r"G[01] (.*)", l.split(";")[0])
        if not m:
            continue
        p = {k: float(v) for k, v in re.findall(r"([XYZEF])(-?[\d.]+)", m[1])}
        if on and p.get("E", 0) > 0 and "X" in p and abs(p["X"] - x) > 50:
            out.append((e, p["E"]))
        e += p.get("E", 0.0)
        x = p.get("X", x)
    return out


def measure(folder, plan, skip):
    """Width along every line, mm, every 0.1 mm in the direction of printing, without skip mm at the ends."""
    img = cv2.GaussianBlur(cv2.imread(str(next(folder.glob("plate.*"))), 0).astype(np.float32), (0, 0), sigmaX=3, sigmaY=0.8)
    xs, ys = zip(*plan["plate_polygon"])
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    corners = np.float32(json.loads((folder / "frame.json").read_text()))  # BL, TL, TR, BR
    A = cv2.estimateAffine2D(np.float32([[x0, y0], [x0, y1], [x1, y1], [x1, y0]]), corners)[0]
    print("scale px/mm", np.linalg.svd(A[:, :2])[1].round(3), "nominal", round(MM, 3))
    s = np.arange(skip, abs(plan["lines"][0]["x_end"] - plan["lines"][0]["x_start"]) - skip, 0.1)
    off = np.arange(-0.95, 0.951, 0.01)

    def strip(l, shift):
        x = l["x_start"] + np.sign(l["x_end"] - l["x_start"]) * s
        X, O = np.meshgrid(x, off)
        Y = l["y"] + O + shift
        return cv2.remap(img, (A[0, 0] * X + A[0, 1] * Y + A[0, 2]).astype(np.float32), (A[1, 0] * X + A[1, 1] * Y + A[1, 2]).astype(np.float32), cv2.INTER_LINEAR), x

    # the corners are read by hand: find how far the lines really lie from the plan, as a smooth map
    pts = []
    kernel = (np.abs(off) < 0.28).astype(np.float32) - (np.abs(off) >= 0.28) * (np.abs(off) < 0.5) * 0.28 / 0.22
    for l in plan["lines"]:
        a, x = strip(l, np.zeros(len(s)))
        for c in range(100, len(s) - 100, 100):
            p = a[:, c - 50:c + 50].mean(1)
            k = np.array([np.sum(np.interp(off - d, off, kernel) * p) for d in np.arange(-0.5, 0.51, 0.02)])
            pts.append((x[c], l["y"], np.arange(-0.5, 0.51, 0.02)[k.argmax()], k.max()))
    pts = np.array(pts)
    basis = lambda x, y: np.stack([np.ones_like(x), x / 100, y / 100, x * y / 1e4, (x / 100) ** 2, (y / 100) ** 2, (x / 100) ** 3], -1)
    keep = pts[:, 3] > np.median(pts[:, 3]) * 0.6
    for _ in range(5):
        C = np.linalg.lstsq(basis(pts[keep, 0], pts[keep, 1]), pts[keep, 2], rcond=None)[0]
        r = np.abs(basis(pts[:, 0], pts[:, 1]) @ C - pts[:, 2])
        keep = r < max(0.04, 2.5 * np.median(r[keep]))
    print(f"line positions: {keep.mean():.0%} of samples fit, median miss {np.median(r[keep]) * 1000:.0f} um")

    W = np.zeros((len(plan["lines"]), len(s)), np.float32)
    level = []
    strips = []
    for l in plan["lines"]:
        x = l["x_start"] + np.sign(l["x_end"] - l["x_start"]) * s
        a, _ = strip(l, basis(x, np.full(len(x), l["y"])) @ C)
        strips.append(a)
        level.append(np.median(a[np.abs(off) < 0.12]))
    plastic = float(np.median(level))
    sides = (np.abs(off) > 0.5) & (np.abs(off) < 0.68)
    for i, a in enumerate(strips):
        back = cv2.blur(np.median(a[sides], 0)[None], (41, 1))[0]
        cut = (back + plastic) / 2
        on = a > cut
        mid = len(off) // 2
        for c in range(len(s)):
            q = on[:, c]
            near = np.flatnonzero(q[mid - 15:mid + 16])
            if len(near) == 0:
                continue
            j = mid - 15 + near[np.abs(near - 15).argmin()]
            lo, hi = j, j
            while lo > 0 and q[lo - 1]:
                lo -= 1
            while hi < len(off) - 1 and q[hi + 1]:
                hi += 1
            v, t = a[:, c], cut[c]
            f0 = (v[lo] - t) / max(v[lo] - v[lo - 1], 1e-3) if lo > 0 else 0
            f1 = (v[hi] - t) / max(v[hi] - v[hi + 1], 1e-3) if hi < len(off) - 1 else 0
            W[i, c] = (hi - lo + f0 + f1) * 0.01
    print(f"plastic grey {plastic:.0f}")
    return W, s


def main():
    folder, plan = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
    W, s = measure(folder, plan, plan["skip_ends"])
    E = filament_starts(sys.argv[3])
    assert len(E) == len(plan["lines"])
    h = plan["layer"]
    slow = np.array([l["flow_mm3_s"] <= 8 for l in plan["lines"]])
    print(f"width of the slow lines: median {np.median(W[slow]):.3f} mm, planned {plan['width']}")
    ratio = section(W, h) / section(np.median(W[slow]), h)
    e = np.array([E[i][0] + E[i][1] * s / 160.0 for i in range(len(E))])
    np.savez(folder / "width.npz", width=W, ratio=ratio, e=e, s=s, temp=[l["temp"] for l in plan["lines"]], flow=[l["flow_mm3_s"] for l in plan["lines"]])
    T, F = np.array([l["temp"] for l in plan["lines"]]), np.array([l["flow_mm3_s"] for l in plan["lines"]])
    print("plastic delivered, % of the slow lines: median | 10 % worst | share of length under 80 %")
    for t in sorted(set(T)):
        for f in sorted(set(F)):
            r = ratio[(T == t) & (F == f)]
            print(f"{t} C {f:>4g}: {100 * np.median(r):5.0f} | {100 * np.percentile(r, 10):4.0f} | {100 * (r < 0.8).mean():4.0f}   per line under 80 %: " + " ".join(f"{100 * (q < 0.8).mean():3.0f}" for q in r)
                  + f"   width {np.median(W[(T == t) & (F == f)]):.3f}")


if __name__ == "__main__":
    main()
