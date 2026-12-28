# z1g3D look — critical teardown (from the 17.6 s Psylocke clip, rule34 #19688059)

Watched the full clip frame-by-frame (1280×720, 17.6 s, one locked-off-ish close shot) plus six
other z1g3D stills. What actually makes his clips read as *his*:

## 1. Specs
- 1280×720 (horizontal) or 720×1184 (vertical for Patreon posts), 24–30 fps, 15–30 s, single setup.
- H.264, moderate bitrate: his frames go soft before he ever adds a filter. Softness is part of the look.
- Audio: voice-acted moans + wet SFX, not music. No soundtrack bed.

## 2. Cast and framing
- Daz-class characters: game-accurate likeness (Marvel Rivals / Fortnite skins), glossy stylised
  proportions — thick hips and thighs, small waist, heavy bust, full lips with coloured gloss.
- Camera is an extreme close-up low-angle 3/4 from behind at hip height: genitals bottom-left,
  body mass dead centre, **face always in frame top-right** showing the reaction. That face-in-corner
  framing is the signature; the clip never cuts away from it.
- Shallow DOF: face and hips in focus, background fully bokeh'd.

## 3. Light and colour
- Warm key from camera-left, cool teal/green bounce from behind (the jungle set fills the bokeh).
- Background bokeh palette: `#2f7a4f` → `#7fae4a` greens, warm yellow fireflies `#d8b23c` floating.
- Skin: near-white specular on oiled surfaces (oily wet skin shader, roughness ≈ 0.15–0.25,
  subsurface scattering on), deep coral shadow `#c98d86`, highlight `#f5c6b8` → `#fff2ea`.
- Her accent colours: cobalt thigh-high boot `#2e4a9e` / shadow `#1b2a6b`, blue lipstick `#4a6fe0`,
  pastel blue + pink hair.
- Blacks on the man are crushed: `#120c0c`, hair detail lost on purpose — he is a dark frame
  for her body.

## 4. Motion grammar
- One steady piston beat, ~80 BPM (0.75 s), constant through the whole clip — no build, no cut.
- Body reacts with soft-body jiggle: hips stroke ~6–8 px at 720p on the impact, butt/cheeks wobble
  damped (≈4 Hz, ~0.2 s decay), breasts and head lag ≈0.12 s behind on the same beat.
- Camera: slow push-in (≈5–6 % over the clip) with tiny handheld drift and ≤0.5° roll. Never static,
  never fast.
- Oil sheen glides over the skin as the body moves; sweat/firefly specks drift in the bokeh.

## 5. Post
- Warm bloom on the speculars, soft radial chromatic fringe, fine grain, vignette ≈0.25–0.3.
- Thumbnail watermark bottom-right, thin uppercase geometric font with wide tracking, ~55 % white:
  `PATREON.COM/Z1G3D`. Always the same spot.

## 6. What this repo matches today vs. what still needs real 3D
| Layer | Status | How |
|---|---|---|
| Camera push-in + handheld sway | matched | `studio/motion.py` `camera_maps` |
| Beat, stroke, damped jiggle, lag | matched (kinematic, not a sim) | `motion.py` `displacement` |
| Oil sheen slide | matched (2.5D approximation) | `render.py` sheen remap |
| Bokeh fireflies | matched | `post.py` `add_particles` |
| Bloom / chroma / grain / vignette / grade | matched | `post.py` |
| Watermark lockup | matched (own mark) | `render.py` `watermark_alpha` |
| Synthesised wet SFX + breath bed | matched (no VO) | `studio/audio.py` |
| **Real 3D body deformation, penetration, new poses, new characters** | **not yet** | needs the Blender/Daz pipeline — next build |

Plate-source shots (this repo's first pass) inherit his exact render and pixels, so style is 1:1 by
construction; motion is 2.5D warp, which holds up for bounce loops but is NOT a substitute for a
rendered 3D scene. That is the honest split. Next: Blender scene builder, own characters, Cycles.
