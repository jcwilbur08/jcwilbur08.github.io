"""Usage: python render_audio.py EP_DIR  -> EP_DIR/episode.mp3
EP_DIR/script.json = {"show":..., "segments":[[title,[[speaker,text],...]],...]}
Per-line wav cache keyed by md5(speaker|text) so re-runs only synthesize changed lines."""
import sys, os, json, hashlib, base64, io, time, urllib.request, urllib.error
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

GKEY = os.environ.get("GOOGLE_TTS_API_KEY", "")
GCACHE = CACHE + "_google"; os.makedirs(GCACHE, exist_ok=True)
GV = CFG.get("google_voices", {})
GH = lambda s, t: f"{GCACHE}/{hashlib.md5((GV.get(s, '') + '|' + t).encode()).hexdigest()}.wav"
def g_synth(s, t):
    body = json.dumps({"input": {"text": prep(t)}, "voice": {"languageCode": "en-US", "name": GV[s]},
                       "audioConfig": {"audioEncoding": "LINEAR16", "sampleRateHertz": 24000}}).encode()
    for k in range(4):
        try:
            r = urllib.request.Request("https://texttospeech.googleapis.com/v1/text:synthesize?key=" + GKEY, data=body, headers={"Content-Type": "application/json"})
            d = json.load(urllib.request.urlopen(r, timeout=90))
            a, sr = sf.read(io.BytesIO(base64.b64decode(d["audioContent"])), dtype="float32"); sf.write(GH(s, t), a, sr); return
        except Exception as e:
            err = e; time.sleep(2 * (k + 1))
    raise RuntimeError(f"google tts failed: {type(err).__name__}")
def google_ok(L):
    """Synthesize every line with Google (cached). True only if ALL lines succeed, so voices are never mixed."""
    if not GKEY or not GV: print("google: no key/voices configured -> Kokoro", flush=True); return False
    try:
        for i, (s, t) in enumerate(L):
            if not os.path.exists(GH(s, t)): g_synth(s, t); print("g done", i, flush=True)
        return True
    except Exception as e:
        print("google failed (", e, ") -> falling back to Kokoro", flush=True); return False
def work(k, need, L):
    from kokoro_onnx import Kokoro
    kk = Kokoro(f"{MODELS}/kokoro.onnx", f"{MODELS}/voices.bin")
    for j, i in enumerate(need):
        if j % 2 != k: continue
        s, t = L[i]; a, sr = kk.create(prep(t), voice=CFG["hosts"][s], speed=1.0, lang="en-us"); sf.write(H(s, t), a, sr); print("done", i, flush=True)
if __name__ == "__main__":
    ep = sys.argv[1]; S = json.load(open(f"{ep}/script.json"))["segments"]
    L = [(s, t) for _, tt in S for s, t in tt]
    use_g = google_ok(L); HH = GH if use_g else H; print("ENGINE", "google" if use_g else "kokoro", flush=True)
    if not use_g:
        need = [i for i, (s, t) in enumerate(L) if not os.path.exists(H(s, t))]
        print("need", len(need), "of", len(L), flush=True)
        if need:
            ps = [Process(target=work, args=(k, need, L)) for k in range(2)]; [p.start() for p in ps]; [p.join() for p in ps]
    open(f"{ep}/engine.txt", "w").write("google" if use_g else "kokoro")
    out = []; sr = None
    for title, tt in S:
        for ti, (s, t) in enumerate(tt):
            a, r = sf.read(HH(s, t)); sr = sr or r; assert r == sr
            out.append(a.astype("float32")); out.append(np.zeros(int(sr * (0.75 if ti == len(tt) - 1 else 0.32)), dtype="float32"))
    x = np.concatenate(out); sf.write(f"{ep}/episode_raw.wav", x, sr); print("dur_min", round(len(x) / sr / 60, 1))
    os.system(f'ffmpeg -y -loglevel error -i {ep}/episode_raw.wav -af loudnorm=I=-16:TP=-1.5:LRA=11 -ac 1 -ar 44100 -c:a libmp3lame -b:a 96k {ep}/episode.mp3')
    print("mp3", os.path.getsize(f"{ep}/episode.mp3"))
