#!/usr/bin/env python3
"""Two runs of max_flow_lines.py side by side, for example before and after a repair.

    python compare_runs.py BEFORE_DIR AFTER_DIR OUT.png [before after]      needs width.npz in both

The slow change along X that comes from an uneven bed is taken out, so what is left belongs to the feed.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def load(folder):
    z = np.load(Path(folder) / "width.npz")
    ratio, temp, flow = z["ratio"], z["temp"], z["flow"]
    g = np.array([q if i % 2 == 0 else q[::-1] for i, q in enumerate(ratio)])
    for t in np.unique(temp):
        m = temp == t
        shape = np.median(g[m] / np.median(g[m], 1, keepdims=True), 0)
        g[m] = g[m] / np.convolve(np.pad(shape, 50, "edge"), np.ones(101) / 101, "valid")
        g[m] = g[m] / np.median(g[m & (flow <= 8)])
    return 100 * g, temp, flow


def main():
    names = sys.argv[4:6] or ["before", "after"]
    runs = [load(p) for p in sys.argv[1:3]]
    fig, ax = plt.subplots(1, 3, figsize=(18, 8))
    for a, (g, temp, flow), name in zip(ax, runs, names):
        a.imshow(g, aspect="auto", cmap="RdYlGn", vmin=30, vmax=110, origin="lower", extent=(10, 150, 0, len(g)), interpolation="nearest")
        a.set_title(f"{name}: plastic that came out, %", fontsize=13)
        a.set_yticks([])
        a.set_xlabel("along the line, mm")
        for i in range(0, len(g), 4):
            a.text(8, i + 2, f"{flow[i]:g}", ha="right", va="center", fontsize=9)
            a.axhline(i, color="w", lw=0.8)
        for t in np.unique(temp):
            rows = np.flatnonzero(temp == t)
            a.text(152, rows.mean(), f"{t} °C", rotation=90, va="center")
            a.axhline(rows.min(), color="k", lw=2.5)
    ax[0].set_ylabel("flow, mm³/s", labelpad=26)
    for (g, temp, flow), style, name in zip(runs, ("--", "-"), names):
        for t, color in zip(np.unique(temp), ("#3b78c4", "#e0682e")):
            f = np.unique(flow)
            ax[2].plot(f, [np.percentile(g[(temp == t) & (flow == q)], 10) for q in f], style, color=color, marker="o", lw=2.2, label=f"{t} °C, {name}")
    ax[2].set_ylim(0, 110)
    ax[2].grid(alpha=0.3)
    ax[2].legend(loc="lower left")
    ax[2].set_xlabel("commanded flow, mm³/s")
    ax[2].set_title("Weak places: a tenth of the length is below this, %", fontsize=13)
    fig.tight_layout()
    fig.savefig(sys.argv[3], dpi=85)


if __name__ == "__main__":
    main()
