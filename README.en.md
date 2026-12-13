# AB Motion Studio

[![CI](https://github.com/berrabahabdelmalek-bit/ab-motion-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/berrabahabdelmalek-bit/ab-motion-studio/actions/workflows/ci.yml)
[![Licence MIT](https://img.shields.io/badge/licence-MIT-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)
[![Release](https://img.shields.io/github/v/release/berrabahabdelmalek-bit/ab-motion-studio)](https://github.com/berrabahabdelmalek-bit/ab-motion-studio/releases)


> **Language:** English | [Français](README.md)

A **local, deterministic programmatic motion graphics engine** to render **YouTube (16:9)**, **Shorts / TikTok / Reels (9:16)**, and standalone motion clips at 30/60 FPS — with zero SaaS subscriptions.

![Preview of procedural Python motion styles](docs/preview_styles.gif)

---

## Architecture

- **`templates/styles_catalog.json`**: Catalog of **41 styles** across 3 engines (`python`, `html_2d`, `webgl_3d`) with default parameters and thematic affinities.
- **`python/engines/python_motion.py`** & **`hook_presets.py`**: Fast procedural styles (Pillow + NumPy + OpenCV).
- **`javascript/engines/motion_2d_lab.html`**, **`motion_3d_lab.html`**, **`social_interactive_lab.html`**: HTML5 / SVG / GSAP / Three.js / GLSL engines.
- **`python/render_html_frames.py`**: Deterministic frame-by-frame Playwright Chromium → FFmpeg `image2pipe` bridge (`h264_nvenc` if an NVIDIA GPU is available, `libx264` fallback).
- **`python/script_director.py`**: Splits a narration script into scenes and selects styles with an anti-repetition rule.
- **`python/audio_sfx.py`** & **`audio_beat_sync.py`**: Local SFX/bed synthesis (whoosh, pop) and beat detection (`librosa`).
- **`python/ab_studio.py`** (`ab-motion` CLI): Unified orchestrator (single style or full multi-scene video with Edge-TTS).
- **`python/qc_verify.py`**: Automated post-render QC via FFprobe + frozen/black-frame detection + JPG preview sheets.

---

## Requirements & Installation

- Python **3.10+**
- **FFmpeg** and **FFprobe** available in your `PATH`

```bash
git clone https://github.com/berrabahabdelmalek-bit/ab-motion-studio.git
cd ab-motion-studio
pip install -e .
playwright install chromium
```

### Docker (zero local setup)

```bash
docker build -t ab-motion-studio .
docker run --rm -v "$(pwd)/renders:/app/renders" ab-motion-studio \
  --style 3d_cinematic --ratio 16:9 --duration 3 --out /app/renders/plan_3d.mp4
```

---

## Quick Start

### 1. Render a full video from a text script

```bash
ab-motion \
  --script examples/demo_script.txt \
  --ratio 9:16 \
  --out renders/demo_9x16.mp4
```

### 2. Render a single style (from the 41 cataloged styles)

```bash
ab-motion \
  --style 3d_cinematic \
  --ratio 16:9 \
  --duration 5 \
  --title "MULTI-AGENT ARCHITECTURE" \
  --subtitle "Deterministic WebGL rendering" \
  --out renders/plan_3d.mp4
```

### 3. Generate only the storyboard JSON

```bash
python python/script_director.py \
  --script examples/demo_script.txt \
  --out renders/plan.json
```

---

## Tests

Fast unit tests (no Chromium or network required):

```bash
python -m unittest discover -s tests -p "test_unit_ci.py" -v
```

Full E2E validation suite (renders styles + Edge-TTS demo):

```bash
python tests/test_studio.py
```

---

## Skins, gallery and options

- **Global skins** `--skin`: `condense-ia`, `clair-pro`, `neon`, `papier`,
  `artisan-beige` (palette + font + subtitles).
- **41-style gallery**: [docs/styles.md](docs/styles.md)
  (Python thumbnails rendered locally, HTML/WebGL honest placeholders).
- `ab-motion --list-styles` lists the catalog; unknown `--style` values
  suggest close IDs.
- Ratios `9:16`, `16:9`, `1:1`, `4:5`; **SRT/VTT** subtitle export next
  to the MP4; `--logo`, `--outro-text`, Edge-TTS `--voice`/`--rate`.
- Examples: `examples/demo_script.txt`, `examples/artisan_script.txt`,
  `examples/condense_ia_script.txt`.

## AB Solutions projects

- [ab-motion-studio](https://github.com/berrabahabdelmalek-bit/ab-motion-studio) — this repository
- [ab-prospect-radar](https://github.com/berrabahabdelmalek-bit/ab-prospect-radar) — local prospecting for trades/SMBs
- [ab-solutions-templates](https://github.com/berrabahabdelmalek-bit/ab-solutions-templates) — website templates for trades
- [absolutionsweb.fr](https://absolutionsweb.fr) — AB Solutions website

## Contributing & Security

- [Contributing Guide](CONTRIBUTING.md)
- [Security Policy](SECURITY.md)
- [Third-Party Notices](THIRD_PARTY_NOTICES.md)

## License

Released under the [MIT License](LICENSE). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for third-party libraries (including locally vendored GSAP).
