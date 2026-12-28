"""Render a shot: plate still -> motion + post stack -> H.264 mp4 with synced audio.

    python -m studio.render shots/psylocke-01.json
"""
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import audio, config, masks as masklib, motion, post

FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-ExtraLight.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)


def load_plate(path, w, h):
    bgr = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if bgr is None:
        raise SystemExit(f"plate not readable: {path}")
    if bgr.shape[1] != w or bgr.shape[0] != h:
        bgr = cv2.resize(bgr, (w, h), interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0


def watermark_alpha(w, h, wm):
    font_path = next((p for p in FONT_CANDIDATES if Path(p).exists()), None)
    if font_path is None or not wm.get("text"):
        return np.zeros((h, w), dtype=np.float32)
    font = ImageFont.truetype(font_path, int(wm["size"]))
    img = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(img)
    text, spacing = wm["text"], float(wm["spacing"])
    advances = [font.getlength(ch) + spacing for ch in text]
    width = sum(advances) - spacing
    if wm.get("corner", "right") == "left":
        x = wm["margin"]
    else:
        x = w - wm["margin"] - width
    y = h - wm["margin"] - int(wm["size"])
    for ch, adv in zip(text, advances):
        draw.text((x, y), ch, fill=255, font=font)
        x += adv
    return (np.asarray(img, dtype=np.float32) / 255.0) * float(wm["opacity"])


def render_frame(t, plate, hi, maps_ctx, spec, masks, rng, wm_alpha, vig):
    w, h = spec["width"], spec["height"]
    cam_x, cam_y = motion.camera_maps(w, h, t, spec["duration"], spec["camera"])
    dx, dy, s, axis = motion.displacement(w, h, t, spec, masks)
    map_x, map_y = (cam_x - dx).astype(np.float32), (cam_y - dy).astype(np.float32)
    frame = cv2.remap(plate, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    slide = spec["motion"]["sheen_slide"] * s
    sx, sy = (map_x - axis[0] * slide).astype(np.float32), (map_y - axis[1] * slide).astype(np.float32)
    sheen = cv2.remap(hi, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101) * masks["hips"]
    frame = frame + sheen[..., None] * spec["motion"]["sheen"] * np.array([1.0, 0.93, 0.88], dtype=np.float32)
    p = spec["particles"]
    frame = post.add_particles(frame, maps_ctx["particles"], t, p["color"], p["opacity"])
    frame = post.bloom(frame, spec["post"]["bloom"])
    ps = spec["post"]
    frame = post.grade(frame, ps["saturation"], ps["contrast"])
    frame = post.chroma_split(frame, maps_ctx["chroma_r"], maps_ctx["chroma_b"])
    frame = frame * vig
    frame = post.add_grain(frame, rng, ps["grain"])
    frame = frame * (1.0 - wm_alpha[..., None]) + wm_alpha[..., None] * 0.98
    return (np.clip(frame, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)


def main():
    spec = config.load_shot(sys.argv[1] if len(sys.argv) > 1 else "shots/psylocke-01.json")
    w, h = spec["width"], spec["height"]
    fps, dur = spec["fps"], spec["duration"]
    total = int(round(dur * fps))
    plate = load_plate(spec["plate"], w, h)
    masks = masklib.build_masks((h, w), spec["regions"])
    gray = plate @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    hi = np.clip((gray - 0.78) / 0.22, 0.0, 1.0).astype(np.float32)
    cr, cb = post.chroma_maps(w, h, spec["post"]["chroma"])
    ctx = {
        "chroma_r": cr,
        "chroma_b": cb,
        "particles": post.make_particles(spec["particles"]["count"], spec["seed"]),
    }
    wm_alpha = watermark_alpha(w, h, spec["watermark"])
    vig = post.vignette_mask(w, h, spec["post"]["vignette"])
    out = Path(spec["out"])
    out.parent.mkdir(parents=True, exist_ok=True)
    wav = None
    if spec["audio"]["enabled"]:
        wav = str(out.with_suffix(".wav"))
        audio.synth_audio(spec, wav)
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
    ]
    if wav:
        cmd += ["-i", wav]
    cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", "15", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart"]
    if wav:
        cmd += ["-c:a", "aac", "-b:a", "160k", "-shortest"]
    cmd += [str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(total):
        t = i / fps
        rng = np.random.default_rng(spec["seed"] * 100003 + i)
        frame = render_frame(t, plate, hi, ctx, spec, masks, rng, wm_alpha, vig)
        proc.stdin.write(frame.tobytes())
        if i % 30 == 0 or i == total - 1:
            print(f"[render] {i + 1}/{total} t={t:.2f}s", flush=True)
    proc.stdin.close()
    code = proc.wait()
    if code != 0:
        raise SystemExit(f"ffmpeg failed with exit {code}")
    if wav:
        Path(wav).unlink(missing_ok=True)
    print(f"[render] wrote {out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
