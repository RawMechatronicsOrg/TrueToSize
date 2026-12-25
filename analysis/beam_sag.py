#!/usr/bin/env python3
"""Height of the nozzle along X, from the width of slow lines in runs of max_flow_lines.py.

    python beam_sag.py PLAN.json RUN_DIR [RUN_DIR ...]      needs width.npz in each, writes beam_sag.png in the last

The same amount of plastic makes a wider line under a lower nozzle. Heights are relative to the middle of
the bed, where Z is homed. The last line printed is ready for [axis_twist_compensation] in Klipper.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from line_width import section


def height(w, area):
    h = np.linspace(0.05, 0.6, 5501)
    return h[np.abs(section(w, h) - area).argmin()]


def main():
    plan, runs = json.loads(Path(sys.argv[1]).read_text()), [Path(p) for p in sys.argv[2:]]
    xs = [p[0] for p in plan["plate_polygon"]]
    middle, start = (min(xs) + max(xs)) / 2, min(l["x_start"] for l in plan["lines"])
    fig, ax = plt.subplots(figsize=(9, 4.8))
    at = np.arange(50, 191, 14)
    every = []
    for run in runs:
        z = np.load(run / "width.npz")
        g = np.array([w if i % 2 == 0 else w[::-1] for i, w in enumerate(z["width"])])[z["flow"] <= 8]
        m, x = np.median(g, 0), start + z["s"]
        area = section(np.median(m[np.abs(x - middle) < 8]), plan["layer"])
        h = np.array([1000 * (height(np.median(m[np.abs(x - b) < 7]), area) - plan["layer"]) for b in at])
        every.append(h)
        print(f"{run.name}: " + " ".join(f"{v:+.0f}" for v in h) + " um")
        ax.plot(at, h, "o-", label=run.name)
    mean = np.mean(every, 0)
    print("X:    " + " ".join(f"{v:.0f}" for v in at) + "\nmean: " + " ".join(f"{v:+.0f}" for v in mean) + " um")
    points = np.linspace(50, 190, 8)
    z = np.interp(points, at, -mean / 1000)
    print("compensation_start_x: 50\ncompensation_end_x: 190\nz_compensations: " + ", ".join(f"{v:.3f}" for v in np.where(np.abs(z) < 0.01, 0, z)))
    ax.axhline(0, color="k", lw=0.8)
    ax.set_xlabel("X, mm")
    ax.set_ylabel("nozzle height against the middle, um")
    ax.set_title("The nozzle runs lower on the right, where the beam has no Z screw")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(runs[-1] / "beam_sag.png", dpi=100)


if __name__ == "__main__":
    main()
