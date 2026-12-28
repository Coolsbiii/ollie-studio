"""Synthesised bed: room air, breath swells, wet impact slaps and sub thumps per beat."""
import wave
import numpy as np

TWO_PI = 2.0 * np.pi
RATE = 48000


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


def synth_audio(spec, out_wav):
    n = int(spec["duration"] * RATE)
    t = np.arange(n, dtype=np.float32) / RATE
    rng = np.random.default_rng(spec["seed"] + 11)
    air_src = rng.normal(0.0, 1.0, n).astype(np.float32)
    air = fft_band(air_src, RATE, 60.0, 700.0) * db(spec["audio"]["air_db"])
    period = spec["beat"]["period"]
    hit0 = spec["beat"]["hit_phase"] * period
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
    left = mono + air + br_l
    right = mono + air + br_r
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
