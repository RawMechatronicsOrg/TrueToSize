#!/usr/bin/env python3
"""Ripple in the line width after speeding up, from the pressure advance lines (pa.npz of score_pa.py).

    python ripple_pa.py SCANS_DIR PLAN.json

The lines lie along X, so this is the X axis shaking along its own way. One speed cannot tell a resonance
from a belt tooth: the wave has to be compared with a second print at another speed (pa_lines.py --fast).
"""
import json
import sys
from pathlib import Path

import numpy as np

from ringing import fit


def main():
    folder, plan = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
    z = np.load(folder / "pa.npz")
    W, s, pa, rep = z["width"], z["s"], z["pa"], z["repeat"]
    first = plan["lines"][0]
    x, v, acc = np.abs(np.array(first["x"]) - first["x"][0]), first["speed"], plan["accel"]
    ups = [(x[i], v[i - 1], v[i]) for i in range(1, len(v)) if v[i] > v[i - 1]]
    best = float(np.mean([np.interp(0, z["extra"][rep == r].mean(1)[np.argsort(pa[rep == r])], np.sort(pa[rep == r])) for r in np.unique(rep)]))
    freqs, zetas = np.arange(20, 90, 0.5), np.array([0.02, 0.03, 0.05, 0.07, 0.1, 0.14, 0.2])

    def wave(at, v0, v1, lines):
        m = (s > at) & (s < at + 18)
        d = s[m] - at
        ramp = (v1 * v1 - v0 * v0) / 2 / acc
        t = np.where(d < ramp, (np.sqrt(v0 * v0 + 2 * acc * np.minimum(d, ramp)) - v0) / acc, (v1 - v0) / acc + (d - ramp) / v1)
        u = np.arange(0.022, min(0.2, t[-1]), 0.0005)
        y = np.interp(u, t, np.median(W[lines][:, m], 0))
        y = y - np.polyval(np.polyfit(u, y, 3), u)
        return u, y / y.std()

    def report(name, lines):
        w = [wave(*c, lines) for c in ups]
        f, damp, share, _ = fit([q[0] for q in w], [q[1] for q in w], freqs, zetas)
        print(f"{name}: {f:.1f} Hz, damping {damp:.2f}, explains {100 * share:.0f} %; wave {ups[0][2] / f:.2f} mm at {ups[0][2]:.0f} mm/s")

    near = np.abs(pa - best) <= 0.0225
    report(f"lines within 0.0225 of PA {best:.3f}", near)
    for r in np.unique(rep):
        report(f"   repeat {r + 1}", near & (rep == r))


if __name__ == "__main__":
    main()
