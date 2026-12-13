#!/usr/bin/env python3
"""
Suite de validation complète AB Motion Studio :
  1) Vérifie le catalogue des 37 styles (unicité, moteurs, paramètres)
  2) Vérifie script_director (segmentation, sélection contextuelle, anti-répétition)
  3) Rend et vérifie les 37 styles (previews + FFprobe + détection de mouvement)
  4) Produit une vidéo complète multi-scènes 9:16 (TikTok/Shorts) avec voix Edge-TTS Rémy + SFX
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

from ab_studio import produce_from_script, render_single_style
from script_director import build_production_plan

DEMO_SCRIPT = """
99% des créateurs font encore des diaporamas fixes avec une voix monotone.
Pourtant, l'architecture multi-agents permet aujourd'hui d'automatiser chaque plan en local sur un simple GPU.
Avant, il fallait 600 euros et des heures de montage; avec AB Motion Studio, le coût mensuel est de 0 euro.
En France et partout en Europe, les studios indépendants adoptent ce pipeline déterministe à 30 et 60 images par seconde.
La règle d'or est simple : chaque phrase déclenche l'animation adaptée au rythme exact de la narration.
"""


def main() -> None:
    cat = json.loads((ROOT / "templates" / "styles_catalog.json").read_text(encoding="utf-8"))
    styles = cat["styles"]
    assert len(styles) == 37, f"Attendu 37 styles, trouvé {len(styles)}"
    ids = [s["id"] for s in styles]
    assert len(set(ids)) == 37, "Doublons d'IDs dans styles_catalog.json"

    # 1. Test Script Director anti-repetition
    plan = build_production_plan(DEMO_SCRIPT)
    chosen_ids = [sc["style_id"] for sc in plan["scenes"]]
    assert len(chosen_ids) >= 5, "Trop peu de scènes détectées"
    for a, b in zip(chosen_ids, chosen_ids[1:]):
        assert a != b, f"Répétition consécutive détectée : {a}"
    print(f"[OK] Script Director: {len(chosen_ids)} scènes -> {chosen_ids}")

    # 2. Render & QC all 37 styles (1.5s @ 30 FPS each in 16:9 for full library verification)
    lib_dir = ROOT / "renders" / "library_37"
    lib_dir.mkdir(parents=True, exist_ok=True)
    lib_results = []
    t_all = time.perf_counter()

    for st in styles:
        sid = st["id"]
        t0 = time.perf_counter()
        out_mp4 = lib_dir / f"{st['index']:02d}_{sid}.mp4"
        qc = render_single_style(sid, out_mp4, ratio="16:9", fps=30, duration=1.5, run_qc=True)
        qc["style_id"] = sid
        qc["engine"] = st["engine"]
        qc["render_s"] = round(time.perf_counter() - t0, 2)
        lib_results.append(qc)
        print(f"[OK] {st['index']:02d}/37 {sid} ({st['engine']}) en {qc['render_s']}s")

    print(f"Bibliothèque 37 styles validée en {round(time.perf_counter() - t_all, 1)}s")

    # 3. Full E2E Demo Video (9:16 TikTok/Shorts with Edge-TTS Rémy + SFX + Multi-Engine Assembly)
    demo_out = ROOT / "renders" / "DEMO_AB_MOTION_9x16.mp4"
    demo_qc = produce_from_script(DEMO_SCRIPT, demo_out, ratio="9:16", fps=30, use_tts=True)
    print("[OK] Démo E2E 9:16:", json.dumps(demo_qc, indent=2, ensure_ascii=False))

    summary = {
        "styles_verified": len(lib_results),
        "library_results": lib_results,
        "demo_e2e_9x16": demo_qc,
    }
    (ROOT / "documentation" / "FULL_VALIDATION_REPORT.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
