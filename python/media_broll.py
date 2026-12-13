#!/usr/bin/env python3
"""Médias réels / B-roll / articles — AB Motion Studio.

Une scène de plan peut porter un média réel :
  {"style_id": "media_broll", "media_path": "broll/chantier.mp4",
   "params": {"title": "...", "credit": "Pexels / Nom", "source": "..."}}
  {"style_id": "article_zoom", "media_path": "captures/article.png", ...}
Image : Ken Burns (zoom lent). Vidéo : remplissage crop, boucle, muet.
Article : zoom progressif plus marqué + bandeau source.
Titre bas lisible sur dégradé sombre, crédit discret. Aucun téléchargement :
les médias sont fournis localement (droits à vérifier par l'utilisateur,
crédit affiché si fourni). Voir docs/medias-reels.md.
"""
from __future__ import annotations

import subprocess
import textwrap
from pathlib import Path

from motion_common import get_skin, resolve_font_path

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".m4v"}
MEDIA_STYLE_IDS = {"media_broll", "article_zoom", "media_pan_zoom"}


def media_kind(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in IMAGE_EXTS:
        return "image"
    if ext in VIDEO_EXTS:
        return "video"
    raise ValueError(f"Média non supporté : {path.name} "
                     f"(images {sorted(IMAGE_EXTS)}, vidéos {sorted(VIDEO_EXTS)})")


def _esc(text: str) -> str:
    return (text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
            .replace("%", "\\%").replace("\n", " "))


def render_media_scene(media_path: Path, out_mp4: Path, width: int, height: int,
                       fps: int, duration: float, audio_wav: Path | None = None,
                       params: dict | None = None, skin: str | None = None,
                       style_id: str = "media_broll") -> Path:
    params = params or {}
    media_path = Path(media_path)
    if not media_path.exists():
        raise ValueError(f"Média introuvable : {media_path}")
    kind = media_kind(media_path)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    frames = max(1, int(round(duration * fps)))
    skin_data = get_skin(skin or params.get("skin"))
    font = resolve_font_path(bold=True, family=skin_data["font_family"]).as_posix().replace(":", "\\:")

    zoom_end = 1.18 if style_id == "article_zoom" else 1.10
    if kind == "image":
        # Sur-échantillonner avant zoompan pour éviter le tremblement.
        vf = (f"scale={width * 2}:{height * 2}:force_original_aspect_ratio=increase,"
              f"crop={width * 2}:{height * 2},"
              f"zoompan=z='1+({zoom_end}-1)*on/{frames}':"
              f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
              f"d={frames}:s={width}x{height}:fps={fps}")
        inputs = ["-loop", "1", "-i", str(media_path)]
    else:
        vf = (f"scale={width}:{height}:force_original_aspect_ratio=increase,"
              f"crop={width}:{height},fps={fps}")
        inputs = ["-stream_loop", "-1", "-i", str(media_path)]

    # Dégradé sombre bas + titre + crédit/source
    vf += (f",drawbox=x=0:y=ih-ih/3:w=iw:h=ih/3:color=black@0.45:t=fill")
    title = str(params.get("title") or "").strip()
    if title:
        size = max(28, width // 22)
        wrapped = "\n".join(textwrap.wrap(title, width=34)[:3])
        for i, line in enumerate(wrapped.split("\n")):
            vf += (f",drawtext=fontfile='{font}':text='{_esc(line)}':fontsize={size}:"
                   f"fontcolor=white:borderw=2:bordercolor=black@0.6:"
                   f"x=(w-text_w)/2:y=h-h/4+{i * int(size * 1.25)}")
    credit = str(params.get("credit") or params.get("source") or "").strip()
    if credit:
        vf += (f",drawtext=fontfile='{font}':text='{_esc(credit[:90])}':"
               f"fontsize={max(16, width // 48)}:fontcolor=white@0.85:"
               f"x=w-text_w-24:y=h-text_h-20")

    cmd = ["ffmpeg", "-y", *inputs]
    if audio_wav is not None and Path(audio_wav).exists():
        cmd += ["-i", str(audio_wav)]
        amap = ["-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k"]
    else:
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        amap = ["-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "128k"]
    cmd += ["-vf", vf, "-t", f"{duration:.3f}", "-r", str(fps), *amap,
            "-c:v", "libx264", "-preset", "medium", "-crf", "19",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_mp4)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Rendu média échoué ({media_path.name}) : {proc.stderr[-800:]}")
    return out_mp4
