#!/usr/bin/env python3
"""
Moteur Python Procédural — AB Motion Studio.
Gère les styles Python haute vitesse (Pillow + NumPy + OpenCV + FFmpeg NVENC/libx264),
dont les 7 styles procéduraux ci-dessous et les 12 hooks (hook_presets.py) :
  - infographies_animees
  - split_screen
  - speed_ramp
  - parallax_25d
  - dynamic_captions
  - film_look
  - audio_reactive
"""
from __future__ import annotations

import math
import subprocess
import sys
import wave
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from audio_sfx import make_ambient_bed, write_wav_stereo
from motion_common import (  # noqa: F401
    CAPCUT_SUBTITLE_CONFIG,
    get_skin,
    load_font,
    skin_palette_rgb,
    validate_duration,
    validate_fps,
)
from artisan_presets import ARTISAN_STYLE_IDS, render_artisan_frame
from hook_presets import HOOK_STYLE_IDS, render_hook_frame
from render_html_frames import has_nvenc, vcodec_args  # noqa: F401

def ease_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def ease_in_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 3 * x * x - 2 * x * x * x




def _blend(a: tuple, b: tuple, ratio: float) -> tuple[int, int, int]:
    return tuple(int(a[i] + (b[i] - a[i]) * ratio) for i in range(3))  # type: ignore[return-value]


def build_grid_bg(w: int, h: int, palette: dict | None = None) -> Image.Image:
    pal = palette or skin_palette_rgb(get_skin(None))
    bg = Image.new("RGB", (w, h), pal["bg"])
    draw = ImageDraw.Draw(bg)
    grid = _blend(pal["bg"], pal["text"], 0.10)
    cross = _blend(pal["bg"], pal["text"], 0.35)
    step = 80
    for x in range(0, w, step):
        draw.line([(x, 0), (x, h)], fill=grid, width=1)
    for y in range(0, h, step):
        draw.line([(0, y), (w, y)], fill=grid, width=1)
    for x in range(step, w, step * 2):
        for y in range(step, h, step * 2):
            draw.line([(x - 5, y), (x + 5, y)], fill=cross, width=1)
            draw.line([(x, y - 5), (x, y + 5)], fill=cross, width=1)
    return bg


def compute_audio_bands(wav_path: Path, fps: int, duration: float, n_bars: int = 32) -> np.ndarray:
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32)
        mono = ((raw[0::2] + raw[1::2]) * 0.5 / 32768.0) if wf.getnchannels() == 2 else (raw / 32768.0)

    total_frames = max(1, int(round(fps * duration)))
    samples_per_frame = max(256, sr // fps)
    bands = np.zeros((total_frames, n_bars), dtype=np.float32)
    for f_idx in range(total_frames):
        start = min(len(mono) - 1, int((f_idx / fps) * sr))
        end = min(len(mono), start + samples_per_frame)
        chunk = mono[start:end]
        if len(chunk) < 64:
            continue
        spec = np.abs(np.fft.rfft(chunk * np.hanning(len(chunk))))[: max(n_bars * 2, 64)]
        edges = np.linspace(1, len(spec) - 1, n_bars + 1).astype(int)
        for b in range(n_bars):
            bands[f_idx, b] = float(np.mean(spec[edges[b] : max(edges[b] + 1, edges[b + 1])]))

    mx = float(np.percentile(bands, 98)) if np.max(bands) > 0 else 1.0
    bands = np.clip(bands / max(mx, 1e-5), 0.0, 1.0)
    for f_idx in range(1, total_frames):
        bands[f_idx] = 0.55 * bands[f_idx] + 0.45 * bands[f_idx - 1]
    return bands


def draw_badge(draw: ImageDraw.ImageDraw, x: int, y: int, text: str, color: tuple[int, int, int], font, surface: tuple[int, int, int] = (28, 31, 38)) -> None:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    draw.rounded_rectangle([(x, y), (x + tw + 34, y + 40)], radius=8, fill=surface, outline=color, width=2)
    draw.text((x + 17, y + 8), text, font=font, fill=color)


def wrap_lines(draw: ImageDraw.ImageDraw, text: str, font, max_w: int) -> list[str]:
    words = text.split()
    lines, cur = [], ""
    for w in words:
        cand = f"{cur} {w}".strip()
        bw = draw.textbbox((0, 0), cand, font=font)[2]
        if bw <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def render_python_style(
    style_id: str,
    out_mp4: Path,
    width: int = 1920,
    height: int = 1080,
    fps: int = 30,
    duration: float = 4.5,
    audio_wav: Path | None = None,
    params: dict | None = None,
) -> Path:
    params = params or {}
    validate_fps(fps)
    duration = validate_duration(duration)
    if width <= 0 or height <= 0:
        raise ValueError(f"Dimensions invalides : {width}x{height}")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    own_wav = out_mp4.with_suffix(".tmp.wav")
    if audio_wav and audio_wav.exists():
        wav_path = audio_wav
    else:
        stereo = make_ambient_bed(duration=duration, pulse_times=[0.0, duration * 0.35, duration * 0.7])
        write_wav_stereo(own_wav, stereo)
        wav_path = own_wav

    skin = get_skin(params.get("skin"))
    pal = skin_palette_rgb(skin)
    BG, SURFACE, TEXT, MUTED = pal["bg"], pal["surface"], pal["text"], pal["muted"]
    ACCENT, ACCENT2, HIGHLIGHT = pal["accent"], pal["accent2"], pal["highlight"]
    params["_palette"] = pal
    is_v = height > width
    n_bars = 24 if is_v else 36
    bands = compute_audio_bands(wav_path, fps, duration, n_bars=n_bars)
    total_frames = len(bands)
    base_bg = build_grid_bg(width, height, pal)

    f_eyebrow = load_font(22 if is_v else 20, bold=True, mono=True)
    f_title = load_font(54 if is_v else 62, bold=True, family=skin["font_family"])
    f_sub = load_font(30 if is_v else 28, bold=False, family=skin["font_family"])
    f_label = load_font(30 if is_v else 28, bold=True, family=skin["font_family"])
    f_big = load_font(84 if is_v else 92, bold=True, family=skin["font_family"])

    mx = 82 if is_v else 125
    mr = 118 if is_v else 125
    top_y = 220 if is_v else 95
    cw = width - mx - mr

    eyebrow = str(params.get("eyebrow", f"AB MOTION // {style_id.upper()}"))
    title = str(params.get("title", "PRODUCTION CINÉMATOGRAPHIQUE"))
    subtitle = str(params.get("subtitle", "Moteur Python Procédural • 0 € • Déterministe"))

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{width}x{height}", "-r", str(fps), "-i", "pipe:0",
        "-i", str(wav_path), "-c:a", "aac", "-b:a", "192k", "-shortest",
        *vcodec_args(), "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_mp4),
    ]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert ff.stdin is not None

    rng = np.random.default_rng(2026)
    bokeh_pts = [(float(rng.uniform(0, width)), float(rng.uniform(0, height)), float(rng.uniform(18, 70)), float(rng.uniform(0.3, 1.0))) for _ in range(28)]

    try:
        for fi in range(total_frames):
            t = fi / float(fps)
            p = t / max(0.01, duration)
            frame = base_bg.copy()
            draw = ImageDraw.Draw(frame)

            if style_id in HOOK_STYLE_IDS:
                frame = render_hook_frame(
                    style_id=style_id,
                    frame=frame,
                    draw=draw,
                    t=t,
                    duration=duration,
                    width=width,
                    height=height,
                    is_v=is_v,
                    mx=mx,
                    cw=cw,
                    top_y=top_y,
                    params=params,
                    fonts={"eyebrow": f_eyebrow, "title": f_title, "sub": f_sub, "label": f_label, "big": f_big},
                    draw_badge_fn=lambda d, x, y, txt, col, fnt: draw_badge(d, x, y, txt, col, fnt, surface=SURFACE),
                    wrap_lines_fn=wrap_lines,
                    audio_energy=float(np.mean(bands[fi])),
                )

            elif style_id == "infographies_animees":
                draw_badge(draw, mx, top_y, eyebrow, ACCENT, f_eyebrow, surface=SURFACE)
                lines = wrap_lines(draw, title, f_title, cw)
                ty = top_y + 62
                for ln in lines[:2]:
                    draw.text((mx, ty), ln, font=f_title, fill=TEXT)
                    ty += 64
                bars = params.get("bars", [["Pipeline Manuel", 28], ["AB Motion Studio", 96], ["Coût API Mensuel", 0]])
                colors = [MUTED, ACCENT2, ACCENT2]
                by = ty + 55
                for idx, item in enumerate(bars[:4]):
                    lbl, val = str(item[0]), float(item[1])
                    col = colors[idx % len(colors)]
                    prog = ease_out_cubic((t - idx * 0.25) / 0.85)
                    draw.text((mx, by), lbl, font=f_label, fill=TEXT)
                    v_txt = f"{int(round(val * prog))}%" if val > 0 else "0 EUR"
                    draw.text((mx + cw - 140, by), v_txt, font=f_label, fill=col)
                    draw.rounded_rectangle([(mx, by + 46), (mx + cw, by + 76)], radius=14, fill=SURFACE)
                    fw = max(28, int(cw * ((val if val > 0 else 100) / 100.0) * prog))
                    draw.rounded_rectangle([(mx, by + 46), (mx + fw, by + 76)], radius=14, fill=col)
                    by += 118 if is_v else 108

                # Live audio-reactive pulse equalizer at bottom so the screen stays alive
                spec_y = (height - 350) if is_v else (height - 95)
                bar_gap = 8
                bar_w = max(8, (cw - bar_gap * (n_bars - 1)) // n_bars)
                for b_idx, amp in enumerate(bands[fi]):
                    bx = mx + b_idx * (bar_w + bar_gap)
                    bh = max(10, int(amp * 110))
                    draw.rounded_rectangle([(bx, spec_y - bh), (bx + bar_w, spec_y)], radius=4, fill=ACCENT if b_idx % 2 == 0 else ACCENT2)

            elif style_id == "split_screen":
                lt = str(params.get("left_title", "AVANT"))
                rt = str(params.get("right_title", "APRÈS"))
                lv = str(params.get("left_val") or params.get("left_sub") or "")
                rv = str(params.get("right_val") or params.get("right_sub") or "")
                if is_v:
                    # Dynamic wipe-in diagonal/horizontal split with floating geometric accents
                    split_y = int(height * (0.48 + 0.05 * math.sin(p * math.pi * 2.5)))
                    draw.rectangle([(0, 0), (width, split_y)], fill=SURFACE)
                    draw.rectangle([(0, split_y), (width, height)], fill=SURFACE)
                    # Moving subtle diagonal grid lines in both halves
                    shift = int(t * 70) % 90
                    for gx in range(-height, width + height, 90):
                        draw.line([(gx + shift, 0), (gx + shift - 260, split_y)], fill=(58, 28, 34), width=2)
                        draw.line([(gx - shift, split_y), (gx - shift + 260, height)], fill=(20, 52, 44), width=2)
                    draw.line([(0, split_y), (width, split_y)], fill=TEXT, width=6)
                    draw.ellipse([(width // 2 - 28, split_y - 28), (width // 2 + 28, split_y + 28)], fill=ACCENT, outline=TEXT, width=4)
                    draw_badge(draw, mx, top_y, eyebrow, ACCENT, f_eyebrow, surface=SURFACE)
                    # Animated reveal offset
                    in_off = int((1.0 - ease_out_cubic(t / 0.4)) * 50)
                    draw.text((mx - in_off, top_y + 95), lt, font=f_title, fill=(248, 113, 113))
                    draw.text((mx - in_off, top_y + 175), lv, font=f_sub, fill=MUTED)
                    in2_off = int((1.0 - ease_out_cubic((t - 0.8) / 0.45)) * 60)
                    draw.text((mx + in2_off, split_y + 90), rt, font=f_title, fill=ACCENT2)
                    draw.text((mx + in2_off, split_y + 170), rv, font=f_sub, fill=TEXT)
                else:
                    split_x = int(width * (0.5 + 0.08 * math.sin(p * math.pi * 2)))
                    draw.rectangle([(0, 0), (split_x, height)], fill=SURFACE)
                    draw.rectangle([(split_x, 0), (width, height)], fill=SURFACE)
                    draw.line([(split_x, 0), (split_x, height)], fill=TEXT, width=5)
                    draw.ellipse([(split_x - 22, height // 2 - 22), (split_x + 22, height // 2 + 22)], fill=ACCENT, outline=TEXT, width=3)
                    draw_badge(draw, mx, top_y, eyebrow, ACCENT, f_eyebrow, surface=SURFACE)
                    draw.text((mx, height // 2 - 70), lt, font=f_title, fill=(248, 113, 113))
                    draw.text((mx, height // 2 + 10), lv, font=f_sub, fill=MUTED)
                    draw.text((width // 2 + 90, height // 2 - 70), rt, font=f_title, fill=ACCENT2)
                    draw.text((width // 2 + 90, height // 2 + 10), rv, font=f_sub, fill=TEXT)

            elif style_id == "speed_ramp":
                # Non-linear time remap curve (slow -> turbo -> slow)
                ramp = 0.5 * p + 0.5 * (p ** 3 if p < 0.5 else 1.0 - (1.0 - p) ** 3)
                vel = 1.0 + 4.5 * math.exp(-((p - 0.5) / 0.16) ** 2)
                # Horizontal speed streaks
                for s_idx in range(36):
                    sy = int((s_idx * 57 + 40) % height)
                    slen = int(80 + vel * 90)
                    sx = int(((s_idx * 290) - ramp * 3400) % (width + slen)) - slen
                    col = ACCENT if s_idx % 3 == 0 else ACCENT2
                    draw.line([(sx, sy), (sx + slen, sy)], fill=col, width=3)
                draw.rounded_rectangle([(mx, height // 2 - 170), (mx + cw, height // 2 + 170)], radius=24, fill=SURFACE, outline=ACCENT, width=3)
                draw_badge(draw, mx + 36, height // 2 - 135, eyebrow, ACCENT, f_eyebrow, surface=SURFACE)
                draw.text((mx + 36, height // 2 - 55), f"VITESSE x{vel:.1f}", font=f_big, fill=ACCENT2)
                draw.text((mx + 36, height // 2 + 55), title[:36], font=f_sub, fill=TEXT)

            elif style_id == "parallax_25d":
                # Multi-depth layered geometric planes moving at different parallax ratios
                cam_x = math.sin(p * math.pi * 2) * 55
                cam_y = math.cos(p * math.pi) * 28
                # Far layer
                for k in range(8):
                    bx = int((k * 280 - cam_x * 0.35) % (width + 200)) - 100
                    by = int(height * 0.25 + (k % 3) * 140 - cam_y * 0.35)
                    draw.rounded_rectangle([(bx, by), (bx + 220, by + 160)], radius=20, fill=(26, 30, 40), outline=(45, 52, 68), width=2)
                # Mid hero card
                cx, cy = int(mx + cam_x * 0.7), int(height // 2 - 165 + cam_y * 0.7)
                draw.rounded_rectangle([(cx, cy), (cx + cw, cy + 330)], radius=24, fill=SURFACE)
                draw_badge(draw, cx + 36, cy + 34, eyebrow, ACCENT, f_eyebrow, surface=SURFACE)
                for idx, ln in enumerate(wrap_lines(draw, title, f_title, cw - 72)[:2]):
                    draw.text((cx + 36, cy + 100 + idx * 66), ln, font=f_title, fill=TEXT)
                draw.text((cx + 36, cy + 250), subtitle[:48], font=f_sub, fill=MUTED)
                # Foreground fast bokeh circles (blurred via OpenCV alpha blend)
                fg = np.zeros((height, width, 3), dtype=np.uint8)
                for bx, by, br, spd in bokeh_pts[:10]:
                    px = int((bx + cam_x * 1.9 * spd) % width)
                    py = int((by + cam_y * 1.9 * spd) % height)
                    cv2.circle(fg, (px, py), int(br * 0.45), ACCENT, -1)
                fg = cv2.GaussianBlur(fg, (31, 31), 0)
                arr = np.clip(np.asarray(frame, dtype=np.int16) + (fg * 0.28).astype(np.int16), 0, 255).astype(np.uint8)
                frame = Image.fromarray(arr)

            elif style_id == "dynamic_captions":
                draw_badge(draw, mx, top_y, eyebrow, ACCENT2, f_eyebrow, surface=SURFACE)
                words = params.get("words", ["ZÉRO", "ABONNEMENT", "RENDU", "LOCAL", "HAUTE", "QUALITÉ"])
                active_idx = min(len(words) - 1, int(p * len(words)))
                cy = height // 2 - 90
                # Render 2-line active karaoke grid inside safe zone
                x_cur, y_cur = mx, cy
                for wi, wtxt in enumerate(words):
                    is_act = wi == active_idx
                    f_use = f_big if is_act else f_title
                    bw = draw.textbbox((0, 0), wtxt, font=f_use)[2] + 36
                    if x_cur + bw > mx + cw:
                        x_cur = mx
                        y_cur += 115
                    if is_act:
                        pop = ease_out_cubic(((p * len(words)) % 1.0) / 0.25)
                        pad = int(6 * pop)
                        draw.rounded_rectangle([(x_cur - 12 - pad, y_cur - 10), (x_cur + bw - 12 + pad, y_cur + 96)], radius=16, fill=HIGHLIGHT)
                        draw.text((x_cur + 4, y_cur), wtxt, font=f_use, fill=BG)
                    else:
                        col = TEXT if wi < active_idx else MUTED
                        draw.text((x_cur, y_cur + 12), wtxt, font=f_use, fill=col)
                    x_cur += bw + 18

            elif style_id == "film_look":
                # Warm 35mm cinema aesthetic + letterbox + subtle grain + halation
                draw.rectangle([(0, 0), (width, height)], fill=SURFACE)
                bar_h = int(height * (0.11 if not is_v else 0.14))
                draw_badge(draw, mx, height // 2 - 140, eyebrow, ACCENT, f_eyebrow, surface=SURFACE)
                for idx, ln in enumerate(wrap_lines(draw, title, f_big, cw)[:2]):
                    draw.text((mx, height // 2 - 75 + idx * 92), ln, font=f_big, fill=TEXT)
                draw.text((mx, height // 2 + 125), subtitle[:54], font=f_sub, fill=ACCENT)
                draw.rectangle([(0, 0), (width, bar_h)], fill=(6, 6, 8))
                draw.rectangle([(0, height - bar_h), (width, height)], fill=(6, 6, 8))
                arr = np.asarray(frame, dtype=np.int16)
                grain = rng.integers(-9, 10, size=(height, width, 1), dtype=np.int16)
                arr = np.clip(arr + grain, 0, 255).astype(np.uint8)
                frame = Image.fromarray(arr)

            elif style_id in ARTISAN_STYLE_IDS:
                frame = render_artisan_frame(
                    style_id=style_id, frame=frame, draw=draw, t=t, duration=duration,
                    width=width, height=height, is_v=is_v, mx=mx, cw=cw, top_y=top_y,
                    params=params, fonts={"eyebrow": f_eyebrow, "title": f_title, "sub": f_sub, "label": f_label, "big": f_big},
                    palette=pal,
                    draw_badge_fn=lambda d, x, y, txt, col, fnt: draw_badge(d, x, y, txt, col, fnt, surface=SURFACE),
                    wrap_lines_fn=wrap_lines,
                )

            else:  # audio_reactive
                draw_badge(draw, mx, top_y, eyebrow, ACCENT2, f_eyebrow, surface=SURFACE)
                for idx, ln in enumerate(wrap_lines(draw, title, f_title, cw)[:2]):
                    draw.text((mx, top_y + 62 + idx * 64), ln, font=f_title, fill=TEXT)
                draw.text((mx, top_y + 195), subtitle[:54], font=f_sub, fill=MUTED)
                energy = float(np.mean(bands[fi]))
                cx, cy = width // 2, int(height * (0.56 if is_v else 0.58))
                rad_base = int((170 if is_v else 165) + energy * 45)
                draw.ellipse([(cx - rad_base, cy - rad_base), (cx + rad_base, cy + rad_base)], outline=ACCENT, width=4)
                # Radial spectrum bars
                n_rad = len(bands[fi])
                for bi, amp in enumerate(bands[fi]):
                    ang = (bi / n_rad) * math.pi * 2 - math.pi / 2
                    r1 = rad_base + 12
                    r2 = r1 + int(18 + amp * 135)
                    x1, y1 = int(cx + math.cos(ang) * r1), int(cy + math.sin(ang) * r1)
                    x2, y2 = int(cx + math.cos(ang) * r2), int(cy + math.sin(ang) * r2)
                    col = ACCENT2 if amp > 0.45 else ACCENT
                    draw.line([(x1, y1), (x2, y2)], fill=col, width=8)

            # Progress bar
            draw = ImageDraw.Draw(frame)
            draw.rectangle([(0, 0), (int(width * p), 6)], fill=ACCENT)
            ff.stdin.write(np.asarray(frame, dtype=np.uint8).tobytes())

    except BaseException:
        try:
            if ff.stdin and not ff.stdin.closed:
                ff.stdin.close()
        except (BrokenPipeError, OSError):
            pass
        ff.kill()
        ff.wait(timeout=10)
        raise
    ff.stdin.close()
    err = ff.stderr.read() if ff.stderr else b""
    ff.wait()
    if own_wav.exists():
        own_wav.unlink(missing_ok=True)
    if ff.returncode != 0:
        raise RuntimeError(f"FFmpeg error: {err.decode('utf-8', errors='replace')[-600:]}")
    return out_mp4
