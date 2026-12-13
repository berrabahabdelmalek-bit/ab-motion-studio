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
from motion_common import (  # noqa: E402
    FONTS_DIR,
    ass_filter_arg,
    load_font,
    resolve_dimensions,
    resolve_font_path,
    validate_duration,
    validate_fps,
)
from script_director import FORBIDDEN_VISUAL_TYPES, build_production_plan, choose_style  # noqa: E402


class TestABMotionUnit(unittest.TestCase):
    def test_catalog_has_41_unique_styles(self) -> None:
        cat = json.loads((ROOT / "templates" / "styles_catalog.json").read_text(encoding="utf-8"))
        styles = cat["styles"]
        self.assertEqual(len(styles), 41)
        self.assertEqual(len({s["id"] for s in styles}), 41)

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

    def test_gsap_vendored_locally(self) -> None:
        gsap = ROOT / "assets" / "vendor" / "gsap.min.js"
        self.assertTrue(gsap.exists() and gsap.stat().st_size > 10000)
        for rel in ("javascript/engines/motion_2d_lab.html",
                    "javascript/engines/social_interactive_lab.html"):
            html = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("assets/vendor/gsap.min.js", html)
            # le CDN ne doit subsister qu'en fallback conditionnel
            self.assertIn("window.gsap||", html)

    def test_input_validation(self) -> None:
        self.assertEqual(resolve_dimensions("1:1"), (1080, 1080))
        self.assertEqual(resolve_dimensions("4:5"), (1080, 1350))
        with self.assertRaises(ValueError):
            resolve_dimensions("3:2")
        with self.assertRaises(ValueError):
            validate_fps(0)
        with self.assertRaises(ValueError):
            validate_fps(240)
        with self.assertRaises(ValueError):
            validate_duration(0)
        with self.assertRaises(ValueError):
            build_production_plan("   ")

    def test_unknown_style_suggests_close_ids(self) -> None:
        sys.path.insert(0, str(ROOT / "python"))
        from ab_studio import get_style_meta

        with self.assertRaises(ValueError) as ctx:
            get_style_meta("infographie_animee")
        self.assertIn("infographies_animees", str(ctx.exception))

    def test_nvenc_probe_is_cached_and_boolean(self) -> None:
        from render_html_frames import has_nvenc

        self.assertIsInstance(has_nvenc(), bool)
        self.assertEqual(has_nvenc.cache_info().hits >= 0, True)

    def test_skins_exist_and_validate(self) -> None:
        from motion_common import SKINS, get_skin

        self.assertEqual(set(SKINS), {"condense-ia", "clair-pro", "neon", "papier", "artisan-beige"})
        for name in SKINS:
            skin = get_skin(name)
            self.assertIn(skin["font_family"], ("sans", "mono", "serif"))
        with self.assertRaises(ValueError):
            get_skin("skin-inexistant")

    def test_artisan_styles_in_catalog_and_engine(self) -> None:
        sys.path.insert(0, str(ROOT / "python" / "engines"))
        from artisan_presets import ARTISAN_STYLE_IDS

        cat = json.loads((ROOT / "templates" / "styles_catalog.json").read_text(encoding="utf-8"))
        by_id = {s["id"]: s for s in cat["styles"]}
        for sid in ARTISAN_STYLE_IDS:
            self.assertIn(sid, by_id)
            self.assertEqual(by_id[sid]["engine"], "python")

    def test_srt_vtt_export(self) -> None:
        from ab_studio import export_subtitle_files, subtitle_cues

        groups = [[{"text": w, "start": i * 0.4, "end": i * 0.4 + 0.35}
                   for i, w in enumerate("bonjour le monde entier ici".split())]]
        cues = subtitle_cues(groups)
        with tempfile.TemporaryDirectory() as tmp:
            files = export_subtitle_files(cues, Path(tmp) / "video.mp4")
            srt = Path(files["subtitles_srt"]).read_text(encoding="utf-8")
            vtt = Path(files["subtitles_vtt"]).read_text(encoding="utf-8")
        self.assertIn("00:00:00,000 -->", srt)
        self.assertIn("bonjour", srt)
        self.assertTrue(vtt.startswith("WEBVTT"))
        self.assertIn("00:00:00.000 -->", vtt)

    def test_list_styles_covers_catalog(self) -> None:
        from ab_studio import list_styles

        listing = list_styles()
        self.assertEqual(len(listing.splitlines()), 41)
        self.assertIn("artisan_prix_promo", listing)

    def test_gallery_docs_exist(self) -> None:
        self.assertTrue((ROOT / "docs" / "styles.md").exists())
        self.assertEqual(len(list((ROOT / "docs" / "gallery").glob("*.png"))), 41)

    def test_python_motion_render_smoke(self) -> None:
        self.assertTrue(callable(render_python_style))


if __name__ == "__main__":
    unittest.main()
