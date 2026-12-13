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
`--rate -4%` par défaut (vitesse 0,96 : dynamique sans déchiffrement ;
`+5%` pour une pub punchy, `-10%` pour un ton posé). Piper : `pip install piper-tts`,
puis `AB_MOTION_PIPER_VOICE=/chemin/fr_FR-siwis-medium.onnx` (voix CC BY 4.0 :
créditer « Piper fr_FR-siwis, SIWIS, CC BY 4.0 » à la publication).
Les timings mot à mot Kokoro/Piper sont estimés au prorata des mots.

## Texte parlé ≠ texte affiché (anti-robotique)

Kokoro lit la ponctuation, pas l'écran : il ignore SSML, marqueurs
d'émotion et MAJUSCULES. Lu littéralement, « 41 STYLES — v0.3.0, 490 €/mois,
API TTS » devient du déchiffrement. La couche `python/spoken_text.py`
convertit donc la narration en version à prononcer — nombres en lettres,
prix et versions développés, sigles épelés, symboles et URL traduits,
parenthèses en respirations, phrases longues coupées — pendant que
l'écran et les sous-titres gardent le texte d'origine. La synthèse se fait
phrase par phrase avec des silences exacts insérés (0,28 s), plus réguliers
que les pauses du modèle. Pour forcer une prononciation, un plan peut
porter `narration_spoken` à côté de `narration`.

Écrire pour l'oreille reste la règle : phrases courtes, virgules là où l'on
respire, « ! » pour l'énergie, « ... » pour une pause dramatique, jamais de
texte d'interface dans la narration.

### Pourquoi pas opentexttospeech.com ?

Vérifié le 2026-12-13 : catalogue web gratuit sans compte (583 voix, dont
22 en français), mais les voix sont générées par des tiers (Speechma,
Microsoft Azure AI) et les conditions interdisent de proposer l'audio de
leurs points de terminaison API « dans le cadre d'un autre produit » sans
autorisation écrite, ainsi que les scripts automatisés contournant les
limites. Usage manuel ponctuel possible à titre personnel ; **intégration
dans AB Motion Studio (outil open source publié) : non**. Kokoro local
reste la voie propre : Apache 2.0, hors ligne, aucun tiers.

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

Guide universel complet (liens URL, effets, sources libres, exemples) : `docs/medias-reels-guide.md`.
