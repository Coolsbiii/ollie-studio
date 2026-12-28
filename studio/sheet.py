"""Contact sheet from a rendered mp4, for checking motion frames at a glance.

    python -m studio.sheet out/shot.mp4 out/shot-sheet.jpg [fractions]
"""
import sys
import cv2
import numpy as np


def main():
    src = sys.argv[1]
    dst = sys.argv[2]
    fracs = [float(x) for x in (sys.argv[3] if len(sys.argv) > 3 else "0.15,0.35,0.55,0.75").split(",")]
    cap = cv2.VideoCapture(src)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    picks = [max(0, min(total - 1, int(f * (total - 1)))) for f in fracs]
    tiles = []
    for idx in picks:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, frame = cap.read()
        if not ok:
            continue
        tiles.append(cv2.resize(frame, (640, 360), interpolation=cv2.INTER_AREA))
    cap.release()
    if not tiles:
        raise SystemExit("no frames read")
    while len(tiles) < 4:
        tiles.append(tiles[-1].copy())
    grid = np.vstack([np.hstack(tiles[0:2]), np.hstack(tiles[2:4])])
    cv2.imwrite(dst, grid, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
    print(f"[sheet] {dst} frames={picks}")


if __name__ == "__main__":
    main()
