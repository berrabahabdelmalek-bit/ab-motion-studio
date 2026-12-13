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
from motion_common import FONTS_DIR, ass_filter_arg, load_font, resolve_font_path  # noqa: E402
from script_director import FORBIDDEN_VISUAL_TYPES, build_production_plan, choose_style  # noqa: E402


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

    def test_embedded_ttf_font_never_falls_back_to_bitmap(self) -> None:
        from PIL import ImageFont

        for bold, mono in [(False, False), (True, False), (False, True)]:
            path = resolve_font_path(bold=bold, mono=mono)
            self.assertEqual(path.parent, FONTS_DIR)  # assets d'abord, multi-OS
            font = load_font(42, bold=bold, mono=mono)
            self.assertIsInstance(font, ImageFont.FreeTypeFont)
            self.assertGreater(font.getlength("AB Motion"), 50)

    def test_ass_filter_uses_embedded_fontsdir(self) -> None:
        arg = ass_filter_arg(Path("subtitles.ass"))
        self.assertIn("fontsdir=", arg)
        self.assertIn("assets/fonts", arg.replace("\\", "/"))

    def test_forbidden_types_do_not_overlap_catalog(self) -> None:
        cat = json.loads((ROOT / "templates" / "styles_catalog.json").read_text(encoding="utf-8"))
        ids = {s["id"] for s in cat["styles"]}
        self.assertEqual(FORBIDDEN_VISUAL_TYPES & ids, set())

    def test_bonus_styles_are_selectable(self) -> None:
        # M3 : infographies_animees / split_screen ne doivent plus être morts.
        cat = json.loads((ROOT / "templates" / "styles_catalog.json").read_text(encoding="utf-8"))["styles"]
        beat = {"text": "croissance de 45% avant après", "emotion": "preuve", "info_type": "statistique"}
        chosen = choose_style(beat, [s for s in cat if s["id"] in ("infographies_animees", "split_screen")], [], [])
        self.assertIn(chosen["id"], ("infographies_animees", "split_screen"))

    def test_version_coherent_pyproject_and_catalog(self) -> None:
        import re

        pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        version = re.search(r'^version = "([^"]+)"', pyproject, re.M).group(1)
        cat = json.loads((ROOT / "templates" / "styles_catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(version, "0.2.0")
        self.assertEqual(cat["version"], version)

    def test_python_motion_render_smoke(self) -> None:
        self.assertTrue(callable(render_python_style))


if __name__ == "__main__":
    unittest.main()
