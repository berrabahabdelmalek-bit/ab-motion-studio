# AB Motion Studio

[![CI](https://github.com/berrabahabdelmalek-bit/ab-motion-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/berrabahabdelmalek-bit/ab-motion-studio/actions/workflows/ci.yml)
[![Licence MIT](https://img.shields.io/badge/licence-MIT-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)
[![Release](https://img.shields.io/github/v/release/berrabahabdelmalek-bit/ab-motion-studio)](https://github.com/berrabahabdelmalek-bit/ab-motion-studio/releases)


> **Langue :** Français | [English](README.en.md)

Moteur de **motion design programmatique local, modulaire et déterministe** pour générer des vidéos **YouTube (16:9)**, **Shorts / TikTok / Reels (9:16)** et des plans unitaires à 30/60 FPS — sans abonnement SaaS.

![Aperçu des styles Python procéduraux](docs/preview_styles.gif)

---

## Démo complète (`v0.4.0` — 3 moteurs, 15 scènes, 1 min 31 s)

Démonstration réelle combinant **Python procédural**, **HTML5/SVG + GSAP (`html_2d`)**, **WebGL Three.js + GLSL (`webgl_3d`)**, **médias réels par URL**, **voix naturelle Rémy (`remy-dynamique`)**, **sous-titres karaoké + SRT/VTT**, **SFX locaux** et **beat-sync `librosa`** sur musique libre Openverse :

![Planche contact Démo complète AB Motion Studio v0.4.0](docs/showcase_v040_contact_sheet.jpg)

- **Vidéo 1080p Master (MP4)** : [Télécharger `AB_MOTION_STUDIO_V040_SHOWCASE_1080p.mp4`](https://github.com/berrabahabdelmalek-bit/ab-motion-studio/releases/download/v0.4.0/AB_MOTION_STUDIO_V040_SHOWCASE_1080p.mp4)
- **Vidéo 720p Web légère (MP4)** : [Télécharger `AB_MOTION_STUDIO_V040_SHOWCASE_720p_web.mp4`](https://github.com/berrabahabdelmalek-bit/ab-motion-studio/releases/download/v0.4.0/AB_MOTION_STUDIO_V040_SHOWCASE_720p_web.mp4)
- **Sous-titres (SRT)** : [`AB_MOTION_STUDIO_V040_SHOWCASE_1080p.srt`](https://github.com/berrabahabdelmalek-bit/ab-motion-studio/releases/download/v0.4.0/AB_MOTION_STUDIO_V040_SHOWCASE_1080p.srt)
- **Storyboard reproductible** : [`examples/plan-showcase-complet.json`](examples/plan-showcase-complet.json)

```bash
ab-motion \
  --plan examples/plan-showcase-complet.json \
  --ratio 16:9 --fps 30 --skin condense-ia --voice-preset remy-dynamique \
  --outro-text "AB Motion Studio v0.4.0 - Open Source MIT" \
  --out renders/AB_MOTION_STUDIO_V040_SHOWCASE_1080p.mp4
```

*Crédits médias de la démo : musique « Newtime - electronic music track » par frankum (CC BY 4.0, Freesound via Openverse) ; photo Pexels par Ivan S.*

---

## Architecture

- **`templates/styles_catalog.json`** : Catalogue officiel de **41 styles** (moteurs `python`, `html_2d`, `webgl_3d`, paramètres par défaut, affinités thématiques).
- **`python/engines/python_motion.py`** & **`hook_presets.py`** : Styles procéduraux rapides (Pillow + NumPy + OpenCV).
- **`javascript/engines/motion_2d_lab.html`**, **`motion_3d_lab.html`**, **`social_interactive_lab.html`** : Moteurs HTML5 / SVG / GSAP / Three.js / GLSL.
- **`python/render_html_frames.py`** : Pont déterministe Playwright Chromium → pipe FFmpeg (`h264_nvenc` si GPU NVIDIA disponible, sinon `libx264`).
- **`python/script_director.py`** : Analyse un script texte, segmente les idées et sélectionne les styles avec règle anti-répétition.
- **`python/audio_sfx.py`** & **`audio_beat_sync.py`** : Synthèse locale de nappes/SFX (whoosh, pop) et détection de rythme (`librosa`).
- **`python/ab_studio.py`** : Chef d'orchestre CLI unifié (style unitaire ou vidéo complète avec voix Kokoro locale (repli Edge-TTS)).
- **`python/qc_verify.py`** : Contrôle qualité post-rendu via FFprobe + détection de frames noires/figées + planches de prévisualisation JPG.

---

## Prérequis & Installation

- Python **3.10+**
- **FFmpeg** et **FFprobe** disponibles dans le `PATH`

```bash
pip install -e .
playwright install chromium
```

### Option Docker (zéro configuration locale)

```bash
docker build -t ab-motion-studio .
docker run --rm -v "$(pwd)/renders:/app/renders" ab-motion-studio \
  --style 3d_cinematic --ratio 16:9 --duration 3 --out /app/renders/plan_3d.mp4
```

---

## Démarrage rapide

### 1. Produire une vidéo complète depuis un script

```bash
ab-motion \
  --script examples/demo_script.txt \
  --ratio 9:16 \
  --out renders/demo_9x16.mp4
```

### 2. Rendre un style unitaire (parmi les 41 du catalogue)

```bash
ab-motion \
  --style 3d_cinematic \
  --ratio 16:9 \
  --duration 5 \
  --title "ARCHITECTURE MULTI-AGENTS" \
  --subtitle "Rendu WebGL déterministe" \
  --out renders/plan_3d.mp4
```

### 3. Générer uniquement le storyboard JSON

```bash
python python/script_director.py \
  --script examples/demo_script.txt \
  --out renders/plan.json
```

---

## Tests

Tests unitaires rapides (sans Chromium ni réseau) :

```bash
python -m unittest discover -s tests -p "test_unit_ci.py" -v
```

Suite complète de validation E2E (rend les 41 styles + démo Edge-TTS) :

```bash
python tests/test_studio.py
```

---

## Skins, galerie et options

- **Skins globaux** `--skin` : `condense-ia`, `clair-pro`, `neon`, `papier`,
  `artisan-beige` (palette + police + sous-titres).
- **Galerie des 41 styles** : [docs/styles.md](docs/styles.md)
  (vignettes Python rendues, HTML/WebGL en placeholder honnête).
- `ab-motion --list-styles` liste le catalogue ; un `--style` inconnu
  suggère les IDs proches.
- Ratios `9:16`, `16:9`, `1:1`, `4:5` ; export sous-titres **SRT/VTT**
  à côté du MP4 ; `--logo`, `--outro-text`, `--tts-engine auto|kokoro|piper|edge`, `--kokoro-voice`, `--voice`/`--rate`, médias réels/B-roll/articles via `media_path` (fichier local) ou `media_url` (lien https direct) — guide universel pas à pas : `docs/medias-reels-guide.md`, exemples prêts à copier : `examples/plan-medias-url.json`, `examples/plan-medias-locaux.json`.
- Exemples : `examples/demo_script.txt`, `examples/artisan_script.txt`,
  `examples/condense_ia_script.txt`.

## Documentation complémentaire

- [Guide d'utilisation](documentation/GUIDE_UTILISATION.md)
- [Étude des 12 accroches](documentation/HOOK_STUDY_12_ACCROCHES.md)
- [Notices des bibliothèques tierces](THIRD_PARTY_NOTICES.md)
- [Changelog](CHANGELOG.md)

## Projets AB Solutions

- [ab-motion-studio](https://github.com/berrabahabdelmalek-bit/ab-motion-studio) — ce dépôt
- [ab-prospect-radar](https://github.com/berrabahabdelmalek-bit/ab-prospect-radar) — prospection locale artisans/TPE
- [ab-solutions-templates](https://github.com/berrabahabdelmalek-bit/ab-solutions-templates) — templates de sites artisans
- [absolutionsweb.fr](https://absolutionsweb.fr) — site AB Solutions

## Licence

Distribué sous licence [MIT](LICENSE). Voir [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) pour les dépendances tierces (dont GSAP vendorisé localement).
