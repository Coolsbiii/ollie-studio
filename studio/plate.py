"""Plate loading and watermark cleanup so only the house mark shows."""
import cv2
import numpy as np


def load_plate(path, w, h):
    bgr = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if bgr is None:
        raise SystemExit(f"plate not readable: {path}")
    if bgr.shape[1] != w or bgr.shape[0] != h:
        bgr = cv2.resize(bgr, (w, h), interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0


def clean_watermark(rgb, box, thr=0.06, grow=4):
    """Inpaint thin bright text inside box=[x0,y0,x1,y1] (normalized)."""
    h, w = rgb.shape[:2]
    x0, y0 = int(box[0] * w), int(box[1] * h)
    x1, y1 = int(box[2] * w), int(box[3] * h)
    band = rgb[y0:y1, x0:x1]
    if band.size == 0:
        return rgb
    gray = band @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    hp = gray - cv2.GaussianBlur(gray, (0, 0), 9)
    mask = (hp > thr).astype(np.uint8) * 255
    mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=int(grow))
    u8 = np.clip(band * 255.0, 0, 255).astype(np.uint8)
    fixed = cv2.inpaint(u8, mask, 4, cv2.INPAINT_TELEA).astype(np.float32) / 255.0
    out = rgb.copy()
    out[y0:y1, x0:x1] = fixed
    return out
