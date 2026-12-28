"""Post stack: bloom, oil sheen, particles, grade, chroma, vignette, grain."""
import numpy as np
import cv2

TWO_PI = 2.0 * np.pi


def bloom(rgb, strength):
    h, w = rgb.shape[:2]
    small = cv2.resize(rgb, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    bright = np.clip((small - 0.70) / 0.30, 0.0, 1.0)
    tight = cv2.GaussianBlur(bright, (0, 0), 2.5)
    wide = cv2.GaussianBlur(bright, (0, 0), 8.0)
    glow = cv2.resize(tight * 0.65 + wide * 0.35, (w, h), interpolation=cv2.INTER_CUBIC)
    return rgb + glow * strength * np.array([0.9, 0.85, 0.8], dtype=np.float32)


def grade(rgb, sat, contrast, bloom_rgb=None):
    r = rgb * (1.0 + contrast) + (0.5 - 0.5 * (1.0 + contrast))
    lum = r @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    lum3 = lum[..., None]
    r = lum3 + (r - lum3) * sat
    shadow = np.clip(1.0 - lum3, 0.0, 1.0) ** 2
    hl = np.clip(lum3, 0.0, 1.0) ** 2
    r = r + shadow * np.array([-0.015, 0.004, 0.022], dtype=np.float32)
    r = r + hl * np.array([0.030, 0.008, -0.020], dtype=np.float32)
    return np.clip(r, 0.0, 1.0)


def chroma_split(rgb, maps_r, maps_b):
    out = rgb.copy()
    out[..., 0] = cv2.remap(rgb[..., 0], maps_r[0], maps_r[1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    out[..., 2] = cv2.remap(rgb[..., 2], maps_b[0], maps_b[1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    return out


def chroma_maps(w, h, amt):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
    up = lambda k: ((cx + (xx - cx) * k).astype(np.float32), (cy + (yy - cy) * k).astype(np.float32))
    return up(1.0 + amt), up(1.0 - amt)


def vignette_mask(w, h, strength):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / (w - 1) - 0.5) * 2.0
    ny = (yy / (h - 1) - 0.5) * 2.0
    r = np.sqrt(nx * nx + ny * ny) / np.sqrt(2.0)
    return (1.0 - strength * np.clip(r, 0.0, 1.0) ** 2.2).astype(np.float32)[..., None]


def make_particles(count, seed):
    rng = np.random.default_rng(seed)
    return [
        {
            "x": float(rng.uniform(0.0, 1.0)),
            "y": float(rng.uniform(0.0, 1.0)),
            "r": float(rng.uniform(1.6, 6.5)),
            "speed": float(rng.uniform(0.006, 0.020)),
            "wob": float(rng.uniform(0.004, 0.014)),
            "phase": float(rng.uniform(0.0, TWO_PI)),
            "gain": float(rng.uniform(0.35, 1.0)),
        }
        for _ in range(max(0, min(int(count), 500)))
    ]


def add_particles(rgb, particles, t, color, opacity):
    h, w = rgb.shape[:2]
    col = np.asarray(color, dtype=np.float32)
    for p in particles:
        py = (p["y"] - p["speed"] * t) % 1.0
        px = (p["x"] + p["wob"] * np.sin(TWO_PI * 0.13 * t + p["phase"])) % 1.0
        gx, gy = int(px * (w - 1)), int(py * (h - 1))
        rad = int(np.ceil(p["r"] * 2.2))
        x0, x1 = max(gx - rad, 0), min(gx + rad + 1, w)
        y0, y1 = max(gy - rad, 0), min(gy + rad + 1, h)
        if x1 <= x0 or y1 <= y0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d2 = (xx - gx) ** 2 + (yy - gy) ** 2
        sprite = np.exp(-0.5 * d2 / (p["r"] ** 2)) * opacity * p["gain"]
        rgb[y0:y1, x0:x1] += sprite[..., None] * col
    return rgb


def add_grain(rgb, rng, amount):
    noise = rng.normal(0.0, amount, rgb.shape[:2] + (1,)).astype(np.float32)
    return rgb + noise
