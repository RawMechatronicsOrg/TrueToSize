#!/usr/bin/env python3
"""Pressure advance plate, first draft.

Single lines that run slow - fast - slow, three lines per pressure advance value, on a two-layer
base. The plate is printed on a glass sheet laid on the bed: the nozzle probes the glass and a
small mesh is taken over the plate only, because the saved mesh of the bare bed does not apply to
the glass. After printing, the glass is laid print side down on the scanner, so the scan sees the
top of the test lines.

Writes the G-code, a JSON plan of every test line (for the scan analysis) and a preview PNG.
Written for the Klipper printer ender-reborn (cartesian, 0.5 mm nozzle, nozzle-contact probe).
"""
import argparse
import json
from pathlib import Path

from plate_common import BED, Z_FEED, Toolpath, glass_rect, solid_layer


def build(a):
    pas = [round(a.pa_start + i * a.pa_step, 4) for i in range(a.pa_count)]
    w, h = a.width, a.layer
    length = 2 * a.slow_len + a.fast_len
    group_span = (a.lines_per_pa - 1) * a.line_pitch
    span_y = len(pas) * group_span + (len(pas) - 1) * a.group_gap
    margin = 6.0
    pw, ph = length + 2 * margin, span_y + 2 * margin
    cx, cy = a.center
    x0, y0, x1, y1 = cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2
    c = a.chamfer
    # counter-clockwise; the chamfered front-right corner tells rotation and flip apart on the scan
    plate = [(x0, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1), (x0, y1)]

    prime_y = y0 - 8.0
    glass = glass_rect(a, ((x0, prime_y), (x1, y1)))

    tp = Toolpath(a)
    g = tp.g
    g("; TrueToSize pressure advance plate, draft v0")
    g(f"; filament {a.filament} {a.temp} C, bed {a.bed} C, nozzle 0.5, width {w} mm, layer {h} mm, flow {a.flow}")
    g(f"; PA {pas[0]} .. {pas[-1]} step {a.pa_step}, {a.lines_per_pa} lines each; "
      f"slow {a.slow} mm/s x {a.slow_len} mm, fast {a.fast} mm/s x {a.fast_len} mm, accel {a.accel}")
    g(f"; plate {pw:.1f} x {ph:.1f} mm centred at {cx}, {cy}; glass {a.glass[0]} x {a.glass[1]} mm centred there too")
    g("; prints on the glass: probes the glass, takes a 4x4 mesh over the plate only, ignores the bed mesh")
    g("G90")
    g("M83")
    g(f"M140 S{a.bed}")
    g("M104 S150 ; the probe works at 150 C")
    g(f"M190 S{a.bed}")
    g("BED_MESH_CLEAR")
    g("G28")
    mx0, my0, mx1, my1 = x0 - 2, prime_y - 2, x1 + 2, y1 + 2
    g(f"BED_MESH_CALIBRATE_BASE PROFILE=tts_glass MESH_MIN={mx0:.1f},{my0:.1f} MESH_MAX={mx1:.1f},{my1:.1f} PROBE_COUNT=4,4")
    g(f"M109 S{a.temp}")
    g(f"SET_VELOCITY_LIMIT ACCEL={a.accel}")
    g(f"SET_PRESSURE_ADVANCE ADVANCE={a.pa_base}")
    g("M107")
    g(f"G1 Z2 F{Z_FEED}")
    g(f"G0 X{x0:.3f} Y{prime_y:.3f} F{a.travel * 60:.0f}")
    tp.x, tp.y = x0, prime_y

    tp.layer(h, "prime and first base layer")
    tp.travel(x0, prime_y)
    tp.line(x1, prime_y, w * 1.5, h, 15, "prime")
    tp.travel(x1, prime_y + 1.0)
    tp.line(x0 + 20, prime_y + 1.0, w * 1.5, h, 15, "prime")
    solid_layer(tp, plate, w, h, 20, 30, along_y=False)

    g("M106 S255")
    tp.layer(2 * h, "second base layer")
    solid_layer(tp, plate, w, h, 40, 60, along_y=True)

    tp.layer(3 * h, "test lines")
    xa = x0 + margin
    plan = []
    for i, pa in enumerate(pas):
        g(f";PA {pa}")
        g(f"SET_PRESSURE_ADVANCE ADVANCE={pa}")
        for k in range(a.lines_per_pa):
            y = y0 + margin + i * (group_span + a.group_gap) + k * a.line_pitch
            xs = [xa, xa + a.slow_len, xa + a.slow_len + a.fast_len, xa + length]
            tp.travel(xs[0], y)
            tp.line(xs[1], y, w, h, a.slow, "slow")
            tp.line(xs[2], y, w, h, a.fast, "fast")
            tp.line(xs[3], y, w, h, a.slow, "slow")
            plan.append({"pa": pa, "y": round(y, 3), "x": [round(v, 3) for v in xs], "speed": [a.slow, a.fast, a.slow]})

    g(f"SET_PRESSURE_ADVANCE ADVANCE={a.pa_base}")
    g(f"SET_VELOCITY_LIMIT ACCEL={a.accel_base}")
    g(f"G1 E{-a.retract:.3f} F{a.retract_speed * 60:.0f}")
    g(f"G1 Z{tp.z + 5:.3f} F{Z_FEED}")
    g("PRINT_END")
    g(f"; estimated motion time {tp.seconds / 60:.1f} min, without heating and probing")

    meta = {
        "sample": "pa_plate", "version": 0, "printer": "ender-reborn",
        "plate_polygon": [[round(x, 3), round(y, 3)] for x, y in plate], "layer": h, "width": w,
        "test_layer_z": 3 * h, "accel": a.accel, "filament": a.filament, "temp": a.temp,
        "flow": a.flow, "lines": plan,
    }
    return tp, meta, glass


def preview(tp, meta, glass, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    from matplotlib.patches import Rectangle

    colors = {"base": "#c8c8c8", "prime": "#9a9a9a", "slow": "#3b78c4", "fast": "#e0682e"}
    fig, (ax, az) = plt.subplots(1, 2, figsize=(15, 7.6), gridspec_kw={"width_ratios": [1, 1.25]})
    for axis in (ax, az):
        for kind in ("base", "prime", "slow", "fast"):
            segs = [((s[0], s[1]), (s[2], s[3])) for s in tp.segs if s[4] == kind]
            lw = 0.35 if kind == "base" else 1.6
            axis.add_collection(LineCollection(segs, colors=colors[kind], linewidths=lw, label=kind))
        axis.set_aspect("equal")
    ax.add_patch(Rectangle((0, 0), *BED, fill=False, ec="k", lw=1.2))
    ax.add_patch(Rectangle(glass[:2], glass[2] - glass[0], glass[3] - glass[1], fill=False, ec="#2a9d8f", lw=1.5, ls="--"))
    ax.plot(BED[0] / 2, BED[1] / 2, "x", color="k")
    ax.set_xlim(-5, BED[0] + 5)
    ax.set_ylim(-5, BED[1] + 5)
    ax.set_title("Bed 235 x 235 (black), glass (dashed), Z probe point (x)")
    ax.set_xlabel("X, mm")
    ax.set_ylabel("Y, mm")
    first = meta["lines"][:6]
    ys = [l["y"] for l in first]
    az.set_xlim(first[0]["x"][0] - 4, first[0]["x"][3] + 4)
    az.set_ylim(min(ys) - 3, max(ys) + 3)
    for l in first:
        az.text(l["x"][3] + 1, l["y"], f"PA {l['pa']}", va="center", fontsize=9)
    az.set_title("Zoom: first two PA values; blue slow, orange fast")
    az.legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=110)


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--out", type=Path, default=Path("out/pa_plate_v0.gcode"))
    p.add_argument("--filament", default="PLA")
    p.add_argument("--temp", type=int, default=210)
    p.add_argument("--bed", type=int, default=60)
    p.add_argument("--width", type=float, default=0.55)
    p.add_argument("--layer", type=float, default=0.2)
    p.add_argument("--flow", type=float, default=1.0)
    p.add_argument("--pa-start", type=float, default=0.0)
    p.add_argument("--pa-step", type=float, default=0.01)
    p.add_argument("--pa-count", type=int, default=11)
    p.add_argument("--pa-base", type=float, default=0.023, help="PA for the base layers and after the print")
    p.add_argument("--lines-per-pa", type=int, default=3)
    p.add_argument("--line-pitch", type=float, default=2.5)
    p.add_argument("--group-gap", type=float, default=4.0)
    p.add_argument("--slow", type=float, default=20.0)
    p.add_argument("--fast", type=float, default=100.0)
    p.add_argument("--slow-len", type=float, default=20.0)
    p.add_argument("--fast-len", type=float, default=40.0)
    p.add_argument("--accel", type=int, default=3000)
    p.add_argument("--accel-base", type=int, default=3000, help="max_accel to restore at the end")
    p.add_argument("--chamfer", type=float, default=6.0)
    p.add_argument("--center", type=float, nargs=2, default=(117.5, 117.5))
    p.add_argument("--glass", type=float, nargs=2, default=(200.0, 200.0), help="glass sheet W H, centred on --center")
    p.add_argument("--retract", type=float, default=0.6)
    p.add_argument("--retract-speed", type=float, default=35.0)
    p.add_argument("--zhop", type=float, default=0.4)
    p.add_argument("--travel", type=float, default=150.0)
    a = p.parse_args()

    tp, meta, glass = build(a)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text("\n".join(tp.out) + "\n", encoding="ascii")
    a.out.with_suffix(".json").write_text(json.dumps(meta, indent=1), encoding="ascii")
    preview(tp, meta, glass, a.out.with_suffix(".png"))
    print(f"{a.out}: {len(tp.out)} lines, plate {meta['plate_polygon'][1][0] - meta['plate_polygon'][0][0] + a.chamfer:.1f} mm wide, "
          f"{len(meta['lines'])} test lines, motion about {tp.seconds / 60:.1f} min")


if __name__ == "__main__":
    main()
