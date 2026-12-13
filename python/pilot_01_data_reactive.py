#!/usr/bin/env python3
"""
Pilote 01 (Tier Python Procédural) — Data Visualization & Audio-Reactive.
Génère un rendu déterministe 30 FPS (16:9 ou 9:16) avec barres animées,
compteur dynamique et spectre audio-réactif piloté par l'enveloppe réelle du WAV.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audio_sfx import make_ambient_bed, write_wav_stereo
from render_html_frames import has_nvenc


def ease_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
        ]
        if bold
        else [
            r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arial.ttf",
        ]
    )
    for c in candidates:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def compute_audio_bands(wav_path: Path, fps: int, duration: float, n_bars: int = 28) -> np.ndarray:
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32)
        if wf.getnchannels() == 2:
            mono = (raw[0::2] + raw[1::2]) * 0.5 / 32768.0
        else:
            mono = raw / 32768.0

    total_frames = max(1, int(round(fps * duration)))
    samples_per_frame = max(256, sr // fps)
    bands = np.zeros((total_frames, n_bars), dtype=np.float32)

    for f_idx in range(total_frames):
        start = min(len(mono) - 1, int((f_idx / fps) * sr))
        end = min(len(mono), start + samples_per_frame)
        chunk = mono[start:end]
        if len(chunk) < 64:
            continue
        windowed = chunk * np.hanning(len(chunk))
        spec = np.abs(np.fft.rfft(windowed))[: max(n_bars * 2, 64)]
        # Split into n_bars logarithmically-ish
        edges = np.linspace(1, len(spec) - 1, n_bars + 1).astype(int)
        for b in range(n_bars):
            seg = spec[edges[b] : max(edges[b] + 1, edges[b + 1])]
            bands[f_idx, b] = float(np.mean(seg))

    mx = float(np.percentile(bands, 98)) if np.max(bands) > 0 else 1.0
    bands = np.clip(bands / max(mx, 1e-5), 0.0, 1.0)
    # Temporal smoothing for fluid motion
    for f_idx in range(1, total_frames):
        bands[f_idx] = 0.55 * bands[f_idx] + 0.45 * bands[f_idx - 1]
    return bands


def build_grid_bg(w: int, h: int) -> Image.Image:
    bg = Image.new("RGB", (w, h), (18, 19, 22))  # #121316
    draw = ImageDraw.Draw(bg)
    step = 80
    for x in range(0, w, step):
        draw.line([(x, 0), (x, h)], fill=(28, 30, 36), width=1)
    for y in range(0, h, step):
        draw.line([(0, y), (w, y)], fill=(28, 30, 36), width=1)
    # Crosshair '+' markers
    for x in range(step, w, step * 2):
        for y in range(step, h, step * 2):
            draw.line([(x - 5, y), (x + 5, y)], fill=(65, 70, 82), width=1)
            draw.line([(x, y - 5), (x, y + 5)], fill=(65, 70, 82), width=1)
    return bg


def render_pilot_01(out_mp4: Path, width: int, height: int, fps: int = 30, duration: float = 6.0) -> Path:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    wav_path = out_mp4.with_suffix(".wav")
    stereo = make_ambient_bed(duration=duration, pulse_times=[0.0, 1.2, 2.4, 3.6, 4.8])
    write_wav_stereo(wav_path, stereo)

    is_vertical = height > width
    n_bars = 24 if is_vertical else 36
    bands = compute_audio_bands(wav_path, fps, duration, n_bars=n_bars)
    total_frames = len(bands)

    base_bg = build_grid_bg(width, height)
    f_eyebrow = load_font(24 if is_vertical else 22, bold=True)
    f_title = load_font(56 if is_vertical else 60, bold=True)
    f_sub = load_font(30 if is_vertical else 28, bold=False)
    f_label = load_font(32 if is_vertical else 28, bold=True)
    f_val = load_font(36 if is_vertical else 32, bold=True)
    f_kpi = load_font(86 if is_vertical else 78, bold=True)

    # Safe margins
    mx = 84 if is_vertical else 130
    right_pad = 120 if is_vertical else 130
    top_y = 220 if is_vertical else 95
    content_w = width - mx - right_pad

    metrics = [
        ("Pipeline Python + NVENC", 94, (217, 119, 87)),   # Terracotta #D97757
        ("Synchronisation Audio", 98, (16, 185, 129)),    # Emerald #10B981
        ("Coût Mensuel API", 0, (56, 189, 248)),          # Cyan #38BDF8 (0 EUR)
    ]

    vcodec_args = (
        ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "18"]
        if has_nvenc()
        else ["-c:v", "libx264", "-preset", "medium", "-crf", "18"]
    )
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{width}x{height}",
        "-r", str(fps),
        "-i", "pipe:0",
        "-i", str(wav_path),
        "-c:a", "aac", "-b:a", "192k", "-shortest",
        *vcodec_args,
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert ff.stdin is not None

    for fi in range(total_frames):
        t = fi / float(fps)
        frame = base_bg.copy()
        draw = ImageDraw.Draw(frame)

        # Header badge + title
        badge_alpha = ease_out_cubic(t / 0.45)
        draw.rounded_rectangle(
            [(mx, top_y), (mx + 390, top_y + 42)],
            radius=8,
            fill=(30, 33, 40),
            outline=(217, 119, 87),
            width=2,
        )
        draw.text((mx + 16, top_y + 8), "AB MOTION // DATA & AUDIO", font=f_eyebrow, fill=(217, 119, 87))

        title_y = top_y + 62 + int((1.0 - badge_alpha) * 20)
        draw.text((mx, title_y), "RENDU LOCAL 0 EUR", font=f_title, fill=(244, 241, 234))
        draw.text((mx, title_y + 72), "Benchmark moteur Python + GPU GTX 1650", font=f_sub, fill=(161, 161, 170))

        # Animated KPI Hero Box
        kpi_y = title_y + 145
        kpi_p = ease_out_cubic((t - 0.3) / 1.5)
        fps_val = int(round(60 * kpi_p))
        draw.rounded_rectangle(
            [(mx, kpi_y), (mx + content_w, kpi_y + 160)],
            radius=18,
            fill=(24, 26, 32),
            outline=(48, 52, 64),
            width=2,
        )
        draw.text((mx + 28, kpi_y + 16), f"{fps_val} FPS", font=f_kpi, fill=(16, 185, 129))
        draw.text(
            (mx + 28, kpi_y + 114),
            "Encodage matériel h264_nvenc déterministe",
            font=f_sub,
            fill=(212, 212, 216),
        )

        # Animated Comparison Bars
        bars_y = kpi_y + 190
        row_h = 135 if is_vertical else 110
        for idx, (label, target, col) in enumerate(metrics):
            p = ease_out_cubic((t - (0.6 + idx * 0.45)) / 1.1)
            ry = bars_y + idx * row_h
            draw.text((mx, ry), label, font=f_label, fill=(244, 241, 234))

            val_str = f"{int(round(target * p))}%" if idx < 2 else "0 EUR"
            draw.text((mx + content_w - 135, ry), val_str, font=f_val, fill=col)

            track_y = ry + 48
            track_h = 26
            draw.rounded_rectangle([(mx, track_y), (mx + content_w, track_y + track_h)], radius=13, fill=(32, 35, 43))
            fill_w = max(26, int(content_w * ((target if idx < 2 else 100) / 100.0) * p))
            draw.rounded_rectangle([(mx, track_y), (mx + fill_w, track_y + track_h)], radius=13, fill=col)

        # Audio-Reactive Spectrum Visualizer (bottom zone inside safe-area)
        spec_y_base = (height - 340) if is_vertical else (height - 115)
        spec_max_h = 140 if is_vertical else 110
        bar_gap = 8
        bar_w = max(8, (content_w - bar_gap * (n_bars - 1)) // n_bars)
        frame_bands = bands[fi]
        for b_idx, amp in enumerate(frame_bands):
            bx = mx + b_idx * (bar_w + bar_gap)
            bh = max(8, int(amp * spec_max_h))
            c_mix = (
                int(217 * (1 - amp) + 16 * amp),
                int(119 * (1 - amp) + 185 * amp),
                int(87 * (1 - amp) + 129 * amp),
            )
            draw.rounded_rectangle(
                [(bx, spec_y_base - bh), (bx + bar_w, spec_y_base)],
                radius=4,
                fill=c_mix,
            )

        # Subtle top progress bar
        prog_w = int(width * (t / duration))
        draw.rectangle([(0, 0), (prog_w, 6)], fill=(217, 119, 87))

        ff.stdin.write(np.asarray(frame, dtype=np.uint8).tobytes())

    ff.stdin.close()
    _, err = ff.communicate()
    if ff.returncode != 0:
        raise RuntimeError(f"FFmpeg error: {err.decode('utf-8', errors='replace')[-600:]}")
    return out_mp4


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--duration", type=float, default=6.0)
    args = ap.parse_args()
    render_pilot_01(Path(args.out), args.width, args.height, args.fps, args.duration)
