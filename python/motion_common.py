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
