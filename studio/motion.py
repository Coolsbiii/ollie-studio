"""Motion: camera push-in with handheld sway, thrust stroke, damped body jiggle."""
import numpy as np

TWO_PI = 2.0 * np.pi


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def stroke_curve(p):
    """1.0 at impact (p=0), fast decay across the beat, 0 at p->1."""
    decay = 0.22
    return float((np.exp(-p / decay) - np.exp(-1.0 / decay)) / (1.0 - np.exp(-1.0 / decay)))


def jiggle_curve(p, hz, decay, period):
    """Damped sine after impact; p is 0..1 through the beat."""
    tau = p * period
    return float(np.exp(-tau / decay) * np.sin(TWO_PI * hz * tau))


def beat_phase(t, period, hit_phase):
    return ((t - hit_phase * period) / period) % 1.0


def camera_maps(w, h, t, dur, cam):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
    u = min(max(t / dur, 0.0), 1.0)
    zoom = cam["zoom_from"] + (cam["zoom_to"] - cam["zoom_from"]) * smooth(u)
    dx = cam["drift"][0] * (u - 0.5)
    dy = cam["drift"][1] * (u - 0.5)
    hh = cam["handheld_px"]
    sx = hh * (np.sin(TWO_PI * 0.23 * t + 0.7) + 0.6 * np.sin(TWO_PI * 0.41 * t + 2.1))
    sy = hh * (np.sin(TWO_PI * 0.19 * t + 1.9) + 0.6 * np.sin(TWO_PI * 0.37 * t + 0.3))
    roll = np.deg2rad(cam["roll_deg"]) * np.sin(TWO_PI * 0.11 * t)
    cr, sr = float(np.cos(roll)), float(np.sin(roll))
    px = xx - cx - dx - sx
    py = yy - cy - dy - sy
    rx = px * cr - py * sr
    ry = px * sr + py * cr
    return (cx + rx / zoom).astype(np.float32), (cy + ry / zoom).astype(np.float32)


def displacement(w, h, t, spec, masks):
    """Per-pixel source displacement (dx, dy) in pixels plus sheen strength."""
    axis = np.asarray(spec["axis"], dtype=np.float32)
    axis = axis / np.linalg.norm(axis)
    perp = np.array([-axis[1], axis[0]], dtype=np.float32)
    beat, mo = spec["beat"], spec["motion"]
    period = beat["period"]
    p = beat_phase(t, period, beat["hit_phase"])
    s = stroke_curve(p)
    j = jiggle_curve(p, mo["jiggle_hz"], mo["jiggle_decay"], period)
    pd = beat_phase(t - mo["face_delay"], period, beat["hit_phase"])
    sd = 0.6 * stroke_curve(pd) + 0.4 * jiggle_curve(pd, mo["jiggle_hz"], mo["jiggle_decay"], period)
    mh = masks["hips"]
    mf = masks["face"]
    ang = 0.0
    if "hips" in masks:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        cx = spec["regions"]["hips"]["center"][0] * (w - 1)
        cy = spec["regions"]["hips"]["center"][1] * (h - 1)
        proj = (xx - cx) * perp[0] + (yy - cy) * perp[1]
        ang = proj * mh * (mo["squash"] * 0.02 * j)
    along = (mo["stroke_px"] * mh * s + mo["jiggle_px"] * mh * j + mo["face_px"] * mf * sd)
    dx = axis[0] * along + perp[0] * ang
    dy = axis[1] * along + perp[1] * ang
    return dx.astype(np.float32), dy.astype(np.float32), s, axis
