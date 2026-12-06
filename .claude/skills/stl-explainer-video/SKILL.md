---
name: stl-explainer-video
description: Make a realistic vertical (9:16) explainer short for a 3D-printable design from its own STL: Blender Cycles render of the print (nozzle cam, layer timelapse with infill, plate flex and pop-off), the finished part in use on a desk, an AI voiceover (Kokoro, Apache-2.0), word-by-word captions (faster-whisper timings), procedural music and SFX, mixed and encoded for TikTok/Reels/Shorts. Use when asked for a promo, social or "how it works" video of an STL or a Cults3D listing.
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
