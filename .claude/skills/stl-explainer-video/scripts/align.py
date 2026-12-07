# Word timestamps for each voiceover line (faster-whisper, tiny.en from Hugging Face)
import json, sys
from faster_whisper import WhisperModel
import numpy as np, soundfile as sf
def load16(path):
    a, sr = sf.read(path, dtype='float32')
    if a.ndim > 1: a = a.mean(1)
    t = np.arange(0, len(a) / sr, 1 / 16000)
    return np.interp(t, np.arange(len(a)) / sr, a).astype(np.float32)
voice = sys.argv[1]
meta = json.load(open(f'vo_{voice}.json'))
m = WhisperModel('tiny.en', device='cpu', compute_type='int8')
for item in meta:
    segs, _ = m.transcribe(load16(f"vo_{voice}_{item['i']}.wav"), word_timestamps=True, language='en')
    words = [{'w': w.word.strip(), 's': round(w.start, 3), 'e': round(w.end, 3)} for s in segs for w in s.words]
    item['words'] = words
    print(item['i'], ' '.join(f"{w['w']}@{w['s']:.2f}" for w in words))
json.dump(meta, open(f'vo_{voice}.json', 'w'), indent=1)
