"""Synthesised bed: room air, breath swells, wet impact slaps, sub thumps, formant moan."""
import wave
import numpy as np

TWO_PI = 2.0 * np.pi
RATE = 48000
HIT_AT = 0.25  # must match studio.motion.HIT_AT


def fft_band(signal, sr, lo, hi, soft=0.25):
    n = len(signal)
    spec = np.fft.rfft(signal)
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    edge = max((hi - lo) * soft, 1.0)
    mask = np.clip((freqs - lo) / edge, 0.0, 1.0) * np.clip((hi - freqs) / edge, 0.0, 1.0)
    return np.fft.irfft(spec * mask, n)


def db(x):
    return 10.0 ** (x / 20.0)


def impact(sr, dur_hit=0.16):
    n = int(sr * dur_hit)
    t = np.arange(n, dtype=np.float32) / sr
    rng = np.random.default_rng(7)
    noise = rng.normal(0.0, 1.0, n).astype(np.float32)
    wet = fft_band(noise, sr, 700.0, 3400.0) * np.exp(-t / 0.035)
    squelch = fft_band(rng.normal(0.0, 1.0, n).astype(np.float32), sr, 260.0, 900.0) * np.exp(-t / 0.06)
    freq = 88.0 * np.exp(-t / 0.09) + 44.0
    phase = TWO_PI * np.cumsum(freq) / sr
    thump = np.sin(phase) * np.exp(-t / 0.055)
    return (wet * 0.9 + squelch * 0.35).astype(np.float32), thump.astype(np.float32)


def vowel_filter(src, sr, f1, f2, f3):
    out = np.zeros_like(src)
    for f, bw, gain in ((f1, 90.0, 1.0), (f2, 120.0, 0.7), (f3, 180.0, 0.35)):
        out += gain * fft_band(src, sr, f - bw, f + bw, soft=1.0).astype(np.float32)
    return out


def moan(sr, duration, period, hit_phase, rng):
    n = int(sr * duration)
    t = np.arange(n, dtype=np.float32) / sr
    phrase = 2.0 * period
    ph = (t / phrase) % 1.0
    f0 = 196.0 + 26.0 * np.sin(TWO_PI * ph - 0.6) + 8.0 * np.sin(TWO_PI * 2.0 * ph)
    phase = TWO_PI * np.cumsum(f0) / sr
    src = np.zeros(n, dtype=np.float32)
    for k in range(1, 13):
        src += (np.sin(k * phase) / (k ** 1.5)).astype(np.float32)
    src += 0.12 * rng.normal(0.0, 1.0, n).astype(np.float32)
    aah = vowel_filter(src, sr, 820.0, 1280.0, 2750.0)
    ooh = vowel_filter(src, sr, 470.0, 880.0, 2500.0)
    blend = (0.5 + 0.5 * np.sin(TWO_PI * ph + 1.2)).astype(np.float32)
    voice = aah * blend + ooh * (1.0 - blend)
    env = np.clip(np.sin(np.pi * ph), 0.0, 1.0) ** 1.4
    env *= 0.75 + 0.25 * np.sin(TWO_PI * (t - (hit_phase + HIT_AT) * period) / period)
    out = voice * env
    peak = max(float(np.max(np.abs(out))), 1e-6)
    return (out / peak).astype(np.float32)


def synth_audio(spec, out_wav):
    n = int(spec["duration"] * RATE)
    t = np.arange(n, dtype=np.float32) / RATE
    rng = np.random.default_rng(spec["seed"] + 11)
    air = fft_band(rng.normal(0.0, 1.0, n).astype(np.float32), RATE, 60.0, 700.0) * db(spec["audio"]["air_db"])
    period = spec["beat"]["period"]
    hit0 = (spec["beat"]["hit_phase"] + HIT_AT) * period
    mono = np.zeros(n, dtype=np.float32)
    wet_gain, thump_gain = db(spec["audio"]["wet_db"]), db(spec["audio"]["thump_db"])
    wet, thump = impact(RATE)
    k = 0
    while hit0 + k * period < spec["duration"]:
        i0 = int((hit0 + k * period) * RATE)
        seg = min(len(wet), n - i0)
        if seg <= 0:
            break
        mono[i0:i0 + seg] += wet[:seg] * wet_gain
        mono[i0:i0 + seg] += thump[:seg] * thump_gain
        k += 1
    env = (0.5 - 0.5 * np.cos(TWO_PI * (t - hit0) / period + np.pi)) ** 2
    breath_gain = db(spec["audio"]["breath_db"])
    br_l = fft_band(rng.normal(0.0, 1.0, n).astype(np.float32), RATE, 420.0, 1500.0) * env * breath_gain
    br_r = fft_band(rng.normal(0.0, 1.0, n).astype(np.float32), RATE, 420.0, 1500.0) * env * breath_gain
    voice = moan(RATE, spec["duration"], period, spec["beat"]["hit_phase"], rng) * db(spec["audio"]["moan_db"])
    left = mono + air + br_l + voice
    right = mono + air + br_r + voice
    peak = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))), 1e-6)
    scale = 0.85 / peak
    stereo = np.stack([left * scale, right * scale], axis=1)
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype("<i2")
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm.tobytes())
    return out_wav
