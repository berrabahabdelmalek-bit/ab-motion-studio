# Guide d'utilisation — AB Motion Studio

**AB Motion Studio** est votre moteur local, modulaire, déterministe et 100 % gratuit (0 € d'abonnement) pour produire des séquences Video Motion haute qualité pour **YouTube (16:9)**, **Shorts / TikTok / Reels (9:16)** et **rendus locaux**.

---

## 1. Architecture du dossier

- `skills/` : Skill maître `ab-motion-studio` + **12 packs MIT `iart-ai/*`** (33 `SKILL.md` spécialisés).
- `templates/styles_catalog.json` : Catalogue officiel des **37 styles** (paramètres, mots-clés, émotions, priorités).
- `python/` :
  - `engines/python_motion.py` : 7 styles Python procéduraux ultra-rapides (`Pillow` + `NumPy` + `OpenCV`).
  - `render_html_frames.py` : Pont déterministe Playwright Chromium → FFmpeg (`h264_nvenc` sur GTX 1650).
  - `audio_sfx.py` : Synthèse locale de nappes musicales et SFX (`whoosh`, `pop`).
  - `script_director.py` : Analyse automatique de script + sélection anti-répétition des styles.
  - `ab_studio.py` : Orchestrateur CLI unifié (style unitaire ou vidéo complète avec Edge-TTS Rémy).
  - `qc_verify.py` : Contrôle qualité FFprobe + détection de frames noires/figées + previews JPG.
- `javascript/engines/` :
  - `motion_2d_lab.html` : 9 styles vectoriels & typographiques (HTML5 / SVG / GSAP).
  - `motion_3d_lab.html` : 9 styles 3D & Shaders GLSL (Three.js `0.186.1` local).
- `renders/` & `previews/` : Exports MP4 et images de contrôle.

---

## 2. Commandes rapides

### Produire une vidéo complète depuis un script (Voix + Motion + SFX + Assemblage + QC)
```powershell
python python\ab_studio.py `
  --script "Votre script de narration ici..." `
  --ratio 9:16 `
  --out "renders\ma_video.mp4"
```

### Rendre un style unitaire parmi les 37 modèles
```powershell
python python\ab_studio.py `
  --style 3d_cinematic `
  --ratio 16:9 `
  --duration 5 `
  --title "ARCHITECTURE MULTI-AGENTS" `
  --subtitle "Simulation 3D WebGL temps réel" `
  --out "renders\mon_plan_3d.mp4"
```

### Générer uniquement le storyboard JSON depuis un script
```powershell
python python\script_director.py `
  --script "mon_script.txt" `
  --out "renders\plan.json"
```

---

## 3. Recommandation stockage (`E:` / `G:`)

Le disque `C:` disposant de peu d'espace libre (~11 Go), pensez à diriger vos productions lourdes de longue durée vers `E:\` ou `G:\` via l'option `--out "renders/ma_video.mp4"`.
