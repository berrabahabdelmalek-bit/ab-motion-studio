#!/usr/bin/env python3
"""
AB Motion Studio — Client Openverse API (100 % gratuit, sans clé API requise).
Permet de rechercher et télécharger des effets sonores (SFX) et musiques
sous licences ouvertes (CC0 / PDM / CC-BY) avec cache local et conversion
automatique en WAV 48 kHz stéréo via FFmpeg.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

OPENVERSE_AUDIO_ENDPOINT = "https://api.openverse.org/v1/audio/"
DEFAULT_CACHE_DIR = Path(__file__).resolve().parent.parent / "sound_effects" / "openverse_cache"
USER_AGENT = "ABMotionStudio/1.0 (https://github.com/WordPress/openverse)"


def search_openverse_audio(
    query: str,
    *,
    license_types: str = "commercial,modification",
    licenses: str = "cc0,pdm,by",
    category: str | None = None,
    page_size: int = 8,
    timeout: int = 15,
) -> list[dict]:
    """Interroge l'API publique Openverse Audio (aucune clé requise pour usage raisonnable)."""
    params: dict[str, str | int] = {
        "q": query,
        "page_size": max(1, min(page_size, 20)),
        "license_type": license_types,
        "license": licenses,
    }
    if category:
        params["category"] = category

    url = f"{OPENVERSE_AUDIO_ENDPOINT}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    results: list[dict] = []
    for item in payload.get("results", []):
        audio_url = item.get("url")
        if not audio_url:
            continue
        results.append(
            {
                "id": item.get("id", ""),
                "title": item.get("title") or "Untitled",
                "creator": item.get("creator") or "Unknown",
                "license": item.get("license") or "",
                "license_version": item.get("license_version") or "",
                "source": item.get("source") or "",
                "duration_ms": item.get("duration") or 0,
                "url": audio_url,
                "foreign_landing_url": item.get("foreign_landing_url") or "",
                "attribution": item.get("attribution") or "",
            }
        )
    return results


def download_and_convert_wav(
    item: dict,
    cache_dir: Path = DEFAULT_CACHE_DIR,
    max_duration_s: float | None = None,
    timeout: int = 30,
) -> Path:
    """Télécharge un asset Openverse dans le cache local et le normalise en WAV 48 kHz stéréo."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    key = item.get("id") or hashlib.sha1(item["url"].encode("utf-8")).hexdigest()[:12]
    wav_path = cache_dir / f"ov_{key}.wav"
    meta_path = cache_dir / f"ov_{key}.json"

    if wav_path.exists() and wav_path.stat().st_size > 1024:
        return wav_path

    raw_ext = Path(urllib.parse.urlparse(item["url"]).path).suffix or ".audio"
    raw_path = cache_dir / f"ov_{key}{raw_ext}"

    req = urllib.request.Request(item["url"], headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw_path.write_bytes(resp.read())

    cmd = [
        "ffmpeg", "-y", "-i", str(raw_path),
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-ar", "48000", "-ac", "2",
    ]
    if max_duration_s and max_duration_s > 0:
        cmd += ["-t", f"{max_duration_s:.2f}"]
    cmd.append(str(wav_path))

    try:
        subprocess.run(cmd, capture_output=True, check=True, timeout=45)
    finally:
        raw_path.unlink(missing_ok=True)

    meta_path.write_text(json.dumps(item, indent=2, ensure_ascii=False), encoding="utf-8")
    return wav_path


def fetch_best_sfx(
    query: str,
    *,
    category: str | None = "sound_effect",
    max_duration_s: float | None = 8.0,
    cache_dir: Path = DEFAULT_CACHE_DIR,
) -> tuple[Path, dict]:
    """Recherche et télécharge le meilleur SFX CC0/PDM/CC-BY correspondant à la requête."""
    results = search_openverse_audio(query, category=category, page_size=8)
    if not results and category is not None:
        results = search_openverse_audio(query, category=None, page_size=8)
    if not results:
        raise RuntimeError(f"Aucun résultat Openverse trouvé pour : {query!r}")

    last_err: Exception | None = None
    for item in results:
        try:
            wav_path = download_and_convert_wav(item, cache_dir=cache_dir, max_duration_s=max_duration_s)
            return wav_path, item
        except Exception as exc:
            last_err = exc
            continue
    raise RuntimeError(f"Impossible de télécharger un asset Openverse pour {query!r}: {last_err}")


def main() -> None:
    ap = argparse.ArgumentParser(description="AB Motion Studio — Recherche & Téléchargement Openverse Audio")
    ap.add_argument("query", help="Requête (ex: 'whoosh transition', 'cinematic synth', 'ui click')")
    ap.add_argument("--category", default=None, help="Catégorie Openverse (sound_effect, music, etc.)")
    ap.add_argument("--limit", type=int, default=5)
    ap.add_argument("--download", action="store_true", help="Télécharge le 1er résultat valide en WAV 48 kHz")
    ap.add_argument("--max-dur", type=float, default=10.0)
    args = ap.parse_args()

    if args.download:
        wav_path, meta = fetch_best_sfx(args.query, category=args.category, max_duration_s=args.max_dur)
        print(json.dumps({"wav": str(wav_path), "meta": meta}, indent=2, ensure_ascii=False))
    else:
        hits = search_openverse_audio(args.query, category=args.category, page_size=args.limit)
        print(json.dumps(hits, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
