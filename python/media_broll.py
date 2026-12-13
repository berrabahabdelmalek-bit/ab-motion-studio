#!/usr/bin/env python3
"""Médias réels / B-roll / articles — AB Motion Studio.

Une scène de plan peut porter un média réel :
  {"style_id": "media_broll", "media_path": "broll/chantier.mp4",
   "params": {"title": "...", "credit": "Pexels / Nom", "source": "..."}}
  {"style_id": "article_zoom", "media_path": "captures/article.png", ...}
Image : Ken Burns (zoom lent). Vidéo : remplissage crop, boucle, muet.
Article : zoom progressif plus marqué + bandeau source.
Titre bas lisible sur dégradé sombre, crédit discret.
Média local via ``media_path`` ou lien direct via ``media_url`` (https,
téléchargé une fois dans un cache local, garde anti-SSRF, taille bornée).
Droits à vérifier par l'utilisateur, crédit affiché si fourni.
Guide universel : docs/medias-reels-guide.md
"""
from __future__ import annotations

import hashlib
import ipaddress
import os
import socket
import subprocess
import textwrap
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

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


MAX_MEDIA_BYTES = 200 * 1024 * 1024
_CONTENT_EXT = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp",
                "video/mp4": ".mp4", "video/webm": ".webm", "video/quicktime": ".mov"}


def _assert_public_https(url: str) -> None:
    """Anti-SSRF : https uniquement, hôte public (pas d'IP privée/locale)."""
    u = urlparse(url)
    if u.scheme != "https" or not u.hostname:
        raise ValueError(f"media_url doit être un lien https direct : {url!r}")
    try:
        infos = socket.getaddrinfo(u.hostname, 443, proto=socket.IPPROTO_TCP)
    except OSError as e:
        raise ValueError(f"media_url hôte injoignable : {u.hostname} ({e})") from e
    # Certains réseaux (proxy d'entreprise, DNS filtrant) résolvent les CDN
    # publics en adresses spéciales : opt-in explicite possible, jamais par défaut.
    if os.environ.get("AB_MOTION_ALLOW_PRIVATE_MEDIA") == "1":
        return
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise ValueError(f"media_url refusé (adresse non publique) : {u.hostname}. "
                             "Si votre réseau résout les CDN publics ainsi, "
                             "AB_MOTION_ALLOW_PRIVATE_MEDIA=1 pour autoriser.")


class _CheckedRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _assert_public_https(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download_media_url(url: str, cache_dir: Path | None = None) -> Path:
    """Télécharge un média direct (image/vidéo) dans un cache, une seule fois.

    Lien direct vers le fichier (ex. images.pexels.com/.../photo.jpg),
    pas une page web. Vérifiez la licence avant publication et créditez.
    """
    _assert_public_https(url)
    cache = Path(cache_dir or os.environ.get("AB_MOTION_MEDIA_CACHE")
                 or Path.home() / ".cache" / "ab-motion" / "media")
    cache.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(url.encode()).hexdigest()[:20]
    for existing in cache.glob(f"{digest}.*"):
        if existing.suffix.lower() in IMAGE_EXTS | VIDEO_EXTS and existing.stat().st_size:
            return existing
    req = urllib.request.Request(url, headers={"User-Agent": "AB-Motion-Studio/0.4"})
    opener = urllib.request.build_opener(_CheckedRedirect)
    with opener.open(req, timeout=60) as resp:
        ctype = (resp.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        ext = Path(urlparse(resp.geturl()).path).suffix.lower()
        if ext not in IMAGE_EXTS | VIDEO_EXTS:
            ext = _CONTENT_EXT.get(ctype, "")
        if ext not in IMAGE_EXTS | VIDEO_EXTS:
            raise ValueError(f"media_url : type non supporté ({ctype or 'inconnu'}). "
                             "Donnez un lien direct .jpg/.png/.webp/.mp4/.webm/.mov")
        out = cache / f"{digest}{ext}"
        tmp = out.with_suffix(ext + ".part")
        total = 0
        with open(tmp, "wb") as fh:
            while chunk := resp.read(1024 * 256):
                total += len(chunk)
                if total > MAX_MEDIA_BYTES:
                    tmp.unlink(missing_ok=True)
                    raise ValueError("media_url : fichier > 200 Mo refusé")
                fh.write(chunk)
    tmp.replace(out)
    return out


def resolve_media(scene: dict, base_dir: Path | None = None) -> Path:
    """Résout media_path (local) ou media_url (lien direct) d'une scène."""
    params = scene.get("params") or {}
    url = scene.get("media_url") or params.get("media_url")
    if url:
        return download_media_url(str(url))
    rel = scene.get("media_path") or params.get("media") or params.get("media_path")
    if not rel:
        raise ValueError("Scène média : ajoutez media_path (fichier local) "
                         "ou media_url (lien https direct) dans le plan.")
    p = Path(str(rel))
    return p if p.is_absolute() else (Path(base_dir) if base_dir else Path.cwd()) / p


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

    effect = str(params.get("effect") or ("zoom_in" if style_id == "article_zoom" else "zoom_in")).lower()
    zoom_end = 1.18 if style_id == "article_zoom" else 1.10
    if kind == "image":
        # Sur-échantillonner avant zoompan pour éviter le tremblement.
        if effect == "zoom_out":
            z = f"{zoom_end}-({zoom_end}-1)*on/{frames}"
            x = y = None
        elif effect in ("pan_left", "pan_right"):
            z = f"{zoom_end}"
            x = None
        elif effect == "none":
            z = "1"
            x = None
        else:  # zoom_in (défaut)
            z = f"1+({zoom_end}-1)*on/{frames}"
            x = None
        if effect == "pan_left":
            xexpr = f"(iw-iw/zoom)*(1-on/{frames})"
        elif effect == "pan_right":
            xexpr = f"(iw-iw/zoom)*on/{frames}"
        else:
            xexpr = "iw/2-(iw/zoom/2)"
        vf = (f"scale={width * 2}:{height * 2}:force_original_aspect_ratio=increase,"
              f"crop={width * 2}:{height * 2},"
              f"zoompan=z='{z}':x='{xexpr}':y='ih/2-(ih/zoom/2)':"
              f"d={frames}:s={width}x{height}:fps={fps}")
        inputs = ["-loop", "1", "-i", str(media_path)]
    else:
        vf = (f"scale={width}:{height}:force_original_aspect_ratio=increase,"
              f"crop={width}:{height},fps={fps}")
        start_s = float(params.get("start_s") or 0)
        inputs = ["-stream_loop", "-1"]
        if start_s > 0:
            inputs += ["-ss", f"{start_s:.3f}"]
        inputs += ["-i", str(media_path)]

    # Dégradé sombre bas + titre + crédit/source
    vf += (f",drawbox=x=0:y=ih*0.54:w=iw:h=ih*0.20:color=black@0.42:t=fill")
    title = str(params.get("title") or "").strip()
    if title:
        size = max(28, width // 22)
        wrapped = "\n".join(textwrap.wrap(title, width=34)[:3])
        for i, line in enumerate(wrapped.split("\n")):
            vf += (f",drawtext=fontfile='{font}':text='{_esc(line)}':fontsize={size}:"
                   f"fontcolor=white:borderw=2:bordercolor=black@0.6:"
                   f"x=(w-text_w)/2:y=h*0.57+{i * int(size * 1.25)}")
    credit = str(params.get("credit") or params.get("source") or "").strip()
    if credit:
        vf += (f",drawtext=fontfile='{font}':text='{_esc(credit[:90])}':"
               f"fontsize={max(16, width // 48)}:fontcolor=white@0.92:"
               f"borderw=2:bordercolor=black@0.55:x=w-text_w-24:y=24")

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
