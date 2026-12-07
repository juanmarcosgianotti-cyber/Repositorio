# Voiceover for a recipe language: Microsoft neural voices via edge-tts (rate fitted to each line's slot),
# then faster-whisper word timings. Writes WORK/vo_<lang>_<i>.wav and WORK/vo_<lang>.json.
# Usage: VENV/bin/python gvoice.py RECIPE.json LANG
import sys, os, json, subprocess, asyncio
import numpy as np, soundfile as sf
R = json.load(open(sys.argv[1])); LANG = sys.argv[2]
RD = os.path.dirname(os.path.abspath(sys.argv[1]))
WORK = os.environ.get('WORK_DIR') or os.path.join(RD, 'work'); os.makedirs(WORK, exist_ok=True)
L = R['lang'][LANG]
CA = '/root/.ccr/ca-bundle.crt'
if os.path.exists(CA):                       # edge-tts verifies TLS with certifi: trust the sandbox proxy CA
    import certifi; certifi.where = lambda: CA
import edge_tts
PROXY = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')

async def say(text, voice, rate, out):
    await edge_tts.Communicate(text, voice, rate=rate, proxy=PROXY).save(out)

def dur(p):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                                capture_output=True, text=True).stdout)

TRIM = 'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse'
meta = []
for i, it in enumerate(L['vo']):
    rate = it.get('rate', 6)
    for _ in range(5):
        raw = os.path.join(WORK, f'vo_{LANG}_{i}.mp3'); wav = os.path.join(WORK, f'vo_{LANG}_{i}.wav')
        asyncio.run(say(it['speak'] if 'speak' in it else it['text'], L['voice'], f'{rate:+d}%', raw))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', TRIM, '-ar', '24000', '-ac', '1', wav], check=True)
        d = dur(wav)
        if d <= it['slot'] or rate >= 45: break
        rate = int(rate + (d / it['slot'] - 1) * 100 + 2)
    print(LANG, i, 'rate', rate, 'dur', round(d, 2), 'slot', it['slot'], flush=True)
    meta.append({'i': i, 'text': it['text'], 't': it['t'], 'dur': round(d, 3), 'rate': rate})

# word timings (whisper); keep the script's own spelling when the word counts match
from faster_whisper import WhisperModel
m = WhisperModel(os.environ.get('WHISPER_MODEL', 'small'), device='cpu', compute_type='int8')
def load16(p):
    a, sr = sf.read(p, dtype='float32')
    if a.ndim > 1: a = a.mean(1)
    t = np.arange(0, len(a) / sr, 1 / 16000)
    a = np.interp(t, np.arange(len(a)) / sr, a).astype(np.float32)
    return np.r_[np.zeros(8000, np.float32), a, np.zeros(8000, np.float32)]   # 0.5 s pads: no hallucinated text on clips that start hot
bad = 0
for it in meta:
    segs, _ = m.transcribe(load16(os.path.join(WORK, f"vo_{LANG}_{it['i']}.wav")), word_timestamps=True,
                           language=LANG, initial_prompt=it['text'])
    ws = [w for s in segs for w in s.words]
    for w in ws: w.start, w.end = max(0.0, w.start - 0.5), max(0.0, w.end - 0.5)
    sw = it['text'].split()
    if len(sw) == len(ws):
        it['words'] = [{'w': a, 's': round(w.start, 3), 'e': round(w.end, 3)} for a, w in zip(sw, ws)]
    else:   # spread the script words over the heard span, proportional to length
        bad += 1
        s0, e0 = (ws[0].start, ws[-1].end) if ws else (0.0, it['dur'])
        lens = np.array([len(x) + 1 for x in sw], float); edges = s0 + (e0 - s0) * np.r_[0, np.cumsum(lens)] / lens.sum()
        it['words'] = [{'w': a, 's': round(edges[k], 3), 'e': round(edges[k + 1], 3)} for k, a in enumerate(sw)]
        print('  count mismatch', len(sw), len(ws), [w.word for w in ws])
    it['heard'] = ' '.join(w.word.strip() for w in ws)
    print(it['i'], it['heard'])
json.dump(meta, open(os.path.join(WORK, f'vo_{LANG}.json'), 'w'), indent=1, ensure_ascii=False)
print('ok', LANG, 'mismatches', bad)
