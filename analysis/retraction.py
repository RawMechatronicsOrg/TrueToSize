#!/usr/bin/env python3
"""Strings between the dashes of combo_sheet.py, and how the dashes start and end, for every retraction length.

    python retraction.py SCANS_DIR PLAN.json
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

from ringing import frame_map, lay_out


def main():
    folder, plan = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
    r = plan["retraction"]
    views = []
    for k in ("270", "090", "000"):
        if (folder / f"plate{k}.png").exists():
            views.append((k, cv2.imread(str(folder / f"plate{k}.png"), 0).astype(np.float32), frame_map(plan, json.loads((folder / f"frame{k}.json").read_text()))))
    right, up = np.array([1.0, 0.0]), np.array([0.0, 1.0])
    off = np.arange(-1.3, 1.301, 0.02)
    table = {}
    for row in r["rows"]:
        strings, start, end = [], [], []
        for j, x in enumerate(row["x"]):
            for k, img, A in views[:2]:
                # the dash itself tells where the row really lies
                s = np.arange(x + 2, x + r["dash"] - 2, 0.05)
                q = lay_out(img, A, np.array([0.0, row["y"]]), right, up, s, off)
                g = cv2.GaussianBlur(np.median(q, 1)[None], (0, 0), 2)[0]
                d = np.convolve(g, np.ones(27) / 27, "same") - np.convolve(g, np.ones(61) / 61, "same")
                mid = np.flatnonzero(np.abs(off) < 0.45)
                y = row["y"] + off[mid[d[mid].argmax()]]
                if j + 1 < len(row["x"]):
                    s = np.arange(x + r["dash"] + 1.6, x + r["dash"] + r["jump"] - 1.2, 0.05)
                    q = lay_out(img, A, np.array([0.0, y]), right, up, s, off)
                    q = cv2.GaussianBlur(q - cv2.GaussianBlur(q, (0, 0), sigmaX=0.01, sigmaY=12), (0, 0), sigmaX=6, sigmaY=1.5)
                    noise = 1.48 * np.median(np.abs(q))
                    here = q[np.abs(off) < 0.3].max(0)
                    there = np.maximum(q[(off > 0.5) & (off < 1.1)].max(0), q[(off < -0.5) & (off > -1.1)].max(0))
                    strings.append((np.mean(here > 5 * noise), np.mean(there > 5 * noise), np.clip(here, 0, None).mean()))
        table.setdefault(row["pull"], []).append(np.mean(strings, 0))
    print("pull, mm | share of the gap with a string: row 1, row 2, mean | the same beside the rows (background) | brightness")
    for p in sorted(table):
        a = np.array(table[p])
        print(f"{p:7.1f}  | " + " ".join(f"{100 * v:4.0f}" for v in a[:, 0]) + f"  {100 * a[:, 0].mean():4.0f} | {100 * a[:, 1].mean():4.0f} | {a[:, 2].mean():5.2f}")


if __name__ == "__main__":
    main()
