"""Styles artisans/TPE (vague 3) — moteur Python, palette du skin actif.

Réutilise les conventions des hooks (badge, wrap, safe-zones) :
  - artisan_avant_apres : avant/après chantier en balayage
  - artisan_avis_client : avis client étoilé
  - artisan_prix_promo  : prix / promo
  - artisan_carte_locale: carte locale animée (zone d'intervention)
"""
from __future__ import annotations

import math
from typing import Any

from PIL import Image, ImageDraw

ARTISAN_STYLE_IDS = {
    "artisan_avant_apres",
    "artisan_avis_client",
    "artisan_prix_promo",
    "artisan_carte_locale",
}


def _ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def render_artisan_frame(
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
    palette: dict[str, tuple[int, int, int]],
    draw_badge_fn: Any,
    wrap_lines_fn: Any,
) -> Image.Image:
    BG, SURFACE, TEXT, MUTED = palette["bg"], palette["surface"], palette["text"], palette["muted"]
    ACCENT, ACCENT2, HIGHLIGHT = palette["accent"], palette["accent2"], palette["highlight"]
    f_eyebrow, f_title, f_sub = fonts["eyebrow"], fonts["title"], fonts["sub"]
    f_label, f_big = fonts["label"], fonts["big"]
    p = max(0.0, min(1.0, t / max(0.01, duration)))
    eyebrow = str(params.get("eyebrow", "ARTISAN // LOCAL"))
    title = str(params.get("title", "VOTRE ARTISAN LOCAL"))
    subtitle = str(params.get("subtitle", ""))
    cx = mx + cw // 2
    cy = int(height * (0.46 if is_v else 0.52))

    if style_id == "artisan_avant_apres":
        before = str(params.get("before_label", "AVANT"))
        after = str(params.get("after_label", "APRÈS"))
        before_txt = str(params.get("before_text", subtitle or "Chantier à rénover"))
        after_txt = str(params.get("after_text", title))
        wipe = _ease(p * 1.4)
        split = int(mx + cw * (0.18 + 0.64 * wipe)) if not is_v else mx + cw // 2
        top = top_y + 80
        bottom = int(height * (0.78 if is_v else 0.86))
        draw.rounded_rectangle([(mx, top), (mx + cw, bottom)], radius=24, fill=SURFACE)
        if is_v:
            mid = (top + bottom) // 2
            reveal = int((bottom - mid) * wipe)
            draw.rectangle([(mx, mid), (mx + cw, mid + reveal)], fill=ACCENT2)
            draw.line([(mx, mid + reveal), (mx + cw, mid + reveal)], fill=TEXT, width=5)
            draw_badge_fn(draw, mx + 28, top + 26, before, ACCENT, f_eyebrow)
            for i, ln in enumerate(wrap_lines_fn(draw, before_txt, f_title, cw - 56)[:2]):
                draw.text((mx + 28, top + 92 + i * 64), ln, font=f_title, fill=TEXT)
            if reveal > 120:
                draw_badge_fn(draw, mx + 28, mid + 26, after, TEXT, f_eyebrow)
                for i, ln in enumerate(wrap_lines_fn(draw, after_txt, f_title, cw - 56)[:2]):
                    draw.text((mx + 28, mid + 92 + i * 64), ln, font=f_title, fill=BG)
        else:
            draw.rectangle([(split, top), (mx + cw, bottom)], fill=ACCENT2)
            draw.line([(split, top), (split, bottom)], fill=TEXT, width=5)
            draw.ellipse([(split - 26, cy - 26), (split + 26, cy + 26)], fill=ACCENT, outline=TEXT, width=4)
            draw_badge_fn(draw, mx + 28, top + 26, before, ACCENT, f_eyebrow)
            for i, ln in enumerate(wrap_lines_fn(draw, before_txt, f_title, cw // 2 - 60)[:3]):
                draw.text((mx + 28, top + 100 + i * 64), ln, font=f_title, fill=TEXT)
            if split < mx + cw - 260:
                draw_badge_fn(draw, split + 28, top + 26, after, TEXT, f_eyebrow)
                for i, ln in enumerate(wrap_lines_fn(draw, after_txt, f_title, mx + cw - split - 56)[:3]):
                    draw.text((split + 28, top + 100 + i * 64), ln, font=f_title, fill=BG)

    elif style_id == "artisan_avis_client":
        stars = max(1, min(5, int(params.get("stars", 5))))
        quote = str(params.get("quote", subtitle or title))
        author = str(params.get("author", "Client vérifié"))
        pop = _ease(t / 0.4)
        quote_lines = wrap_lines_fn(draw, f"« {quote} »", f_title, cw - 64)[:4]
        card_h = max(430 if is_v else 380, 320 + len(quote_lines) * 62)
        card_y = max(top_y, cy - card_h // 2 + int((1 - pop) * 40))
        draw.rounded_rectangle([(mx, card_y), (mx + cw, card_y + card_h)], radius=26,
                               fill=SURFACE, outline=ACCENT, width=3)
        draw_badge_fn(draw, mx + 32, card_y + 30, eyebrow, ACCENT, f_eyebrow)
        star_txt = "★" * stars + "☆" * (5 - stars)
        shown = star_txt[: max(1, int(5 * _ease(t / 0.9)))] if t < 0.9 else star_txt
        draw.text((mx + 32, card_y + 92), shown, font=f_big, fill=HIGHLIGHT)
        qy = card_y + 205
        for i, ln in enumerate(quote_lines):
            draw.text((mx + 32, qy + i * 62), ln, font=f_title, fill=TEXT)
        draw.text((mx + 32, qy + len(quote_lines) * 62 + 14), f"— {author}", font=f_sub, fill=MUTED)

    elif style_id == "artisan_prix_promo":
        price = str(params.get("price", "490 €"))
        old_price = str(params.get("old_price", ""))
        badge = str(params.get("promo_badge", "OFFRE LOCALE"))
        draw_badge_fn(draw, mx, top_y, eyebrow, ACCENT, f_eyebrow)
        for i, ln in enumerate(wrap_lines_fn(draw, title, f_title, cw)[:2]):
            draw.text((mx, top_y + 64 + i * 64), ln, font=f_title, fill=TEXT)
        pop = _ease(t / 0.35)
        card_y = cy - 40
        draw.rounded_rectangle([(mx, card_y), (mx + cw, card_y + 300)], radius=26, fill=ACCENT)
        draw.text((mx + 36, card_y + 34), badge, font=f_label, fill=BG)
        price_y = card_y + 92 + int((1 - pop) * 26)
        draw.text((mx + 36, price_y), price, font=f_big, fill=BG)
        if old_price:
            bbox = draw.textbbox((0, 0), price, font=f_big)
            ox = mx + 60 + (bbox[2] - bbox[0])
            draw.text((ox, price_y + 34), old_price, font=f_title, fill=BG)
            ob = draw.textbbox((0, 0), old_price, font=f_title)
            draw.line([(ox, price_y + 68), (ox + ob[2] - ob[0], price_y + 68)], fill=BG, width=5)
        if subtitle:
            draw.text((mx + 36, card_y + 225), subtitle[:52], font=f_sub, fill=BG)

    else:  # artisan_carte_locale
        city = str(params.get("city", title))
        radius_km = str(params.get("radius_label", subtitle or "Intervention 30 km"))
        draw_badge_fn(draw, mx, top_y, eyebrow, ACCENT2, f_eyebrow)
        map_top, map_bottom = top_y + 80, int(height * (0.80 if is_v else 0.88))
        draw.rounded_rectangle([(mx, map_top), (mx + cw, map_bottom)], radius=24, fill=SURFACE)
        # Routes stylisées
        for k in range(6):
            y = map_top + 60 + k * ((map_bottom - map_top - 120) // 5)
            draw.line([(mx + 24, y), (mx + cw - 24, y + (40 if k % 2 else -30))], fill=MUTED, width=3)
        for k in range(5):
            x = mx + 70 + k * ((cw - 140) // 4)
            draw.line([(x, map_top + 24), (x + (36 if k % 2 else -24), map_bottom - 24)], fill=MUTED, width=3)
        pin_x, pin_y = cx, (map_top + map_bottom) // 2
        pulse = 90 + int(70 * _ease(p)) + int(10 * math.sin(t * 4))
        draw.ellipse([(pin_x - pulse, pin_y - pulse), (pin_x + pulse, pin_y + pulse)],
                     outline=ACCENT2, width=4)
        bob = int(8 * math.sin(t * 3))
        draw.ellipse([(pin_x - 30, pin_y - 78 + bob), (pin_x + 30, pin_y - 18 + bob)], fill=ACCENT)
        draw.polygon([(pin_x - 20, pin_y - 34 + bob), (pin_x + 20, pin_y - 34 + bob),
                      (pin_x, pin_y + 6 + bob)], fill=ACCENT)
        draw.ellipse([(pin_x - 11, pin_y - 59 + bob), (pin_x + 11, pin_y - 37 + bob)], fill=BG)
        bbox = draw.textbbox((0, 0), city, font=f_title)
        draw.text((cx - (bbox[2] - bbox[0]) // 2, map_bottom - 118), city, font=f_title, fill=TEXT)
        bbox = draw.textbbox((0, 0), radius_km, font=f_sub)
        draw.text((cx - (bbox[2] - bbox[0]) // 2, map_bottom - 52), radius_km, font=f_sub, fill=ACCENT2)

    return frame
