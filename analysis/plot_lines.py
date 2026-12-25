#!/usr/bin/env python3
"""Picture of the line scores: the scan with starved lines marked, and the defects against the drive gear's turn.

    python plot_lines.py SCANS_DIR PLAN.json      writes SCANS_DIR/result.png
"""
import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from register import to_px

TURN = 22.679  # rotation_distance of the extruder: filament moved by one turn of the drive gear, mm

folder, plan = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
rows = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(folder / "lines.csv"))]
img = np.load(folder / "registered.npz")["r270"][::4, ::4]
fig, (a, b) = plt.subplots(1, 2, figsize=(16, 9), gridspec_kw={"width_ratios": [1.05, 1]})
a.imshow(img, cmap="gray", vmin=40, vmax=170)
for block in plan["blocks"]:
    for q in block["bands"]:
        for r in rows:
            if r["temp"] == block["temp"] and r["flow"] == q["flow_mm3_s"] and r["bad"] > 0.5:
                y = q["y"][0] + plan["width"] / 2 + plan["line_pitch"] * r["line"] + 0.34
                x, yy = to_px(plan, q["x"], [y, y])
                a.plot(x / 4, yy / 4, color="#ff4040", lw=1.3, alpha=0.75)
        x, yy = to_px(plan, [q["x"][0] - 0.6], [sum(q["y"]) / 2])
        a.text(x[0] / 4, yy[0] / 4, f"{q['flow_mm3_s']:g}", color="white", ha="right", va="center", fontsize=8)
    x, yy = to_px(plan, [sum(block["bands"][0]["x"]) / 2], [block["bands"][-1]["y"][1] + 2.2])
    a.text(x[0] / 4, yy[0] / 4, f"{block['temp']} °C", color="white", ha="center", va="center", fontsize=12, weight="bold")
a.set_title("Red: lines short of plastic over more than half of their length\nnumbers on the left: flow, mm³/s", fontsize=11)
a.axis("off")
phase = np.array([r["e_mid"] % TURN for r in rows]) / TURN * 360
bad = 100 * np.array([r["bad"] for r in rows])
flow = np.array([r["flow"] for r in rows])
edges = np.linspace(0, 360, 13)
mid = (edges[:-1] + edges[1:]) / 2
for sel, color, name in ((flow >= 12, "#e0682e", "12-18 mm³/s"), (flow <= 10, "#3b78c4", "4-10 mm³/s")):
    b.scatter(phase[sel], bad[sel], s=14, color=color, alpha=0.35, linewidths=0)
    b.plot(mid, [bad[sel & (phase >= p) & (phase < q)].mean() for p, q in zip(edges[:-1], edges[1:])], color=color, lw=2.5, label=f"mean, {name}")
b.set_xlim(0, 360)
b.set_xticks(range(0, 361, 45))
b.set_xlabel("angle of the extruder's drive gear, degrees (zero is arbitrary)")
b.set_ylabel("share of the line short of plastic, %")
b.set_title("One dot is one line: the faults gather in one part of the turn")
b.grid(alpha=0.3)
b.legend(loc="upper center")
fig.tight_layout()
fig.savefig(folder / "result.png", dpi=100)
