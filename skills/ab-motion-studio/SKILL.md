---
name: ab-motion-studio
description: >-
  Chef d'orchestre cinématographique et moteur de production Video Motion
  100 % gratuit et déterministe pour YouTube (16:9), Shorts/TikTok/Reels (9:16)
  et rendu local. Couvre 41 styles d'animation via Python (NumPy/Pillow/OpenCV/librosa),
  HTML5/CSS/SVG+GSAP+Lottie+Tweakpane, WebGL Three.js+GLSL+three.quarks, Openverse Audio
  et FFmpeg NVENC.
---

# AB Motion Studio — Architecture de Production Cinématographique

Ce skill pilote la bibliothèque locale située dans :
`.`

Il complète `studio-video-ultime` en remplaçant les diapositives statiques par **41 styles de Video Motion** modulaires, paramétrables, synchronisés à l'audio et vérifiés automatiquement.

## Architecture des moteurs (100 % gratuite, déterministe, zéro abonnement)

1. **Moteur Python Procédural & Audio (`python/engines/python_motion.py`, `python/audio_openverse.py`, `python/audio_beat_sync.py`)**
   - Pillow + NumPy + OpenCV + `librosa` (détection BPM, beats, onsets et enveloppe RMS frame-par-frame) + **Openverse API** (SFX/musiques CC0/PDM/CC-BY sans clé API) + FFmpeg `h264_nvenc` si GPU NVIDIA utilisable, sinon `libx264`.
   - Styles : `infographies_animees`, `split_screen`, `speed_ramp`, `parallax_25d`, `dynamic_captions`, `film_look`, `audio_reactive`, 12 hooks et 4 styles artisans (`artisan_avant_apres`, `artisan_avis_client`, `artisan_prix_promo`, `artisan_carte_locale`). Skins globaux `--skin` : `condense-ia`, `clair-pro`, `neon`, `papier`, `artisan-beige`.
2. **Moteur 2D Vectoriel & Typographie (`javascript/engines/motion_2d_lab.html`)**
   - HTML5 / SVG / Canvas 2D + `GSAP` local + `Lottie` (`lottie.min.js`, piloté de façon déterministe via `params.lottie_json` / `params.lottie_data`) + `Tweakpane` (`?preview=1` pour calibration temps réel) + courbes Disney (`window.AB_EASINGS`) + runtime `clip` (`assets/vendor/clip/`), capturé image par image via Playwright Chromium (`render_html_frames.py`, jamais `record_video_dir`).
   - Styles : `kinetic_typography`, `futuristic_hud`, `minimal_motion`, `glitch_effect`, `whiteboard`, `paper_cut`, `flat_design`, `animated_maps`, `scientific_motion`.
3. **Moteur 3D & Shaders WebGL (`javascript/engines/motion_3d_lab.html`)**
   - `Three.js 0.186.1` local + `three.quarks.esm.js` + `Tweakpane` (`?preview=1`) + Shaders GLSL personnalisés, capturé image par image en rendu déterministe `window.__renderAtTime(t)`.
   - Styles : `particle_systems`, `3d_cinematic`, `isometric_world`, `exploded_view` (éclatement multi-couches avec axes guides inspiré de `anatomy-reveal-skill`), `space_motion`, `digital_globe`, `fluid_simulation`, `low_poly`, `infinite_zoom`.

## Packs de compétences externes installés (`skills/external_packs/`)
- `motion-design-skill` (LottieFiles) : principes d'animation Disney & courbes d'accélération.
- `anatomy-reveal-skill` : révélations 3D éclatées de produits et structures mécaniques.

## Commandes de production

1. **Analyser un script et générer un storyboard anti-répétition :**
   `python python\script_director.py --script "mon_script.txt" --out "renders/plan.json"`
2. **Produire une vidéo complète multi-scènes (Voix + Motion + SFX + Assemblage + QC) :**
   `python python\ab_studio.py --script "mon_script.txt" --ratio 9:16 --out "renders/sortie.mp4"`
3. **Rechercher/télécharger un SFX libre de droits via Openverse (zéro clé API) :**
   `python python\audio_openverse.py "whoosh transition" --download`
4. **Analyser le rythme/beats/RMS d'une piste audio via `librosa` :**
   `python python\audio_beat_sync.py "sound_effects/ambient_bed_6s.wav" --fps 30`

## Règles de contrôle qualité obligatoires

- Toujours vérifier chaque rendu via `qc_verify.py` (`ffprobe` + détection frames noires/figées + piste audio).
- Toujours respecter les **safe-zones 9:16** (`top >= 210px`, `bottom >= 330px`, `right >= 115px`).
- Toujours inspecter visuellement les images extraites dans `previews/` avant livraison.
