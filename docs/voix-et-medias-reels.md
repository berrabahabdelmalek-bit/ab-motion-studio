# Voix naturelle et médias réels

## Voix : Kokoro local d'abord

« Rémy » est la voix Edge-TTS `fr-FR-RemyMultilingualNeural` (cloud Microsoft),
jugée trop robotique. Le moteur par défaut est maintenant `--tts-engine auto` :
**Kokoro local → Piper local → Edge-TTS → nappe synthétique signalée**.

Kokoro-82M (Apache 2.0, voix française `ff_siwis`) tourne hors ligne sur CPU.
Installation optionnelle, une fois :

```bash
pip install kokoro-onnx soundfile
python ab_motion_cli.py --script examples/demo_script.txt --out demo.mp4
# le modèle (~310 Mo) se télécharge au premier usage dans
# ~/.cache/ab-motion/kokoro/ (ou $AB_MOTION_KOKORO_DIR), jamais dans le dépôt
```

Options : `--tts-engine kokoro|piper|edge|auto`, `--kokoro-voice ff_siwis`,
`--rate +8%` (converti en vitesse Kokoro). Piper : `pip install piper-tts`,
puis `AB_MOTION_PIPER_VOICE=/chemin/fr_FR-siwis-medium.onnx` (voix CC BY 4.0 :
créditer « Piper fr_FR-siwis, SIWIS, CC BY 4.0 » à la publication).
Les timings mot à mot Kokoro/Piper sont estimés au prorata des mots.

## Médias réels, B-roll, articles

Dans un plan JSON, une scène peut porter un média local (image ou vidéo) :

```json
{"scene_index": 3, "duration_s": 4.5, "narration": "Sur le terrain, ça donne ça.",
 "style_id": "media_broll", "media_path": "broll/chantier.mp4",
 "transition_in": "whoosh",
 "params": {"title": "Chantier réel, Pont-de-Chéruy", "credit": "Vidéo : Pexels / Nom"}}
```

- `media_broll` / `media_pan_zoom` : image en Ken Burns, vidéo en remplissage
  recadré bouclé et muet, titre bas lisible, crédit discret.
- `article_zoom` : capture d'article (image) avec zoom progressif plus marqué ;
  mettre la source dans `params.credit` ou `params.source`.
- `media_path` relatif = relatif au dossier du plan (ou `--media-dir`).
- Droits : ne publier que des médias libres ou autorisés, crédit affiché.
  Sources gratuites : Pexels/Pixabay (licences propres), Openverse/Wikimedia
  (vérifier la licence par média, CC BY = attribution obligatoire).
