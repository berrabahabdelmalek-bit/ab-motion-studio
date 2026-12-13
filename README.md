# AB Motion Studio

> **Langue :** Français | [English](README.en.md)

Moteur de **motion design programmatique local, modulaire et déterministe** pour générer des vidéos **YouTube (16:9)**, **Shorts / TikTok / Reels (9:16)** et des plans unitaires à 30/60 FPS — sans abonnement SaaS.

![Aperçu des styles Python procéduraux](docs/preview_styles.gif)

---

## Architecture

- **`templates/styles_catalog.json`** : Catalogue officiel de **37 styles** (moteurs `python`, `html_2d`, `webgl_3d`, paramètres par défaut, affinités thématiques).
- **`python/engines/python_motion.py`** & **`hook_presets.py`** : Styles procéduraux rapides (Pillow + NumPy + OpenCV).
- **`javascript/engines/motion_2d_lab.html`**, **`motion_3d_lab.html`**, **`social_interactive_lab.html`** : Moteurs HTML5 / SVG / GSAP / Three.js / GLSL.
- **`python/render_html_frames.py`** : Pont déterministe Playwright Chromium → pipe FFmpeg (`h264_nvenc` si GPU NVIDIA disponible, sinon `libx264`).
- **`python/script_director.py`** : Analyse un script texte, segmente les idées et sélectionne les styles avec règle anti-répétition.
- **`python/audio_sfx.py`** & **`audio_beat_sync.py`** : Synthèse locale de nappes/SFX (whoosh, pop) et détection de rythme (`librosa`).
- **`python/ab_studio.py`** : Chef d'orchestre CLI unifié (style unitaire ou vidéo complète avec Edge-TTS).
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

### 2. Rendre un style unitaire (parmi les 37 du catalogue)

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

Suite complète de validation E2E (rend les 37 styles + démo Edge-TTS) :

```bash
python tests/test_studio.py
```

---

## Documentation complémentaire

- [Guide d'utilisation](documentation/GUIDE_UTILISATION.md)
- [Étude des 12 accroches](documentation/HOOK_STUDY_12_ACCROCHES.md)
- [Notices des bibliothèques tierces](THIRD_PARTY_NOTICES.md)

## Licence

Distribué sous licence [MIT](LICENSE). Voir [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) pour les dépendances tierces (dont GSAP vendorisé localement).
