#!/usr/bin/env python3
"""Relief of the plate from the four registered scans.

The lamp lies on opposite sides of the plate in scans 180 degrees apart. For a matte surface
(I_a - I_b) / (I_a + I_b) = slope / tan(lamp elevation), whatever the colour of the plastic. One pair
gives the slope along x, the other along y, and the two are integrated to a height map.
The lamp's elevation is not calibrated, so the height is scaled to a step known from the G-code:
a printed band stands one layer above the base.

    python relief.py SCANS_DIR PLAN.json      writes SCANS_DIR/relief.npz (height in mm)
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy import fft

from register import PX, to_px


def dark(a):
    """Gaps between lines are dark from every side; clip the highlights, which move with the light."""
    l = np.log(np.maximum(a, 8.0))
    return cv2.GaussianBlur(np.clip(l - cv2.GaussianBlur(l, (0, 0), 10), -0.4, 0.08), (0, 0), 1.2)


def carriage_shift(ref, mov, reach, half):
    """Shift of mov against ref along the rows' axis, one value per row: the carriage runs unevenly."""
    m = int(2 * PX)
    ref, mov = ref[:, m:-m], mov[:, m:-m]
    box = lambda v: cv2.GaussianBlur(v.astype(np.float64)[:, None], (1, 0 * 2 + 6 * half + 1), 0, sigmaY=half)[:, 0]
    score = []
    for d in range(-reach, reach + 1):
        q = np.roll(mov, -d, 0)
        score.append(box((ref * q).sum(1)) / np.sqrt(box((ref * ref).sum(1)) * box((q * q).sum(1)) + 1e-9))
    s = np.array(score).T
    i = np.clip(s.argmax(1), 1, 2 * reach - 1)
    r = np.arange(len(s))
    a, b, c = s[r, i - 1], s[r, i], s[r, i + 1]
    sub = i - reach + 0.5 * (a - c) / np.minimum(a - 2 * b + c, -1e-9)
    sub = cv2.medianBlur(np.clip(sub, -reach, reach).astype(np.float32)[:, None], 5)[:, 0]
    return cv2.GaussianBlur(sub[:, None], (1, 0 * 2 + 61), 0, sigmaY=10)[:, 0], float(np.median(b))


def move(a, shift, axis):
    h, w = a.shape
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    if axis == 0:
        gy = gy + shift[:, None]
    else:
        gx = gx + shift[None, :]
    return cv2.remap(a, gx, gy.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def integrate(p, q, highpass):
    """Height whose x and y slopes fit p and q best (Frankot-Chellappa), without waves longer than highpass px."""
    h, w = p.shape
    H, W = (fft.next_fast_len(n + 400) for n in (h, w))
    P, Q = (fft.rfft2(v, (H, W), workers=8) for v in (p, q))
    u, v = 2 * np.pi * fft.rfftfreq(W)[None], 2 * np.pi * fft.fftfreq(H)[:, None]
    k2 = u * u + v * v
    k2[0, 0] = 1
    Z = (-1j * u * P - 1j * v * Q) / k2 * (1 - np.exp(-k2 * highpass ** 2 / 2))
    return fft.irfft2(Z, (H, W), workers=8)[:h, :w].astype(np.float32)


def slopes(folder):
    """Slopes along x and y of the plate for a lamp at 45 degrees, and the levelled scans."""
    z = np.load(folder / "registered.npz")
    r = {k: z["r" + k].astype(np.float32) for k in ("000", "090", "180", "270")}
    for reach, half in ((12, 40), (5, 16)):
        # the carriage runs along y in 000 and 180, along x in 090 and 270; each pair trusts the other
        ref = dark(r["090"]) + dark(r["270"])
        for k in ("000", "180"):
            s, c = carriage_shift(ref, dark(r[k]), reach, half)
            r[k] = move(r[k], s, 0)
            print(f"{k} along y: correlation {c:.2f}, shift p5..p95 {np.percentile(s, 5):+.1f}..{np.percentile(s, 95):+.1f} px")
        ref = (dark(r["000"]) + dark(r["180"])).T.copy()
        for k in ("090", "270"):
            s, c = carriage_shift(ref, dark(r[k]).T.copy(), reach, half)
            r[k] = move(r[k], s, 1)
            print(f"{k} along x: correlation {c:.2f}, shift p5..p95 {np.percentile(s, 5):+.1f}..{np.percentile(s, 95):+.1f} px")

    # the scanner writes sRGB; the lamp and the glass distance vary slowly, so level each scan first
    lin = {}
    for k, a in r.items():
        c = np.clip(a / 255, 0.02, 1)
        c = cv2.GaussianBlur(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32), (0, 0), 1.0)
        lin[k] = c / cv2.GaussianBlur(c, (0, 0), 6 * PX)
    ratio = lambda a, b: np.clip((lin[a] - lin[b]) / (lin[a] + lin[b]), -0.8, 0.8)
    sx, sy = ratio("090", "270"), ratio("000", "180")

    # Lamp side in the plate's frame: it lights the plate from the back in scan 000 and from the right in 090.
    # So a slope rising to the back is brighter in 000, and one rising to the right is darker in 090.
    p, q = -sx, sy
    curl = np.corrcoef(cv2.GaussianBlur(np.gradient(p, axis=0), (0, 0), 3)[200:-200:3, 200:-200:3].ravel(),
                       cv2.GaussianBlur(np.gradient(q, axis=1), (0, 0), 3)[200:-200:3, 200:-200:3].ravel())[0, 1]
    print(f"cross slopes agree with correlation {curl:+.2f} (positive when the signs are right)")
    return p, q, lin


def main():
    folder, plan = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
    p, q, lin = slopes(folder)
    h = integrate(p, q, 4 * PX) / PX
    steps = []
    for band in [v for b in plan["blocks"][2:] for v in b["bands"][:4]]:  # 245 and 255 C, up to 10 mm3/s: whole
        c = to_px(plan, [band["x"][0] + 8, band["x"][1] - 8], [0, 0])[0].astype(int)
        rows = lambda lo, hi: slice(*sorted(int(v) for v in to_px(plan, [0, 0], [lo + 0.34, hi + 0.34])[1]))
        top = np.median(h[rows(band["y"][1] - 1.2, band["y"][1] - 0.6), c[0]:c[1]])
        gap = np.median(h[rows(band["y"][1] + 0.35, band["y"][1] + 0.65), c[0]:c[1]])
        steps.append(top - gap)
    step = float(np.median(steps))
    scale = plan["layer"] / step
    print(f"band over base {step:.4f} mm for a lamp at 45 degrees (spread {np.std(steps):.4f}), known {plan['layer']} mm: "
          f"height scale x{scale:.3f}, lamp at about {np.degrees(np.arctan(scale)):.0f} degrees")
    np.savez(folder / "relief.npz", height=h * scale, grey=np.mean([lin[k] for k in lin], 0).astype(np.float32))


if __name__ == "__main__":
    main()
