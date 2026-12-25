#!/usr/bin/env python3
"""Best pressure advance from the slow - fast - slow lines of pa_lines.py.

At every change of speed the plastic too much or too little beside the change is summed up, mm3.
A pressure advance off by d puts d * (change of flow) too much plastic there when speeding up, and
as much too little when slowing down. So the sum grows along a straight line with the setting,
crosses zero at the right value, and its slope is known in advance: a check of the whole method.

    python score_pa.py SCANS_DIR PLAN.json      needs plate.png and frame.json, writes result.png
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from line_width import measure, section

SKIP, REACH, FAR = 3.0, 9.0, 12.0  # mm: line ends left out; summed on each side of a change; end of the steady part


def main():
    folder, plan = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
    W, s = measure(folder, plan, SKIP)
    h = plan["layer"]
    A = section(W, h)
    pa = np.array([l["pa"] for l in plan["lines"]])
    rep = np.array([l["repeat"] for l in plan["lines"]])
    x = np.abs(np.array(plan["lines"][0]["x"]) - plan["lines"][0]["x"][0])
    v = plan["lines"][0]["speed"]
    changes = [(x[i], v[i] - v[i - 1]) for i in range(1, len(v))]
    planned = (plan["width"] - h) * h + np.pi * h * h / 4
    step = planned * abs(changes[0][1])  # mm3/s

    extra = np.zeros((len(pa), len(changes)))
    for i, a in enumerate(A):
        for j, (at, dv) in enumerate(changes):
            d = s - at
            before = np.median(a[(d > -FAR) & (d < -REACH + 1)])
            after = np.median(a[(d < FAR) & (d > REACH - 1)])
            near = np.abs(d) <= REACH
            extra[i, j] = np.sum(a[near] - np.where(d[near] < 0, before, after)) * 0.1 * np.sign(dv)
    print("extra plastic at the changes, mm3 (up and down turned to one sign)")
    values = np.unique(pa)
    for p in values:
        print(f"PA {p:.3f}: " + "  ".join(f"{q:+.3f}" for q in extra[pa == p].mean(0)) + f"   mean {extra[pa == p].mean():+.3f}")

    def zero(m, cols=slice(None)):
        y = extra[m][:, cols].mean(1)
        k, c = np.polyfit(pa[m], y, 1)
        for _ in range(5):  # leave out lines spoiled by a speck
            r = np.abs(np.polyval((k, c), pa[m]) - y)
            ok = r < 3 * 1.48 * np.median(r) + 1e-6
            k, c = np.polyfit(pa[m][ok], y[ok], 1)
        return -c / k, k

    every = np.ones(len(pa), bool)
    best, slope = zero(every)
    parts = [zero(rep == r)[0] for r in np.unique(rep)]
    print(f"zero at PA {best:.4f}; slope {slope:.1f} mm3 per unit, expected {step:.1f}")
    print("each repeat alone: " + ", ".join(f"{p:.4f}" for p in parts))
    print("speeding up alone %.4f, slowing down alone %.4f" % (zero(every, [0, 2])[0], zero(every, [1, 3])[0]))
    low = pa <= 0.06
    print("only PA up to 0.06: %.4f, slope %.1f" % zero(low))
    uneven = np.array([np.mean([np.std(a[np.abs(s - at) < REACH] / np.median(a[np.abs(s - at) < FAR])) for at, _ in changes]) for a in A])
    print("unevenness around the changes, %: " + "  ".join(f"{p:.3f}:{100 * uneven[pa == p].mean():.1f}" for p in values))
    np.savez(folder / "pa.npz", width=W, s=s, pa=pa, repeat=rep, extra=extra)

    fig, (a, b) = plt.subplots(1, 2, figsize=(16, 7.5), gridspec_kw={"width_ratios": [1.25, 1]})
    for n, p in enumerate(values[::2]):
        w = np.median(W[pa == p], 0)
        a.plot(s, w + n * 0.35, color="#e0682e" if abs(p - best) <= 0.006 else "#3b4a6b", lw=1.6)
        a.text(s[-1] + 1.5, w[-60:].mean() + n * 0.35, f"PA {p:g}", va="center", fontsize=10)
    for i in range(1, len(x) - 2, 2):
        a.axvspan(x[i], x[i + 1], color="#f3d9c9", alpha=0.5, lw=0)
    a.set_yticks([])
    a.set_xlim(0, s[-1] + 14)
    a.set_xlabel("вдоль линии, мм (светлые полосы: 80 мм/с, между ними 20 мм/с)")
    a.set_title("Ширина линии при разном PA")
    y = extra.mean(1)
    b.axhline(0, color="k", lw=0.8)
    for r, m in zip(np.unique(rep), "osD"):
        b.plot(pa[rep == r], y[rep == r], m, ms=6, alpha=0.7, label=f"повтор {r + 1}")
    t = np.array([values[0], values[-1]])
    b.plot(t, slope * (t - best), color="#e0682e", lw=2.2, label="по измерениям")
    b.plot(t, step * (t - best), "--", color="#777777", lw=1.5, label="наклон по теории")
    b.axvline(best, color="#e0682e", lw=1, ls=":")
    b.set_title(f"Лишний пластик на смене скорости: ноль при PA {best:.3f}".replace(".", ","))
    b.set_xlabel("pressure advance")
    b.set_ylabel("мм³ на одну смену скорости")
    b.legend()
    b.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(folder / "result.png", dpi=95)


if __name__ == "__main__":
    main()
