"""Soft region masks in normalized plate coordinates (0..1)."""
import numpy as np


def gaussian_mask(shape, center, sigma):
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / max(w - 1, 1) - center[0]) / sigma[0]
    ny = (yy / max(h - 1, 1) - center[1]) / sigma[1]
    return np.exp(-0.5 * (nx * nx + ny * ny)).astype(np.float32)


def build_masks(shape, regions):
    return {name: gaussian_mask(shape, r["center"], r["sigma"]) for name, r in regions.items()}
