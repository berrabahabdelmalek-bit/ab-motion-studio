#!/usr/bin/env python3
"""Génère docs/styles.md + docs/gallery/*.png depuis le catalogue.

Styles Python : vignette réellement rendue localement (frame extraite).
Styles HTML/WebGL : vignette placeholder honnête (rendu navigateur requis),
avec la commande pour produire le vrai aperçu.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "python" / "engines"))

from motion_common import get_skin, load_catalog, load_font, skin_palette_rgb  # noqa: E402
from python_motion import render_python_style  # noqa: E402

GALLERY = ROOT / "docs" / "gallery"


def _placeholder(style: dict, out: Path) -> None:
    from PIL import Image, ImageDraw

    pal = skin_palette_rgb(get_skin(None))
    img = Image.new("RGB", (540, 720), pal["surface"])
    draw = ImageDraw.Draw(img)
    draw.rectangle([(0, 0), (540, 10)], fill=pal["accent"])
    draw.text((36, 60), style["engine"].upper(), font=load_font(24, bold=True, mono=True), fill=pal["accent2"])
    y = 130
    for word in style["name"].split(" — "):
        draw.text((36, y), word[:26], font=load_font(40, bold=True), fill=pal["text"])
        y += 54
    draw.text((36, y + 30), style["id"], font=load_font(24, mono=True), fill=pal["muted"])
    draw.text((36, 600), "Aperçu non rendu ici :", font=load_font(24, bold=True), fill=pal["text"])
    draw.text((36, 640), "moteur navigateur requis", font=load_font(24), fill=pal["muted"])
    img.save(out)


def _render_python_thumb(style: dict, out: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        mp4 = Path(tmp) / f"{style['id']}.mp4"
        params = dict(style.get("params", {}))
        render_python_style(style["id"], mp4, 540, 960, fps=12, duration=1.4, params=params)
        subprocess.run(
            ["ffmpeg", "-y", "-ss", "1.0", "-i", str(mp4), "-frames:v", "1",
             "-vf", "scale=360:-1", str(out)],
            capture_output=True, check=True,
        )


def main() -> None:
    GALLERY.mkdir(parents=True, exist_ok=True)
    styles = load_catalog()["styles"]
    by_engine: dict[str, list[dict]] = {}
    for st in styles:
        thumb = GALLERY / f"{st['id']}.png"
        if st["engine"] == "python":
            _render_python_thumb(st, thumb)
            note = "vignette rendue localement"
        else:
            _placeholder(st, thumb)
            note = "placeholder (rendu navigateur requis)"
        by_engine.setdefault(st["engine"], []).append({**st, "_note": note})
        print(st["id"], note)

    lines = [
        "# Galerie des styles — AB Motion Studio",
        "",
        f"{len(styles)} styles au catalogue. Vignettes Python rendues localement ;",
        "vignettes HTML/WebGL en placeholder honnête (le rendu exige Chromium),",
        "la commande sous chaque style produit le vrai aperçu.",
        "",
        "Régénérer : `python python/generate_gallery.py`",
        "",
    ]
    titles = {"python": "Moteur Python", "html_2d": "Moteur HTML 2D", "webgl_3d": "Moteur WebGL 3D"}
    for engine in ("python", "html_2d", "webgl_3d"):
        lines += [f"## {titles[engine]}", ""]
        for st in by_engine.get(engine, []):
            lines += [
                f"### {st['index']:02d}. {st['name']} (`{st['id']}`)",
                "",
                f"![{st['id']}](gallery/{st['id']}.png)",
                "",
                f"_{st['_note']}_ — catégorie : {st['category']}",
                "",
                "```bash",
                f"ab-motion --style {st['id']} --ratio 9:16 --skin condense-ia --out renders/{st['id']}.mp4",
                "```",
                "",
            ]
    (ROOT / "docs" / "styles.md").write_text("\n".join(lines), encoding="utf-8")
    print("docs/styles.md généré :", len(styles), "styles")


if __name__ == "__main__":
    main()
