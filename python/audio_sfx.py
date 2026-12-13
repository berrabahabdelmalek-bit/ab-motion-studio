#!/usr/bin/env python3
"""Générateur de nappe sonore et SFX synthétiques 100 % locaux (NumPy -> WAV 48 kHz)."""
from pathlib import Path
import wave
import numpy as np

SR = 48000


def write_wav_stereo(path: Path, stereo: np.ndarray) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    peak = np.max(np.abs(stereo))
    if peak > 0.98:
        stereo = stereo * (0.95 / peak)
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return path


def make_whoosh(duration: float = 0.45) -> np.ndarray:
    n = int(SR * duration)
    t = np.linspace(0, duration, n, endpoint=False)
    rng = np.random.default_rng(42)
    noise = rng.normal(0, 1, n)
    # Simple moving-average smoothing envelope for warm air whoosh
    env = np.sin(np.pi * (t / duration)) ** 1.6
    freq_sweep = 140 + 420 * np.sin(np.pi * (t / duration))
    tone = 0.25 * np.sin(2 * np.pi * np.cumsum(freq_sweep) / SR)
    # Smooth noise via cumulative filter
    kernel = np.ones(24) / 24.0
    filt = np.convolve(noise, kernel, mode="same")
    sig = (filt * 0.65 + tone) * env * 0.45
    pan = np.linspace(-0.35, 0.35, n)
    return np.stack([sig * (1 - pan), sig * (1 + pan)], axis=1)


def make_pop(duration: float = 0.14) -> np.ndarray:
    n = int(SR * duration)
    t = np.linspace(0, duration, n, endpoint=False)
    freq = 680 * np.exp(-t * 28.0) + 160
    env = np.exp(-t * 36.0)
    sig = np.sin(2 * np.pi * np.cumsum(freq) / SR) * env * 0.55
    return np.stack([sig, sig], axis=1)


def make_ambient_bed(duration: float = 8.0, pulse_times: list[float] | None = None) -> np.ndarray:
    n = int(SR * duration)
    t = np.linspace(0, duration, n, endpoint=False)
    # Warm dark-tech chord pad (D2, A2, F3, A3)
    freqs = [73.42, 110.0, 146.83, 220.0, 261.63]
    weights = [0.35, 0.28, 0.18, 0.12, 0.08]
    pad = np.zeros(n, dtype=np.float64)
    for idx, (f, w) in enumerate(zip(freqs, weights)):
        detune = 1.0 + 0.002 * np.sin(2 * np.pi * (0.18 + idx * 0.05) * t)
        pad += w * np.sin(2 * np.pi * f * detune * t)

    # Subtle rhythmic sub-pulse at 120 BPM (every 0.5s) for audio-reactive visuals
    beat = (np.maximum(0.0, np.sin(2 * np.pi * 2.0 * t)) ** 6)
    sub = 0.25 * beat * np.sin(2 * np.pi * 55.0 * t)

    mix_l = (pad * 0.32 + sub) * 0.5
    mix_r = (pad * 0.32 + sub) * 0.5
    stereo = np.stack([mix_l, mix_r], axis=1)

    # Global fade-in / fade-out
    fi = min(n, int(0.35 * SR))
    fo = min(n, int(0.6 * SR))
    stereo[:fi] *= np.linspace(0, 1, fi)[:, None]
    stereo[-fo:] *= np.linspace(1, 0, fo)[:, None]

    # Overlay synchronized whooshes and pops
    whoosh = make_whoosh()
    pop = make_pop()
    if pulse_times:
        for i, pt in enumerate(pulse_times):
            idx = int(pt * SR)
            sfx = whoosh if i % 2 == 0 else pop
            end = min(n, idx + len(sfx))
            if idx >= 0 and end > idx:
                stereo[idx:end] += sfx[: end - idx] * 0.65

    return stereo


def ensure_studio_sfx(sfx_dir: Path) -> None:
    write_wav_stereo(sfx_dir / "whoosh.wav", make_whoosh())
    write_wav_stereo(sfx_dir / "pop.wav", make_pop())
    write_wav_stereo(sfx_dir / "ambient_bed_6s.wav", make_ambient_bed(6.0, [0.0, 1.5, 3.0, 4.5]))


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent / "sound_effects"
    ensure_studio_sfx(root)
    print("SFX generated in:", root)
