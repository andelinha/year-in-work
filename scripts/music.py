#!/usr/bin/env python3
"""Original background music for year-in-work videos, composed in code.

The default style, "afro-lofi", is an instrumental Afro lo-fi groove: a kalimba (mbira) melody,
amapiano-style log drums, shakers and rim clicks on a syncopated Afrobeats bounce, a talking-drum
fill every few bars, warm electric-piano chords, vinyl crackle and a little tape wobble.
No vocals, no samples, nothing downloaded: every sound is synthesised here, so the track is
original and can be shared with the video.

Three styles:
    afrobeats   (default) modern Afrobeats, about 108 BPM: swung tresillo groove, interlocking highlife
                guitars, agogo bell, congas and talking drum, shakers, round bass, warm chords, marimba hook
    afro-house  deep, melodic Afro house with energy, about 122 BPM: four-on-the-floor kick,
                rolling bass, tribal congas, offbeat hats, warm minor chords, a marimba hook with echo,
                a build and a drop
    afro-lofi   the calmer groove described above, about 102 BPM

Usage:
    python3 scripts/music.py SECONDS out.wav [--style afrobeats|afro-house|afro-lofi] [--seed N]

Needs numpy.
"""
import sys
import wave

import numpy as np

SR = 44100


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def t_(sec):
    return np.arange(int(sec * SR)) / SR


def place(buf, x, at, gain=1.0, pan=0.0):
    """Add mono sound x into stereo buf at sample index `at`, with equal-power pan (-1 left, +1 right)."""
    if at < 0:
        x, at = x[-at:], 0
    if at >= len(buf) or len(x) == 0:
        return
    n = min(len(x), len(buf) - at)
    a = (pan + 1) * np.pi / 4
    buf[at:at + n, 0] += x[:n] * gain * np.cos(a)
    buf[at:at + n, 1] += x[:n] * gain * np.sin(a)


def spectral(x, fn):
    """Filter a mono or stereo signal with a magnitude response fn(freqs) using one FFT."""
    X = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    h = fn(f)
    return np.fft.irfft(X * (h[:, None] if X.ndim == 2 else h), n=len(x), axis=0)


def lowpass(x, fc, order=2):
    return spectral(x, lambda f: 1 / np.sqrt(1 + (f / fc) ** (2 * order)))


def highpass(x, fc, order=2):
    return spectral(x, lambda f: 1 / np.sqrt(1 + (fc / np.maximum(f, 1e-3)) ** (2 * order)))


def bandpass(x, lo, hi):
    return highpass(lowpass(x, hi), lo)


# ---------------------------------------------------------------- instruments
def kick():
    t = t_(0.42)
    f = 46 + 82 * np.exp(-t * 32)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7.5)
    click = np.random.default_rng(1).standard_normal(len(t)) * np.exp(-t * 900) * 0.25
    return np.tanh(1.6 * (body + click)) * 0.9


def log_drum(f0, length=0.55):
    """Amapiano log drum: a pitched, slightly overdriven thump that bends down onto the note."""
    t = t_(length)
    f = f0 * (1 + 0.45 * np.exp(-t * 55))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)) * np.exp(-t * 6.5)
    x *= np.minimum(1, t / 0.004)
    return np.tanh(2.4 * x) / np.tanh(2.4) * 0.8


def noise_hit(rng, length, decay, lo, hi, attack=0.002):
    t = t_(length)
    n = bandpass(rng.standard_normal(len(t)), lo, hi)
    n /= np.max(np.abs(n)) + 1e-9
    return n * np.exp(-t * decay) * np.minimum(1, t / attack)


def rim():
    t = t_(0.06)
    tone = np.sin(2 * np.pi * 1750 * t) * np.exp(-t * 90) + 0.6 * np.sin(2 * np.pi * 480 * t) * np.exp(-t * 70)
    return tone * 0.6


def clap(rng):
    out = np.zeros(int(0.22 * SR))
    for k, d in enumerate((0, 0.011, 0.023)):
        h = noise_hit(rng, 0.2, 60 if k < 2 else 18, 900, 3200)
        place_mono(out, h * (0.6 if k < 2 else 1.0), int(d * SR))
    return out * 0.7


def place_mono(buf, x, at):
    n = min(len(x), len(buf) - at)
    if n > 0:
        buf[at:at + n] += x[:n]


def talking_drum(f0, length=0.32, up=True):
    """A squeezed hourglass drum: the pitch rises (or falls) while the note rings."""
    t = t_(length)
    bend = (1 + 0.5 * (1 - np.exp(-t * 18))) if up else (1.45 - 0.45 * (1 - np.exp(-t * 14)))
    ph = 2 * np.pi * np.cumsum(f0 * bend) / SR
    return (np.sin(ph) + 0.25 * np.sin(2 * ph)) * np.exp(-t * 9) * np.minimum(1, t / 0.003) * 0.7


def kalimba(f0, length=1.6):
    """Mbira / kalimba tine: a clean fundamental plus the bright, slightly out-of-tune overtone of a metal tine."""
    t = t_(length)
    x = (np.sin(2 * np.pi * f0 * t) * np.exp(-t * 3.2)
         + 0.22 * np.sin(2 * np.pi * f0 * 5.43 * t) * np.exp(-t * 16)
         + 0.10 * np.sin(2 * np.pi * f0 * 2.0 * t) * np.exp(-t * 7))
    x *= np.minimum(1, t / 0.0025)
    return x * 0.5


def rhodes(freqs, length):
    """Electric-piano chord with a soft attack, bell-like overtones and tremolo."""
    t = t_(length)
    x = np.zeros(len(t))
    for f in freqs:
        x += (np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 2.4)
              + 0.12 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 5))
    env = np.minimum(1, t / 0.02) * (0.35 + 0.65 * np.exp(-t * 0.9)) * np.minimum(1, (length - t) / 0.12)
    trem = 1 - 0.18 * (0.5 + 0.5 * np.sin(2 * np.pi * 4.6 * t))
    return x * env * trem / len(freqs) * 0.55


# ---------------------------------------------------------------- composition
CHORDS = [  # A minor, lo-fi jazz voicings: Am9, Fmaj7, Dm9, Em7
    {"root": 33, "pad": [60, 64, 67, 71], "tones": [69, 72, 76, 79]},
    {"root": 29, "pad": [57, 60, 64, 67], "tones": [69, 72, 76, 79]},
    {"root": 38, "pad": [53, 57, 60, 64], "tones": [69, 72, 74, 76]},
    {"root": 40, "pad": [55, 59, 62, 64], "tones": [67, 74, 76, 79]},
]
KICK = [[0, 7, 10], [0, 7, 10, 14]]
LOG = [[(2, 0), (5, 0), (10, 12), (14, 7)], [(3, 0), (6, 0), (11, 7), (13, 12)]]
SHAKE = [0.32, 0.55, 0.42, 0.85] * 4


def make_track(duration, seed=0, bpm=102):
    rng = np.random.default_rng(seed)
    step = 60 / bpm / 4
    bar = 16 * step
    n_bars = int(np.ceil(duration / bar)) + 1
    total = int((duration + 1.5) * SR)
    drums = np.zeros((total, 2))
    music = np.zeros((total, 2))

    def at(b, s, jitter=0.004):
        swing = 0.1 * step if s % 2 else 0
        return int((b * bar + s * step + swing + rng.uniform(-jitter, jitter)) * SR)

    K, R = kick(), rim()
    claps = [clap(rng) for _ in range(3)]
    shakers = [noise_hit(rng, 0.09, 55, 3500, 11000) for _ in range(4)]
    hats = [noise_hit(rng, 0.2, 22, 5000, 12000) for _ in range(2)]

    # a two-bar kalimba motif per chord pair, varied every four bars
    def motif(chord, var):
        r = np.random.default_rng(seed * 100 + var)
        steps = [0, 3, 6, 8, 10, 13] if var % 2 == 0 else [0, 2, 6, 9, 11, 14]
        notes, i = [], r.integers(0, len(chord["tones"]))
        for _ in steps:
            i = int(np.clip(i + r.choice([-1, 0, 1, 1, 2]), 0, len(chord["tones"]) - 1))
            notes.append(chord["tones"][i])
        return list(zip(steps, notes))

    intro, outro = 2, 2
    for b in range(n_bars):
        ch = CHORDS[b % 4]
        full = intro <= b < n_bars - outro
        drop = full and b % 8 == 7
        # chords and melody all the way through
        place(music, rhodes([hz(m) for m in ch["pad"]], bar * 1.02), at(b, 0, 0), 1.3, 0)
        for s, m in motif(ch, (b // 4) * 4 + b % 4):
            v = 0.55 + 0.35 * rng.random()
            place(music, kalimba(hz(m)), at(b, s), v * (1.0 if not full else 1.5), 0.35 if m > 72 else -0.2)
        # shaker from the first bar, softer in the intro and outro
        for s in range(16):
            place(drums, shakers[s % 4], at(b, s), SHAKE[s] * (1.6 if full else 0.8) * (0.9 + 0.2 * rng.random()), 0.45)
        if not full:
            continue
        for s in (2, 6, 10, 14):
            place(drums, hats[s // 4 % 2], at(b, s), 0.6, -0.4)
        for s in (3, 6, 11, 14):
            place(drums, R, at(b, s), 0.5 * (0.8 + 0.4 * rng.random()), -0.25)
        for s in (4, 12):
            place(drums, claps[(b + s) % 3], at(b, s), 0.6, 0.05)
        if drop:   # a breath: no kick or log drum, a talking-drum phrase instead
            for s, up, f in ((8, True, 190), (10, False, 230), (12, True, 170), (13, True, 210), (14, False, 250)):
                place(drums, talking_drum(f, up=up), at(b, s), 0.5, -0.5)
            continue
        for s in KICK[b % 2]:
            place(drums, K, at(b, s, 0.002), 0.55, 0)
        for s, iv in LOG[(b // 2) % 2]:
            place(drums, log_drum(hz(ch["root"] + 12 + iv) / 2), at(b, s, 0.003), 0.36, 0)
        if b % 4 == 3:
            for s, up in ((13, True), (15, False)):
                place(drums, talking_drum(200, 0.25, up), at(b, s), 0.35, -0.55)

    # space: a short plate-like reverb on the melodic parts
    ir_t = t_(1.5)
    irs = []
    for c in range(2):
        ir = np.random.default_rng(7 + c).standard_normal(len(ir_t)) * np.exp(-ir_t * 3.2)
        irs.append(lowpass(ir, 4500) * 0.012)
    L = 1 << int(np.ceil(np.log2(total + len(ir_t))))
    wet = np.stack([np.fft.irfft(np.fft.rfft(music[:, c], L) * np.fft.rfft(irs[c], L), L)[:total] for c in range(2)], axis=1)
    music = lowpass(music, 5200, 1) + wet * 0.9

    # tape wobble on the melodic bus
    tt = np.arange(total) / SR
    warp = tt + 0.0011 * np.sin(2 * np.pi * 0.47 * tt) + 0.0004 * np.sin(2 * np.pi * 3.1 * tt)
    music = np.stack([np.interp(warp, tt, music[:, c]) for c in range(2)], axis=1)

    mix = drums * 0.9 + music * 1.1
    # vinyl: low hiss and sparse crackle
    hiss = lowpass(highpass(rng.standard_normal((total, 2)), 1500), 6000) * 0.006
    crackle = np.zeros((total, 2))
    for i in rng.integers(0, total, int(duration * 9)):
        place(crackle, noise_hit(rng, 0.004, 900, 2000, 9000), int(i), 0.06 * rng.random(), rng.uniform(-0.6, 0.6))
    mix = mix + hiss + crackle

    # lo-fi master: soften the top, gentle glue, fades, normalise
    mix = lowpass(mix, 11000, 1)
    mix = highpass(mix, 32, 2)
    mix = np.tanh(1.25 * mix / (np.max(np.abs(mix)) + 1e-9)) / np.tanh(1.25)
    n = int(duration * SR)
    mix = mix[:n]
    fade_in, fade_out = int(0.6 * SR), int(min(3.0, duration / 4) * SR)
    mix[:fade_in] *= np.linspace(0, 1, fade_in)[:, None]
    mix[-fade_out:] *= np.linspace(1, 0, fade_out)[:, None] ** 1.5
    return mix / (np.max(np.abs(mix)) + 1e-9) * 0.89


# ================================================================ deep Afro house
def saw(f, t, n=12, phase=0.0):
    x = np.zeros_like(t)
    for k in range(1, n + 1):
        if f * k > 15000:
            break
        x += np.sin(2 * np.pi * f * k * t + phase * k) / k
    return x


def sweep(x, f0, f1, q=0.0):
    """Low-pass whose cutoff glides from f0 to f1 Hz across the signal (short-time FFT, overlap-add)."""
    n, hop = 2048, 512
    win = np.hanning(n)
    pad = np.pad(x, ((n, n), (0, 0)) if x.ndim == 2 else (n, n))
    out = np.zeros_like(pad)
    norm = np.zeros(len(pad))
    frames = range(0, len(pad) - n, hop)
    f = np.fft.rfftfreq(n, 1 / SR)
    for k, i in enumerate(frames):
        fc = f0 * (f1 / f0) ** (k / max(1, len(frames) - 1))
        h = 1 / np.sqrt(1 + (f / fc) ** 4) * (1 + q * np.exp(-((f - fc) / (0.25 * fc)) ** 2))
        seg = pad[i:i + n] * (win[:, None] if pad.ndim == 2 else win)
        F = np.fft.rfft(seg, axis=0) * (h[:, None] if pad.ndim == 2 else h)
        out[i:i + n] += np.fft.irfft(F, n=n, axis=0) * (win[:, None] if pad.ndim == 2 else win)
        norm[i:i + n] += win ** 2
    out /= np.maximum(norm, 1e-3)[:, None] if pad.ndim == 2 else np.maximum(norm, 1e-3)
    return out[n:n + len(x)]


def house_kick():
    t = t_(0.38)
    f = 47 + 115 * np.exp(-t * 30)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 8.5)
    click = np.random.default_rng(3).standard_normal(len(t)) * np.exp(-t * 1200) * 0.35
    return np.tanh(1.9 * (body + click)) * 0.95


def conga(f0, slap=0.35, rng=None, length=0.3):
    t = t_(length)
    f = f0 * (1 + 0.28 * np.exp(-t * 45))
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 13)
    n = (rng or np.random.default_rng(5)).standard_normal(len(t))
    slapn = bandpass(n, 900, 4500) * np.exp(-t * 70)
    slapn /= np.max(np.abs(slapn)) + 1e-9
    return (tone + slap * slapn) * np.minimum(1, t / 0.0015) * 0.7


def marimba(f0, length=1.0):
    t = t_(length)
    x = (np.sin(2 * np.pi * f0 * t) * np.exp(-t * 5.5) + 0.32 * np.sin(2 * np.pi * 4 * f0 * t) * np.exp(-t * 16)
         + 0.08 * np.sin(2 * np.pi * 9.9 * f0 * t) * np.exp(-t * 30))
    return x * np.minimum(1, t / 0.002) * 0.55


def house_bass(f0, length=0.24):
    t = t_(length)
    x = np.sin(2 * np.pi * f0 * t) + 0.3 * np.sin(2 * np.pi * 2 * f0 * t) + 0.08 * np.sin(2 * np.pi * 3 * f0 * t)
    env = np.minimum(1, t / 0.006) * np.exp(-t * 4.5) * np.minimum(1, (length - t) / 0.03)
    return np.tanh(1.8 * x * env) * 0.8


def house_pad(freqs, length):
    t = t_(length)
    x = np.zeros(len(t))
    for j, f in enumerate(freqs):
        for d in (-0.0045, 0.0045):
            x += saw(f * (1 + d), t, 10, phase=j + d * 100)
    x /= 2 * len(freqs)
    env = np.minimum(1, t / 0.35) * np.minimum(1, (length - t) / 0.25)
    return lowpass(x, 1600, 2) * env * 0.9


def stab(freqs, length=0.32):
    t = t_(length)
    x = sum(saw(f, t, 9) for f in freqs) / len(freqs)
    return lowpass(x, 2600, 2) * np.exp(-t * 11) * np.minimum(1, t / 0.003) * 0.8


def riser(length):
    t = t_(length)
    n = np.random.default_rng(11).standard_normal((len(t), 2))
    x = sweep(n, 400, 9000) * (t / length)[:, None] ** 2 * 0.25
    tone = np.sin(2 * np.pi * np.cumsum(220 * 2 ** (2 * t / length)) / SR) * (t / length) ** 3 * 0.12
    return x + tone[:, None]


HOUSE_CHORDS = [  # A minor: Am9, Fmaj9, Cmaj7, G6/9, voiced warm and low
    {"bass": 45, "pad": [57, 60, 64, 67, 71], "stab": [60, 64, 67, 71], "tones": [69, 72, 76, 79, 81]},
    {"bass": 41, "pad": [57, 60, 64, 67, 69], "stab": [57, 60, 64, 67], "tones": [69, 72, 76, 79, 81]},
    {"bass": 48, "pad": [55, 59, 60, 64, 67], "stab": [59, 60, 64, 67], "tones": [67, 72, 76, 79, 84]},
    {"bass": 43, "pad": [55, 57, 59, 62, 64], "stab": [57, 59, 62, 67], "tones": [67, 69, 74, 76, 79]},
]
HOUSE_BASS = [(2, 0), (3, 0), (6, 0), (10, 12), (11, 0), (14, 7)]
CONGA_A = [(3, 330), (6, 250), (7, 250), (10, 330), (11, 250), (14, 250), (15, 330)]
CONGA_B = [(2, 440), (3, 330), (6, 250), (9, 440), (10, 330), (13, 250), (14, 330)]


def afro_house(duration, seed=0, bpm=122):
    """Deep, melodic Afro house with energy: four-on-the-floor kick, rolling bass, tribal congas,
    offbeat hats and shakers, warm minor chords, a hypnotic marimba hook with echo, a build and a drop."""
    rng = np.random.default_rng(seed)
    step = 60 / bpm / 4
    bar = 16 * step
    n_bars = int(np.ceil(duration / bar)) + 1
    total = int((duration + 2) * SR)
    drums = np.zeros((total, 2))
    bassb = np.zeros((total, 2))
    padb = np.zeros((total, 2))
    lead = np.zeros((total, 2))
    fx = np.zeros((total, 2))

    def at(b, s, jitter=0.003):
        return int((b * bar + s * step + rng.uniform(-jitter, jitter)) * SR)

    intro = 4 if n_bars >= 24 else 2
    brk = max(intro + 6, int(n_bars * 0.5))      # two-bar breakdown, then the drop
    drop = brk + 2
    outro = n_bars - 2
    K = house_kick()
    claps = [clap(rng) for _ in range(3)]
    shakers = [noise_hit(rng, 0.08, 60, 4000, 12000) for _ in range(4)]
    ohat = noise_hit(rng, 0.3, 10, 6500, 15000)
    chat = noise_hit(rng, 0.05, 80, 7000, 15000)
    congas = {f: conga(f, rng=rng) for f in (250, 330, 440)}
    kick_times = []

    # the hook: a two-bar marimba phrase, varied a little per person
    r = np.random.default_rng(seed + 17)
    hook_steps = [0, 3, 6, 8, 11, 14, 16 + 2, 16 + 6, 16 + 8, 16 + 12]
    def hook(ch, b):
        i, out = 2, []
        for s in hook_steps:
            i = int(np.clip(i + r.choice([-1, 0, 1, 1, -2]), 0, 4))
            if (s >= 16) == (b % 2 == 1):
                out.append((s % 16, ch["tones"][i]))
        return out

    for b in range(n_bars):
        ch = HOUSE_CHORDS[(b // 2) % 4] if b >= intro else HOUSE_CHORDS[b % 4 if intro > 2 else 0]
        is_intro, is_break, is_drop, is_outro = b < intro, brk <= b < drop, drop <= b < outro, b >= outro
        energy = 1.0 if is_drop else 0.8
        # pads everywhere (swept open in the intro)
        place(padb, house_pad([hz(m) for m in ch["pad"]], bar * 1.01), at(b, 0, 0), 0.85 if not is_drop else 0.7, 0)
        # shakers and percussion
        for s in range(16):
            place(drums, shakers[s % 4], at(b, s), SHAKE[s] * (2.4 if not is_intro else 1.2), 0.4)
        congas_on = not is_outro
        pat = CONGA_A if b % 2 == 0 else CONGA_B
        for s, f in (pat if congas_on else []):
            place(drums, congas[f], at(b, s), (0.95 if is_drop else 0.7) * (0.8 + 0.4 * rng.random()), -0.45 if f > 300 else 0.3)
        # the hook (sparse before the drop, full after)
        for s, m in hook(ch, b):
            if is_intro and b < intro - 2:
                continue
            place(lead, marimba(hz(m)), at(b, s), 0.75 if (is_drop or is_break) else 0.5, 0.2)
        if is_break:
            if b == drop - 1:   # snare-roll build into the drop
                for s in range(16):
                    place(drums, claps[s % 3], at(b, s, 0.001), 0.15 + 0.5 * s / 15, 0)
            continue
        if is_intro:
            if b == intro - 1:
                place(fx, riser(bar)[:, 0], at(b, 0, 0), 1.0, 0)
            continue
        # groove: kick, clap, hats, bass
        for s in (0, 4, 8, 12):
            place(drums, K, at(b, s, 0.001), 0.6, 0)
            kick_times.append(b * bar + s * step)
        for s in (4, 12):
            place(drums, claps[(b + s) % 3], at(b, s), 0.75, 0.05)
        for s in (2, 6, 10, 14):
            place(drums, ohat, at(b, s), 1.05 * energy, -0.3)
        if is_drop:
            for s in range(1, 16, 2):
                place(drums, chat, at(b, s), 0.45, 0.35)
            for s in (2, 7, 10):   # offbeat chord stabs
                place(padb, stab([hz(m) for m in ch["stab"]]), at(b, s), 0.85, -0.15 if s == 7 else 0.15)
        if not is_outro:
            for s, iv in HOUSE_BASS:
                place(bassb, house_bass(hz(ch["bass"] - 12 + iv)), at(b, s, 0.002), 0.55, 0)
        if b == drop:   # impact on the downbeat of the drop
            t = t_(1.2)
            boom = np.sin(2 * np.pi * np.cumsum(55 * np.exp(-t * 1.2) + 25) / SR) * np.exp(-t * 3)
            place(fx, boom, at(b, 0, 0), 0.6, 0)
            place(fx, noise_hit(rng, 1.6, 2.5, 3000, 14000), at(b, 0, 0), 0.22, 0)
    # breakdown riser
    rz = riser(2 * bar)
    place(fx, rz[:, 0], int(brk * bar * SR), 1.0, -0.4)
    place(fx, rz[:, 1], int(brk * bar * SR), 1.0, 0.4)

    # intro filter opening and outro closing on the pads
    a, z = int(intro * bar * SR), int(outro * bar * SR)
    padb[:a] = sweep(padb[:a], 250, 2400)
    padb[z:] = sweep(padb[z:], 2400, 300)

    # sidechain pump from the kick on bass and pads
    duck = np.ones(total)
    kern = np.exp(-np.arange(int(0.22 * SR)) / (0.07 * SR))
    imp = np.zeros(total)
    for kt in kick_times:
        i = int(kt * SR)
        if i < total:
            imp[i] = 1
    env = np.convolve(imp, kern)[:total]
    duck = 1 - 0.55 * np.clip(env, 0, 1)
    bassb *= duck[:, None]
    padb *= (1 - 0.4 * np.clip(env, 0, 1))[:, None]

    # ping-pong echo on the hook (dotted eighth), plus a short room
    d = int(3 * step * SR)
    echo = np.zeros_like(lead)
    for k in range(1, 5):
        g = 0.42 ** k
        src = lead[:-d * k] if d * k < total else lead[:0]
        if k % 2:
            echo[d * k:, 0] += src[:, 1] * g
            echo[d * k:, 1] += src[:, 0] * g * 0.4
        else:
            echo[d * k:, 1] += src[:, 0] * g
            echo[d * k:, 0] += src[:, 1] * g * 0.4
    lead = lowpass(lead + echo * 0.8, 6500, 1)

    ir_t = t_(1.1)
    L = 1 << int(np.ceil(np.log2(total + len(ir_t))))
    room = np.zeros_like(lead)
    for c in range(2):
        ir = lowpass(np.random.default_rng(31 + c).standard_normal(len(ir_t)) * np.exp(-ir_t * 4.2), 5000) * 0.01
        room[:, c] = np.fft.irfft(np.fft.rfft(lead[:, c] + padb[:, c] * 0.6 + drums[:, c] * 0.15, L) * np.fft.rfft(ir, L), L)[:total]

    mix = drums * 1.0 + bassb * 0.9 + padb * 1.05 + lead * 1.5 + fx * 0.8 + room * 1.0
    mix = highpass(mix, 28, 2)
    mix = lowpass(mix, 16000, 1)
    mix = spectral(mix, lambda f: 1 + 0.55 / (1 + (5000 / np.maximum(f, 1)) ** 2))   # a little sparkle on top
    mix = np.tanh(1.5 * mix / (np.max(np.abs(mix)) + 1e-9)) / np.tanh(1.5)
    n = int(duration * SR)
    mix = mix[:n]
    fi, fo = int(0.3 * SR), int(min(2.5, duration / 5) * SR)
    mix[:fi] *= np.linspace(0, 1, fi)[:, None]
    mix[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.3
    return mix / (np.max(np.abs(mix)) + 1e-9) * 0.9


# ================================================================ Afrobeats
def guitar(f0, length=0.3, mute=True, rng=None):
    """Highlife-style electric guitar pluck (additive strings with a pick click); palm-muted by default."""
    t = t_(length)
    x = np.zeros(len(t))
    for k in range(1, 13):
        fk = f0 * k * (1 + 0.0003 * k * k)
        if fk > 11000:
            break
        decay = (7 if mute else 2.6) + k * (2.4 if mute else 1.1)
        x += np.sin(2 * np.pi * fk * t + 0.7 * k) * np.exp(-t * decay) / k ** 1.05
    n = (rng or np.random.default_rng(9)).standard_normal(len(t))
    pick = bandpass(n, 2000, 7000) * np.exp(-t * 500)
    pick /= np.max(np.abs(pick)) + 1e-9
    return (x * 0.5 + 0.12 * pick) * np.minimum(1, t / 0.0008) * np.minimum(1, (length - t) / 0.01)


def bell(f0, length=0.25):
    """Agogo bell: bright, inharmonic and short."""
    t = t_(length)
    x = (np.sin(2 * np.pi * f0 * t) + 0.5 * np.sin(2 * np.pi * 2.76 * f0 * t) * np.exp(-t * 20)
         + 0.25 * np.sin(2 * np.pi * 5.4 * f0 * t) * np.exp(-t * 40))
    return x * np.exp(-t * 14) * np.minimum(1, t / 0.001) * 0.4


def ab_bass(f0, length=0.3):
    t = t_(length)
    f = f0 * (1 + 0.06 * np.exp(-t * 60))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)
    env = np.minimum(1, t / 0.005) * np.exp(-t * 3.5) * np.minimum(1, (length - t) / 0.03)
    return np.tanh(1.7 * x * env) * 0.8


def ab_kick():
    t = t_(0.3)
    f = 52 + 120 * np.exp(-t * 35)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 10)
    click = np.random.default_rng(4).standard_normal(len(t)) * np.exp(-t * 1400) * 0.4
    return np.tanh(2.0 * (body + click)) * 0.9


def snare(rng):
    t = t_(0.22)
    tone = np.sin(2 * np.pi * 200 * t) * np.exp(-t * 30) * 0.5
    n = bandpass(rng.standard_normal(len(t)), 1500, 9000)
    n /= np.max(np.abs(n)) + 1e-9
    return (tone + n * np.exp(-t * 22)) * np.minimum(1, t / 0.001) * 0.7


AB_CHORDS = [  # C major, the bright IV-V-iii-vi loop: Fmaj7, G6, Em7, Am7
    {"bass": 29, "pad": [53, 57, 60, 64], "gtr": [69, 72, 76, 77], "lead": [69, 72, 76, 79]},
    {"bass": 31, "pad": [55, 59, 62, 64], "gtr": [71, 74, 76, 79], "lead": [67, 74, 76, 79]},
    {"bass": 28, "pad": [52, 55, 59, 62], "gtr": [67, 71, 74, 76], "lead": [67, 69, 74, 76]},
    {"bass": 33, "pad": [57, 60, 64, 67], "gtr": [69, 72, 76, 79], "lead": [69, 72, 76, 81]},
]
AB_KICK = [[0, 6, 10], [0, 6, 10, 13]]
AB_RIM = [3, 7, 10, 14]
AB_BELL = [(0, 1), (2, 0), (5, 1), (7, 0), (10, 1), (12, 0), (14, 0)]
AB_BASS = [(0, 0), (3, 0), (6, 12), (8, 7), (11, 0), (14, 10)]
GTR1 = [(0, 3), (2, 2), (3, 1), (6, 3), (8, 2), (10, 1), (11, 2), (14, 3)]   # (step, chord-tone index): rolling top line
GTR2 = [(1, 0), (5, 1), (9, 0), (13, 1)]                                      # answering low double-stops
CONGA_AB = [(2, 330), (3, 250), (7, 330), (9, 250), (11, 330), (14, 250), (15, 250)]


def afrobeats(duration, seed=0, bpm=108):
    """Modern Afrobeats: a bouncy, swung groove (tresillo kick, rim and clap), interlocking highlife guitars,
    agogo bell, congas and talking drum, shakers, a round bassline, warm chords and a marimba hook.
    Intro, groove, a short percussion break, then a fuller, higher-energy second half."""
    rng = np.random.default_rng(seed)
    step = 60 / bpm / 4
    bar = 16 * step
    swing = 0.16 * step   # the Afrobeats bounce: late off-beat sixteenths
    n_bars = int(np.ceil(duration / bar)) + 1
    total = int((duration + 2) * SR)
    drums, bassb, music, lead, fx = (np.zeros((total, 2)) for _ in range(5))

    def at(b, s, jitter=0.003):
        return int((b * bar + s * step + (swing if s % 2 else 0) + rng.uniform(-jitter, jitter)) * SR)

    intro = 2
    brk = max(intro + 6, int(n_bars * 0.48))
    full = brk + 1
    outro = n_bars - 2
    K = ab_kick()
    snares = [snare(rng) for _ in range(3)]
    claps = [clap(rng) for _ in range(3)]
    shakers = [noise_hit(rng, 0.07, 65, 4500, 12000) for _ in range(4)]
    bells = [bell(620), bell(930)]
    congas = {f: conga(f, rng=rng) for f in (250, 330)}
    R = rim()
    kick_times = []
    r = np.random.default_rng(seed + 29)
    hook_steps = [0, 2, 4, 7, 10, 12, 14]

    for b in range(n_bars):
        ch = AB_CHORDS[b % 4]
        is_intro, is_break, is_full, is_outro = b < intro, b == brk, full <= b < outro, b >= outro
        lift = 1.15 if is_full else 1.0
        # warm chords
        place(music, rhodes([hz(m) for m in ch["pad"]], bar * 1.02), at(b, 0, 0), 0.9, 0)
        # highlife guitars (the heart of it), from the first bar
        for s, i in GTR1:
            place(music, guitar(hz(ch["gtr"][i]), rng=rng), at(b, s), 0.78 * (0.85 + 0.3 * rng.random()) * lift, 0.45)
        if not is_intro:
            for s, i in GTR2:
                place(music, guitar(hz(ch["gtr"][i] - 12), 0.22, rng=rng) + guitar(hz(ch["gtr"][i + 2] - 12), 0.22, rng=rng),
                      at(b, s), 0.32, -0.45)
        # shakers everywhere
        for s in range(16):
            place(drums, shakers[s % 4], at(b, s), SHAKE[s] * (2.9 if not is_intro else 1.5), 0.3)
        if is_intro:
            continue
        # talking drum phrase on the break bar
        if is_break:
            for s, up, f in ((0, True, 180), (3, False, 230), (6, True, 170), (8, True, 210), (10, False, 250),
                             (12, True, 190), (13, True, 220), (14, False, 260), (15, True, 240)):
                place(drums, talking_drum(f, up=up), at(b, s), 0.75, -0.3)
            for s in range(8, 16):
                place(drums, snares[s % 3], at(b, s, 0.001), 0.15 + 0.45 * (s - 8) / 7, 0)
            continue
        # drums
        for s in AB_KICK[b % 2]:
            place(drums, K, at(b, s, 0.001), 0.75, 0)
            kick_times.append(b * bar + s * step + (swing if s % 2 else 0))
        for s in (4, 12):
            place(drums, snares[(b + s) % 3], at(b, s), 0.55, 0.05)
            place(drums, claps[(b + s) % 3], at(b, s), 0.45, -0.05)
        for s in AB_RIM:
            place(drums, R, at(b, s), 0.55 * (0.8 + 0.4 * rng.random()), -0.25)
        for s, hi in AB_BELL:
            place(drums, bells[hi], at(b, s), (0.75 if is_full else 0.55) * (0.85 + 0.3 * rng.random()), 0.55)
        for s, f in CONGA_AB:
            place(drums, congas[f], at(b, s), (0.9 if is_full else 0.65) * (0.8 + 0.4 * rng.random()), -0.5 if f > 300 else 0.25)
        if b % 4 == 3:
            for s, up in ((13, True), (15, False)):
                place(drums, talking_drum(210, 0.25, up), at(b, s), 0.55, -0.4)
        if not is_outro:
            for s, iv in AB_BASS:
                place(bassb, ab_bass(hz(ch["bass"] + iv)), at(b, s, 0.002), 0.75, 0)
        # marimba hook in the fuller second half (and a hint before it)
        if is_full or (b >= intro + 2 and b % 4 >= 2):
            i = 1
            for s in hook_steps:
                i = int(np.clip(i + r.choice([-1, 0, 1, 1, -1, 2]), 0, 3))
                place(lead, marimba(hz(ch["lead"][i])), at(b, s), 0.7 if is_full else 0.45, -0.15)
        if b == full:
            t = t_(1.0)
            boom = np.sin(2 * np.pi * np.cumsum(60 * np.exp(-t * 1.5) + 30) / SR) * np.exp(-t * 3.5)
            place(fx, boom, at(b, 0, 0), 0.5, 0)
            place(fx, noise_hit(rng, 1.4, 3, 3000, 14000), at(b, 0, 0), 0.2, 0)

    # light sidechain from the kick on bass and chords, for bounce
    imp = np.zeros(total)
    for kt in kick_times:
        if int(kt * SR) < total:
            imp[int(kt * SR)] = 1
    env = np.clip(np.convolve(imp, np.exp(-np.arange(int(0.2 * SR)) / (0.06 * SR)))[:total], 0, 1)
    bassb *= (1 - 0.45 * env)[:, None]
    music *= (1 - 0.2 * env)[:, None]

    # echo on the hook, a small room on the melodic parts
    d = int(3 * step * SR)
    echo = np.zeros_like(lead)
    for k in range(1, 4):
        g = 0.38 ** k
        if d * k < total:
            echo[d * k:, k % 2] += lead[:-d * k, 1 - k % 2] * g
    lead = lowpass(lead + echo * 0.8, 7000, 1)
    ir_t = t_(0.9)
    L = 1 << int(np.ceil(np.log2(total + len(ir_t))))
    room = np.zeros_like(lead)
    for c in range(2):
        ir = lowpass(np.random.default_rng(41 + c).standard_normal(len(ir_t)) * np.exp(-ir_t * 5), 5000) * 0.01
        room[:, c] = np.fft.irfft(np.fft.rfft(lead[:, c] + music[:, c] * 0.5 + drums[:, c] * 0.12, L) * np.fft.rfft(ir, L), L)[:total]

    mix = drums * 1.0 + bassb * 0.85 + music * 1.1 + lead * 1.3 + fx * 0.7 + room * 1.0
    mix = highpass(mix, 30, 2)
    mix = lowpass(mix, 16000, 1)
    mix = spectral(mix, lambda f: 1 + 0.45 / (1 + (5000 / np.maximum(f, 1)) ** 2))
    mix = np.tanh(1.5 * mix / (np.max(np.abs(mix)) + 1e-9)) / np.tanh(1.5)
    n = int(duration * SR)
    mix = mix[:n]
    fi, fo = int(0.3 * SR), int(min(2.5, duration / 5) * SR)
    mix[:fi] *= np.linspace(0, 1, fi)[:, None]
    mix[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.3
    return mix / (np.max(np.abs(mix)) + 1e-9) * 0.9


STYLES = {"afrobeats": "Afrobeats", "afro-house": "deep Afro house", "afro-lofi": "Afro lo-fi"}


def compose(duration, style="afrobeats", seed=0):
    if style == "afro-lofi":
        return make_track(duration, seed=seed)
    if style == "afro-house":
        return afro_house(duration, seed=seed)
    return afrobeats(duration, seed=seed)


def write_wav(x, path):
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) < 2:
        sys.exit(__doc__)
    seed = int(args[args.index("--seed") + 1]) if "--seed" in args else 0
    style = args[args.index("--style") + 1] if "--style" in args else "afrobeats"
    write_wav(compose(float(args[0]), style, seed), args[1])
    print("Wrote", args[1])
