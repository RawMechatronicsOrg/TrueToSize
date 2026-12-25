#!/usr/bin/env python3
"""Sharpen the four frame corners read roughly from a preview: fit a line to each side, take the crossings.

    python find_frame.py SCAN_DIR "x,y x,y x,y x,y"      corners of plate.png, px: front-left, back-left,
                                                         back-right, front-right (as if it were not cut)
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

folder = Path(sys.argv[1])
img = cv2.GaussianBlur(cv2.imread(str(next(folder.glob("plate.*"))), 0).astype(np.float32), (0, 0), 2)
rough = np.array([[float(v) for v in p.split(",")] for p in sys.argv[2].split()])
reach = np.arange(-45, 46)
ridge = np.exp(-(np.arange(-40, 41) / 12.0) ** 4)  # a bright line 0.6 mm wide on a darker ground
ridge -= ridge.mean()
sides = []
for i in range(4):
    a, b = rough[i], rough[(i + 1) % 4]
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array([-d[1], d[0]])
    pts = []
    for t in np.linspace(0.08, 0.90, 60):
        c = a + (b - a) * t
        o = np.arange(-90, 91)
        along = np.arange(-30, 31, 3)
        q = c + o[:, None, None] * n + along[None, :, None] * d
        p = cv2.remap(img, q[..., 0].astype(np.float32), q[..., 1].astype(np.float32), cv2.INTER_LINEAR).mean(1)
        s = np.correlate(p, ridge, "valid")
        pts.append(c + (s.argmax() - len(s) // 2) * n)
    pts = np.array(pts)
    keep = np.ones(len(pts), bool)
    for _ in range(6):
        m = pts[keep].mean(0)
        v = np.linalg.svd(pts[keep] - m)[2][0]
        r = np.abs((pts - m) @ np.array([-v[1], v[0]]))
        keep = r < max(2.0, 2.5 * np.median(r[keep]))
    print(f"side {i}: {keep.sum()}/60 points on the line, miss {np.median(r[keep]):.1f} px")
    sides.append((m, v))
out = []
for i in range(4):
    (p, u), (q, w) = sides[i - 1], sides[i]
    out.append((p + np.linalg.solve(np.stack([u, -w], 1), q - p)[0] * u).tolist())
json.dump(out, open(folder / "frame.json", "w"))
print("moved by, px:", np.linalg.norm(np.array(out) - rough, axis=1).round(1))
