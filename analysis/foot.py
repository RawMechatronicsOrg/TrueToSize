#!/usr/bin/env python3
"""Size of the elephant foot on foot_comb.py's teeth, from a scan of the soles and one of a side.

    python foot.py SOLES.png SIDE.png PLAN.json

Both scans at 1200 dpi with the comb across the scanner, so that the teeth's length lies along the
sensor. In SIDE the teeth point up. The edge of a tooth is where the brightness changes most.
"""
import json
import sys

import cv2
import numpy as np

MM = 1200 / 25.4


def straighten(a, slope):
    h, w = a.shape
    M = np.float32([[1, 0, 0], [slope, 1, -slope * w / 2]])
    return cv2.warpAffine(a, M, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)


def edge(p, guess, reach):
    """Position of the steepest change of a row of brightness near guess, px."""
    g = np.abs(np.gradient(cv2.GaussianBlur(p[None].astype(np.float32), (0, 0), 2.0)[0]))
    lo, hi = max(int(guess - reach), 1), min(int(guess + reach), len(p) - 2)
    i = lo + int(g[lo:hi].argmax())
    d = g[i - 1] - 2 * g[i] + g[i + 1]
    return i + (0.5 * (g[i - 1] - g[i + 1]) / d if d < 0 else 0), float(g[i])


def comb_start(row_profile, teeth):
    """Shift of the plan that puts most tooth edges on real edges."""
    g = np.abs(np.gradient(cv2.GaussianBlur(row_profile[None].astype(np.float32), (0, 0), 6.0)[0]))
    marks = np.array([v for t in teeth for v in t]) * MM
    best = max(range(0, int(len(g) - marks[-1] - 1)), key=lambda s: np.minimum(g[(marks + s).astype(int)], np.percentile(g, 97)).sum())
    return best


def main():
    soles, side, plan = cv2.imread(sys.argv[1], 0), cv2.imread(sys.argv[2], 0), json.load(open(sys.argv[3]))
    teeth = [[v - plan["x0"] for v in t["x"]] for t in plan["teeth"]]
    L = teeth[0][1] - teeth[0][0]

    def tilt(a, up):
        """Slope of the comb from the upper edge of its teeth."""
        s = comb_start(a[int(up[0]):int(up[1])].mean(0), teeth)
        xs, ys = [], []
        for t in teeth:
            c = int(s + (t[0] + t[1]) / 2 * MM)
            col = a[:, c - 120:c + 120].mean(1)
            g = np.gradient(cv2.GaussianBlur(col[None].astype(np.float32), (0, 0), 2)[0])
            xs.append(c)
            ys.append(int(g[:int(up[1])].argmax()))
        k = np.polyfit(xs, ys, 1)[0]
        return k, s, xs, ys

    out = []
    k, s, xs, ys = tilt(soles, (soles.shape[0] * 0.38, soles.shape[0] * 0.62))
    flat = straighten(soles, k)
    mid = int(np.median([y - k * (x - soles.shape[1] / 2) for x, y in zip(xs, ys)]) + plan["size"][1] / 2 * MM)
    print(f"soles: tilt {np.degrees(np.arctan(k)):+.2f} deg, tooth middle at row {mid}")
    for t in teeth:
        w = []
        for r in range(mid - 70, mid + 71, 10):
            p = flat[r - 5:r + 6].mean(0)
            a, b = edge(p, s + t[0] * MM, 35), edge(p, s + t[1] * MM, 35)
            w.append((a[0], b[0]))
        out.append(np.median(np.array(w), 0))
    _, s2, xs, ys = tilt(side, (side.shape[0] * 0.33, side.shape[0] * 0.45))
    h, layers = plan["layer"], plan["tooth_layers"]
    print("tooth  nozzle inset | sole length | wall length | foot per side: measured, without the inset")
    rows = []
    for i, (t, top) in enumerate(zip(teeth, ys)):
        # Near the beam the gaps between the teeth are in deep shadow, so the wall stands out as a step
        # from black to grey; higher up the lid behind is as bright as the plastic.
        w = []
        for n in np.arange(13.5, layers - 1, 0.5):
            r = int(round(top + n * h * MM))
            q = cv2.GaussianBlur(side[r - 5:r + 6].mean(0)[None].astype(np.float32), (0, 0), 1.5)[0]
            c = int(s2 + (t[0] + t[1]) / 2 * MM)
            grey = np.median(q[c - 150:c + 150])
            sides = []
            for way in (-1, 1):
                x = c + way * int((L / 2 + 0.9) * MM)
                if not 0 <= x < len(q) or q[x] > 0.55 * grey:
                    break  # an outer end of the comb, or too bright behind
                cut = (q[x] + grey) / 2
                while q[x] < cut:
                    x -= way
                sides.append(x + way * (q[x] - cut) / max(q[x] - q[x + way], 1e-3))
            if len(sides) == 2:
                w.append((sides[1] - sides[0]) / MM)
        rows.append((np.median(w) if len(w) > 3 else np.nan, np.std(w) if w else np.nan, len(w)))
    usual = np.nanmedian([r[0] for r in rows])
    for i, (wall, spread, n) in enumerate(rows):
        sole = (out[i][1] - out[i][0]) / MM
        q = plan["teeth"][i]
        foot = (sole - usual) / 2
        print(f"{i + 1}     {q['nozzle_shift']:+.2f}  {q['inset']:.1f} | {sole:.3f} | {wall:.3f} (+-{spread:.3f}, {n} rows) | {foot:+.3f}, {foot + q['inset']:+.3f}")
    print(f"usual wall {usual:.3f} mm, planned {L:g}")


if __name__ == "__main__":
    main()
