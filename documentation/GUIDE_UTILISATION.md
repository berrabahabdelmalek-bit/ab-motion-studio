# Guide d'utilisation — AB Motion Studio

**AB Motion Studio** est un moteur local, modulaire et déterministe pour
produire des séquences de motion design pour **YouTube (16:9)**,
**Shorts / TikTok / Reels (9:16)**, **carré (1:1)** et **portrait (4:5)**,
sans abonnement SaaS. Tout tourne sur votre machine : Python, HTML5/SVG,
WebGL et FFmpeg.

## 1. Prérequis et installation

- Python **3.10+**
- **FFmpeg** et **FFprobe** dans le `PATH`
- Un GPU NVIDIA est optionnel : `h264_nvenc` n'est utilisé que si un
  encodage de test réussit, sinon repli automatique sur `libx264`.

```bash
git clone https://github.com/berrabahabdelmalek-bit/ab-motion-studio.git
cd ab-motion-studio
pip install -e .
playwright install chromium   # pour les moteurs HTML/WebGL
```

Option Docker (zéro configuration locale) :

```bash
docker build -t ab-motion-studio .
docker run --rm -v "$(pwd)/renders:/app/renders" ab-motion-studio \
  --style 3d_cinematic --ratio 16:9 --duration 3 --out /app/renders/plan_3d.mp4
```

Note réseau : le rendu est local (GSAP et les polices sont vendorisés dans
`assets/`). Seule la voix Edge-TTS exige un accès réseau ; en cas d'échec,
un fallback synthétique est utilisé et **signalé** dans le JSON de résultat
(champ `warnings`), jamais silencieux.

## 2. Architecture

- `templates/styles_catalog.json` : catalogue officiel des **41 styles**
  (paramètres, mots-clés, émotions, priorités).
- `python/`
  - `ab_studio.py` : orchestrateur CLI unifié (style unitaire ou vidéo
    complète avec voix Edge-TTS, sous-titres, beat-sync, QC).
  - `script_director.py` : segmentation du script + sélection de styles
    anti-répétition, storyboard JSON.
  - `engines/python_motion.py` + `engines/hook_presets.py` : styles Python
    procéduraux et hooks (Pillow + NumPy + OpenCV).
  - `render_html_frames.py` : pont Playwright Chromium → FFmpeg, image par
    image, déterministe.
  - `qc_verify.py` : contrôle qualité (FFprobe, durée, niveau audio,
    frames noires/figées, previews à côté du fichier de sortie).
  - `motion_common.py` : police embarquée multi-OS, validation d'entrée,
    catalogue en cache, configuration des sous-titres.
- `javascript/engines/` : moteurs HTML5/SVG/GSAP (`motion_2d_lab.html`),
  WebGL Three.js (`motion_3d_lab.html`) et social (`social_interactive_lab.html`).
- `assets/` : polices (Inter woff2 pour le HTML, DejaVu TTF pour Python et
  les sous-titres) et bibliothèques vendorisées (GSAP, Three.js, Lottie…).
- `examples/` : scripts de démonstration.

## 3. Commandes rapides

Lister les styles du catalogue :

```bash
ab-motion --list-styles
```

Produire une vidéo complète depuis un script (voix + motion + SFX + QC) :

```bash
ab-motion --script examples/demo_script.txt --ratio 9:16 --out renders/ma_video.mp4
```

Rendre un style unitaire parmi les 41 modèles :

```bash
ab-motion --style 3d_cinematic --ratio 16:9 --duration 5 \
  --title "ARCHITECTURE MULTI-AGENTS" \
  --subtitle "Simulation 3D WebGL temps réel" \
  --out renders/mon_plan_3d.mp4
```

Générer uniquement le storyboard JSON depuis un script :

```bash
python python/script_director.py --script examples/demo_script.txt --out renders/plan.json
```

## 4. Paramètres utiles

| Option | Valeurs | Rôle |
|---|---|---|
| `--ratio` | `9:16`, `16:9`, `1:1`, `4:5` | Format de sortie (validé, erreur explicite sinon) |
| `--fps` | 1 à 60 | Images par seconde |
| `--duration` | 0,2 à 180 s | Durée d'un style unitaire |
| `--no-tts` | — | Pas de voix Edge-TTS (nappe synthétique) |
| `--no-subs` | — | Ne pas brûler les sous-titres ASS |
| `--no-beat-sync` | — | Désactiver l'alignement sur les beats |
| `--music` | chemin WAV/MP3 | Piste musicale pour mixage et beat-sync |
| `--skin` | `condense-ia`, `clair-pro`, `neon`, `papier`, `artisan-beige` | Palette + police + sous-titres |
| `--list-styles` | — | Liste les 41 styles et quitte |
| `--logo` | chemin PNG | Logo incrusté en haut à droite |
| `--outro-text` | texte | Scène de fin (mode script) |
| `--voice` / `--rate` | voix Edge-TTS / ex. `+8%` | Voix et vitesse de narration |
| `--out` | chemin `.mp4` | Fichier de sortie (dossier créé si besoin) |

Un script vide, un ratio inconnu ou des bornes dépassées produisent une
erreur claire avant tout rendu.

## 5. Sorties et contrôle qualité

À côté du MP4, vous trouverez : le plan JSON (`<nom>.plan.json` en mode
script), un dossier `previews/` (images de contrôle) et, dans la sortie
console, le rapport QC en JSON : résolution, fps, durée, niveau audio,
`warnings` éventuels (fallback TTS, beat-sync indisponible, clipping…),
ainsi que les sous-titres `<nom>.srt` et `<nom>.vtt` réutilisables.
Galerie des styles : `docs/styles.md`.

## 6. Tests

```bash
python -m unittest discover -s tests -p "test_unit_ci.py" -v   # rapide, hors réseau
python tests/test_studio.py                                    # E2E complet (41 styles + démo TTS)
```
