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
    "clean_plate": None,
    "watermark": {"text": "OL.LIE", "opacity": 0.5, "margin": 34, "size": 26, "spacing": 4, "corner": "left"},
    "camera": {"zoom_from": 1.0, "zoom_to": 1.06, "drift": [10.0, -4.0], "handheld_px": 2.6,
               "roll_deg": 0.45, "jolt_px": 2.0},
    "beat": {"period": 0.7, "hit_phase": 0.18},
    "axis": [0.95, 0.31],
    "parts": {},
    "motion": {"sheen_slide": 6.0, "sheen": 0.18},
    "particles": {"count": 42, "color": [1.0, 0.78, 0.32], "opacity": 0.18},
    "post": {"bloom": 0.5, "chroma": 0.0012, "grain": 0.013, "vignette": 0.28,
             "saturation": 1.04, "contrast": 0.03},
    "audio": {"enabled": True, "wet_db": -8.0, "thump_db": -10.0, "air_db": -36.0,
              "breath_db": -28.0, "moan_db": -17.0},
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
