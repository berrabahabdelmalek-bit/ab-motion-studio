# Changelog

## Non publié (améliorations locales, en attente de validation avant push)

### Rémy par défaut + correctif CI (2026-12-13)
- TTS `auto` inversé : Edge-TTS Rémy d'abord, Kokoro/Piper replis hors ligne.
- Presets `--voice-preset` : `remy-dynamique` défaut (+6 %, pitch +4 Hz,
  enthousiaste), `remy-naturel`, `remy-pose`, `remy-punchy` ; `--pitch` ajouté.
  Échantillons A/B : `examples/echantillons-voix-remy.py`, plan démo
  `examples/plan-demo-v5-remy.json`.
- Correctif CI rouge (e20b83f) : backslash dans une f-string de
  `spoken_text.py` (syntaxe invalide avant Python 3.12, ruff vise py310) ;
  variables inutilisées et f-string superflue nettoyées dans `media_broll.py`.

### Médias universels (2026-12-13)
- `media_url` : lien https direct image/vidéo, cache local, anti-SSRF, 200 Mo max ; effets `zoom_in/zoom_out/pan_left/pan_right/none`, `start_s` B-roll.
- Guide universel `docs/medias-reels-guide.md` + exemples `examples/plan-medias-url.json`, `plan-medias-locaux.json`, modèle de crédits.

### Voix plus naturelle (retour utilisateur, 2026-12-13)
- `python/spoken_text.py` : texte parlé séparé du texte affiché (nombres,
  prix, versions, sigles, symboles, URL en forme prononçable ; phrases
  longues coupées ; champ plan `narration_spoken` pour forcer).
- Synthèse Kokoro phrase par phrase + silences exacts ; vitesse par défaut
  0,96 (`--rate -4%`, était +8 % jugé déchiffré).
- opentexttospeech.com écarté après lecture des conditions : voix tierces
  Azure/Speechma, intégration produit sans autorisation écrite interdite.

### Voix naturelle + médias réels (audit démo v0.3.0, 2026-12-13)
- TTS `--tts-engine auto` : Kokoro local (Apache 2.0, `ff_siwis`) > Piper
  local > Edge-TTS Rémy > synthétique signalé. Modèle Kokoro téléchargé une
  fois dans `~/.cache/ab-motion/kokoro`, jamais commité.
- Médias réels : scènes `media_broll` / `media_pan_zoom` / `article_zoom`
  via `media_path` (image Ken Burns, vidéo B-roll bouclée muette, capture
  d'article zoomée, titre + crédit affichés). Voir `docs/voix-et-medias-reels.md`.
- `script_director` : styles `artisan_*` réservés aux scripts artisan/tarif
  (corrige le prix promo sur phrase réseaux neuronaux de la démo v0.3.0).

### Vague 1 — corrections critiques
- Police TTF libre DejaVu embarquée (`assets/fonts/`, licence incluse),
  résolution multi-OS assets → Linux/macOS/Windows, plus de repli bitmap ;
  sous-titres ASS en police embarquée via `fontsdir` FFmpeg.
- Nombre de styles aligné partout (catalogue, tests, README, guide, CLI,
  skill, lab HTML).
- `script_director` : les styles du catalogue ne sont plus interdits, les
  bonus de sélection redeviennent vivants (choix documenté dans le code).
- Version 0.2.0 cohérente (`pyproject.toml` + catalogue).

### Vague 2 — fiabilité
- GSAP 3.14.2 vendorisé localement (repli CDN conditionnel uniquement).
- Repli NVENC réel : encodage de test d'1 frame, cache, sinon `libx264` ;
  fermeture propre FFmpeg/Playwright, erreurs JavaScript remontées.
- Validation d'entrée : script vide, ratios, fps et durée bornés ;
  erreurs TTS/beat-sync journalisées et signalées dans `warnings`.
- QC : durée attendue, niveau audio/clipping, previews à côté de la
  sortie, `VideoCapture` libéré dans tous les cas.
- Guide réécrit pour un utilisateur externe.
- CI : `permissions: contents: read`, concurrency, cache pip, matrice
  Python 3.10/3.12, ruff, rendu smoke d'un style Python.

### Vague 3 — adoption
- Skins globaux `--skin` : `condense-ia`, `clair-pro`, `neon`, `papier`,
  `artisan-beige` (palette + police + sous-titres ; variables CSS côté HTML).
- 4 nouveaux styles artisans/TPE : `artisan_avant_apres`,
  `artisan_avis_client`, `artisan_prix_promo`, `artisan_carte_locale`
  (catalogue porté à 41 styles).
- Galerie `docs/styles.md` générée depuis le catalogue, vignettes dans
  `docs/gallery/` (Python rendues, HTML/WebGL en placeholder honnête).
- `--list-styles`, validation `--style` avec suggestions proches.
- Ratios `1:1` et `4:5`, export sous-titres SRT/VTT, `--logo`,
  `--outro-text`, `--voice`/`--rate` Edge-TTS avec fallback signalé.
- Badges et liens croisés README, exemples de scripts supplémentaires.

## 0.2.0
- Release GitHub v0.2.0 (catalogue de styles, moteurs Python/HTML/WebGL,
  Docker, CI).
