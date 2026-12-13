"""Tests médias réels, garde-fou artisan et utilitaires TTS (hors réseau)."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

from media_broll import media_kind, render_media_scene  # noqa: E402
from script_director import build_production_plan  # noqa: E402
from tts_engines import estimate_word_events, rate_to_speed  # noqa: E402


class TestDirectorArtisanGate(unittest.TestCase):
    def test_no_artisan_on_neural_network_sentence(self) -> None:
        plan = build_production_plan(
            "Les réseaux neuronaux transforment la vidéo. "
            "Les agents IA raisonnent plus vite chaque année. "
            "Conclusion : le local gagne.")
        ids = [sc["style_id"] for sc in plan["scenes"]]
        self.assertFalse(any(i.startswith("artisan_") for i in ids), ids)

    def test_artisan_possible_with_tariff_context(self) -> None:
        plan = build_production_plan(
            "Artisan plombier : devis gratuit, tarif clair, promo du mois. "
            "Avis client cinq étoiles après le chantier.")
        ids = [sc["style_id"] for sc in plan["scenes"]]
        self.assertTrue(any(i.startswith("artisan_") for i in ids), ids)


class TestTTSUtils(unittest.TestCase):
    def test_rate_to_speed(self) -> None:
        self.assertAlmostEqual(rate_to_speed("+8%"), 1.08)
        self.assertAlmostEqual(rate_to_speed("-10%"), 0.90)
        self.assertEqual(rate_to_speed("nimporte"), 1.0)

    def test_word_events_cover_duration(self) -> None:
        ev = estimate_word_events("Bonjour le monde entier", 2.0)
        self.assertEqual(len(ev), 4)
        self.assertLessEqual(ev[-1]["end"], 2.0)
        self.assertTrue(all(ev[i]["end"] <= ev[i + 1]["start"] + 0.01
                            for i in range(len(ev) - 1)))


class TestMediaBroll(unittest.TestCase):
    def test_media_kind(self) -> None:
        self.assertEqual(media_kind(Path("a.jpg")), "image")
        self.assertEqual(media_kind(Path("a.mp4")), "video")
        with self.assertRaises(ValueError):
            media_kind(Path("a.gif"))

    def test_image_scene_renders(self) -> None:
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            img = Path(tmp) / "photo.jpg"
            Image.new("RGB", (800, 1000), (40, 90, 140)).save(img)
            out = Path(tmp) / "scene.mp4"
            render_media_scene(img, out, 320, 568, 30, 1.0,
                               params={"title": "Chantier réel",
                                       "credit": "Photo : test"})
            self.assertTrue(out.exists() and out.stat().st_size > 5000)
            probe = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "json", str(out)], capture_output=True, text=True)
            dur = float(json.loads(probe.stdout)["format"]["duration"])
            self.assertAlmostEqual(dur, 1.0, delta=0.2)

    def test_missing_media_raises(self) -> None:
        with self.assertRaises(ValueError):
            render_media_scene(Path("/tmp/introuvable-xyz.jpg"),
                               Path("/tmp/out.mp4"), 320, 568, 30, 1.0)


if __name__ == "__main__":
    unittest.main()


class TestSpokenText(unittest.TestCase):
    def test_numbers_money_version(self) -> None:
        from spoken_text import number_fr, to_spoken
        self.assertEqual(number_fr(71), "soixante-et-onze")
        self.assertEqual(number_fr(490), "quatre cent quatre-vingt-dix")
        spoken = to_spoken("41 STYLES, v0.3.0, 490 €/mois, 100% local !")
        self.assertIn("Quarante et un Styles", spoken)
        self.assertIn("version zéro point trois point zéro", spoken)
        self.assertIn("euros par mois", spoken)
        self.assertIn("cent pour cent", spoken)
        self.assertNotIn("41", spoken)

    def test_sigles_and_symbols_not_read_literally(self) -> None:
        from spoken_text import to_spoken
        spoken = to_spoken("AB Motion Studio : API TTS, IA, B-roll sur absolutionsweb.fr")
        for bad in ("API", "TTS", "absolutionsweb.fr", "_"):
            self.assertNotIn(bad, spoken)
        self.assertIn("A B Motion Studio", spoken)
        self.assertIn("bi-roll", spoken)

    def test_long_sentence_split_and_terminal_punctuation(self) -> None:
        from spoken_text import split_sentences, to_spoken
        spoken = to_spoken(" ".join(["mot"] * 30) + " mais la suite arrive "
                           "avec une respiration claire pour la voix")
        self.assertTrue(spoken.endswith("."))
        self.assertGreaterEqual(len(split_sentences(spoken)), 2)
