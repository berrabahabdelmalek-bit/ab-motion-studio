#!/usr/bin/env python3
"""
Lance le rendu des 3 animations pilotes en 16:9 (1920x1080) et 9:16 (1080x1920) @ 30 FPS,
exécute le contrôle qualité (qc_verify) et génère un rapport JSON complet.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

from audio_sfx import ensure_studio_sfx
from pilot_01_data_reactive import render_pilot_01
from render_html_frames import render_html_to_mp4
from qc_verify import verify_render


def main() -> None:
    sfx_dir = ROOT / "sound_effects"
    renders_dir = ROOT / "renders"
    previews_dir = ROOT / "previews"
    ensure_studio_sfx(sfx_dir)
    bed_wav = sfx_dir / "ambient_bed_6s.wav"

    formats = [("16x9", 1920, 1080), ("9x16", 1080, 1920)]
    results = []

    for label, w, h in formats:
        # Pilot 1: Python procedural Data & Audio-Reactive
        t0 = time.perf_counter()
        out1 = renders_dir / f"pilot_01_data_reactive_{label}.mp4"
        render_pilot_01(out1, w, h, fps=30, duration=6.0)
        qc1 = verify_render(out1, previews_dir, w, h, 30)
        qc1["render_seconds"] = round(time.perf_counter() - t0, 2)
        qc1["engine"] = "Python (Pillow + NumPy + FFmpeg NVENC)"
        results.append(qc1)

        # Pilot 2: HTML5 + GSAP Kinetic Typography
        t0 = time.perf_counter()
        out2 = renders_dir / f"pilot_02_kinetic_type_{label}.mp4"
        render_html_to_mp4(
            ROOT / "javascript" / "pilot_02_kinetic_type.html",
            out2, w, h, fps=30, duration=6.0, audio_wav=bed_wav,
        )
        qc2 = verify_render(out2, previews_dir, w, h, 30)
        qc2["render_seconds"] = round(time.perf_counter() - t0, 2)
        qc2["engine"] = "HTML5 + GSAP + Playwright Chromium -> FFmpeg"
        results.append(qc2)

        # Pilot 3: Three.js WebGL 3D Neural Network
        t0 = time.perf_counter()
        out3 = renders_dir / f"pilot_03_neural_3d_{label}.mp4"
        render_html_to_mp4(
            ROOT / "javascript" / "pilot_03_neural_3d.html",
            out3, w, h, fps=30, duration=6.0, audio_wav=bed_wav,
        )
        qc3 = verify_render(out3, previews_dir, w, h, 30)
        qc3["render_seconds"] = round(time.perf_counter() - t0, 2)
        qc3["engine"] = "WebGL Three.js + Playwright Chromium -> FFmpeg"
        results.append(qc3)

    report_path = ROOT / "documentation" / "PILOTS_QC_REPORT.json"
    report_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
