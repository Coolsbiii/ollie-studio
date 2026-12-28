"""Contact sheet from a rendered mp4, for checking motion frames at a glance.

    python -m studio.sheet out/shot.mp4 out/shot-sheet.jpg [times in seconds]
"""
import sys
import cv2
import numpy as np


def main():
    src = sys.argv[1]
    dst = sys.argv[2]
    times = [float(x) for x in (sys.argv[3] if len(sys.argv) > 3 else "0.05,0.30,0.34,0.45").split(",")]
    cap = cv2.VideoCapture(src)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    picks = [max(0, min(total - 1, int(round(t * fps)))) for t in times]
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
    print(f"[sheet] {dst} frames={picks} times={times}")


if __name__ == "__main__":
    main()
