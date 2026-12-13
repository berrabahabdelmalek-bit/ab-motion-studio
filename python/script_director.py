#!/usr/bin/env python3
"""
Intelligence de sélection cinématographique — AB Motion Studio.
Analyse un script de narration, segmente les idées, détecte sujet / émotion / type d'info /
importance, choisit le meilleur style parmi les 41 modèles du catalogue avec anti-répétition, et génère
un plan de production JSON prêt pour ab_studio.py.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "templates" / "styles_catalog.json"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion_common import load_catalog  # noqa: E402

# Choix M3 (audit 2026-12-13) : les styles du catalogue ne sont PAS interdits.
# L'ancienne liste excluait infographies_animees, split_screen, glitch_effect,
# minimal_motion, whiteboard, low_poly, audio_reactive et 3d_cinematic alors
# que choose_style() leur accordait des bonus : code mort, styles jamais
# choisis depuis un script. On retire donc ces IDs de l'exclusion (les bonus
# deviennent vivants) et on ne garde que des types hérités absents du
# catalogue, comme garde-fou si un ancien plan les réintroduit.
FORBIDDEN_VISUAL_TYPES = {
    "3d_nodes",
    "point_cloud_3d",
    "gauges",
    "percentage_bars",
    "stats_split",
    "split_screen_stats",
    "generic_motion",
}

ALLOWED_FAST_VISUAL_TYPES = {
    "article_zoom",      # Capture d'article avec zoom/recadrage progressif
    "media_pan_zoom",    # Visuel/média récolté avec mouvement fluide
    "gflow_clip",        # Clip court généré via gflow (Veo / Imagen)
    "hook_headline",     # Titre choc court centré sur fond propre/sombre
}

FAST_SHORT_RULES = {
    "target_max_words_per_beat": 9,
    "min_cut_sec": 1.4,
    "max_cut_sec": 2.6,
    "voice_rate_boost": "+18%",
    "subtitle_max_words": 3,
}


def split_script_into_beats(script_text: str) -> list[str]:
    """Découpe le script en micro-plans nerveux (6-10 mots max par coupe, mode Fast Short)."""
    raw = [ln.strip() for ln in re.split(r"\n+", script_text) if ln.strip()]
    beats: list[str] = []
    for block in raw:
        parts = [p.strip() for p in re.split(r"(?<=[.!?:;])\s+", block) if p.strip()]
        for p in parts:
            words = p.split()
            if len(words) > 10:
                # Découper les phrases longues en blocs de 8 mots max
                for i in range(0, len(words), 8):
                    chunk = " ".join(words[i : i + 8])
                    if chunk:
                        beats.append(chunk)
            elif beats and len(words) < 4 and len(beats[-1].split()) <= 6:
                beats[-1] = f"{beats[-1]} {p}"
            else:
                beats.append(p)
    return beats


def analyze_beat(text: str, index: int, total: int) -> dict:
    low = text.lower()
    has_numbers = bool(re.search(r"\d+(?:[.,]\d+)?\s*(?:%|€|\$|ms|fps|x|fois)", low))
    has_compare = any(w in low for w in ["avant", "après", "contre", "versus", "vs", "alors que", "différence"])
    has_geo = any(w in low for w in ["france", "europe", "monde", "mondial", "lyon", "isère", "usa", "chine", "carte"])
    has_tech3d = any(w in low for w in ["ia", "modèle", "neuronal", "agent", "gpu", "3d", "architecture", "serveur", "local"])
    has_math = any(w in low for w in ["équation", "algorithme", "vecteur", "courbe", "calcul", "arxiv", "fonction"])

    if index == 0:
        info_type, emotion, importance = "accroche", "impact", "critique"
    elif index == total - 1:
        info_type, emotion, importance = "conclusion", "autorite", "haute"
    elif has_compare:
        info_type, emotion, importance = "comparaison", "contraste", "haute"
    elif has_numbers:
        info_type, emotion, importance = "statistique", "preuve", "haute"
    elif has_geo:
        info_type, emotion, importance = "geographie", "ancrage", "moyenne"
    elif has_math:
        info_type, emotion, importance = "science", "rigueur", "haute"
    elif has_tech3d:
        info_type, emotion, importance = "technologie", "innovation", "haute"
    else:
        info_type, emotion, importance = "narration", "clarte", "moyenne"

    words = text.split()
    # Mode Fast Short (TikTok/Reels/Snap) : coupes vives de 1.5s à 2.5s (~3.2 mots/sec)
    est_dur = round(max(1.5, min(2.5, len(words) / 3.2 + 0.25)), 2)

    # Extract concise visual title (4-6 uppercase words) & highlight (sans troncature '...')
    clean_words = [w.strip(",.;:!?\"'()«»") for w in words if w.strip(",.;:!?\"'()«»")]
    title = " ".join(clean_words[:5]).upper()
    highlight = text if len(text) <= 52 else " ".join(clean_words[:8])

    return {
        "text": text,
        "info_type": info_type,
        "emotion": emotion,
        "importance": importance,
        "estimated_duration": est_dur,
        "title": title,
        "highlight": highlight,
        "caption_words": [w.upper() for w in clean_words[:7]],
    }


# Styles artisans : réservés aux scripts qui parlent vraiment d'artisanat,
# de commerce local ou de tarif. Sans ce garde-fou, les bonus émotion/priorité
# plaçaient artisan_prix_promo (490 €) sur une phrase de réseaux neuronaux
# (défaut constaté sur la démo v0.3.0 du 2026-12-13).
ARTISAN_CONTEXT_WORDS = (
    "artisan", "chantier", "rénovation", "renovation", "travaux", "plombier",
    "coiffeur", "électricien", "electricien", "menuisier", "maçon", "macon",
    "peintre en bâtiment", "devis", "tarif", "prix", "promo", "promotion",
    "offre locale", "avis client", "témoignage client", "zone d'intervention",
    "commerce local", "boulanger", "garagiste", "€", "euro",
)


def _artisan_allowed(low: str) -> bool:
    return any(w in low for w in ARTISAN_CONTEXT_WORDS)


def choose_style(beat: dict, catalog: list[dict], recent_styles: list[str], recent_engines: list[str]) -> dict:
    low = beat["text"].lower()
    scored: list[tuple[float, dict]] = []

    for st in catalog:
        if st["id"] in FORBIDDEN_VISUAL_TYPES:
            continue
        if st["id"].startswith("artisan_") and not _artisan_allowed(low):
            continue
        score = 0.0
        for kw in st.get("keywords", []):
            if kw in low:
                score += 3.0
        if beat["emotion"] in st.get("emotions", []):
            score += 2.2
        if beat["info_type"] == "accroche" and st["id"] in ("kinetic_typography", "glitch_effect", "infinite_zoom"):
            score += 4.5
        if beat["info_type"] == "statistique" and st["id"] in ("infographies_animees", "futuristic_hud"):
            score += 4.5
        if beat["info_type"] == "comparaison" and st["id"] == "split_screen":
            score += 5.0
        if beat["info_type"] == "geographie" and st["id"] in ("animated_maps", "digital_globe"):
            score += 4.5
        if beat["info_type"] == "science" and st["id"] in ("scientific_motion", "whiteboard"):
            score += 4.5
        if beat["info_type"] == "technologie" and st["engine"] == "webgl_3d":
            score += 2.5
        if beat["info_type"] == "conclusion" and st["id"] in ("film_look", "dynamic_captions", "minimal_motion"):
            score += 3.5

        # Priority boost
        score += (4 - st.get("priority", 2)) * 0.6

        # Anti-repetition penalties
        if recent_styles and st["id"] == recent_styles[-1]:
            score -= 100.0
        elif st["id"] in recent_styles[-3:]:
            score -= 12.0
        if len(recent_engines) >= 2 and recent_engines[-1] == recent_engines[-2] == st["engine"]:
            score -= 4.0

        scored.append((score, st))

    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[0][1]


def build_production_plan(script_text: str) -> dict:
    if not (script_text or "").strip():
        raise ValueError("Script vide : aucune narration à découper en scènes.")
    catalog = load_catalog()["styles"]
    beats = split_script_into_beats(script_text)
    if not beats:
        raise ValueError("Script sans phrase exploitable : aucune scène générée.")

    scenes = []
    recent_styles: list[str] = []
    recent_engines: list[str] = []
    cursor_t = 0.0
    transitions = ["whoosh", "cut", "pop", "whoosh"]

    for idx, raw_text in enumerate(beats):
        meta = analyze_beat(raw_text, idx, len(beats))
        chosen = choose_style(meta, catalog, recent_styles, recent_engines)

        params = dict(chosen.get("params", {}))
        params["eyebrow"] = f"{idx + 1:02d} // {chosen['name'].upper()}"
        params["title"] = meta["title"]
        params["highlight"] = meta["highlight"]
        params["subtitle"] = meta["highlight"]
        if chosen["id"] == "dynamic_captions":
            params["words"] = meta["caption_words"]

        scenes.append({
            "scene_index": idx + 1,
            "start_s": round(cursor_t, 2),
            "duration_s": meta["estimated_duration"],
            "narration": raw_text,
            "analysis": {
                "info_type": meta["info_type"],
                "emotion": meta["emotion"],
                "importance": meta["importance"],
            },
            "style_id": chosen["id"],
            "style_name": chosen["name"],
            "engine": chosen["engine"],
            "transition_in": transitions[idx % len(transitions)],
            "params": params,
        })
        cursor_t += meta["estimated_duration"]
        recent_styles.append(chosen["id"])
        recent_engines.append(chosen["engine"])

    return {
        "total_scenes": len(scenes),
        "estimated_total_duration_s": round(cursor_t, 2),
        "scenes": scenes,
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True, help="Fichier texte ou texte brut")
    ap.add_argument("--out", required=True, help="Chemin du plan JSON généré")
    args = ap.parse_args()

    s_path = Path(args.script)
    content = s_path.read_text(encoding="utf-8") if s_path.exists() else args.script
    plan = build_production_plan(content)
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Plan généré ({plan['total_scenes']} scènes, ~{plan['estimated_total_duration_s']} s) -> {out_p}")
