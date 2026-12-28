# ollie studio

Video maker bench for z1g3D-house 3D NSFW clips. First pass: animate a still plate into a 720p
clip with his camera language, beat, jiggle, oil sheen, bokeh fireflies, bloom/grain/grade and
synthesised wet SFX, watermarked bottom-right.

- `style/Z1G3D-STYLE.md` — the critical teardown the motion and post defaults come from.
- `studio/` — renderer (`config`, `masks`, `motion`, `post`, `audio`, `render`, `sheet`).
- `shots/` — one JSON spec per shot + its plate.
- `.github/workflows/render.yml` — renders on push and uploads the mp4 + contact sheet to the
  `latest` release (public repo, free Actions).

Local render (needs `ffmpeg`, `numpy`, `opencv-python-headless`, `pillow`):

    python -m studio.render shots/psylocke-01.json
    python -m studio.sheet out/psylocke-01.mp4 out/psylocke-01-sheet.jpg

Shot spec knobs worth knowing: `beat.period` / `beat.hit_phase` (stroke rhythm), `axis` (thrust
direction in plate px), `regions.*` (soft body masks in 0–1 plate coords), `motion.*` (stroke,
jiggle, lag, squash, sheen), `post.*`, `audio.*`. All defaults live in `studio/config.py`.
