# Vos médias réels dans AB Motion Studio — guide universel

Pour tout utilisateur, depuis GitHub ou YouTube : montez vos propres
photos, vidéos B-roll, captures d'articles et images, avec effets,
titres, crédits, voix locale et sous-titres. Aucun abonnement, rendu local.

## 1. Le principe en 30 secondes

Un plan JSON décrit les scènes. Une scène média porte **au choix** :

- `media_path` : fichier sur votre disque (relatif au plan ou `--media-dir`)
- `media_url` : lien **https direct** vers le fichier image/vidéo
  (téléchargé une fois dans `~/.cache/ab-motion/media`, 200 Mo max,
  adresses privées refusées). Pas une page web : le lien du fichier.

```json
{"scene_index": 2, "duration_s": 5.5,
 "narration": "Sur le terrain, ça donne ça.",
 "style_id": "media_broll",
 "media_url": "https://images.pexels.com/photos/4491880/pexels-photo-4491880.jpeg?auto=compress&cs=tinysrgb&w=1600",
 "transition_in": "whoosh",
 "params": {"title": "Atelier réel", "credit": "Photo : Ivan S / Pexels",
            "effect": "pan_right"}}
```

Rendu :

```bash
pip install -r requirements.txt
pip install -r requirements-tts.txt   # voix Kokoro locale (optionnel mais recommandé)
python ab_motion_cli.py --plan examples/plan-medias-url.json \
  --ratio 9:16 --skin clair-pro --out ma-video.mp4
```

## 2. Les trois styles médias

| style_id | Usage | Effet par défaut |
|---|---|---|
| `media_broll` | photo ou vidéo B-roll plein écran | zoom lent / vidéo bouclée muette |
| `media_pan_zoom` | image à explorer | zoom lent |
| `article_zoom` | capture d'article, page, avis, tarif | zoom marqué vers le centre |

`params` utiles : `title` (bandeau bas), `credit` ou `source` (affiché en
bas à droite, mettez-y l'auteur et la source), `effect` :
`zoom_in` | `zoom_out` | `pan_left` | `pan_right` | `none`,
`start_s` (départ dans une vidéo B-roll, en secondes).

Formats : images `.jpg .png .webp .bmp`, vidéos `.mp4 .mov .mkv .webm .m4v`.
Vertical 9:16, carré 1:1, 4:5 ou 16:9 via `--ratio` ; le média est
recadré proprement au format choisi. Préférez des médias verticaux pour
les Shorts/Reels/TikTok.

## 3. Où trouver des médias libres (vérifié le 13/12/2026)

| Source | Licence | Commercial | Attribution |
|---|---|---|---|
| Pexels (photos + vidéos) | Licence Pexels | Oui | Non obligatoire, appréciée |
| Pixabay (photos + vidéos) | Pixabay Content License | Oui | Non obligatoire, appréciée |
| Wikimedia Commons / Openverse | Par fichier : CC0, CC BY, CC BY-SA… | Selon licence | CC BY/BY-SA : **obligatoire** |
| Vos propres fichiers | À vous | Oui | — |

Règles qui restent vraies partout : ne revendez pas le fichier tel quel,
ne laissez pas croire qu'une personne ou une marque visible soutient votre
produit, vérifiez la licence sur la page du média avant de publier, et
créditez quand même (`params.credit`) : c'est propre et ça protège.
Licences : https://www.pexels.com/fr-fr/license/ ·
https://pixabay.com/fr/service/license-summary/ ·
https://commons.wikimedia.org

Pour un article : capturez votre propre page, votre blog, un avis client
avec accord, ou citez la source dans `credit`. Ne republiez pas le texte
intégral d'un tiers.

## 4. Exemples prêts à copier

- `examples/plan-medias-url.json` — liens directs, zéro téléchargement manuel
- `examples/plan-medias-locaux.json` — vos fichiers dans `media/`
- `examples/CREDITS-medias.md` — modèle de crédits à joindre à la publication

Mélangez librement scènes médias et styles animés (41 styles,
`--list-styles`), un skin unique pour l'identité (`--skin clair-pro`,
`condense-ia`, `neon`, `papier`, `artisan-beige`), voix Kokoro locale
naturelle, sous-titres incrustés + SRT/VTT exportés.

## 5. Publier proprement

1. Vérifiez chaque licence, gardez les liens sources dans vos crédits.
2. Crédit affiché dans la vidéo (`params.credit`) + fichier crédits.
3. Version légère pour mobile si le fichier dépasse ~25 Mo :
   `ffmpeg -i ma-video.mp4 -vf scale=720:1280 -crf 26 -c:a aac ma-video-leger.mp4`

---

**English summary** — Add your own photos, B-roll videos, article
screenshots and images to any scene with `media_path` (local file) or
`media_url` (direct https link, cached locally). Styles: `media_broll`,
`media_pan_zoom`, `article_zoom`; effects: zoom/pan; credits rendered on
screen. Free sources: Pexels and Pixabay (commercial use, attribution
appreciated), Wikimedia/Openverse (check each licence, CC BY requires
credit). Examples in `examples/plan-medias-*.json`.
