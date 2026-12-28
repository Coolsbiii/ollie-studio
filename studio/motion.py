"""Motion: camera push-in with handheld sway + impact jolt, part-based piston and jiggle.

Beat convention: phase p = ((t - hit_phase * period) / period) % 1.
`piston(p)` peaks (+1, full thrust) at p = HIT_AT = 0.25, so impacts land at
t = (hit_phase + HIT_AT) * period + k * period. Jiggle clocks start at HIT_AT.
"""
import numpy as np

TWO_PI = 2.0 * np.pi
HIT_AT = 0.25


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def beat_phase(t, period, hit_phase):
    return ((t - hit_phase * period) / period) % 1.0


def piston(p):
    """Signed stroke: +1 full thrust at p=0.25, -1 retract at p=0.75, sharpened."""
    return float(np.sign(np.sin(TWO_PI * p)) * abs(np.sin(TWO_PI * p)) ** 0.7)


def jiggle(p, hz, decay, period):
    """Damped sine measured from the hit (p is phase; clock offset by HIT_AT)."""
    tau = ((p - HIT_AT) % 1.0) * period
    return float(np.exp(-tau / decay) * np.sin(TWO_PI * hz * tau))


def camera_maps(w, h, t, spec, xx, yy):
    cam = spec["camera"]
    beat = spec["beat"]
    axis = np.asarray(spec["axis"], dtype=np.float32)
    axis = axis / np.linalg.norm(axis)
    perp = np.array([-axis[1], axis[0]], dtype=np.float32)
    cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
    u = min(max(t / spec["duration"], 0.0), 1.0)
    zoom = cam["zoom_from"] + (cam["zoom_to"] - cam["zoom_from"]) * smooth(u)
    dx = cam["drift"][0] * (u - 0.5)
    dy = cam["drift"][1] * (u - 0.5)
    hh = cam["handheld_px"]
    sx = hh * (np.sin(TWO_PI * 0.23 * t + 0.7) + 0.6 * np.sin(TWO_PI * 0.41 * t + 2.1))
    sy = hh * (np.sin(TWO_PI * 0.19 * t + 1.9) + 0.6 * np.sin(TWO_PI * 0.37 * t + 0.3))
    jolt = cam.get("jolt_px", 0.0)
    if jolt:
        p = beat_phase(t, beat["period"], beat["hit_phase"])
        tau = ((p - HIT_AT) % 1.0) * beat["period"]
        lift = jolt * np.exp(-tau / 0.045) * np.cos(TWO_PI * 7.0 * tau)
        dx += axis[0] * lift
        dy += axis[1] * lift
        sx += perp[0] * lift * 0.35
        sy += perp[1] * lift * 0.35
    roll = np.deg2rad(cam["roll_deg"]) * np.sin(TWO_PI * 0.11 * t)
    cr, sr = float(np.cos(roll)), float(np.sin(roll))
    px = xx - cx - dx - sx
    py = yy - cy - dy - sy
    rx = px * cr - py * sr
    ry = px * sr + py * cr
    return (cx + rx / zoom).astype(np.float32), (cy + ry / zoom).astype(np.float32)


def displacement(t, spec, ctx):
    """Sum part fields: thrust along axis, jiggle, radial swell, shear, jaw drop."""
    axis = np.asarray(spec["axis"], dtype=np.float32)
    axis = axis / np.linalg.norm(axis)
    perp = np.array([-axis[1], axis[0]], dtype=np.float32)
    beat = spec["beat"]
    period = beat["period"]
    xx, yy = ctx["xx"], ctx["yy"]
    dx = np.zeros_like(xx)
    dy = np.zeros_like(xx)
    for name, part in spec["parts"].items():
        mask, cx, cy = ctx["parts"][name]
        p = beat_phase(t - part.get("lag", 0.0), period, beat["hit_phase"])
        s = piston(p)
        j = jiggle(p, part.get("hz", 4.2), part.get("decay", 0.22), period)
        along = part.get("translate", 0.0) * s + part.get("jiggle_px", 0.0) * j
        if along:
            dx += axis[0] * along * mask
            dy += axis[1] * along * mask
        if part.get("shear", 0.0):
            proj = (xx - cx) * perp[0] + (yy - cy) * perp[1]
            sw = proj * mask * (part["shear"] * j)
            dx += perp[0] * sw
            dy += perp[1] * sw
        if part.get("radial", 0.0):
            grow = mask * (part["radial"] * j)
            dx += (xx - cx) * grow
            dy += (yy - cy) * grow
        if part.get("jaw", 0.0):
            open_ph = ((t - beat["hit_phase"] * period) / (period * 2.0)) % 1.0
            opening = 0.5 - 0.5 * np.cos(TWO_PI * open_ph)
            dy += part["jaw"] * opening * mask
    glide = piston(beat_phase(t, period, beat["hit_phase"]))
    return dx.astype(np.float32), dy.astype(np.float32), glide
