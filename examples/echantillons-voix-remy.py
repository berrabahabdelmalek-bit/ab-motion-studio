#!/usr/bin/env python3
"""Échantillons A/B voix Rémy — à lancer sur une machine avec réseau Edge.

    pip install edge-tts
    python examples/echantillons-voix-remy.py

Génère un MP3 par preset (même texte parlé) dans renders/voix-remy/
pour choisir à l'oreille : dynamique (défaut), naturel, posé, punchy.
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from spoken_text import to_spoken  # noqa: E402
from tts_engines import DEFAULT_EDGE_VOICE, VOICE_PRESETS  # noqa: E402

TEXTE = ("Quarante et un styles ! Cinq skins ! Une seule commande ! "
         "AB Motion Studio crée vos vidéos localement, sans abonnement, "
         "avec vos images, vos B-rolls et vos articles. "
         "Professionnel, rapide, et cent pour cent à vous !")


async def main() -> None:
    import edge_tts
    out = Path("renders/voix-remy"); out.mkdir(parents=True, exist_ok=True)
    spoken = to_spoken(TEXTE)
    print("Texte parlé :", spoken)
    for name, preset in VOICE_PRESETS.items():
        dest = out / f"remy-{name}.mp3"
        await edge_tts.Communicate(spoken, voice=DEFAULT_EDGE_VOICE,
                                   rate=preset["rate"],
                                   pitch=preset["pitch"]).save(str(dest))
        print(dest, preset)


if __name__ == "__main__":
    asyncio.run(main())
