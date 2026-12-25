#!/usr/bin/env python3
"""Relief of a combo_sheet.py print for the 3D viewer: fine shape from the scans, block heights from the G-code.

    python relief_sheet.py SCANS_DIR PLAN.json PLATE.gcode VIEWER_DATA_DIR

Four scans give slopes, and slopes lose the height of wide things: a tile 1 mm high would come out as a
rim. So everything wider than a few millimetres takes its height from the toolpaths, and everything finer
is measured. The page says so.
"""
import json
import re
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy import fft

from register import PAD, PX, frame_size, to_px
from relief import integrate, slopes

LAMP = 1.033   # slope scale found on the temperature plate, whose 0.25 mm steps are known
BLEND = 1.0    # mm: finer than this is measured, wider is planned


def planned(plan, gcode, shape):
    """Height the G-code should leave, mm, drawn line by line."""
    out = np.zeros(shape, np.float32)
    x = y = z = None
    feed = 0.0
    for l in open(gcode, encoding="ascii"):
        if not re.match("G[01] ", l):
            continue
        p = {k: float(v) for k, v in re.findall(r"([XYZEF])(-?[\d.]+)", l.split(";")[0])}
        nx, ny, z = p.get("X", x), p.get("Y", y), p.get("Z", z)
        if p.get("E", 0) > 0 and x is not None and (nx, ny) != (x, y):
            d = np.hypot(nx - x, ny - y)
            area = p["E"] * np.pi * 0.875 ** 2 / d
            h = z if z <= 0.31 else 0.25
            width = (area - np.pi * h * h / 4) / h + h
            a, b = to_px(plan, [x, nx], [y, ny])
            m = [int(v) for v in (min(a) - 30, max(a) + 30, min(b) - 30, max(b) + 30)]
            m = [max(m[0], 0), min(m[1], shape[1]), max(m[2], 0), min(m[3], shape[0])]
            if m[1] > m[0] and m[3] > m[2]:
                t = np.zeros((m[3] - m[2], m[1] - m[0]), np.uint8)
                cv2.line(t, (int(round(a[0] - m[0])), int(round(b[0] - m[2]))), (int(round(a[1] - m[0])), int(round(b[1] - m[2]))), 1, max(1, int(round(width * PX))))
                part = out[m[2]:m[3], m[0]:m[1]]
                np.maximum(part, t * np.float32(z), out=part)
        x, y = nx, ny
    return out


def main():
    folder, plan, data = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()), Path(sys.argv[4])
    p, q, lin = slopes(folder)
    grey = np.mean([lin[k] for k in lin], 0).astype(np.float32)
    model = planned(plan, sys.argv[3], p.shape)
    # where the print really lies against the plan: compare the drawn plan with the scans' brightness
    a = cv2.resize(cv2.GaussianBlur((model > 0).astype(np.float32), (0, 0), 6), None, fx=0.25, fy=0.25)
    b = cv2.resize(cv2.GaussianBlur(grey, (0, 0), 6) - cv2.GaussianBlur(grey, (0, 0), 80), None, fx=0.25, fy=0.25)
    (dx, dy), r = cv2.phaseCorrelate(a - a.mean(), b - b.mean(), cv2.createHanningWindow(a.shape[::-1], cv2.CV_32F))
    if max(abs(dx), abs(dy)) * 4 > 0.6 * PX:
        dx = dy = 0
    print(f"print against the plan: {4 * dx / PX:+.2f}, {-4 * dy / PX:+.2f} mm (match {r:.2f})")
    model = cv2.warpAffine(model, np.float32([[1, 0, 4 * dx], [0, 1, 4 * dy]]), model.shape[::-1])
    fine = integrate(p, q, BLEND * PX) / PX * LAMP
    h = cv2.GaussianBlur(model, (0, 0), BLEND * PX) + fine
    flat = (cv2.dilate((model > 0).astype(np.uint8), np.ones((95, 95))) == 0)
    h -= np.median(h[flat])
    for name, m in (("sheet", flat), ("tiles", cv2.erode((model > 0.9).astype(np.uint8), np.ones((61, 61))) > 0),
                    ("line middles", (model > 0.15) & (model < 0.35) & (cv2.erode((model > 0).astype(np.uint8), np.ones((9, 9))) > 0))):
        print(f"{name}: planned {np.median(model[m]):.2f}, got {np.median(h[m]):.3f} mm, spread {h[m].std():.3f}")

    x0, x1, y0, y1 = frame_size(plan)
    size = (x1 - x0 + 2 * PAD, y1 - y0 + 2 * PAD)
    at = lambda v, step: cv2.resize(v, tuple(int(round(k / step)) for k in size), interpolation=cv2.INTER_AREA)
    n = np.clip((at(h, 0.1) + 1) * 25000, 0, 65535).astype(np.uint16)
    data.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(data / "height.png"), np.dstack([np.zeros(n.shape, np.uint8), (n & 255).astype(np.uint8), (n >> 8).astype(np.uint8)]), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    byte = lambda v: np.clip(v, 0, 255).round().astype(np.uint8)
    s = [at(np.gradient(h, axis=1) * PX, 0.06), at(-np.gradient(h, axis=0) * PX, 0.06)]
    g = at(grey, 0.06)
    cv2.imwrite(str(data / "slope.png"), np.dstack([byte(g / np.percentile(g, 99.5) * 230), byte((s[1] + 1) * 127.5), byte((s[0] + 1) * 127.5)]), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    np.savez_compressed(folder / "relief.npz", height=h.astype(np.float16))

    X, Y = (lambda v: round(v - x0 + 4 * dx / PX, 2)), (lambda v: round(v - y0 - 4 * dy / PX, 2))
    f, ret, ring = plan["flow"], plan["retraction"], plan["ringing"]["lines"]
    labels, zones = [], []
    for t in f["tiles"]:
        labels.append({"text": f"{t['flow']:g}".replace(".", ","), "x": X(t["x"] + f["size"] / 2), "y": Y(t["y"] - 1.6), "size": 2.4})
        zones.append({"x": [X(t["x"]), X(t["x"] + f["size"])], "y": [Y(t["y"]), Y(t["y"] + f["size"])], "text": f"Плитка, flow {t['flow']:g}".replace(".", ",")})
    end = ret["rows"][0]["x"][-1] + ret["dash"]
    for row in ret["rows"]:
        labels.append({"text": f"{row['pull']:g}".replace(".", ","), "x": X(end + 3.2), "y": Y(row["y"]), "size": 2.2})
        zones.append({"x": [X(row["x"][0] - 0.5), X(end + 0.5)], "y": [Y(row["y"] - 1), Y(row["y"] + 1)], "text": f"Ретракт {row['pull']:g} мм".replace(".", ",")})
    for v in sorted({l["speed"] for l in ring}):
        own = [l for l in ring if l["speed"] == v]
        cx, cy = max(l["corner"][0] for l in own), min(l["corner"][1] for l in own)
        labels.append({"text": f"{v:.0f} мм/с", "x": X(cx + 20), "y": Y(cy - 8), "size": 4})
        x_lo, y_hi = min(l["corner"][0] for l in own), max(l["corner"][1] for l in own)
        x_hi, y_lo = max(max(l["start"][0], l["end"][0]) for l in own), min(min(l["start"][1], l["end"][1]) for l in own)
        zones.append({"x": [X(x_lo - 0.6), X(x_hi)], "y": [Y(cy - 0.6), Y(y_hi + 0.6)], "text": f"Звон Y, {v:.0f} мм/с"})
        zones.append({"x": [X(x_lo - 0.6), X(cx + 0.6)], "y": [Y(y_lo), Y(cy)], "text": f"Звон X, {v:.0f} мм/с"})
    tile = {t["flow"]: t for t in f["tiles"]}
    at100 = [l for l in ring if l["speed"] == 100 and l["shakes"] == "x"][0]["corner"]
    near = lambda x, y, d: [X(x), Y(y), d]
    views = [{"text": "Звон вблизи", "at": near(at100[0], at100[1] - 9, 22)}, {"text": "Нитки", "at": near(ret["rows"][3]["x"][3] - 4, ret["rows"][4]["y"], 24)},
             {"text": "Flow 0,95", "at": near(tile[0.95]["x"] + 9, tile[0.95]["y"] + 9, 20)}, {"text": "Flow 1,1", "at": near(tile[1.1]["x"] + 9, tile[1.1]["y"] + 9, 20)}]
    (data / "plate.json").write_text(json.dumps({"size": [round(x1 - x0, 2), round(y1 - y0, 2)], "pad": PAD, "height": {"zero": 1, "steps": 25000},
        "outline": [[round(a - x0, 2), round(b - y0, 2)] for a, b in plan["plate_polygon"]], "range": [-0.1, 1.1], "labels": labels, "zones": zones, "views": views}, ensure_ascii=False), encoding="utf-8")
    print({k.name: k.stat().st_size // 1024 for k in data.iterdir()})


if __name__ == "__main__":
    main()
