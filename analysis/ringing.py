#!/usr/bin/env python3
"""Resonance of the X and Y axes from the wavy legs after the corners of combo_sheet.py.

    python ringing.py SCANS_DIR PLAN.json      needs plate270.png, plate000.png and frame270.json, frame000.json

A leg is measured on the scan where it lies along the carriage, so its sideways waves are read along
the sensor. Distance from the corner is turned into time with the printer's acceleration, and one
damped wave is fitted to all speeds of an axis at once: a resonance keeps its frequency in time, a
belt tooth or a pulley keeps its length on the sheet.
"""
import json
import sys
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

STEP, SCV = 0.05, 5.0


def frame_map(plan, corners):
    xs, ys = zip(*plan["plate_polygon"])
    p = np.float32([[min(xs), min(ys)], [min(xs), max(ys)], [max(xs), max(ys)], [max(xs), min(ys)]])
    return cv2.estimateAffine2D(p, np.float32(corners))[0]


def lay_out(img, A, p, d, n, s, off):
    """The strip along a leg: rows across it at offsets off, columns along it at distances s."""
    X = p[0] + s[None] * d[0] + off[:, None] * n[0]
    Y = p[1] + s[None] * d[1] + off[:, None] * n[1]
    return cv2.remap(img, (A[0, 0] * X + A[0, 1] * Y + A[0, 2]).astype(np.float32), (A[1, 0] * X + A[1, 1] * Y + A[1, 2]).astype(np.float32), cv2.INTER_CUBIC)


def find_line(img, A, p, d, n, width):
    """How far the line really lies from the plan: where both of its edges are sharpest."""
    o = np.arange(-0.95, 0.951, 0.01)
    g = np.abs(np.gradient(cv2.GaussianBlur(np.median(lay_out(img, A, p, d, n, np.arange(8, 34, 0.1), o), 1)[None], (0, 0), 3)[0]))
    h = int(width / 2 / 0.01)
    mid = np.flatnonzero(np.abs(o) < 0.4)
    return float(o[max(mid, key=lambda i: min(g[i - h - 6:i - h + 7].max(), g[i + h - 6:i + h + 7].max()))])


def edge_match(img, A, p, d, n, s, width, side):
    """How well the edge of a line fits every sideways shift (rows, -0.22..0.22 mm) at every distance s."""
    off = np.arange(-0.75, 0.7505, 0.01)
    q = cv2.GaussianBlur(lay_out(img, A, p, d, n, s, off), (0, 0), sigmaX=4, sigmaY=3)
    g = np.gradient(q, axis=0)
    t = np.median(g[:, len(s) // 3:], 1)
    near = np.flatnonzero(np.abs(off - side * width / 2) < 0.12)
    at = near[np.abs(t[near]).argmax()]
    k = np.arange(-9, 10)
    t0 = t[at + k] / np.linalg.norm(t[at + k])
    return np.stack([(g[np.clip(at + k + j, 0, len(off) - 1)] * t0[:, None]).sum(0)
                     / (np.linalg.norm(g[np.clip(at + k + j, 0, len(off) - 1)], axis=0) + 3.0) for j in range(-22, 23)])


def follow(score, stiff=0.06):
    """Smoothest path through the best fits, mm."""
    m, n = score.shape
    cost = stiff * np.abs(np.arange(m)[:, None] - np.arange(m)[None])
    total, back = score[:, 0].copy(), np.zeros((n, m), int)
    for i in range(1, n):
        c = total[None] - cost
        back[i] = c.argmax(1)
        total = score[:, i] + c.max(1)
    path = [int(total.argmax())]
    for i in range(n - 1, 0, -1):
        path.append(back[i][path[-1]])
    i = np.clip(np.array(path[::-1]), 1, m - 2)
    r = np.arange(n)
    y0, y1, y2 = score[i - 1, r], score[i, r], score[i + 1, r]
    return (i - m // 2 + np.clip(0.5 * (y0 - y2) / np.minimum(y0 - 2 * y1 + y2, -1e-9), -0.5, 0.5)) * 0.01


def time_of(s, v, a):
    """Seconds since the corner at distance s, starting at the corner speed."""
    s1 = (v * v - SCV * SCV) / (2 * a)
    return np.where(s < s1, (np.sqrt(SCV ** 2 + 2 * a * np.minimum(s, s1)) - SCV) / a, (v - SCV) / a + (s - s1) / v)


def fit(ts, ys, freqs, zetas):
    """Best common frequency and damping; every speed has its own amplitude, phase and slow drift."""
    score = np.zeros((len(freqs), len(zetas)))
    whole = sum((np.asarray(y) ** 2).sum() for y in ys)
    for i, f in enumerate(freqs):
        for j, z in enumerate(zetas):
            left = 0
            for t, y in zip(ts, ys):
                w, u = 2 * np.pi * f, (t - t.mean()) / np.ptp(t)
                B = np.stack([np.exp(-z * w * t) * np.cos(w * t), np.exp(-z * w * t) * np.sin(w * t), np.ones_like(t), u, u ** 2], 1)
                c, *_ = np.linalg.lstsq(B, y, rcond=None)
                left += ((y - B @ c) ** 2).sum()
            score[i, j] = 1 - left / whole
    i, j = np.unravel_index(score.argmax(), score.shape)
    return freqs[i], zetas[j], score[i, j], score.max(1)


def main():
    folder, plan = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
    width = plan["ringing"]["width"]
    freqs, zetas = np.arange(15, 110, 0.5), np.array([0.01, 0.02, 0.03, 0.05, 0.07, 0.1, 0.14, 0.2])
    waves = {"x": [], "y": []}  # (how it was seen, speed, time, wave)
    for axis, scans in (("y", ("270", "090")), ("x", ("000", "180"))):
        views = [(cv2.imread(str(folder / f"plate{k}.png"), 0).astype(np.float32), frame_map(plan, json.loads((folder / f"frame{k}.json").read_text())))
                 for k in scans if (folder / f"plate{k}.png").exists()]
        lines = [l for l in plan["ringing"]["lines"] if l["shakes"] == axis]
        s = np.arange(1.0, 34, STEP)
        for v in sorted({l["speed"] for l in lines}):
            maps = {-1: [], 1: []}
            for l in [q for q in lines if q["speed"] == v]:
                p, e = np.array(l["corner"]), np.array(l["end"])
                d = (e - p) / np.linalg.norm(e - p)
                n = np.array([-d[1], d[0]])
                n = n * np.sign((p - np.array(l["start"])) @ n)  # positive is where the axis was going before the corner
                for img, A in views:
                    q = p + find_line(img, A, p, d, n, width) * n
                    for side in (-1, 1):
                        maps[side].append(edge_match(img, A, q, d, n, s, width, side))
            t = time_of(s, v, plan["accel"])
            level = lambda y: y - np.polyval(np.polyfit(s, y, 3), s)
            half = lambda part: [follow(np.sum(maps[side][part::2], 0) / len(maps[side][part::2]) * 2) for side in (-1, 1)]
            low, up = (follow(np.sum(maps[side], 0) / len(maps[side]) * 2) for side in (-1, 1))
            (l1, u1), (l2, u2) = half(0), half(1)
            u = np.arange(0.014, min(t[-1], 0.25), 0.0005)
            other = "x" if axis == "y" else "y"
            for who, how, y, y1, y2 in ((axis, "sideways", low + up, l1 + u1, l2 + u2), (other, "thickness", up - low, u1 - l1, u2 - l2)):
                y, y1, y2 = (level(q) / (2 if how == "sideways" else 1) for q in (y, y1, y2))
                agree = np.corrcoef(y1[t < 0.15], y2[t < 0.15])[0, 1]
                waves[who].append((how, v, u, np.interp(u, t, y), agree))
    fig, ax = plt.subplots(2, 2, figsize=(16, 10), gridspec_kw={"width_ratios": [2.2, 1]})
    for row, axis in enumerate(("x", "y")):
        w = waves[axis]
        good = [q for q in w if q[4] > 0.6] or w[:1]
        f, z, r2, curve = fit([q[2] for q in good], [q[3] / q[3].std() for q in good], freqs, zetas)
        sure = len(good) >= 3 and len({q[1] for q in good}) >= 2
        print(f"{axis.upper()} axis: " + (f"{f:.1f} Hz, damping {z:.2f}, explains {100 * r2:.0f} % of {len(good)} waves of {len(w)}" if sure
              else f"NOT RESOLVED, only {len(good)} of {len(w)} waves repeat"))
        for how, v, t, y, agree in w:
            fi, zi, ri, _ = fit([t], [y], freqs, zetas)
            print(f"   {how:9s} {v:4.0f} mm/s: {fi:5.1f} Hz, {v / fi:.2f} mm, damping {zi:.2f}, {100 * ri:3.0f} %; swing {1000 * np.ptp(y):4.0f} um; halves agree {agree:+.2f}" + ("" if agree > 0.6 else "   left out"))
        for k, (how, v, t, y, agree) in enumerate(w):
            ax[row, 0].plot(1000 * t, y / np.ptp(y) + k, lw=1.6, color="#e0682e" if how == "sideways" else "#3b78c4", alpha=1 if agree > 0.6 else 0.3)
            ax[row, 0].text(252, k, f"{v:.0f} mm/s, {how}", va="center", fontsize=9)
        for k in range(8 if sure else 0):
            ax[row, 0].axvline(1000 * k / f, color="k", lw=0.5, alpha=0.25)
        ax[row, 0].set_xlim(0, 300)
        ax[row, 0].set_yticks([])
        ax[row, 0].set_title(f"Shaking of the {axis.upper()} axis: " + (f"{f:.0f} Hz (grey lines: one period)" if sure else "not resolved, the waves do not repeat well enough"))
        ax[row, 0].set_xlabel("time after the corner, ms")
        ax[row, 1].plot(freqs, 100 * curve, color="#e0682e")
        ax[row, 1].set_title("How much of the waves one frequency explains, %")
        ax[row, 1].set_xlabel("Hz")
        ax[row, 1].grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(folder / "ringing.png", dpi=90)


if __name__ == "__main__":
    main()
