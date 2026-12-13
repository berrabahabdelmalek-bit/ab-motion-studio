# HOOK STUDY — Les 12 accroches d'ouverture (0–2 s)

Source : Infographie animée **« HOOK STUDY »** de `@midori_tatsuta` (traduite du japonais).  
Principe directeur : **« Les 2 premières secondes décident si le pouce s'arrête. Retenir ces schémas fait monter le taux de visionnage complet. »**

---

## Les 12 schémas par famille & implémentation AB Motion Studio

### 1. Par l'information (`INFO`)
| # | Nom | Règle & timing | Preset `AB_MOTION_STUDIO` |
|---|---|---|---|
| 1 | **Conclusion d'abord** | Montrer la réponse dès la **1re seconde** (`0.0–1.0 s`). | `hook_conclusion` |
| 2 | **Chiffre choc** | Un gros chiffre sur **la moitié de l'écran** (ex. `97 %`). | `hook_chiffre_choc` |
| 3 | **Question en zoom** | Zoom sur une question (« Pourquoi ça ne décolle pas ? ») en **~0,5 s**. | `hook_question_zoom` |

### 2. Par le contraste (`CONTRAST`)
| # | Nom | Règle & timing | Preset `AB_MOTION_STUDIO` |
|---|---|---|---|
| 4 | **Avant / après** | Teaser le **résultat d'abord**. Plus l'écart est grand, plus c'est fort. | `hook_avant_apres` |
| 5 | **Mauvais exemple → bon** | Croix rouge (`✕`) puis coche verte (`✓`) : lecture instantanée. | `hook_mauvais_bon` |
| 6 | **Écran coupé en deux** | Split **haut / bas** (A au-dessus de B), plus lisible sur mobile que gauche/droite. | `hook_split_vertical` |

### 3. Par le mouvement (`MOTION`)
| # | Nom | Règle & timing | Preset `AB_MOTION_STUDIO` |
|---|---|---|---|
| 7 | **Compte à rebours rapide** | `3 - 2 - 1`, environ **0,3 s par chiffre** (`0.9 s` total). | `hook_countdown` |
| 8 | **Interruption d'écran** | Un 2e écran entre par le côté (« Attends une seconde ! ») en **< 0,5 s**. | `hook_interruption` |
| 9 | **Zoom éclair** | Zoom ponctuel puis retour, entre **×1,3 et ×1,6**. | `hook_zoom_eclair` |

### 4. Par les astuces (`TRICK`)
| # | Nom | Règle & timing | Preset `AB_MOTION_STUDIO` |
|---|---|---|---|
| 10 | **Flou → net** | L'image floue fait le point en **~1 s** (rack focus). | `hook_flou_net` |
| 11 | **Silence → boum** | Couper le son **0,3 s seulement**, puis envoyer tout d'un coup. | `hook_silence_boum` |
| 12 | **Timeline en accéléré** | Déroulé en **×4 à ×8**, uniquement l'essentiel. | `hook_timeline_accel` |

---

## Utilisation rapide en CLI

```powershell
python python\ab_studio.py --style hook_chiffre_choc --ratio 9:16 --fps 60 --duration 2.0 --title "97 %" --subtitle "Des vidéos échouent dans les 2 premières secondes" --out renders/test_hook.mp4
```

> **Compatibilité `auto_prompter.py` :** Le schéma #11 (`Silence → boum`, `0,3 s`) respecte largement le seuil `max_intro_silence_sec` (`1.2 s`). Ne jamais dépasser `0,3 s` de silence d'ouverture.
