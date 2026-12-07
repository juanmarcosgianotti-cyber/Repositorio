import numpy as np, soundfile as sf, json, sys, time
from kokoro_onnx import Kokoro
M = '../models/'
np.savez(M + 'voices.npz', **{v: np.fromfile(M + v + '.bin', dtype=np.float32).reshape(-1, 1, 256) for v in ['af_heart', 'am_michael', 'af_bella', 'am_puck']})
k = Kokoro(M + 'kokoro_q.onnx', M + 'voices.npz')
LINES = [
    "Guess what this printer is making.",
    "A hundred and fifty layers, each as thin as two sheets of paper.",
    "No supports. Flex the plate, and it pops right off.",
    "The trick? The tail catches your phone, and the back holds it at the perfect angle.",
    "Get the file on Cults three D. Link in bio.",
]
voice = sys.argv[1] if len(sys.argv) > 1 else 'af_heart'
speed = float(sys.argv[2]) if len(sys.argv) > 2 else 1.1
out = []
for i, t in enumerate(LINES):
    t0 = time.time()
    s, sr = k.create(t, voice=voice, speed=speed, lang='en-us')
    sf.write(f'vo_{voice}_{i}.wav', s, sr)
    out.append({'i': i, 'text': t, 'dur': len(s) / sr, 'sr': sr})
    print(i, round(len(s) / sr, 2), 's', 'gen', round(time.time() - t0, 2), 's', 'peak', round(float(np.abs(s).max()), 3))
json.dump(out, open(f'vo_{voice}.json', 'w'), indent=1)
