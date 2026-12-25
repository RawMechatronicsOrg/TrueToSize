#!/usr/bin/env python3
"""Compare the flow tiles of combo_sheet.py: how deep the grooves between the lines are, and what is rough.

    python flow_tiles.py SCANS_DIR PLAN.json      writes SCANS_DIR/tiles.png

The top lines run at 45 degrees. Averaging the middle of a tile along them leaves the pattern across the lines.
Too little plastic leaves dark grooves at every line; too much pushes ridges up and makes the surface uneven
along the lines as well.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

from ringing import frame_map

PX = 40  # per mm


def main():
    folder, plan = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
    f = plan["flow"]
    pitch = f["width"] - f["layer"] * (1 - np.pi / 4)
    scans = [k for k in ("000", "090", "270") if (folder / f"plate{k}.png").exists()]
    rows = []
    for t in sorted(f["tiles"], key=lambda q: q["flow"]):
        marks, show = [], []
        for k in scans:
            img = VIEW.setdefault(k, (cv2.imread(str(folder / f"plate{k}.png"), 0).astype(np.float32), frame_map(plan, json.loads((folder / f"frame{k}.json").read_text()))))
            a, A = img
            cx, cy, r = t["x"] + f["size"] / 2, t["y"] + f["size"] / 2, 6.0
            u, v = np.meshgrid(np.arange(-r, r, 1 / PX), np.arange(-r, r, 1 / PX))
            c = np.sqrt(0.5)
            X, Y = cx + (u - v) * c, cy + (u + v) * c  # u along the lines of the top layer
            q = cv2.remap(a, (A[0, 0] * X + A[0, 1] * Y + A[0, 2]).astype(np.float32), (A[1, 0] * X + A[1, 1] * Y + A[1, 2]).astype(np.float32), cv2.INTER_AREA)
            q = q / cv2.GaussianBlur(q, (0, 0), 2 * PX)
            ok = np.abs(u) + np.abs(v) < 8.4
            across = np.array([q[i][ok[i]].mean() for i in range(len(q))])
            fr = np.abs(np.fft.rfft((across - across.mean()) * np.hanning(len(across)), 8192)) / (len(across) / 4)
            hz = np.fft.rfftfreq(8192, 1 / PX)
            line = fr[np.abs(hz - 1 / pitch) < 0.12 / pitch].max()
            fine = cv2.GaussianBlur(q, (0, 0), 1.5)
            along = np.sqrt(np.mean(((fine - cv2.blur(fine, (1, 3)) * 0 - cv2.GaussianBlur(fine, (0, 0), sigmaX=1.0 * PX, sigmaY=0.01)) ** 2)[ok]))
            dark = float((fine[ok] < 0.80).mean())
            marks.append((100 * line, 100 * along, 100 * dark))
            show.append(np.clip(q[80:400, 80:400] * 125, 0, 255).astype(np.uint8))
        m = np.mean(marks, 0)
        print(f"flow {t['flow']:.3f}: groove pattern {m[0]:5.2f} %, unevenness along the lines {m[1]:5.2f} %, dark spots {m[2]:5.2f} %   by scan: " + " ".join(f"{q[0]:.1f}/{q[1]:.1f}" for q in marks))
        strip = np.hstack(show)
        cv2.putText(strip, f"{t['flow']:g}", (8, 40), 0, 1.2, 255, 3)
        rows.append(strip)
    n = 3
    cv2.imwrite(str(folder / "tiles.png"), np.hstack([np.vstack(rows[i:i + n]) for i in range(0, len(rows), n)]))


VIEW = {}
if __name__ == "__main__":
    main()
