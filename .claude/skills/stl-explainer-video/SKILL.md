---
name: stl-explainer-video
description: Make a realistic vertical (9:16) explainer short for a 3D-printable design from its own STL: Blender Cycles render of the print (layer timelapse with a solid cut face), a hero turntable and an optional product-specific "use" shot, an AI voiceover in English and Spanish (Microsoft neural voices via edge-tts), word-by-word captions (faster-whisper timings), procedural music and SFX, loudness-normalised and encoded for TikTok/Reels/Shorts, with automatic QA. Recipe-driven (gen/) so a scheduled run can produce one design per run from the Cults3D catalogue. Use when asked for a promo, social or "how it works" video of an STL or a Cults3D listing, or for the scheduled HowItPrints video run.
---

# STL explainer video (TikTok / Reels / Shorts)

Turns a design's real STL into a ~18 s, 1080×1920 video with voice, captions and sound. Every shape and number in it
comes from the STL, never from a generative model, so the buyer gets what the video shows.

## Rules
- **Numbers only from the file:** layer count, mm and angles are computed from the STL. Never invent print times or grams.
- **Keep the honesty tag:** a small "3D RENDER" tag stays on, plus a photo of the real print when one exists.
- **English VO for the US market**, written as hook → process → how it works → CTA, about 55 words.
- **Never post through the user's existing Instagram connection in Composio.** New brand accounts are separate connections, used by account ID.

## Setup (cloud container, about 5 min)
```bash
W=$SCRATCH/vid            # any work dir
mkdir -p $W/{stl_in,models,photos_in,v2} && cd $W
python3 -m venv venv && ./venv/bin/pip install -q bpy kokoro-onnx soundfile faster-whisper   # bpy 5.x wheel is about 430 MB
HF=https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/main
curl -sSL -o models/kokoro_q.onnx $HF/onnx/model_quantized.onnx
for v in af_heart am_michael af_bella am_puck; do curl -sSL -o models/$v.bin $HF/voices/$v.bin; done
cp <skill>/scripts/*.py v2/
```
- Put the STL at `stl_in/dino.stl` (or edit the `STL` paths) and a real photo at `photos_in/dino_0.jpg`.
- GitHub release downloads are blocked here. Hugging Face and PyPI work.
- EEVEE needs EGL and is slower than Cycles on llvmpipe, so use Cycles CPU.

## Pipeline (run inside `v2/`)
1. `python3 geom.py`: reads the binary STL and writes the cap outline loops (`loops.json`) and the volume. A pure extrusion has only 2 distinct z values.
2. `python3 pose.py`: works out how a phone rests on the stand by minimising centre-of-mass height without overlap. Writes `pose.json`. Product-specific: replace it for non-stands.
3. `python3 textures.py`: writes the infill/perimeter mask for the top face while printing and the phone lock-screen image.
4. `../venv/bin/python tts.py af_heart 1.08`: writes one WAV per VO line. Then run `align.py af_heart` for word timestamps. Whisper may mishear brand names, so fix them in `compose.py` `REPL`.
5. `../venv/bin/python scene.py --shot print --samples 10 --pct 50 --out frames`, then `--shot desk --pct 60`. Run in the background.
   - Takes about 6.6 s/frame at 50 % and about 8 s/frame at 60 % on 4 vCPU, roughly 50 min for 17.6 s at 24 fps.
   - Timeline constants `S1..S5`, `T_POP` and `T_LAND` sit at the top of the file. Keep them in sync with `VO_START` in `audio.py`.
   - Preview first: `--frames 0,40,120,... --samples 8 --pct 34` takes about 2 s/frame.
6. `../venv/bin/python audio.py af_heart`: writes `soundtrack.wav` with music ducked under the VO, SFX for steppers, whoosh, pop and clack, and the VO.
7. `python3 compose.py out.mp4`: upscales the frames, adds grain, the title and second open loop, the layer counter, labels with arrows, the angle arc, the CTA, the real-photo PiP and karaoke captions, then encodes H.264 CRF 17 with AAC 192k. Use `--check 0,120` for JPEG previews.

## Lessons from the first build
- **Scene scale:** it is metres and desk-sized, so area lights need only 1–20 W. 100 W+ blows everything out.
- **Partial print:** sink the finished part below the opaque bed (`z = h − 30 mm`) instead of scaling it, so the layer pitch stays correct.
- **Timelapse:** park the hot end (smooth-timelapse style), otherwise it hides the shape being revealed.
- **Plate flex:** lift the sheet about 30 mm before bending, or the magnetic base pokes through.
- **Safe zones in 1080×1920:**
  - text at y 220–1500;
  - nothing at x > 940 for y 900–1700, because of the TikTok buttons;
  - captions at y ≈ 1395.
- **Retention design:**
  - hook text on frame 0;
  - a second open loop around 4 s;
  - payoff before 12 s;
  - narration timed to the action (Mayer temporal contiguity);
  - the active word highlighted (signaling).


## Automatic pipeline (`gen/`, recipe-driven) — use this for new videos
Everything a video needs lives in `videos/recetas/<slug>/recipe.json` (+ optional `use.py`); the run procedure is
`videos/RUNBOOK.md`, the queue `videos/cola.json`, the content rules `videos/viralidad_y_automatizacion.md`.
STL and photos sit next to the recipe but are gitignored (public repo, paid files): re-download them from the Cults API.

| Script | What it does |
|---|---|
| `setup.sh` | venv at `~/.hip/venv`: bpy, faster-whisper, edge-tts, soundfile, pillow; `libegl1` |
| `gscene.py RECIPE --shot print\|hero\|use` | Blender Cycles. **print**: the STL(s) laid out on a PEI sheet, a clip plane rises layer by layer (back faces shaded as a flat infill cap), parked hot end, orbiting camera, writes `meta_print.json` (layer per frame). **hero**: turntable on a coloured sweep, part shown in `hero_rot` while layer lines stay on the print axis. **use**: `use.py` builds and animates it (`ctx.animate(f, t)` runs each frame, `ctx.anchors[name] = fn` gets projected to `proj_<shot>.json` for labels) |
| `render_all.sh DIR WORK` | all shots at 60 % / 14 samples |
| `gvoice.py RECIPE en\|es` | edge-tts (rate fitted to each line's slot) + whisper words; pads 0.5 s so whisper doesn't hallucinate on hot starts |
| `gaudio.py RECIPE LANG` | ukulele groove (+ `music.jingle` sleigh bells), whooshes on every cut, steppers in the print, bloops on labels, ding on CTA, recipe `sfx` events, ducking, −14.5 LUFS |
| `gcompose.py RECIPE LANG OUT` | tags (3D RENDER / RENDER 3D), hook, layer counter, labels + leaders from anchors, facts, question, CTA, captions, whip-blur cuts, blur on the loop seam; `src: photo` segments fit a photo/GIF over a blurred cover |
| `qa.py RECIPE LANG OUT` | duration, LUFS window, whisper on the final mix vs script (≥ 0.75), dark/frozen frames, contact sheet; exit 1 on failure |

Recipe essentials: `parts[].file/color/print_rot/hero_rot` (Euler XYZ degrees on the raw STL), `shots` (seconds),
`segments` (what the compositor shows when), `lang.<l>.vo[]` (`t`, `slot`, `text`), `hook`, `print_label`, `labels`,
`facts_label`, `question`, `cta`, `cta_t`. Timing of the cutter recipe: use 0–3 s, print 3–6.4 s, hero 6.4–9 s, use 9–12 s.

### Lessons from the generic build (Dec 2026)
- Strip/plane winding decides which side is the back face: a sheet built with rows going −Y needs faces `(a, a+NX, a+NX+1, a+1)` to face up.
- Transparent clip needs `transparent_max_bounces ≥ 8`, otherwise far walls of a thin part go black.
- Whisper `small` invents "Thanks for watching!" on clips that start without silence: pad 0.5 s and subtract it.
- Composio workbench cells die after ~60 s of MCP wait: run long downloads with `nohup` in `COMPOSIO_REMOTE_BASH_TOOL`.
- Cults API returns signed `fileUrl`s for the owner's own files: no need to ask the user for STLs.
