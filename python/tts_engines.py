#!/usr/bin/env python3
"""Moteurs TTS AB Motion Studio — Edge-TTS Rémy > Kokoro local > Piper local > synthétique.

Choix (audit 2026-12-13) :
- Rémy (fr-FR-RemyMultilingualNeural, Edge-TTS, service cloud Microsoft gratuit
  sans clé) est la voix par défaut, choix d'Abdelmalek le 2026-12-13, avec le
  preset « remy-dynamique » ci-dessous et la couche texte parlé anti-déchiffrement.
- Kokoro-82M (Apache 2.0, voix ff_siwis) : local CPU, hors ligne, plus naturel,
  aucun coût. Modèle ~310 Mo téléchargé une fois dans ~/.cache/ab-motion/kokoro
  (ou $AB_MOTION_KOKORO_DIR), jamais commité dans le dépôt.
- Piper (moteur GPL-3.0, voix fr_FR-siwis-medium CC BY 4.0) : local très rapide,
  appelé en sous-processus séparé, voix via $AB_MOTION_PIPER_VOICE.
- Kokoro/Piper sont les replis hors ligne si le réseau Edge est injoignable.

Kokoro/Piper ne fournissent pas de timings mot à mot : ils sont estimés au
prorata de la longueur des mots, suffisant pour le karaoké ASS/SRT.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import wave
from pathlib import Path

KOKORO_MODEL_URL = ("https://github.com/thewh1teagle/kokoro-onnx/releases/download/"
                    "model-files-v1.0/kokoro-v1.0.onnx")
KOKORO_VOICES_URL = ("https://github.com/thewh1teagle/kokoro-onnx/releases/download/"
                     "model-files-v1.0/voices-v1.0.bin")
DEFAULT_KOKORO_VOICE = "ff_siwis"
DEFAULT_EDGE_VOICE = "fr-FR-RemyMultilingualNeural"
ENGINES = ("auto", "edge", "kokoro", "piper")
AUTO_CHAIN = ("edge", "kokoro", "piper")

# Presets voix Rémy (Edge-TTS). Rémy lit ~190 mots/min, timbre bright/cheerful.
# Dynamique/enthousiaste sans déchiffrement : +6 % (~200 mots/min, rythme
# pub/short) et pitch +4 Hz (légère brillance ; au-delà, effet caricature).
# L'enthousiasme vient surtout de la ponctuation du texte parlé : phrases
# courtes, « ! » sur les accroches, virgules = respirations.
VOICE_PRESETS = {
    "remy-dynamique": {"rate": "+6%", "pitch": "+4Hz"},
    "remy-naturel": {"rate": "+0%", "pitch": "+0Hz"},
    "remy-pose": {"rate": "-6%", "pitch": "-2Hz"},
    "remy-punchy": {"rate": "+12%", "pitch": "+6Hz"},
}
DEFAULT_PRESET = "remy-dynamique"


def resolve_preset(preset: str = DEFAULT_PRESET, rate: str | None = None,
                   pitch: str | None = None) -> tuple[str, str]:
    """(rate, pitch) du preset, surchargés par --rate/--pitch explicites."""
    base = VOICE_PRESETS.get(preset or DEFAULT_PRESET,
                             VOICE_PRESETS[DEFAULT_PRESET])
    return rate or base["rate"], pitch or base["pitch"]


def kokoro_dir() -> Path:
    return Path(os.environ.get("AB_MOTION_KOKORO_DIR",
                               Path.home() / ".cache" / "ab-motion" / "kokoro"))


def estimate_word_events(text: str, duration_s: float, lead_in_s: float = 0.05) -> list[dict]:
    """Timings mot à mot estimés, proportionnels à la longueur des mots."""
    words = [w for w in re.split(r"\s+", text.strip()) if w]
    if not words or duration_s <= 0:
        return []
    weights = [max(2, len(w.strip(".,;:!?…«»\"'()"))) for w in words]
    total = sum(weights)
    usable = max(0.1, duration_s - lead_in_s - 0.05)
    events, cursor = [], lead_in_s
    for word, weight in zip(words, weights):
        span = usable * weight / total
        events.append({"text": word, "start": round(cursor, 3),
                       "end": round(cursor + span, 3), "estimated": True})
        cursor += span
    return events


def _wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


def _to_wav48(src: Path, out_wav: Path) -> float:
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(src),
         "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000",
         "-ar", "48000", "-ac", "2", str(out_wav)],
        capture_output=True, check=True, timeout=60)
    return _wav_duration(out_wav)


def ensure_kokoro_models(download: bool = True) -> tuple[Path, Path]:
    """Retourne (modèle, voix) ; télécharge une fois si absent et download=True."""
    d = kokoro_dir()
    model, voices = d / "kokoro-v1.0.onnx", d / "voices-v1.0.bin"
    if model.exists() and voices.exists():
        return model, voices
    if not download:
        raise FileNotFoundError(f"Modèles Kokoro absents dans {d}")
    import urllib.request
    d.mkdir(parents=True, exist_ok=True)
    for url, dest in ((KOKORO_MODEL_URL, model), (KOKORO_VOICES_URL, voices)):
        tmp = dest.with_suffix(dest.suffix + ".part")
        urllib.request.urlretrieve(url, tmp)  # noqa: S310 - URL figée ci-dessus
        tmp.replace(dest)
    return model, voices


_KOKORO = None


def synthesize_kokoro(text: str, out_wav: Path, voice: str = DEFAULT_KOKORO_VOICE,
                      speed: float = 1.0) -> tuple[float, list[dict]]:
    global _KOKORO
    from kokoro_onnx import Kokoro  # dépendance optionnelle
    import soundfile as sf
    if _KOKORO is None:
        model, voices = ensure_kokoro_models()
        _KOKORO = Kokoro(str(model), str(voices))
    lang = "fr-fr" if voice.startswith("ff_") else "en-us"
    # Phrase par phrase + silences exacts : les pauses synthétisées varient
    # et sonnent mécaniques ; des gaps insérés donnent une respiration régulière.
    from spoken_text import GAP_SENTENCE_S, split_sentences
    import numpy as np
    pieces, sample_rate = [], 24000
    for i, sentence in enumerate(split_sentences(text) or [text]):
        chunk, sample_rate = _KOKORO.create(sentence, voice=voice,
                                            speed=speed, lang=lang)
        if i:
            pieces.append(np.zeros(int(sample_rate * GAP_SENTENCE_S),
                                   dtype=chunk.dtype))
        pieces.append(chunk)
    samples = np.concatenate(pieces) if pieces else np.zeros(1)
    raw = out_wav.with_suffix(".kokoro.wav")
    sf.write(str(raw), samples, sample_rate)
    try:
        dur = _to_wav48(raw, out_wav)
    finally:
        raw.unlink(missing_ok=True)
    return dur, estimate_word_events(text, dur)


def synthesize_piper(text: str, out_wav: Path, voice_path: str | None = None) -> tuple[float, list[dict]]:
    """Piper en sous-processus (moteur GPL séparé du code MIT du dépôt)."""
    exe = shutil.which("piper")
    voice = voice_path or os.environ.get("AB_MOTION_PIPER_VOICE", "")
    if not exe:
        raise RuntimeError("piper introuvable dans le PATH (pip install piper-tts)")
    if not voice or not Path(voice).exists():
        raise RuntimeError("Voix Piper absente : définir AB_MOTION_PIPER_VOICE=/chemin/fr_FR-siwis-medium.onnx")
    raw = out_wav.with_suffix(".piper.wav")
    subprocess.run([exe, "--model", voice, "--output_file", str(raw)],
                   input=text.encode("utf-8"), capture_output=True, check=True, timeout=120)
    try:
        dur = _to_wav48(raw, out_wav)
    finally:
        raw.unlink(missing_ok=True)
    return dur, estimate_word_events(text, dur)


def rate_to_speed(rate: str) -> float:
    """'+8%' -> 1.08 ; '-10%' -> 0.90 ; invalide -> 1.0, borné [0.5, 2.0]."""
    m = re.fullmatch(r"([+-]?\d+(?:\.\d+)?)%", (rate or "").strip())
    if not m:
        return 1.0
    return max(0.5, min(2.0, 1.0 + float(m.group(1)) / 100.0))
