"""Tests unitaires rapides (hors Chromium / réseau) pour AB Motion Studio."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "python" / "engines"))

from audio_sfx import make_ambient_bed, make_pop, make_whoosh, write_wav_stereo  # noqa: E402
from python_motion import render_python_style  # noqa: E402
from script_director import build_production_plan  # noqa: E402


class TestABMotionUnit(unittest.TestCase):
    def test_catalog_has_37_unique_styles(self) -> None:
        cat = json.loads((ROOT / "templates" / "styles_catalog.json").read_text(encoding="utf-8"))
        styles = cat["styles"]
        self.assertEqual(len(styles), 37)
        self.assertEqual(len({s["id"] for s in styles}), 37)

    def test_script_director_no_consecutive_duplicates(self) -> None:
        script = (
            "Première phrase sur l'intelligence artificielle et le code.\n"
            "Deuxième phrase sur la croissance de 45% des performances.\n"
            "Troisième phrase sur l'architecture système et les agents.\n"
            "Quatrième phrase sur la conclusion et l'adoption rapide.\n"
        )
        plan = build_production_plan(script)
        ids = [sc["style_id"] for sc in plan["scenes"]]
        self.assertGreaterEqual(len(ids), 4)
        for a, b in zip(ids, ids[1:]):
            self.assertNotEqual(a, b)

    def test_audio_sfx_generates_valid_wav(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "bed.wav"
            bed = make_ambient_bed(duration=0.5, pulse_times=[0.0, 0.25])
            write_wav_stereo(wav, bed)
            self.assertTrue(wav.exists())
            self.assertGreater(wav.stat().st_size, 1000)
            self.assertGreater(len(make_whoosh()), 100)
            self.assertGreater(len(make_pop()), 100)

    def test_python_motion_render_smoke(self) -> None:
        self.assertTrue(callable(render_python_style))


if __name__ == "__main__":
    unittest.main()
