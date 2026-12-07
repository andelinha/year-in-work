"""Find the beat grid of a music file, so scene cuts and big reveals can land on the beat.

    python3 scripts/beats.py track.mp3          # prints tempo, first downbeat and beat count as JSON

Needs ffmpeg (to decode) and numpy. It estimates the tempo from the onset envelope's autocorrelation,
tracks beats with dynamic programming (Ellis, 2007), and picks the downbeat as the beat of each bar
with the most low-frequency (kick) energy. Accurate enough for music with a steady pulse; for rubato
or ambient tracks it says so (`confidence`), and the renderer then leaves the timing alone.
"""
import json
import subprocess
import sys

SR, HOP, NFFT = 22050, 512, 2048


def decode(path, sr=SR):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def onset_envelopes(y):
    import numpy as np
    n = 1 + (len(y) - NFFT) // HOP
    win = np.hanning(NFFT).astype(np.float32)
    frames = np.lib.stride_tricks.as_strided(y, shape=(n, NFFT), strides=(y.strides[0] * HOP, y.strides[0]))
    mag = np.abs(np.fft.rfft(frames * win, axis=1))
    logm = np.log1p(100 * mag)
    flux = np.maximum(0, np.diff(logm, axis=0))
    freqs = np.fft.rfftfreq(NFFT, 1 / SR)
    full = flux.sum(axis=1)
    low = flux[:, freqs < 150].sum(axis=1)
    norm = lambda e: (e - e.mean()) / (e.std() + 1e-9)  # noqa: E731
    return norm(np.concatenate([[0], full])), norm(np.concatenate([[0], low]))


def tempo(env, lo=70, hi=180, prior=120):
    import numpy as np
    fps = SR / HOP
    ac = np.correlate(env, env, mode="full")[len(env) - 1:]
    lags = np.arange(int(fps * 60 / hi), int(fps * 60 / lo) + 1)
    bpms = 60 * fps / lags
    weight = np.exp(-0.5 * (np.log2(bpms / prior) / 0.9) ** 2)   # prefer tempos near 120, gently
    score = ac[lags] * weight
    k = int(np.argmax(score))
    conf = float(ac[lags[k]] / (ac[0] + 1e-9))
    return float(bpms[k]), float(lags[k]), conf


def track(env, period, tightness=100.0):
    """Dynamic-programming beat tracker: best path of onsets spaced about one period apart."""
    import numpy as np
    n = len(env)
    score = env.astype(float).copy()
    back = np.full(n, -1)
    lo, hi = int(round(period / 2)), int(round(period * 2))
    for i in range(n):
        a, b = max(0, i - hi), i - lo
        if b <= a:
            continue
        prev = np.arange(a, b)
        pen = -tightness * np.log((i - prev) / period) ** 2
        cand = score[prev] + pen
        j = int(np.argmax(cand))
        if cand[j] > 0:
            score[i] += cand[j]
            back[i] = prev[j]
    i = int(np.argmax(score[-int(period * 2):])) + n - int(period * 2)
    beats = []
    while i >= 0:
        beats.append(i)
        i = back[i]
    return np.array(beats[::-1])


def analyze(path, beats_per_bar=4):
    import numpy as np
    y = decode(path)
    env, low = onset_envelopes(y)
    bpm, period, conf = tempo(env)
    b = track(env, period)
    fps = SR / HOP
    times = b / fps
    # the downbeat: which of the bar's beats carries the most kick energy
    phase = int(np.argmax([low[b[p::beats_per_bar]].mean() for p in range(beats_per_bar)])) if len(b) >= beats_per_bar else 0
    downbeats = times[phase::beats_per_bar]
    # the music proper starts at the first beat with clear energy
    strong = np.where(env[b] > 0.5)[0]
    first = float(times[strong[0]]) if len(strong) else float(times[0])
    first_down = float(downbeats[downbeats >= first - 1e-6][0]) if (downbeats >= first - 1e-6).any() else float(downbeats[0])
    return {"bpm": round(bpm, 2), "beat": round(60 / bpm, 4), "confidence": round(conf, 3),
            "beats": [round(float(t), 3) for t in times], "downbeats": [round(float(t), 3) for t in downbeats],
            "first_downbeat": round(first_down, 3), "duration": round(len(y) / SR, 3)}


def grid(path, beats_per_bar=4):
    """The beat grid in video time: the video starts on the first downbeat (the track is offset to it),
    beats are evenly spaced at the tracked mean, and `outro` is where the track's energy drops for good."""
    import numpy as np
    a = analyze(path, beats_per_bar)
    if a["confidence"] < 0.2 or len(a["beats"]) < 16:
        return None
    bt = np.array(a["beats"])
    y = decode(path)
    db = np.array(a["downbeats"])
    rms = np.array([np.sqrt(np.mean(y[int(t * SR):int(u * SR)] ** 2)) for t, u in zip(db[:-1], db[1:])])
    outro_track = None
    if len(rms) > 8:
        low = rms < np.median(rms) * 0.6
        for k in range(len(rms) - 2):   # the first bar after which every bar stays quiet
            if low[k:].all() and db[k] > a["first_downbeat"] + 20:
                outro_track = float(db[k])
                break
    # the tempo: a straight line through every beat of the steady part (the outro would bend it)
    steady = np.arange(len(bt))[bt < (outro_track or bt[-1] + 1)]
    slope, icpt = np.polyfit(steady, bt[steady], 1)
    beat = float(slope)
    k0 = int(np.argmin(np.abs(bt - a["first_downbeat"])))
    offset = float(icpt + slope * k0)   # the first downbeat, read off the line rather than one detected onset
    outro = round(outro_track - offset, 3) if outro_track else None
    return {"beat": round(beat, 5), "bar": round(beat * beats_per_bar, 5), "offset": round(offset, 3), "bpm": round(60 / beat, 2),
            "outro": outro, "duration": a["duration"], "confidence": a["confidence"]}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    a = analyze(sys.argv[1])
    print(json.dumps({k: a[k] for k in ("bpm", "beat", "confidence", "first_downbeat", "duration")} | {"beats": len(a["beats"])}, indent=2))
