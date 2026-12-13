"""
12 presets d'accroches d'ouverture (0–2 s) — HOOK STUDY (@midori_tatsuta)
Moteur Python déterministe (Pillow + NumPy + OpenCV) pour AB Motion Studio.
Respecte les safe-zones 9:16 (top >= 210px, bottom >= 330px, right >= 115px).
"""
from __future__ import annotations

import math
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw

HOOK_STYLE_IDS = {
    "hook_conclusion",
    "hook_chiffre_choc",
    "hook_question_zoom",
    "hook_avant_apres",
    "hook_mauvais_bon",
    "hook_split_vertical",
    "hook_countdown",
    "hook_interruption",
    "hook_zoom_eclair",
    "hook_flou_net",
    "hook_silence_boum",
    "hook_timeline_accel",
}


def _ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def _zoom_frame(frame: Image.Image, scale: float) -> Image.Image:
    """Applique un zoom centré fluide via OpenCV sans changer les dimensions."""
    if scale <= 1.001:
        return frame
    arr = np.asarray(frame, dtype=np.uint8)
    h, w = arr.shape[:2]
    nw, nh = max(2, int(round(w / scale))), max(2, int(round(h / scale)))
    x0 = (w - nw) // 2
    y0 = (h - nh) // 2
    crop = arr[y0 : y0 + nh, x0 : x0 + nw]
    resized = cv2.resize(crop, (w, h), interpolation=cv2.INTER_LINEAR)
    return Image.fromarray(resized)


def _draw_centered_lines(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    cx: int,
    start_y: int,
    font: Any,
    fill: tuple[int, int, int],
    line_step: int,
) -> None:
    y = start_y
    for ln in lines:
        bbox = draw.textbbox((0, 0), ln, font=font)
        tw = bbox[2] - bbox[0]
        draw.text((cx - tw // 2, y), ln, font=font, fill=fill)
        y += line_step


def render_hook_frame(
    style_id: str,
    frame: Image.Image,
    draw: ImageDraw.ImageDraw,
    t: float,
    duration: float,
    width: int,
    height: int,
    is_v: bool,
    mx: int,
    cw: int,
    top_y: int,
    params: dict[str, Any],
    fonts: dict[str, Any],
    draw_badge_fn: Any,
    wrap_lines_fn: Any,
    audio_energy: float = 0.2,
) -> Image.Image:
    """Dessine une frame pour l'un des 12 schémas d'accroche 0–2 s."""
    f_eyebrow = fonts["eyebrow"]
    f_title = fonts["title"]
    f_sub = fonts["sub"]
    f_label = fonts["label"]
    f_big = fonts["big"]

    p = max(0.0, min(1.0, t / max(0.01, duration)))
    eyebrow = str(params.get("eyebrow", "HOOK STUDY // 0-2S"))
    title = str(params.get("title", "ACCROCHE D'OUVERTURE"))
    subtitle = str(params.get("subtitle", ""))
    cx = mx + cw // 2
    cy = int(height * (0.44 if is_v else 0.48))

    # 1. Conclusion d'abord (< 1.0 s)
    if style_id == "hook_conclusion":
        pop = _ease_out(t / 0.28)
        draw_badge_fn(draw, mx, top_y, eyebrow, (217, 119, 87), f_eyebrow)
        card_y = top_y + 85
        card_h = 340 if is_v else 260
        offset_y = int((1.0 - pop) * 40 + 6 * math.sin(p * math.pi * 2))
        draw.rounded_rectangle(
            [(mx, card_y + offset_y), (mx + cw, card_y + card_h + offset_y)],
            radius=24, fill=(24, 28, 38), outline=(217, 119, 87), width=4,
        )
        draw_badge_fn(draw, mx + 32, card_y + 28 + offset_y, "RÉPONSE IMMÉDIATE • 0.0S", (16, 185, 129), f_eyebrow)
        lines = wrap_lines_fn(draw, title, f_title, cw - 64)[:2]
        for idx, ln in enumerate(lines):
            draw.text((mx + 32, card_y + 92 + idx * 66 + offset_y), ln, font=f_title, fill=(244, 241, 234))
        if subtitle:
            draw.text((mx + 32, card_y + card_h - 62 + offset_y), subtitle[:48], font=f_sub, fill=(148, 163, 184))
        # Timeline 0.0s -> 2.0s montrant la conclusion en 1er
        tl_y = card_y + card_h + 75
        seg_w = (cw - 24) // 3
        labels = [("0.0s CONCLUSION", (217, 119, 87), True), ("CONTEXTE", (38, 42, 54), False), ("PREUVE", (38, 42, 54), False)]
        for i, (lbl, col, active) in enumerate(labels):
            sx = mx + i * (seg_w + 12)
            draw.rounded_rectangle([(sx, tl_y), (sx + seg_w, tl_y + 64)], radius=12, fill=col)
            draw.text((sx + 16, tl_y + 18), lbl, font=f_eyebrow, fill=(255, 255, 255) if active else (148, 163, 184))
        # Curseur temporel actif
        cur_x = mx + int(cw * p)
        draw.line([(cur_x, tl_y - 10), (cur_x, tl_y + 74)], fill=(16, 185, 129), width=4)

    # 2. Chiffre choc (moitié d'écran)
    elif style_id == "hook_chiffre_choc":
        metric = str(params.get("metric", title if len(title) <= 10 else "97 %"))
        sub_txt = subtitle or (title if len(title) > 10 else "Des vidéos perdent l'attention avant 2 s")
        split_prog = _ease_out(t / 0.25)
        breathe = 1.0 + 0.04 * math.sin(p * math.pi * 2)
        if is_v:
            half_h = int(height * (0.48 * split_prog + 0.02 * math.sin(p * math.pi * 2)))
            draw.rectangle([(0, 0), (width, half_h)], fill=(217, 119, 87))
            draw_badge_fn(draw, mx, top_y, eyebrow, (18, 19, 22), f_eyebrow)
            bbox = draw.textbbox((0, 0), metric, font=f_big)
            mw = bbox[2] - bbox[0]
            draw.text((width // 2 - mw // 2, int(half_h * 0.54)), metric, font=f_big, fill=(18, 19, 22))
            lines = wrap_lines_fn(draw, sub_txt, f_title, cw)[:3]
            _draw_centered_lines(draw, lines, cx, half_h + 75, f_title, (244, 241, 234), 68)
        else:
            half_w = int(width * (0.50 * split_prog + 0.02 * math.sin(p * math.pi * 2)))
            draw.rectangle([(0, 0), (half_w, height)], fill=(217, 119, 87))
            bbox = draw.textbbox((0, 0), metric, font=f_big)
            mw = bbox[2] - bbox[0]
            draw.text((half_w // 2 - mw // 2, height // 2 - 50), metric, font=f_big, fill=(18, 19, 22))
            lines = wrap_lines_fn(draw, sub_txt, f_title, width - half_w - 140)[:3]
            _draw_centered_lines(draw, lines, half_w + (width - half_w) // 2, height // 2 - 80, f_title, (244, 241, 234), 68)
        frame = _zoom_frame(frame, breathe)

    # 3. Question en zoom (~0.5 s)
    elif style_id == "hook_question_zoom":
        # Viewfinder REC + zoom progressif sur 0.5s
        pad_x = mx - 16
        box_t = cy - 170
        box_b = cy + 170
        draw.rounded_rectangle([(pad_x, box_t), (mx + cw + 16, box_b)], radius=20, fill=(244, 241, 234))
        draw.ellipse([(pad_x + 28, box_t + 26), (pad_x + 48, box_t + 46)], fill=(239, 68, 68))
        draw.text((pad_x + 60, box_t + 24), "REC  •  QUESTION HOOK", font=f_eyebrow, fill=(24, 24, 27))
        zoom_val = 1.0 + 0.42 * _ease_out(t / 0.50)
        draw.text((mx + cw - 110, box_b - 48), f"x{zoom_val:.2f}", font=f_eyebrow, fill=(217, 119, 87))
        lines = wrap_lines_fn(draw, title, f_title, cw - 40)[:3]
        _draw_centered_lines(draw, lines, cx, cy - 45, f_title, (24, 24, 27), 66)
        frame = _zoom_frame(frame, zoom_val)

    # 4. Avant / Après (résultat d'abord)
    elif style_id == "hook_avant_apres":
        after_lbl = str(params.get("after_label", "APRÈS : +340 % RÉTENTION"))
        before_lbl = str(params.get("before_label", "AVANT : 12 % À 2 SEC"))
        draw_badge_fn(draw, mx, top_y, eyebrow, (16, 185, 129), f_eyebrow)
        # 0.0 -> 0.9s : tease APRÈS en grand
        res_prog = _ease_out(t / 0.35)
        draw.rounded_rectangle([(mx, top_y + 85), (mx + cw, top_y + 330)], radius=22, fill=(14, 38, 30), outline=(16, 185, 129), width=4)
        draw.text((mx + 32, top_y + 115), after_lbl[:34], font=f_title, fill=(16, 185, 129))
        bar_w = max(40, int((cw - 64) * 0.92 * res_prog))
        draw.rounded_rectangle([(mx + 32, top_y + 225), (mx + 32 + bar_w, top_y + 275)], radius=12, fill=(16, 185, 129))
        # À partir de 0.75s : révèle l'écart avec AVANT
        if t >= 0.75:
            b_prog = _ease_out((t - 0.75) / 0.35)
            by = top_y + 380
            draw.rounded_rectangle([(mx, by), (mx + cw, by + 200)], radius=22, fill=(38, 20, 24), outline=(239, 68, 68), width=3)
            draw.text((mx + 32, by + 28), before_lbl[:34], font=f_label, fill=(248, 113, 113))
            bw2 = max(24, int((cw - 64) * 0.16 * b_prog))
            draw.rounded_rectangle([(mx + 32, by + 108), (mx + 32 + bw2, by + 150)], radius=10, fill=(239, 68, 68))

    # 5. Mauvais exemple -> Bon exemple (Rouge -> Vert)
    elif style_id == "hook_mauvais_bon":
        is_good = t >= 0.90
        bad_txt = str(params.get("bad_text", "✕  « Bonjour à tous, aujourd'hui... »"))
        good_txt = str(params.get("good_text", title if title != "ACCROCHE D'OUVERTURE" else "✓  « Voici pourquoi 90 % échouent. »"))
        bg_col = (12, 42, 30) if is_good else (48, 16, 20)
        border_col = (16, 185, 129) if is_good else (239, 68, 68)
        tag = "OK • BON EXEMPLE" if is_good else "NG • À ÉVITER"
        txt = good_txt if is_good else bad_txt
        draw.rectangle([(0, 0), (width, height)], fill=bg_col)
        draw_badge_fn(draw, mx, top_y, tag, border_col, f_eyebrow)
        draw.rounded_rectangle([(mx, cy - 160), (mx + cw, cy + 160)], radius=26, fill=(18, 20, 26), outline=border_col, width=5)
        lines = wrap_lines_fn(draw, txt, f_title, cw - 64)[:3]
        _draw_centered_lines(draw, lines, cx, cy - 75, f_title, border_col, 68)

    # 6. Écran coupé en deux (Haut / Bas)
    elif style_id == "hook_split_vertical":
        top_txt = str(params.get("top_text", "OPTION A : INTRO LENTE"))
        bot_txt = str(params.get("bottom_text", title if title != "ACCROCHE D'OUVERTURE" else "OPTION B : HOOK 0.0S"))
        mid_y = int(height * (0.50 + 0.03 * math.sin(p * math.pi * 2)))
        draw.rectangle([(0, 0), (width, mid_y)], fill=(38, 20, 24))
        draw.rectangle([(0, mid_y), (width, height)], fill=(14, 38, 30))
        draw.line([(0, mid_y), (width, mid_y)], fill=(244, 241, 234), width=6)
        draw.ellipse([(width // 2 - 34, mid_y - 34), (width // 2 + 34, mid_y + 34)], fill=(217, 119, 87), outline=(244, 241, 234), width=4)
        draw.text((width // 2 - 16, mid_y - 16), "VS", font=f_eyebrow, fill=(255, 255, 255))
        _draw_centered_lines(draw, wrap_lines_fn(draw, top_txt, f_title, cw)[:2], cx, top_y + 90, f_title, (248, 113, 113), 66)
        _draw_centered_lines(draw, wrap_lines_fn(draw, bot_txt, f_title, cw)[:2], cx, mid_y + 110, f_title, (16, 185, 129), 66)

    # 7. Compte à rebours rapide (3 - 2 - 1, 0.3 s par chiffre)
    elif style_id == "hook_countdown":
        draw_badge_fn(draw, mx, top_y, eyebrow, (217, 119, 87), f_eyebrow)
        if t < 0.90:
            digit = "3" if t < 0.30 else ("2" if t < 0.60 else "1")
            local_p = (t % 0.30) / 0.30
            rad = int(130 + 35 * (1.0 - _ease_out(local_p)))
            draw.ellipse([(cx - rad, cy - rad), (cx + rad, cy + rad)], fill=(217, 119, 87), outline=(244, 241, 234), width=6)
            bbox = draw.textbbox((0, 0), digit, font=f_big)
            dw, dh = bbox[2] - bbox[0], bbox[3] - bbox[1]
            draw.text((cx - dw // 2, cy - dh // 2 - 12), digit, font=f_big, fill=(18, 19, 22))
        else:
            pop = _ease_out((t - 0.90) / 0.25)
            draw.rounded_rectangle([(mx, cy - 140), (mx + cw, cy + 140)], radius=24, fill=(16, 185, 129))
            _draw_centered_lines(draw, wrap_lines_fn(draw, title, f_title, cw - 48)[:2], cx, cy - 55, f_title, (18, 19, 22), 68)
            frame = _zoom_frame(frame, 1.0 + 0.08 * (1.0 - pop))

    # 8. Interruption d'écran (< 0.5 s)
    elif style_id == "hook_interruption":
        base_txt = str(params.get("base_text", "SCRIPT CLASSIQUE EN COURS..."))
        inter_txt = str(params.get("interrupt_text", title if title != "ACCROCHE D'OUVERTURE" else "ATTENDS UNE SECONDE !"))
        draw_badge_fn(draw, mx, top_y, eyebrow, (148, 163, 184), f_eyebrow)
        draw.rounded_rectangle([(mx, cy - 140), (mx + cw, cy + 140)], radius=22, fill=(28, 32, 42))
        _draw_centered_lines(draw, wrap_lines_fn(draw, base_txt, f_label, cw - 60)[:2], cx, cy - 40, f_label, (148, 163, 184), 48)
        # 2e écran entre par la droite en 0.42s
        if t >= 0.35:
            slide = _ease_out((t - 0.35) / 0.42)
            x_off = int((1.0 - slide) * width)
            draw.rounded_rectangle([(mx + x_off, cy - 165), (mx + cw + x_off, cy + 165)], radius=24, fill=(217, 119, 87), outline=(255, 255, 255), width=4)
            _draw_centered_lines(draw, wrap_lines_fn(draw, inter_txt, f_title, cw - 64)[:2], cx + x_off, cy - 55, f_title, (18, 19, 22), 68)

    # 9. Zoom éclair (x1.3 - x1.6 puis retour)
    elif style_id == "hook_zoom_eclair":
        draw_badge_fn(draw, mx, top_y, eyebrow, (56, 189, 248), f_eyebrow)
        draw.rounded_rectangle([(mx, cy - 160), (mx + cw, cy + 160)], radius=24, fill=(22, 26, 36), outline=(56, 189, 248), width=4)
        _draw_centered_lines(draw, wrap_lines_fn(draw, title, f_title, cw - 64)[:3], cx, cy - 75, f_title, (244, 241, 234), 66)
        # Pic de zoom entre 0.35s et 0.95s jusqu'à x1.50
        pulse = math.exp(-((t - 0.65) / 0.22) ** 2)
        scale = 1.0 + 0.50 * pulse
        draw.text((mx + cw - 120, cy + 110), f"x{scale:.2f}", font=f_eyebrow, fill=(56, 189, 248))
        frame = _zoom_frame(frame, scale)

    # 10. Flou -> net (~1.0 s)
    elif style_id == "hook_flou_net":
        draw_badge_fn(draw, mx, top_y, eyebrow, (16, 185, 129), f_eyebrow)
        draw.rounded_rectangle([(mx, cy - 170), (mx + cw, cy + 170)], radius=24, fill=(244, 241, 234))
        _draw_centered_lines(draw, wrap_lines_fn(draw, title, f_title, cw - 64)[:3], cx, cy - 75, f_title, (24, 24, 27), 66)
        blur_ratio = max(0.0, 1.0 - _ease_out(t / 1.0))
        ksize = int(blur_ratio * 42) * 2 + 1
        if ksize >= 3:
            arr = cv2.GaussianBlur(np.asarray(frame, dtype=np.uint8), (ksize, ksize), 0)
            frame = Image.fromarray(arr)
            draw = ImageDraw.Draw(frame)
        af_txt = "AF • MISE AU POINT..." if t < 1.0 else "AF • NET (1.0S)"
        af_col = (250, 204, 21) if t < 1.0 else (16, 185, 129)
        draw_badge_fn(draw, mx, cy + 205, af_txt, af_col, f_eyebrow)

    # 11. Silence -> boum (0.3 s silence puis impact)
    elif style_id == "hook_silence_boum":
        if t < 0.30:
            draw.rectangle([(0, 0), (width, height)], fill=(10, 11, 14))
            draw_badge_fn(draw, mx, cy - 90, "SILENCE • 0.3S", (148, 163, 184), f_eyebrow)
            draw.line([(mx, cy + 10), (mx + cw, cy + 10)], fill=(100, 116, 139), width=4)
        else:
            boom_p = _ease_out((t - 0.30) / 0.25)
            rad = int(80 + boom_p * 420)
            draw.ellipse([(cx - rad, cy - rad), (cx + rad, cy + rad)], outline=(217, 119, 87), width=6)
            draw_badge_fn(draw, mx, top_y, "BOUM • IMPACT", (217, 119, 87), f_eyebrow)
            _draw_centered_lines(draw, wrap_lines_fn(draw, title, f_big, cw)[:2], cx, cy - 90, f_big, (244, 241, 234), 96)
            # Barres audio explosives
            for bi in range(18):
                bx = mx + bi * (cw // 18)
                bh = int((35 + 120 * abs(math.sin(bi * 0.9 + t * 18))) * (0.6 + audio_energy))
                draw.rounded_rectangle([(bx, cy + 160), (bx + 18, cy + 160 + bh)], radius=6, fill=(16, 185, 129))
            frame = _zoom_frame(frame, 1.0 + 0.10 * (1.0 - boom_p))

    # 12. Timeline en accéléré (x4 - x8)
    else:  # hook_timeline_accel
        draw_badge_fn(draw, mx, top_y, "TIMELINE • x6 ACCÉLÉRÉ", (250, 204, 21), f_eyebrow)
        _draw_centered_lines(draw, wrap_lines_fn(draw, title, f_title, cw)[:2], cx, top_y + 95, f_title, (244, 241, 234), 68)
        strip_y = cy + 20
        draw.rounded_rectangle([(mx, strip_y), (mx + cw, strip_y + 190)], radius=18, fill=(24, 28, 38), outline=(250, 204, 21), width=3)
        shift = int(p * 1800) % 210
        colors = [(217, 119, 87), (16, 185, 129), (56, 189, 248), (250, 204, 21)]
        for k in range(-1, 7):
            kx = mx + 20 + k * 210 - shift
            x0 = max(mx + 12, kx)
            x1 = min(mx + cw - 12, kx + 180)
            if x1 <= x0 + 6:
                continue
            draw.rounded_rectangle([(x0, strip_y + 24), (x1, strip_y + 166)], radius=12, fill=colors[k % len(colors)])
        draw.text((mx, strip_y + 220), ">> x6  L'ESSENTIEL EN 2 SEC", font=f_label, fill=(250, 204, 21))

    return frame
