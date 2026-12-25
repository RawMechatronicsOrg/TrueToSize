#!/usr/bin/env python3
"""Does the extruder feed unevenly with every turn of one of its parts?

Takes the delivered plastic along every line (width.npz from line_width.py), lays it out along the
filament instead of along the sheet, and looks for a repeating period. A period equal to the
filament moved by one turn of a part points at that part.

    python feed_rhythm.py SCANS_DIR [--turn 22.679] [--gear-ratio 5] [--min-flow 12]

--turn is rotation_distance of [extruder] in printer.cfg: one turn of the drive gear.
--min-flow leaves out the slow lines, where a slipping gear still copes.
"""
import argparse
from pathlib import Path

import numpy as np


def level(ratio, temp, flow):
    """Take out what depends on the place on the sheet (an uneven bed) and on the flow itself."""
    on_sheet = np.array([q if i % 2 == 0 else q[::-1] for i, q in enumerate(ratio)])
    for t in np.unique(temp):
        m = temp == t
        shape = np.median(on_sheet[m] / np.median(on_sheet[m], 1, keepdims=True), 0)
        on_sheet[m] /= np.convolve(np.pad(shape, 50, "edge"), np.ones(101) / 101, "valid")
        on_sheet[m] /= np.median(on_sheet[m & (flow == flow[m].min())])
    out = np.array([q if i % 2 == 0 else q[::-1] for i, q in enumerate(on_sheet)])
    return np.clip(out - np.median(out, 1, keepdims=True), -1, 0.5)


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("folder", type=Path)
    p.add_argument("--turn", type=float, default=22.679, help="filament per turn of the drive gear, mm")
    p.add_argument("--gear-ratio", type=float, default=5.0, help="motor turns per turn of the drive gear")
    p.add_argument("--min-flow", type=float, default=12.0, help="mm3/s")
    a = p.parse_args()

    z = np.load(a.folder / "width.npz")
    y = level(z["ratio"].astype(float), z["temp"], z["flow"])[:, ::5]
    fast = z["flow"] >= a.min_flow
    y, e = y[fast], z["e"][:, ::5][fast]
    swing = lambda period: 200 * abs((y * np.exp(2j * np.pi * e / period)).mean())  # +- %

    periods = 1 / np.linspace(1 / 45, 1 / 3, 3000)
    all_swings = np.array([swing(q) for q in periods])
    floor = np.percentile(all_swings, 95)
    best = periods[all_swings.argmax()]
    length = e.max() - e.min()
    print(f"{length / a.turn:.0f} turns of the drive gear; ordinary unevenness at any period: up to +-{floor:.1f} %")
    note = ""
    for name, period in (("line of the test, so the sheet and not the extruder", e[0, -1] - e[0, 0] + e[1, 0] - e[0, -1]), ("turn of the drive gear", a.turn), ("turn of the motor", a.turn / a.gear_ratio)):
        for k, part in ((0.5, "two "), (1, "one "), (2, "half a ")):
            if abs(best - period / k) < best ** 2 / length:
                note = f" = {part}{name}"
    print(f"strongest period {best:.2f} mm, +-{all_swings.max():.1f} %{note}")
    for name, period in (("drive gear", a.turn), ("motor", a.turn / a.gear_ratio)):
        s = swing(period)
        print(f"{name}: {period:.2f} mm per turn, +-{s:.1f} %" + ("   <-- stands out" if s > 2 * floor else ""))
    if swing(a.turn) > 2 * floor:
        phase = (e / a.turn) % 1
        turn = [100 * y[(phase >= i / 8) & (phase < (i + 1) / 8)].mean() for i in range(8)]
        print("feed by eighths of the drive gear's turn, % against the line's median: " + " ".join(f"{v:+.0f}" for v in turn))
        lost = -100 * y[y < -0.2].sum() / y.size
        print(f"plastic missing in the thin places: about {lost:.0f} % of all, or {lost / 100 * e.shape[0] * (e[0, -1] - e[0, 0]):.0f} mm of filament. "
              f"Had the motor lost these steps, the weak place would have wandered by as much")
        near = np.linspace(a.turn - a.turn ** 2 / length, a.turn + a.turn ** 2 / length, 201)
        off = near[np.argmax([swing(q) for q in near])] - a.turn
        print(f"it wandered by about {abs(off) / a.turn * length:.0f} mm: " + ("the motor keeps its steps, the filament slips in the gears"
              if abs(off) / a.turn * length < 0.3 * lost / 100 * e.shape[0] * (e[0, -1] - e[0, 0]) else "lost motor steps are possible"))


if __name__ == "__main__":
    main()
