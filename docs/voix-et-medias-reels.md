# Voix naturelle et médias réels

## Voix : Rémy par défaut, dynamique et enthousiaste

La voix par défaut est **Rémy** (`fr-FR-RemyMultilingualNeural`, Edge-TTS,
service Microsoft gratuit sans clé API, via Internet), choix de l'utilisateur.
`--tts-engine auto` essaie : **Edge-TTS Rémy → Kokoro local → Piper local →
nappe synthétique signalée** (les replis locaux servent hors ligne).

### Le bon réglage : preset `remy-dynamique` (défaut)

Rémy lit ~190 mots/min avec un timbre bright/cheerful. Le preset par défaut
ajoute **rate +6 %** (~200 mots/min, rythme pub/short sans déchiffrement) et
**pitch +4 Hz** (légère brillance ; au-delà, effet caricature). L'enthousiasme
vient surtout de la ponctuation du texte parlé : phrases courtes, « ! » sur
les accroches, virgules là où l'on respire, « ... » pour une pause.

| Preset | Rate | Pitch | Usage |
|---|---|---|---|
| `remy-dynamique` (défaut) | +6 % | +4 Hz | démo, pub, short enthousiaste |
| `remy-naturel` | +0 % | +0 Hz | narration neutre |
| `remy-pose` | −6 % | −2 Hz | documentaire, tutoriel calme |
| `remy-punchy` | +12 % | +6 Hz | hook très court uniquement |

```bash
python ab_motion_cli.py --plan examples/plan-demo-v5-remy.json --ratio 9:16 --skin clair-pro --out demo-v5.mp4
python ab_motion_cli.py --script examples/demo_script.txt --voice-preset remy-naturel --out demo.mp4
python examples/echantillons-voix-remy.py   # 4 MP3 A/B pour choisir à l'oreille
```

`--rate` / `--pitch` surchargent le preset. En repli Kokoro, la vitesse est
plafonnée à 0,98 (au-delà, Kokoro déchiffre). Kokoro-82M (Apache 2.0, voix
`ff_siwis`) reste l'option hors ligne : `pip install kokoro-onnx soundfile`,
modèle ~310 Mo téléchargé une fois dans `~/.cache/ab-motion/kokoro`, jamais
dans le dépôt. Piper : `pip install piper-tts` +
`AB_MOTION_PIPER_VOICE=/chemin/fr_FR-siwis-medium.onnx` (voix CC BY 4.0,
créditer à la publication). Timings mot à mot : natifs chez Edge, estimés
chez Kokoro/Piper.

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
