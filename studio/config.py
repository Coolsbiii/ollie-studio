"""Shot spec loading: JSON on top of house defaults."""
import json
from pathlib import Path

# House defaults are the z1g3d plate look measured off the Psylocke clip (see style/Z1G3D-STYLE.md).
DEFAULTS = {
    "name": "shot",
    "out": "out/shot.mp4",
    "duration": 8.0,
    "fps": 30,
    "seed": 1,
    "width": 1280,
    "height": 720,
    "watermark": {"text": "OL.LIE", "opacity": 0.55, "margin": 34, "size": 26, "spacing": 4, "corner": "left"},
    "camera": {"zoom_from": 1.0, "zoom_to": 1.06, "drift": [10.0, -4.0], "handheld_px": 2.2, "roll_deg": 0.4},
    "beat": {"period": 0.75, "hit_phase": 0.18},
    "axis": [0.95, 0.31],
    "regions": {
        "hips": {"center": [0.42, 0.55], "sigma": [0.20, 0.26]},
        "face": {"center": [0.87, 0.17], "sigma": [0.065, 0.085]},
    },
    "motion": {
        "stroke_px": 7.0, "jiggle_px": 5.0, "jiggle_hz": 4.2, "jiggle_decay": 0.22,
        "face_px": 1.6, "face_delay": 0.12, "squash": 1.0, "sheen_slide": 6.0, "sheen": 0.35,
    },
    "particles": {"count": 38, "color": [1.0, 0.78, 0.32], "opacity": 0.18},
    "post": {"bloom": 1.0, "chroma": 0.0012, "grain": 0.014, "vignette": 0.28,
             "saturation": 1.06, "contrast": 0.06},
    "audio": {"enabled": True, "wet_db": -9.0, "thump_db": -11.0, "air_db": -34.0, "breath_db": -27.0},
}


def _merge(base, over):
    out = dict(base)
    for k, v in over.items():
        out[k] = _merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


def load_shot(path):
    spec = json.loads(Path(path).read_text())
    merged = _merge(DEFAULTS, spec)
    merged["shot_path"] = str(path)
    return merged
