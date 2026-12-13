#!/usr/bin/env python3
"""Contrôle qualité post-rendu : FFprobe, durée attendue, niveau audio, frames figées/noires, previews."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
import cv2
import numpy as np


def probe_video(video_path: Path) -> dict:
    # 1. Width, height, fps, duration via ffprobe
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(video_path)],
        capture_output=True, text=True, check=True,
    )
    data = json.loads(res.stdout)
    streams = data.get("streams", [])
    v_stream = next((s for s in streams if "width" in s and "height" in s), None)
    if not v_stream:
        raise RuntimeError(f"Aucun flux vidéo dans {video_path}")

    fps_parts = str(v_stream.get("r_frame_rate", "30/1")).split("/")
    fps = float(fps_parts[0]) / float(fps_parts[1]) if len(fps_parts) == 2 and float(fps_parts[1]) != 0 else float(fps_parts[0])

    # 2. Codec & audio presence via ffmpeg -i (works even when ffprobe is a minimal shim)
    info = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(video_path)],
        capture_output=True, text=True,
    )
    stderr = info.stderr or ""
    v_match = re.search(r"Stream #\d+:\d+[^:]*: Video: ([^,\s(]+)", stderr)
    a_match = re.search(r"Stream #\d+:\d+[^:]*: Audio: ([^,\s(]+)", stderr)

    return {
        "file": video_path.name,
        "size_kb": round(video_path.stat().st_size / 1024.0, 1),
        "width": int(v_stream["width"]),
        "height": int(v_stream["height"]),
        "fps": round(fps, 2),
        "vcodec": v_match.group(1) if v_match else "unknown",
        "duration_s": round(float(data["format"]["duration"]), 2),
        "has_audio": a_match is not None,
        "acodec": a_match.group(1) if a_match else None,
    }


def audio_levels(video_path: Path) -> dict:
    """Niveau audio via ffmpeg volumedetect (mean/max en dB, clipping)."""
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(video_path),
         "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    stderr = res.stderr or ""
    mean = re.search(r"mean_volume:\s*(-?[\d.]+) dB", stderr)
    peak = re.search(r"max_volume:\s*(-?[\d.]+) dB", stderr)
    if not mean or not peak:
        return {"audio_mean_db": None, "audio_max_db": None, "audio_clipping": False}
    max_db = float(peak.group(1))
    return {
        "audio_mean_db": float(mean.group(1)),
        "audio_max_db": max_db,
        "audio_clipping": max_db > -0.1,
    }


def extract_and_check_frames(video_path: Path, preview_dir: Path, stem: str) -> dict:
    preview_dir.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(video_path))
    try:
        return _extract_frames(cap, video_path, preview_dir, stem)
    finally:
        cap.release()


def _extract_frames(cap, video_path: Path, preview_dir: Path, stem: str) -> dict:
    if not cap.isOpened():
        raise RuntimeError(f"Impossible d'ouvrir {video_path}")

    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    sample_indices = sorted(set([
        min(total - 1, max(0, int(total * 0.12))),
        min(total - 1, max(0, int(total * 0.50))),
        min(total - 1, max(0, int(total * 0.85))),
    ]))

    frames = []
    saved_previews = []
    for i, idx in enumerate(sample_indices):
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, img = cap.read()
        if not ok or img is None:
            raise RuntimeError(f"Frame {idx} illisible dans {video_path}")
        mean_luma = float(np.mean(img))
        if mean_luma < 2.0:
            raise RuntimeError(f"Frame {idx} quasi-noire (luma={mean_luma:.2f}) dans {video_path}")
        frames.append(img)
        out_img = preview_dir / f"{stem}_f{i+1}.jpg"
        cv2.imwrite(str(out_img), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
        saved_previews.append(str(out_img))

    diffs = [float(np.mean(np.abs(a.astype(np.float32) - b.astype(np.float32)))) for a, b in zip(frames, frames[1:])]
    if diffs and max(diffs) < 0.5:
        raise RuntimeError(f"Vidéo figée détectée dans {video_path} (diff max={max(diffs):.3f})")

    return {
        "total_frames": total,
        "mean_motion_diff": round(float(np.mean(diffs)) if diffs else 0.0, 2),
        "previews": saved_previews,
    }


def verify_render(
    video_path: Path,
    preview_dir: Path,
    expected_w: int,
    expected_h: int,
    expected_fps: int,
    expected_duration_s: float | None = None,
    duration_tolerance_s: float = 0.75,
) -> dict:
    meta = probe_video(video_path)
    if meta["width"] != expected_w or meta["height"] != expected_h:
        raise AssertionError(f"Résolution attendue {expected_w}x{expected_h}, obtenue {meta['width']}x{meta['height']}")
    if abs(meta["fps"] - expected_fps) > 0.1:
        raise AssertionError(f"FPS attendu {expected_fps}, obtenu {meta['fps']}")
    if not meta["has_audio"]:
        raise AssertionError("Piste audio manquante")
    warnings: list[str] = []
    if expected_duration_s is not None and abs(meta["duration_s"] - expected_duration_s) > duration_tolerance_s:
        raise AssertionError(
            f"Durée attendue {expected_duration_s:.2f}s (±{duration_tolerance_s}s), obtenue {meta['duration_s']}s"
        )
    levels = audio_levels(video_path)
    if levels["audio_clipping"]:
        warnings.append(f"audio_clipping: max_volume={levels['audio_max_db']} dB")
    if levels["audio_mean_db"] is not None and levels["audio_mean_db"] < -55:
        warnings.append(f"audio_tres_faible: mean_volume={levels['audio_mean_db']} dB")
    frame_check = extract_and_check_frames(video_path, preview_dir, video_path.stem)
    return {**meta, **levels, **frame_check, "warnings": warnings}
