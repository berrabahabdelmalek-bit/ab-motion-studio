#!/usr/bin/env python3
"""Constantes et utilitaires partagés AB Motion Studio.

Factorise ce qui était dupliqué entre les moteurs : résolution de police
multi-OS (police libre embarquée d'abord), journalisation et aide FFmpeg
pour les sous-titres ASS.
"""
from __future__ import annotations

import logging
from pathlib import Path

from PIL import ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS_DIR = ROOT / "assets" / "fonts"

# Police libre embarquée (DejaVu, licence Bitstream Vera : voir
# assets/fonts/DejaVu-LICENSE.txt). Pillow ne sait pas lire les .woff2
# Inter utilisés par les moteurs HTML, d'où ces TTF.
EMBEDDED_FILES = {
    ("sans", False): "DejaVuSans.ttf",
    ("sans", True): "DejaVuSans-Bold.ttf",
    ("mono", False): "DejaVuSansMono.ttf",
    ("mono", True): "DejaVuSansMono-Bold.ttf",
    ("serif", False): "DejaVuSerif.ttf",
    ("serif", True): "DejaVuSerif-Bold.ttf",
}
ASS_FONT_NAMES = {"sans": "DejaVu Sans", "mono": "DejaVu Sans Mono", "serif": "DejaVu Serif"}

_SYSTEM_CANDIDATES = {
    ("sans", False): [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/Library/Fonts/Arial.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ],
    ("sans", True): [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/Library/Fonts/Arial Bold.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
    ],
    ("mono", False): [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
        "/System/Library/Fonts/Menlo.ttc",
        "/Library/Fonts/Courier New.ttf",
        r"C:\Windows\Fonts\consola.ttf",
        r"C:\Windows\Fonts\cour.ttf",
    ],
    ("mono", True): [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
        "/System/Library/Fonts/Menlo.ttc",
        "/Library/Fonts/Courier New Bold.ttf",
        r"C:\Windows\Fonts\consolab.ttf",
        r"C:\Windows\Fonts\courbd.ttf",
    ],
    ("serif", False): [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
        "/System/Library/Fonts/Times.ttc",
        "/Library/Fonts/Georgia.ttf",
        r"C:\Windows\Fonts\times.ttf",
        r"C:\Windows\Fonts\georgia.ttf",
    ],
    ("serif", True): [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
        "/System/Library/Fonts/Times.ttc",
        "/Library/Fonts/Georgia Bold.ttf",
        r"C:\Windows\Fonts\timesbd.ttf",
        r"C:\Windows\Fonts\georgiab.ttf",
    ],
}


def get_logger(name: str = "ab_motion") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logging.getLogger().handlers:
        logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    return logger


def font_candidates(bold: bool = False, mono: bool = False, family: str = "sans") -> list[Path]:
    """Ordre de résolution : assets embarqués, puis Linux, macOS, Windows."""
    kind = "mono" if mono else family
    if kind not in ("sans", "mono", "serif"):
        raise ValueError(f"Famille de police inconnue : {family!r} (sans, mono ou serif)")
    embedded = FONTS_DIR / EMBEDDED_FILES[(kind, bold)]
    return [embedded, *(Path(p) for p in _SYSTEM_CANDIDATES[(kind, bold)])]


def resolve_font_path(bold: bool = False, mono: bool = False, family: str = "sans") -> Path:
    for candidate in font_candidates(bold=bold, mono=mono, family=family):
        if candidate.exists():
            return candidate
    raise RuntimeError(
        "Aucune police TTF trouvée (ni assets/fonts/ ni polices système "
        "Linux/macOS/Windows) : rendu interrompu plutôt que dégradé en "
        "police bitmap par défaut."
    )


def load_font(
    size: int, bold: bool = False, mono: bool = False, family: str = "sans"
) -> ImageFont.FreeTypeFont:
    """Charge une vraie police TrueType ; ne retombe jamais sur load_default()."""
    return ImageFont.truetype(str(resolve_font_path(bold=bold, mono=mono, family=family)), size)


def _escape_filter_path(path: Path) -> str:
    return path.resolve().as_posix().replace("\\", "/").replace(":", r"\:").replace("'", r"\'")


def ass_filter_arg(ass_path: Path) -> str:
    """Filtre FFmpeg ASS pointant sur la police embarquée via fontsdir."""
    return f"ass='{_escape_filter_path(ass_path)}':fontsdir='{_escape_filter_path(FONTS_DIR)}'"


# --- Validation d'entrée partagée (M7) -------------------------------------
RATIOS = {
    "9:16": (1080, 1920),
    "16:9": (1920, 1080),
    "1:1": (1080, 1080),
    "4:5": (1080, 1350),
}
FPS_MIN, FPS_MAX = 1, 60
DURATION_MIN, DURATION_MAX = 0.2, 180.0


def resolve_dimensions(ratio: str) -> tuple[int, int]:
    try:
        return RATIOS[ratio]
    except KeyError:
        raise ValueError(
            f"Ratio inconnu : {ratio!r}. Ratios acceptés : {', '.join(sorted(RATIOS))}"
        ) from None


def validate_fps(fps: int) -> int:
    if not isinstance(fps, int) or isinstance(fps, bool) or not (FPS_MIN <= fps <= FPS_MAX):
        raise ValueError(f"fps invalide : {fps!r} (entier entre {FPS_MIN} et {FPS_MAX} attendu)")
    return fps


def validate_duration(duration: float) -> float:
    value = float(duration)
    if not (DURATION_MIN <= value <= DURATION_MAX):
        raise ValueError(
            f"duration invalide : {duration!r} (entre {DURATION_MIN} et {DURATION_MAX} s attendu)"
        )
    return value


# --- Catalogue (cache) -------------------------------------------------------
import copy as _copy
import functools as _functools
import json as _json

CATALOG_PATH = ROOT / "templates" / "styles_catalog.json"


@_functools.lru_cache(maxsize=1)
def _catalog_cached() -> dict:
    return _json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def load_catalog() -> dict:
    """Catalogue des styles, lu une seule fois (copie défensive renvoyée)."""
    return _copy.deepcopy(_catalog_cached())


# --- Sous-titres (config unique, ex-dupliquée ab_studio/python_motion) ------
CAPCUT_SUBTITLE_CONFIG = {
    "max_words_per_chunk": 3,
    "y_position_ratio": 0.64,
    "font_size_vertical": 86,
    "font_size_horizontal": 54,
    "font_scale_multiplier": 1.45,
    "pop_duration_sec": 0.08,
    "pop_duration_ms": 75,
    "pop_scale_peak": 1.06,
    "base_color": "#FFFFFF",
    "highlight_color": "#FFE600",
    "stroke_color": "#000000",
    "stroke_px": 8,
    "base_color_ass": "&H00FFFFFF",
    "highlight_color_ass": "&H0000E6FF&",
    "flash_max_duration_sec": 0.08,
}


# --- Skins globaux (vague 3) -------------------------------------------------
# Un skin pilote palette + famille de police + couleurs de sous-titres.
# Moteurs Python : palette appliquée aux dessins. Moteurs HTML : variables
# CSS --skin-* + accent transmis dans params. Sous-titres ASS : couleurs et
# police du skin.
SKINS = {
    "condense-ia": {
        "label": "Condensé IA (sombre terracotta/émeraude)",
        "bg": "#121316", "surface": "#1C1F26", "text": "#F4F1EA",
        "muted": "#A1A1AA", "accent": "#D97757", "accent2": "#10B981",
        "highlight": "#FACC15", "font_family": "sans",
    },
    "clair-pro": {
        "label": "Clair pro (fond clair, bleu professionnel)",
        "bg": "#F7F8FA", "surface": "#FFFFFF", "text": "#18181B",
        "muted": "#52525B", "accent": "#1D4ED8", "accent2": "#0F766E",
        "highlight": "#B45309", "font_family": "sans",
    },
    "neon": {
        "label": "Néon (cyan/magenta sur noir bleuté, mono)",
        "bg": "#050510", "surface": "#101024", "text": "#E0F7FF",
        "muted": "#8B9DC3", "accent": "#00C2E8", "accent2": "#FF2E97",
        "highlight": "#B6E800", "font_family": "mono",
    },
    "papier": {
        "label": "Papier (crème, serif, ocre/olive)",
        "bg": "#F4F1EA", "surface": "#FFFDF6", "text": "#292524",
        "muted": "#78716C", "accent": "#B45309", "accent2": "#4D7C0F",
        "highlight": "#9A3412", "font_family": "serif",
    },
    "artisan-beige": {
        "label": "Artisan beige (beige chaud, brun/sauge)",
        "bg": "#EFE6D8", "surface": "#FBF6EC", "text": "#3E2F23",
        "muted": "#7A6A58", "accent": "#9A3412", "accent2": "#5B7553",
        "highlight": "#A16207", "font_family": "sans",
    },
}
DEFAULT_SKIN = "condense-ia"


def get_skin(name: str | None) -> dict:
    key = name or DEFAULT_SKIN
    if key not in SKINS:
        import difflib

        close = difflib.get_close_matches(key, list(SKINS), n=2, cutoff=0.4)
        hint = f" Skins proches : {', '.join(close)}." if close else ""
        raise ValueError(f"Skin inconnu : {key!r}. Skins : {', '.join(SKINS)}.{hint}")
    return {"id": key, **SKINS[key]}


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def skin_palette_rgb(skin: dict) -> dict[str, tuple[int, int, int]]:
    return {k: hex_to_rgb(skin[k]) for k in
            ("bg", "surface", "text", "muted", "accent", "accent2", "highlight")}


def hex_to_ass(value: str) -> str:
    r, g, b = hex_to_rgb(value)
    return f"&H00{b:02X}{g:02X}{r:02X}"
