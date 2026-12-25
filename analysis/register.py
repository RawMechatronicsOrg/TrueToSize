#!/usr/bin/env python3
"""Bring four flatbed scans of a plate, turned by 90 degrees, into the plate's own frame.

Start from hand-read plate corners, then refine each scan against the first one by local phase
correlation of a texture measure that does not depend on the light's direction. The last step is
a smooth displacement map, because the scanner carriage does not run perfectly evenly.

    python register.py SCANS_DIR PLAN.json      reads SCANS_DIR/corners.json, writes registered.npz
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

PX = 1200 / 25.4  # px per mm
PAD = 1.0         # mm around the plate


def frame_size(plan):
    xs, ys = zip(*plan["plate_polygon"])
    return min(xs), max(xs), min(ys), max(ys)


def to_px(plan, x, y):
    """Plate millimetres to pixels of the registered image (front edge at the bottom)."""
    x0, _, _, y1 = frame_size(plan)
    return (np.asarray(x) - x0 + PAD) * PX, (y1 - np.asarray(y) + PAD) * PX


def texture(a, sigma):
    """Local contrast of the logarithm: ridges and gaps are bright whichever side the light is on."""
    l = np.log(np.maximum(a, 8.0))
    d = np.abs(l - cv2.GaussianBlur(l, (0, 0), 8))
    return cv2.GaussianBlur(d, (0, 0), sigma)


def shifts(ref, mov, size, step, limit, min_response):
    """Local shift of mov against ref: rows of x, y, dx, dy, response."""
    win = cv2.createHanningWindow((size, size), cv2.CV_32F)
    out = []
    for y in range(0, ref.shape[0] - size, step):
        for x in range(0, ref.shape[1] - size, step):
            p, q = ref[y:y + size, x:x + size], mov[y:y + size, x:x + size]
            (dx, dy), r = cv2.phaseCorrelate(p - p.mean(), q - q.mean(), win)
            if r > min_response and max(abs(dx), abs(dy)) < limit:
                out.append((x + size / 2, y + size / 2, dx, dy, r))
    return np.array(out).reshape(-1, 5)


def register(scans, corners, plan):
    x0, x1, y0, y1 = frame_size(plan)
    w, h = (int(round((d + 2 * PAD) * PX)) for d in (x1 - x0, y1 - y0))
    plate = np.float32(np.stack(to_px(plan, [x0, x0, x1, x1], [y0, y1, y1, y0]), 1))
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    out, ref = {}, {}
    for name, a in scans.items():
        A = cv2.estimateAffine2D(plate, np.float32(corners[name]))[0]  # plate px -> scan px
        mapx = (A[0, 0] * gx + A[0, 1] * gy + A[0, 2]).astype(np.float32)
        mapy = (A[1, 0] * gx + A[1, 1] * gy + A[1, 2]).astype(np.float32)
        warp = lambda: cv2.remap(a, mapx, mapy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        if ref:
            for scale, size, step, limit, order in ((4, 384, 128, 90, 1), (4, 256, 96, 25, 1), (2, 384, 192, 12, 2), (2, 256, 128, 6, 5), (2, 256, 128, 6, 5)):
                t = cv2.resize(texture(warp(), 2.0), None, fx=1 / scale, fy=1 / scale, interpolation=cv2.INTER_AREA)
                s = shifts(ref[scale], t, size, step, limit, 0.05)
                s[:, :4] *= scale
                keep = np.ones(len(s), bool)
                basis = lambda x, y: np.stack([(x / w - .5) ** i * (y / h - .5) ** j for i in range(order + 1) for j in range(order + 1 - i)], -1)
                for _ in range(4):
                    C = np.linalg.lstsq(basis(s[keep, 0], s[keep, 1]), s[keep, 2:4], rcond=None)[0]
                    e = np.hypot(*(basis(s[:, 0], s[:, 1]) @ C - s[:, 2:4]).T)
                    keep = e < max(1.5, 3 * np.median(e[keep]))
                small = [np.arange(0, n + 32, 32, dtype=np.float32) for n in (w, h)]
                D = (basis(*np.meshgrid(*small)) @ C).astype(np.float32)
                dx, dy = (cv2.remap(D[..., i], gx / 32, gy / 32, cv2.INTER_LINEAR) for i in (0, 1))
                mapx, mapy = (cv2.remap(m, gx + dx, gy + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for m in (mapx, mapy))
                print(f"{name} 1/{scale}: {keep.sum()}/{len(s)} patches, median |shift| {np.median(np.hypot(s[keep, 2], s[keep, 3])):.2f} px, "
                      f"left after the fit {np.median(e[keep]):.2f} px, p90 {np.percentile(e[keep], 90):.2f}")
        out[name] = warp()
        if not ref:
            t = texture(out[name], 2.0)
            ref = {s: cv2.resize(t, None, fx=1 / s, fy=1 / s, interpolation=cv2.INTER_AREA) for s in (4, 2)}
    return out


def main():
    folder, plan = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
    corners = json.loads((folder / "corners.json").read_text())
    scans = {k: cv2.imread(str(folder / f"rot{k}.png"), cv2.IMREAD_GRAYSCALE).astype(np.float32) for k in corners}
    reg = register(scans, corners, plan)
    np.savez(folder / "registered.npz", **{f"r{k}": np.clip(v, 0, 255).round().astype(np.uint8) for k, v in reg.items()})


if __name__ == "__main__":
    main()
