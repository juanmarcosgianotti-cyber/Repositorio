# Automatic QA of a finished short: duration, loudness, the voice says the script (whisper on the final mix),
# no black/frozen frames, and a contact sheet to look at.  Exit code 1 if a hard check fails.
# Usage: VENV/bin/python qa.py RECIPE.json LANG VIDEO.mp4
import sys, os, json, subprocess, re, difflib
import numpy as np
from PIL import Image
R = json.load(open(sys.argv[1])); LANG = sys.argv[2]; V = sys.argv[3]
WORK = os.environ.get('WORK_DIR') or os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), 'work')
L = R['lang'][LANG]; fails = []

def run(*a): return subprocess.run(a, capture_output=True, text=True)
dur = float(run('ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', V).stdout)
if abs(dur - R['dur']) > 0.25: fails.append(f'duration {dur:.2f} vs {R["dur"]}')
lu = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', run('ffmpeg', '-nostats', '-i', V, '-af', 'ebur128', '-f', 'null', '-').stderr)[-1])
if not -16.0 <= lu <= -13.0: fails.append(f'loudness {lu} LUFS')
# whisper on the final mix (music + SFX included): every VO line should be recognisable
wav = os.path.join(WORK, f'qa_{LANG}.wav'); run('ffmpeg', '-v', 'error', '-y', '-i', V, '-ac', '1', '-ar', '16000', wav)
from faster_whisper import WhisperModel
import soundfile as sf
a, _ = sf.read(wav, dtype='float32')
m = WhisperModel(os.environ.get('WHISPER_MODEL', 'small'), device='cpu', compute_type='int8')
segs, _ = m.transcribe(a, language=LANG, word_timestamps=False)
heard = ' '.join(s.text for s in segs)
norm = lambda s: re.sub(r'[^\wáéíóúñü ]', '', s.lower())
script = ' '.join(it['text'] for it in L['vo'])
ratio = difflib.SequenceMatcher(None, norm(script).split(), norm(heard).split()).ratio()
if ratio < 0.75: fails.append(f'voice/script match {ratio:.2f}')
# frames: black or frozen
tmp = os.path.join(WORK, 'qa_frames'); os.makedirs(tmp, exist_ok=True)
run('ffmpeg', '-v', 'error', '-y', '-i', V, '-vf', 'fps=2,scale=216:384', os.path.join(tmp, f'{LANG}_%03d.png'))
fr = sorted(f for f in os.listdir(tmp) if f.startswith(LANG + '_'))
ims = [np.asarray(Image.open(os.path.join(tmp, f)).convert('L'), np.float32) for f in fr]
dark = [i for i, x in enumerate(ims) if x.mean() < 12]
if dark: fails.append(f'dark frames at {[i / 2 for i in dark]} s')
frozen = sum(1 for p, q in zip(ims, ims[1:]) if np.abs(p - q).mean() < 0.4)
if frozen > 3: fails.append(f'{frozen} frozen half-seconds')
sheet = Image.new('RGB', (216 * 8, 384 * ((len(fr) + 7) // 8)))
for k, f in enumerate(fr): sheet.paste(Image.open(os.path.join(tmp, f)).convert('RGB'), ((k % 8) * 216, (k // 8) * 384))
sp = os.path.join(WORK, f'qa_sheet_{LANG}.jpg'); sheet.save(sp, quality=82)
print(json.dumps({'video': V, 'dur': round(dur, 2), 'lufs': lu, 'voice_match': round(ratio, 2), 'heard': heard.strip(),
                  'sheet': sp, 'fails': fails}, ensure_ascii=False, indent=1))
sys.exit(1 if fails else 0)
