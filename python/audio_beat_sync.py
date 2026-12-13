#!/usr/bin/env python3
"""
AB Motion Studio — Synchronisation Musicale & Analyse Audio (librosa).
Extrait :
  - Tempo estimé (BPM)
  - Timestamps exacts des temps forts (beats_s)
  - Onsets percussifs / transitoires (onsets_s)
  - Courbe d'énergie RMS normalisée frame par frame (à 30 ou 60 FPS)
    pour piloter les styles `audio_reactive`, coupes rythmiques et pulses WebGL/2D.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import numpy as np


def analyze_audio_rhythm(
    audio_path: Path,
    *,
    fps: int = 30,
    sr: int = 22050,
    hop_length: int = 512,
) -> dict:
    """Analyse un fichier audio (WAV/MP3/etc.) avec librosa et renvoie un manifeste de synchro."""
    import librosa

    y, sample_rate = librosa.load(str(audio_path), sr=sr, mono=True)
    duration_s = float(len(y) / sample_rate) if len(y) > 0 else 0.0
    if duration_s <= 0.0:
        return {
            "file": str(audio_path),
            "duration_s": 0.0,
            "fps": fps,
            "bpm": 0.0,
            "beats_s": [],
            "onsets_s": [],
            "rms_frames": [],
        }

    # Détection des onsets (impacts / attaques) et enveloppe d'énergie spectrale
    onset_env = librosa.onset.onset_strength(y=y, sr=sample_rate, hop_length=hop_length)
    onset_frames = librosa.onset.onset_detect(
        onset_envelope=onset_env, sr=sample_rate, hop_length=hop_length, backtrack=True
    )
    onsets_s = [round(float(t), 3) for t in librosa.frames_to_time(onset_frames, sr=sample_rate, hop_length=hop_length)]

    # Détection du tempo et des beats (avec repli sur les onsets regroupés pour les nappes douces)
    tempo, beat_frames = librosa.beat.beat_track(
        onset_envelope=onset_env, sr=sample_rate, hop_length=hop_length, trim=False
    )
    bpm = float(np.asarray(tempo).reshape(-1)[0]) if np.size(tempo) > 0 else 0.0
    beats_s = [round(float(t), 3) for t in librosa.frames_to_time(beat_frames, sr=sample_rate, hop_length=hop_length)]

    if not beats_s and onsets_s:
        clustered: list[float] = []
        for ot in onsets_s:
            if not clustered or (ot - clustered[-1]) >= 0.38:
                clustered.append(ot)
        beats_s = clustered
        if len(beats_s) >= 2:
            diffs = np.diff(np.asarray(beats_s, dtype=np.float64))
            med = float(np.median(diffs))
            if med > 0.1:
                bpm = 60.0 / med

    # Enveloppe RMS échantillonnée exactement au framerate vidéo
    rms = librosa.feature.rms(y=y, hop_length=hop_length)[0]
    rms_times = librosa.frames_to_time(np.arange(len(rms)), sr=sample_rate, hop_length=hop_length)
    max_rms = float(np.max(rms)) if len(rms) > 0 else 1.0
    rms_norm = rms / max(max_rms, 1e-6)

    n_video_frames = max(1, int(round(duration_s * fps)))
    target_times = np.linspace(0.0, duration_s, n_video_frames, endpoint=False)
    rms_video = np.interp(target_times, rms_times, rms_norm)

    return {
        "file": str(audio_path),
        "duration_s": round(duration_s, 3),
        "fps": fps,
        "bpm": round(bpm, 2),
        "beat_count": len(beats_s),
        "beats_s": beats_s,
        "onset_count": len(onsets_s),
        "onsets_s": onsets_s,
        "rms_frames": [round(float(v), 4) for v in rms_video],
    }


def snap_cuts_to_beats(cut_times: list[float], beats_s: list[float], max_shift_s: float = 0.25) -> list[float]:
    """Aligne une liste de points de coupe sur le temps musical le plus proche (dans la limite de max_shift_s)."""
    if not beats_s:
        return list(cut_times)
    beats_arr = np.asarray(beats_s, dtype=np.float64)
    snapped: list[float] = []
    for ct in cut_times:
        idx = int(np.argmin(np.abs(beats_arr - ct)))
        nearest = float(beats_arr[idx])
        snapped.append(round(nearest if abs(nearest - ct) <= max_shift_s else ct, 3))
    return snapped


def main() -> None:
    ap = argparse.ArgumentParser(description="AB Motion Studio — Analyse Rythmique & Beats (librosa)")
    ap.add_argument("audio", help="Chemin vers le fichier audio (WAV/MP3)")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--out", default=None, help="Chemin JSON de sortie (optionnel)")
    args = ap.parse_args()

    result = analyze_audio_rhythm(Path(args.audio), fps=args.fps)
    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        summary = {k: v for k, v in result.items() if k != "rms_frames"}
        summary["rms_frames_count"] = len(result["rms_frames"])
        summary["out_json"] = str(out_p)
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        summary = {k: v for k, v in result.items() if k != "rms_frames"}
        summary["rms_frames_count"] = len(result["rms_frames"])
        print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
