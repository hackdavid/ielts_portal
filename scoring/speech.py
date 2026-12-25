"""Deterministic voice analysis with numpy: no speech model, no network.

Reads a recording and measures what can be measured from sound alone: how much
speech there is, pace (syllable peaks per second), pauses, pitch movement and
recording quality. It does not recognise words; content is only judged when the
student's browser supplies a transcript.
"""

import io
import shutil
import subprocess
import wave

import numpy as np

RATE = 16_000
HOP = 160  # 10 ms
FRAME = 400  # 25 ms
MIN_PAUSE = 0.25
LONG_PAUSE = 1.0


def decode(data):
    """Bytes → mono float32 at 16 kHz, or None if the format can't be read."""
    if data[:4] == b"RIFF":
        try:
            with wave.open(io.BytesIO(data)) as w:
                if w.getsampwidth() != 2:
                    return None
                raw = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
                x = raw.astype(np.float32) / 32768
                if w.getnchannels() > 1:
                    x = x[: len(x) // w.getnchannels() * w.getnchannels()]
                    x = x.reshape(-1, w.getnchannels()).mean(axis=1)
                rate = w.getframerate()
        except (wave.Error, EOFError):
            return None
        if rate != RATE and len(x):
            steps = np.arange(0, len(x), rate / RATE)
            x = np.interp(steps, np.arange(len(x)), x).astype(np.float32)
        return x
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return None
    try:
        done = subprocess.run(
            [ffmpeg, "-loglevel", "error", "-i", "pipe:0", "-ac", "1", "-ar", str(RATE),
             "-f", "s16le", "pipe:1"],
            input=data, capture_output=True, timeout=20, check=False,
        )  # fmt: skip
    except subprocess.TimeoutExpired:
        return None
    if done.returncode or not done.stdout:
        return None
    return np.frombuffer(done.stdout, dtype="<i2").astype(np.float32) / 32768


def _runs(mask):
    """[(start, end)] of consecutive True frames."""
    padded = np.concatenate([[False], mask, [False]]).astype(np.int8)
    edges = np.flatnonzero(np.diff(padded))
    return list(zip(edges[::2], edges[1::2]))


def _levels(x):
    count = 1 + (len(x) - FRAME) // HOP
    squares = np.concatenate([[0.0], np.cumsum(x.astype(np.float64) ** 2)])
    starts = np.arange(count) * HOP
    power = (squares[starts + FRAME] - squares[starts]) / FRAME
    return 10 * np.log10(np.maximum(power, 1e-10))


def _pitch(x, frames):
    """Autocorrelation pitch for the given frame starts → (hz, strength)."""
    size = 1024
    starts = frames[frames + size <= len(x)]
    if not len(starts):
        return np.array([]), np.array([])
    block = x[starts[:, None] + np.arange(size)] * np.hanning(size).astype(np.float32)
    spectrum = np.fft.rfft(block, 2 * size, axis=1)
    auto = np.fft.irfft(np.abs(spectrum) ** 2, axis=1)[:, :size]
    auto /= np.maximum(auto[:, :1], 1e-9)
    low, high = RATE // 400, RATE // 75
    lags = low + auto[:, low:high].argmax(axis=1)
    return RATE / lags, auto[np.arange(len(lags)), lags]


def _syllables(db, speech):
    """Count loudness peaks that rise at least 2 dB above the dip before them."""
    smooth = np.convolve(db, np.ones(5) / 5, mode="same")
    total = 0
    for start, end in speech:
        dip, last, rising, peak = smooth[start], -99, False, -200.0
        for i in range(start, end):
            v = smooth[i]
            if not rising:
                dip = min(dip, v)
                if v > dip + 2.0:
                    rising, peak = True, v
            elif v > peak:
                peak = v
            elif v < peak - 2.0:
                if i - last >= 9:
                    total += 1
                    last = i
                rising, dip = False, v
        if rising and end - last >= 9:
            total += 1
    return total


def analyse(data):
    """Bytes → metrics dict. `ok` is False when nothing usable was recorded."""
    x = decode(data)
    if x is None:
        return {"ok": False, "reason": "unreadable"}
    seconds = len(x) / RATE
    if seconds < 0.3:
        return {"ok": False, "reason": "too_short", "seconds": round(seconds, 1)}
    x = x - x.mean()
    db = _levels(x)
    peak, floor = float(np.percentile(db, 97)), float(np.percentile(db, 8))
    out = {"seconds": round(seconds, 1), "level_db": round(peak, 1)}
    if peak < -50:
        return {**out, "ok": False, "reason": "silent"}
    gate = max(peak - 28, -55, floor + min(8, (peak - floor) * 0.35))
    active = db > gate
    for start, end in _runs(~active):  # bridge very short gaps inside words
        if 0 < start and end < len(active) and end - start < 12:
            active[start:end] = True
    speech = [(a, b) for a, b in _runs(active) if b - a >= 8]
    if not speech:
        return {**out, "ok": False, "reason": "silent"}
    frames = np.concatenate([np.arange(a, b, 2) for a, b in speech]) * HOP
    hz, strength = _pitch(x, frames)
    voiced = strength > 0.45
    voiced_share = float(voiced.mean()) if len(voiced) else 0.0
    if voiced_share < 0.2:
        return {**out, "ok": False, "reason": "noise"}
    speech_sec = float(sum(b - a for a, b in speech)) * HOP / RATE
    speech = [(int(a), int(b)) for a, b in speech]
    first, last = speech[0][0], speech[-1][1]
    span = (last - first) * HOP / RATE
    gaps = [(c - b) * HOP / RATE for (_, b), (c, _) in zip(speech, speech[1:])]
    pauses = [g for g in gaps if g >= MIN_PAUSE]
    syllables = _syllables(db, speech)
    semitones = 12 * np.log2(hz[voiced] / np.median(hz[voiced]))
    semitones = semitones[np.abs(semitones) < 10]  # drop octave jumps
    quiet = db[~active]
    noise = float(np.median(quiet)) if len(quiet) else floor
    return {
        **out,
        "ok": True,
        "speech_sec": round(speech_sec, 1),
        "start_delay": round(first * HOP / RATE, 1),
        "syllables": int(syllables),
        "speech_rate": round(syllables / span, 2) if span else 0.0,
        "articulation_rate": round(syllables / speech_sec, 2) if speech_sec else 0.0,
        "pauses": len(pauses),
        "long_pauses": sum(1 for p in pauses if p >= LONG_PAUSE),
        "mean_pause": round(float(np.mean(pauses)), 2) if pauses else 0.0,
        "pause_share": round(sum(pauses) / span, 2) if span else 0.0,
        "pitch_range": round(float(np.std(semitones)), 1) if len(semitones) else 0.0,
        "snr_db": round(peak - noise, 1),
        "clipped": bool((np.abs(x) > 0.985).mean() > 0.002),
    }


VOWELS = "aeiouy"


def count_syllables(text):
    """Expected syllables in a reference text (rule of thumb, ±10%)."""
    total = 0
    for raw in text.lower().split():
        w = "".join(c for c in raw if c.isalpha())
        if not w:
            total += len(raw.strip(".,;:!?")) and 2
            continue
        groups, before = 0, False
        for c in w:
            vowel = c in VOWELS
            groups += vowel and not before
            before = vowel
        if w.endswith("e") and not w.endswith(("le", "ee")) and groups > 1:
            groups -= 1
        total += max(groups, 1)
    return total
