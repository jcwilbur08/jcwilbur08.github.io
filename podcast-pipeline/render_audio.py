"""Usage: python render_audio.py EP_DIR  -> EP_DIR/episode.mp3
EP_DIR/script.json = {"show":..., "segments":[[title,[[speaker,text],...]],...]}
Per-line wav cache keyed by md5(speaker|text) so re-runs only synthesize changed lines."""
import sys, os, json, hashlib
from multiprocessing import Process
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import soundfile as sf, numpy as np
from tts_prep import prep as _prep
CFG = json.load(open(os.path.join(HERE, "config.json")))
MODELS = os.environ.get("KOKORO_DIR", os.path.expanduser("~/kokoro-models"))
CACHE = os.environ.get("WAV_CACHE", os.path.expanduser("~/wavh")); os.makedirs(CACHE, exist_ok=True)
def prep(t):
    for k, v in CFG["pron"].items(): t = t.replace(k, v)
    return _prep(t)
H = lambda s, t: f"{CACHE}/{hashlib.md5((s + '|' + t).encode()).hexdigest()}.wav"
def work(k, need, L):
    from kokoro_onnx import Kokoro
    kk = Kokoro(f"{MODELS}/kokoro.onnx", f"{MODELS}/voices.bin")
    for j, i in enumerate(need):
        if j % 2 != k: continue
        s, t = L[i]; a, sr = kk.create(prep(t), voice=CFG["hosts"][s], speed=1.0, lang="en-us"); sf.write(H(s, t), a, sr); print("done", i, flush=True)
if __name__ == "__main__":
    ep = sys.argv[1]; S = json.load(open(f"{ep}/script.json"))["segments"]
    L = [(s, t) for _, tt in S for s, t in tt]
    need = [i for i, (s, t) in enumerate(L) if not os.path.exists(H(s, t))]
    print("need", len(need), "of", len(L), flush=True)
    if need:
        ps = [Process(target=work, args=(k, need, L)) for k in range(2)]; [p.start() for p in ps]; [p.join() for p in ps]
    out = []; sr = None
    for title, tt in S:
        for ti, (s, t) in enumerate(tt):
            a, r = sf.read(H(s, t)); sr = sr or r; assert r == sr
            out.append(a.astype("float32")); out.append(np.zeros(int(sr * (0.75 if ti == len(tt) - 1 else 0.32)), dtype="float32"))
    x = np.concatenate(out); sf.write(f"{ep}/episode_raw.wav", x, sr); print("dur_min", round(len(x) / sr / 60, 1))
    os.system(f'ffmpeg -y -loglevel error -i {ep}/episode_raw.wav -af loudnorm=I=-16:TP=-1.5:LRA=11 -ac 1 -ar 44100 -c:a libmp3lame -b:a 96k {ep}/episode.mp3')
    print("mp3", os.path.getsize(f"{ep}/episode.mp3"))
