#!/usr/bin/env python3
"""Turn a scan so that the front edge of the print is at the bottom, and find the printed frame.

    python prepare_scan.py SCAN.png OUT_DIR --turn 90 --corners "x,y x,y x,y x,y"

--turn      degrees to turn the scan clockwise. In the result the cut corner of the frame is at the lower right.
--corners   the frame's corners in the turned picture, px, within about 1 mm: front-left, back-left,
            back-right, front-right (where it would be if it were not cut). Leave it out the first time:
            the turned picture is written, open it and read the corners off.
"""
import argparse
import subprocess
import sys
from pathlib import Path

import cv2

TURNS = {0: None, 90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("scan", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--turn", type=int, choices=TURNS, default=0)
    p.add_argument("--corners")
    a = p.parse_args()
    img = cv2.imread(str(a.scan), cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise SystemExit(f"cannot read {a.scan}")
    if TURNS[a.turn] is not None:
        img = cv2.rotate(img, TURNS[a.turn])
    a.out.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(a.out / "plate.png"), img, [cv2.IMWRITE_PNG_COMPRESSION, 2])
    print(f"{a.out / 'plate.png'}: {img.shape[1]} x {img.shape[0]} px")
    if a.corners:
        sys.exit(subprocess.call([sys.executable, str(Path(__file__).with_name("find_frame.py")), str(a.out), a.corners]))
    print("now read the four corners off this picture and run again with --corners")


if __name__ == "__main__":
    main()
