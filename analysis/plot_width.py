#!/usr/bin/env python3
"""Picture of the maximum flow test: delivered plastic along every line, and against the flow.

    python plot_width.py SCANS_DIR      needs width.npz from line_width.py, writes result.png
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

TURN = 22.679  # filament moved by one turn of the extruder's drive gear, mm
folder = Path(sys.argv[1])
z = np.load(folder / "width.npz")
ratio, e, temp, flow = z["ratio"], z["e"], z["temp"], z["flow"]
flows = sorted(set(flow))
phase = (e / TURN) % 1
sectors = np.floor(phase * 12)
fast = np.repeat((flow >= 12)[:, None], ratio.shape[1], 1)
q = np.array([np.median(ratio[fast & (sectors == i)]) for i in range(12)])
best = np.angle((q - q.mean()) @ np.exp(2j * np.pi * (np.arange(12) + 0.5) / 12)) / 2 / np.pi % 1
away = np.abs((phase - best + 0.5) % 1 - 0.5)

fig, (a, b) = plt.subplots(1, 2, figsize=(16, 8.5), gridspec_kw={"width_ratios": [1.25, 1]})
show = np.array([r if i % 2 == 0 else r[::-1] for i, r in enumerate(ratio)])
im = a.imshow(100 * show, aspect="auto", cmap="RdYlGn", vmin=30, vmax=110, origin="lower", extent=(10, 150, 0, len(show)), interpolation="nearest")
for i in range(0, len(show), 4):
    a.text(8, i + 2, f"{flow[i]:g}", ha="right", va="center", fontsize=9)
    a.axhline(i, color="white", lw=0.8)
a.axhline(40, color="black", lw=2.5)
a.text(153, 20, f"{temp[0]} °C", rotation=90, va="center", fontsize=13)
a.text(153, 60, f"{temp[-1]} °C", rotation=90, va="center", fontsize=13)
a.set_yticks([])
a.set_xlabel("вдоль линии, мм")
a.set_ylabel("расход, мм³/с (по 4 линии)", labelpad=28)
a.set_title("Сколько пластика вышло на самом деле")
fig.colorbar(im, ax=a, label="% от медленных линий", pad=0.07)
for t, color in ((245, "#3b78c4"), (255, "#e0682e")):
    for near, style, name in ((True, "-", "лучшая треть оборота"), (False, "--", "худшая треть оборота")):
        y = [100 * np.median(ratio[(temp == t) & (flow == f)][(away[(temp == t) & (flow == f)] < 1 / 6) if near else (away[(temp == t) & (flow == f)] > 1 / 3)]) for f in flows]
        b.plot(flows, y, style, color=color, marker="o", lw=2.2, label=f"{t} °C, {name}")
b.set_ylim(0, 120)
b.set_xticks(flows)
b.grid(alpha=0.3)
b.set_xlabel("заданный расход, мм³/с")
b.set_ylabel("вышло пластика, % (медиана)")
b.set_title("Сплошные: что может хотэнд. Штриховые: где проскальзывает экструдер")
b.legend(loc="lower left")
fig.tight_layout()
fig.savefig(folder / "result.png", dpi=95)
