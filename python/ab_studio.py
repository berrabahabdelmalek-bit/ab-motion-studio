#!/usr/bin/env python3
"""
AB Motion Studio — Chef d'orchestre unifié (CLI).
Permet :
  1) Le rendu unitaire de n'importe lequel des 41 styles (--style <id>)
  2) La production automatique d'un film multi-scènes depuis un script (--script <fichier.txt>)
     avec voix-off Kokoro locale (repli Piper/Edge-TTS Rémy, puis synthétique), SFX, assemblage FFmpeg et QC automatique.
"""
from __future__ import annotations

import argparse
import asyncio
import difflib
import json
import subprocess
import sys
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "python" / "engines"))

from motion_common import (
    ASS_FONT_NAMES,
    CAPCUT_SUBTITLE_CONFIG,
    SKINS,
    ass_filter_arg,
    get_logger,
    get_skin,
    hex_to_ass,
    load_catalog,
    resolve_dimensions,
    validate_duration,
    validate_fps,
)

logger = get_logger(__name__)
from audio_beat_sync import analyze_audio_rhythm
from audio_sfx import make_ambient_bed, make_pop, make_whoosh, write_wav_stereo
from python_motion import render_python_style
from qc_verify import verify_render
from render_html_frames import has_nvenc, render_html_to_mp4, vcodec_args  # noqa: F401
from media_broll import MEDIA_STYLE_IDS, render_media_scene, resolve_media
from script_director import build_production_plan
from spoken_text import to_spoken
from tts_engines import (AUTO_CHAIN, DEFAULT_EDGE_VOICE, DEFAULT_KOKORO_VOICE,
                         DEFAULT_PRESET, VOICE_PRESETS, rate_to_speed,
                         resolve_preset, synthesize_kokoro, synthesize_piper)

CATALOG_PATH = ROOT / "templates" / "styles_catalog.json"
HTML_2D_PATH = ROOT / "javascript" / "engines" / "motion_2d_lab.html"
HTML_3D_PATH = ROOT / "javascript" / "engines" / "motion_3d_lab.html"
HTML_SOCIAL_V3_PATH = ROOT / "javascript" / "engines" / "social_interactive_lab.html"


def get_style_meta(style_id: str) -> dict:
    styles = load_catalog()["styles"]
    for st in styles:
        if st["id"] == style_id:
            return st
    close = difflib.get_close_matches(style_id, [s["id"] for s in styles], n=3, cutoff=0.4)
    hint = f" Styles proches : {', '.join(close)}." if close else " Voir --list-styles."
    raise ValueError(f"Style inconnu : {style_id}.{hint}")


def render_single_style(
    style_id: str,
    out_mp4: Path,
    ratio: str = "16:9",
    fps: int = 30,
    duration: float | None = None,
    params: dict | None = None,
    audio_wav: Path | None = None,
    run_qc: bool = True,
    engine_override: str | None = None,
    beat_sync: bool = True,
    skin: str | None = None,
    logo_path: Path | None = None,
) -> dict:
    validate_fps(fps)
    if duration is not None:
        duration = validate_duration(duration)
    warnings: list[str] = []
    if engine_override == "social_v3":
        meta = {"engine": "social_v3", "default_duration": 3.5, "params": {}}
    else:
        meta = get_style_meta(style_id)
    w, h = resolve_dimensions(ratio)
    dur = float(duration or meta.get("default_duration", 4.5))
    merged_params = dict(meta.get("params", {}))
    if params:
        merged_params.update(params)
    skin_data = get_skin(skin or merged_params.get("skin"))
    merged_params["skin"] = skin_data["id"]
    merged_params["skin_palette"] = {k: skin_data[k] for k in
        ("bg", "surface", "text", "muted", "accent", "accent2", "highlight", "font_family")}
    if skin:  # un skin explicite pilote aussi l'accent des moteurs HTML
        merged_params["accent"] = skin_data["accent"]

    # Ensure an audio bed exists if none provided
    tmp_wav = None
    if audio_wav is None or not audio_wav.exists():
        tmp_wav = out_mp4.with_suffix(".bed.wav")
        write_wav_stereo(tmp_wav, make_ambient_bed(duration=dur, pulse_times=[0.0, dur * 0.45]))
        audio_wav = tmp_wav

    if beat_sync and "beat_times" not in merged_params and audio_wav and audio_wav.exists():
        try:
            rhythm = analyze_audio_rhythm(audio_wav, fps=fps)
            merged_params["beat_times"] = rhythm.get("beats_s", [])
            merged_params["bpm"] = rhythm.get("bpm", 0.0)
        except Exception as exc:  # noqa: BLE001 - signalé, pas avalé
            logger.warning("Beat-sync indisponible pour %s : %s", style_id, exc)
            warnings.append(f"beat_sync_indisponible: {exc}")

    engine = engine_override or meta["engine"]
    if engine == "python":
        render_python_style(style_id, out_mp4, w, h, fps, dur, audio_wav=audio_wav, params=merged_params)
    elif engine == "html_2d":
        render_html_to_mp4(
            HTML_2D_PATH, out_mp4, w, h, fps, dur, audio_wav=audio_wav,
            params={"style": style_id, "params": merged_params},
        )
    elif engine == "webgl_3d":
        render_html_to_mp4(
            HTML_3D_PATH, out_mp4, w, h, fps, dur, audio_wav=audio_wav,
            params={"style": style_id, "params": merged_params},
        )
    elif engine == "social_v3":
        render_html_to_mp4(
            HTML_SOCIAL_V3_PATH, out_mp4, w, h, fps, dur, audio_wav=audio_wav,
            params={"style": style_id, "params": merged_params},
        )
    else:
        raise ValueError(f"Moteur inconnu : {engine}")

    if tmp_wav and tmp_wav.exists():
        tmp_wav.unlink(missing_ok=True)
    if logo_path is not None:
        apply_logo(out_mp4, logo_path)

    if run_qc:
        # Previews à côté de la sortie, jamais dans le dépôt installé (M8).
        qc = verify_render(out_mp4, out_mp4.parent / "previews", w, h, fps,
                           expected_duration_s=dur)
        qc["warnings"] = warnings + qc.get("warnings", [])
        qc["skin"] = skin_data["id"]
        return qc
    return {"file": out_mp4.name, "width": w, "height": h, "fps": fps, "warnings": warnings, "skin": skin_data["id"]}



def apply_logo(mp4_path: Path, logo_path: Path) -> Path:
    """Incruste un logo en haut à droite (ré-encodage FFmpeg)."""
    if not logo_path.exists():
        raise ValueError(f"Logo introuvable : {logo_path}")
    tmp = mp4_path.with_suffix(".logo.mp4")
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(mp4_path), "-i", str(logo_path),
         "-filter_complex", "[1:v]scale=180:-1[logo];[0:v][logo]overlay=W-w-36:36[v]",
         "-map", "[v]", "-map", "0:a?", *vcodec_args(), "-pix_fmt", "yuv420p",
         "-c:a", "copy", "-movflags", "+faststart", str(tmp)],
        capture_output=True, check=True,
    )
    tmp.replace(mp4_path)
    return mp4_path


def _fmt_srt_time(sec: float, sep: str = ",") -> str:
    sec = max(0.0, sec)
    ms = int(round((sec - int(sec)) * 1000))
    s = int(sec)
    if ms >= 1000:
        s += 1
        ms = 0
    return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}{sep}{ms:03d}"


def subtitle_cues(scene_word_groups: list[list[dict]], fallback_scenes: list[dict] | None = None) -> list[dict]:
    """Cues SRT/VTT : groupes de mots TTS si dispo, sinon narration par scène."""
    cues: list[dict] = []
    for group in scene_word_groups:
        for i in range(0, len(group), 5):
            chunk = group[i : i + 5]
            cues.append({"start": chunk[0]["start"], "end": chunk[-1]["end"] + 0.08,
                         "text": " ".join(w["text"] for w in chunk)})
    if not cues and fallback_scenes:
        for sc in fallback_scenes:
            start = float(sc.get("start_s", 0.0))
            cues.append({"start": start, "end": start + float(sc.get("duration_s", 2.0)),
                         "text": str(sc.get("narration", "")).strip()})
    return [c for c in cues if c["text"]]


def export_subtitle_files(cues: list[dict], out_mp4: Path) -> dict:
    """Écrit <sortie>.srt et <sortie>.vtt à côté du MP4."""
    srt = out_mp4.with_suffix(".srt")
    vtt = out_mp4.with_suffix(".vtt")
    srt.write_text("".join(
        f"{i}\n{_fmt_srt_time(c['start'])} --> {_fmt_srt_time(c['end'])}\n{c['text']}\n\n"
        for i, c in enumerate(cues, 1)), encoding="utf-8")
    vtt.write_text("WEBVTT\n\n" + "".join(
        f"{_fmt_srt_time(c['start'], '.')} --> {_fmt_srt_time(c['end'], '.')}\n{c['text']}\n\n"
        for c in cues), encoding="utf-8")
    return {"subtitles_srt": str(srt), "subtitles_vtt": str(vtt)}


def list_styles() -> str:
    lines = []
    for st in load_catalog()["styles"]:
        lines.append(f"{st['index']:02d}  {st['id']:<28} {st['engine']:<10} {st['name']}")
    return "\n".join(lines)


async def _tts_edge(text: str, out_mp3: Path, voice: str = "fr-FR-RemyMultilingualNeural",
                    rate: str = "+6%", pitch: str = "+4Hz") -> list[dict]:
    import edge_tts
    comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch,
                                boundary="WordBoundary")
    word_events: list[dict] = []
    with open(out_mp3, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_s = chunk["offset"] / 10_000_000.0
                dur_s = chunk["duration"] / 10_000_000.0
                word_events.append({
                    "text": chunk["text"],
                    "start": start_s,
                    "end": start_s + dur_s,
                })
    return word_events


def synthesize_voice_wav(text: str, out_wav: Path, voice: str = DEFAULT_EDGE_VOICE, rate: str = "+6%",
                         engine: str = "auto", kokoro_voice: str = DEFAULT_KOKORO_VOICE,
                         spoken_text: str | None = None,
                         pitch: str = "+4Hz") -> tuple[bool, float, list[dict], str | None]:
    """Voix-off : auto = Edge-TTS Rémy > Kokoro local > Piper local > échec signalé.

    ``text`` est le texte affiché (sous-titres) ; la voix prononce
    ``spoken_text`` si fourni, sinon sa normalisation ``to_spoken``.

    Retourne (ok, durée, word_events, erreur_ou_moteur). En cas de succès,
    le 4e élément nomme le moteur réellement utilisé.
    """
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    spoken = (spoken_text or '').strip() or to_spoken(text)
    chain = list(AUTO_CHAIN) if engine == "auto" else [engine]
    errors: list[str] = []
    for eng in chain:
        if eng == "edge":
            ok, dur, events, info = _synthesize_edge(spoken, text, out_wav,
                                                    voice, rate, pitch)
            if ok:
                return True, dur, events, info
            errors.append(f"edge: {info}")
            continue
        if eng == "kokoro":
            try:
                dur, events = synthesize_kokoro(spoken, out_wav, voice=kokoro_voice, speed=min(rate_to_speed(rate), 0.98))  # Kokoro déchiffre au-delà
                from tts_engines import estimate_word_events
                return True, round(max(1.8, dur + 0.18), 2), estimate_word_events(text, dur), f"kokoro ({kokoro_voice})"
            except Exception as exc:  # noqa: BLE001
                errors.append(f"kokoro: {exc}")
                continue
        if eng == "piper":
            try:
                dur, events = synthesize_piper(spoken, out_wav)
                from tts_engines import estimate_word_events
                return True, round(max(1.8, dur + 0.18), 2), estimate_word_events(text, dur), "piper (local)"
            except Exception as exc:  # noqa: BLE001
                errors.append(f"piper: {exc}")
                continue
    logger.warning("TTS indisponible (%s), fallback synthétique", " ; ".join(errors))
    return False, 0.0, [], " ; ".join(errors)


def _synthesize_edge(spoken: str, text: str, out_wav: Path, voice: str,
                     rate: str, pitch: str) -> tuple[bool, float, list[dict], str]:
    mp3_tmp = out_wav.with_suffix(".mp3")
    try:
        word_events = asyncio.run(_tts_edge(spoken, mp3_tmp, voice=voice,
                                            rate=rate, pitch=pitch))
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(mp3_tmp),
                "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-ar", "48000", "-ac", "2", str(out_wav),
            ],
            capture_output=True, check=True, timeout=30,
        )
        mp3_tmp.unlink(missing_ok=True)
        with wave.open(str(out_wav), "rb") as wf:
            dur = wf.getnframes() / float(wf.getframerate())
        if word_events:
            speech_end = max(dur, word_events[-1]["end"] + 0.18)
        else:
            speech_end = dur + 0.18
        return True, round(max(1.8, speech_end), 2), word_events, f"edge-tts ({voice}, rate={rate}, pitch={pitch})"
    except Exception as exc:  # noqa: BLE001 - repli géré par l'appelant
        mp3_tmp.unlink(missing_ok=True)
        return False, 0.0, [], str(exc)


def _fmt_ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - int(sec)) * 100))
    if cs >= 100:
        s += 1
        cs = 0
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def build_ass_subtitles(scene_word_groups: list[list[dict]], out_ass: Path, width: int, height: int, skin: str | None = None) -> None:
    """Génère des sous-titres CapCut Gros + Dynamique + Centré (2-3 mots max, contour net, y≈0.64)."""
    is_v = height > width
    font_size = CAPCUT_SUBTITLE_CONFIG["font_size_vertical"] if is_v else CAPCUT_SUBTITLE_CONFIG["font_size_horizontal"]
    margin_v = int(height * (1.0 - CAPCUT_SUBTITLE_CONFIG["y_position_ratio"])) if is_v else 60
    margin_lr = 60 if is_v else 120
    stroke_px = CAPCUT_SUBTITLE_CONFIG["stroke_px"]
    skin_data = get_skin(skin)
    ass_font = ASS_FONT_NAMES[skin_data["font_family"]]
    primary = hex_to_ass(skin_data["text"])
    secondary = hex_to_ass(skin_data["highlight"])
    outline = hex_to_ass(skin_data["bg"])
    header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        f"PlayResX: {width}\n"
        f"PlayResY: {height}\n"
        "WrapStyle: 2\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Default,{ass_font},{font_size},{primary},{secondary},{outline},&H80000000,-1,0,0,0,100,100,0,0,1,{stroke_px},4,2,{margin_lr},{margin_lr},{margin_v},1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    lines: list[str] = []
    chunk_size = CAPCUT_SUBTITLE_CONFIG["max_words_per_chunk"] if is_v else 5
    pop_tag = r"{\fscx85\fscy85\t(0,75,\fscx108\fscy108)\t(75,140,\fscx100\fscy100)}"
    for sc_words in scene_word_groups:
        for i in range(0, len(sc_words), chunk_size):
            grp = sc_words[i : i + chunk_size]
            for active_idx, cur in enumerate(grp):
                st = _fmt_ass_time(cur["start"])
                en = _fmt_ass_time(grp[active_idx + 1]["start"] if active_idx + 1 < len(grp) else cur["end"] + 0.08)
                parts = []
                for j, w in enumerate(grp):
                    txt = w["text"].replace("{", "(").replace("}", ")").upper() if is_v else w["text"].replace("{", "(").replace("}", ")")
                    if j == active_idx:
                        parts.append(r"{\c" + secondary + r"&\b1}" + txt + r"{\c" + primary + r"&}")
                    else:
                        parts.append(txt)
                # Police adaptative : 3 mots longs à 86 px débordaient des bords
                # verticaux (constaté sur démo v2). Réduire selon la longueur.
                chunk_chars = sum(len(w["text"]) for w in grp) + len(grp) - 1
                scale = 100 if chunk_chars <= 18 else max(58, int(18 / chunk_chars * 100))
                size_tag = "{\\fscx%d\\fscy%d}" % (scale, scale) if scale < 100 else ""
                lines.append(f"Dialogue: 0,{st},{en},Default,,0,0,0,,{pop_tag}{size_tag}{' '.join(parts)}")
    out_ass.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")


def _load_wav_stereo_f32(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        ch = wf.getnchannels()
        if ch == 2:
            return raw.reshape(-1, 2)
        return np.stack([raw, raw], axis=1)


def _snap_scene_durations_to_beats(raw_durs: list[float], beats_s: list[float], max_stretch_s: float = 0.45) -> list[float]:
    """Cale chaque fin de scène sur le beat le plus proche sans jamais tronquer la voix."""
    if not beats_s:
        return list(raw_durs)
    beats_arr = np.asarray(beats_s, dtype=np.float64)
    adjusted: list[float] = []
    cur_t = 0.0
    for d in raw_durs:
        target_end = cur_t + d
        # Cherche un beat dans [target_end, target_end + max_stretch_s] pour ne jamais couper la voix
        candidates = beats_arr[(beats_arr >= target_end - 0.04) & (beats_arr <= target_end + max_stretch_s)]
        if len(candidates) > 0:
            snapped_end = float(candidates[0])
            new_d = round(max(d, snapped_end - cur_t), 3)
        else:
            new_d = round(d, 3)
        adjusted.append(new_d)
        cur_t += new_d
    return adjusted


def produce_from_script(
    script_text: str,
    out_mp4: Path,
    ratio: str = "9:16",
    fps: int = 30,
    use_tts: bool = True,
    plan_override: dict | None = None,
    burn_subtitles: bool = True,
    music_path: Path | None = None,
    beat_sync: bool = True,
    skin: str | None = None,
    voice: str = DEFAULT_EDGE_VOICE,
    rate: str = "+6%",
    pitch: str = "+4Hz",
    tts_engine: str = "auto",
    kokoro_voice: str = DEFAULT_KOKORO_VOICE,
    media_base_dir: Path | None = None,
    logo_path: Path | None = None,
    outro_text: str | None = None,
) -> dict:
    w, h = resolve_dimensions(ratio)
    validate_fps(fps)
    warnings: list[str] = []
    if plan_override is None and not (script_text or "").strip():
        raise ValueError("Script vide : fournissez un texte de narration non vide (--script).")
    work_dir = out_mp4.parent / f"_work_{out_mp4.stem}"
    work_dir.mkdir(parents=True, exist_ok=True)

    plan = plan_override if plan_override is not None else build_production_plan(script_text)
    if not plan.get("scenes"):
        raise ValueError("Plan sans scène : le script ne contient aucune phrase exploitable.")

    # Passe 1 : Synthèse voix-off par scène pour connaître les durées minimales exactes
    scene_voice_data: list[tuple[Path, float, list[dict]]] = []
    for sc in plan["scenes"]:
        idx = sc["scene_index"]
        sc_wav = work_dir / f"scene_{idx:02d}_voice.wav"
        dur = float(sc["duration_s"])
        word_events: list[dict] = []

        if use_tts:
            ok, tts_dur, word_events, tts_error = synthesize_voice_wav(
                sc["narration"], sc_wav, voice=voice, rate=rate,
                engine=tts_engine, kokoro_voice=kokoro_voice, pitch=pitch,
                spoken_text=sc.get("narration_spoken"))
            if ok and tts_dur > 0:
                dur = tts_dur
                sc["tts_engine"] = tts_error
            else:
                write_wav_stereo(sc_wav, make_ambient_bed(duration=dur, pulse_times=[0.0]))
                sc["tts_engine"] = "synthetic_fallback"
                warnings.append(f"tts_fallback_scene_{idx}: {tts_error}")
        else:
            write_wav_stereo(sc_wav, make_ambient_bed(duration=dur, pulse_times=[0.0]))
            sc["tts_engine"] = "synthetic_bed"

        scene_voice_data.append((sc_wav, dur, word_events))

    # Passe 2 : Nappe musicale continue + analyse rythmique librosa (beats & BPM)
    raw_durs = [d for _, d, _ in scene_voice_data]
    est_total = sum(raw_durs) + max(2.0, len(raw_durs) * 0.5)
    full_bed_wav = work_dir / "full_music_bed.wav"
    if music_path is not None and music_path.exists():
        subprocess.run(
            [
                "ffmpeg", "-y", "-stream_loop", "-1", "-i", str(music_path),
                "-t", f"{est_total:.2f}",
                "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-ar", "48000", "-ac", "2", str(full_bed_wav),
            ],
            capture_output=True, check=True, timeout=45,
        )
    else:
        write_wav_stereo(full_bed_wav, make_ambient_bed(duration=est_total, pulse_times=None))

    rhythm: dict = {"bpm": 0.0, "beats_s": [], "onsets_s": []}
    if beat_sync:
        try:
            rhythm = analyze_audio_rhythm(full_bed_wav, fps=fps)
        except Exception as exc:  # noqa: BLE001 - signalé dans le résultat
            logger.warning("Beat-sync global indisponible : %s", exc)
            warnings.append(f"beat_sync_indisponible: {exc}")
            rhythm = {"bpm": 0.0, "beats_s": [], "onsets_s": []}

    beats_s: list[float] = rhythm.get("beats_s", [])
    final_durs = _snap_scene_durations_to_beats(raw_durs, beats_s) if (beat_sync and beats_s) else raw_durs
    full_bed_st = _load_wav_stereo_f32(full_bed_wav)
    sr = 48000

    # Passe 3 : Mixage calé sur la nappe continue + injection beat_times par scène + rendu
    scene_files: list[Path] = []
    actual_total_dur = 0.0
    scene_word_groups: list[list[dict]] = []
    snapped_cuts_s: list[float] = []

    for sc, (sc_wav, _raw_dur, word_events), dur in zip(plan["scenes"], scene_voice_data, final_durs):
        idx = sc["scene_index"]
        sc["duration_s"] = dur
        sc["start_s"] = round(actual_total_dur, 3)
        end_s = actual_total_dur + dur
        snapped_cuts_s.append(round(end_s, 3))

        if word_events:
            scene_word_groups.append([
                {
                    "text": we["text"],
                    "start": actual_total_dur + we["start"],
                    "end": actual_total_dur + we["end"],
                }
                for we in word_events
            ])

        # Extrait la fenêtre exacte de la nappe continue + SFX transition + voix-off
        n_samples = int(round(dur * sr))
        s0 = int(round(actual_total_dur * sr))
        bed = np.zeros((n_samples, 2), dtype=np.float32)
        if s0 < len(full_bed_st):
            avail = min(n_samples, len(full_bed_st) - s0)
            bed[:avail] = full_bed_st[s0 : s0 + avail] * 0.14

        if sc["transition_in"] == "whoosh":
            sfx = make_whoosh() * 0.45
        elif sc["transition_in"] == "pop":
            sfx = make_pop() * 0.50
        else:
            sfx = None
        if sfx is not None:
            n_sfx = min(len(bed), len(sfx))
            bed[:n_sfx] += sfx[:n_sfx]

        v_norm = work_dir / f"scene_{idx:02d}_v48.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(sc_wav), "-ar", "48000", "-ac", "2", str(v_norm)],
            capture_output=True, check=True,
        )
        voice_st = _load_wav_stereo_f32(v_norm)
        n_copy = min(len(bed), len(voice_st))
        bed[:n_copy] += voice_st[:n_copy] * 0.92
        padded_wav = work_dir / f"scene_{idx:02d}_mix.wav"
        write_wav_stereo(padded_wav, bed)

        # Injection des temps forts locaux (relatifs à la scène) pour pulses visuels
        local_beats = [round(b - actual_total_dur, 3) for b in beats_s if actual_total_dur <= b < end_s]
        sc_params = dict(sc.get("params", {}))
        if beat_sync:
            sc_params["beat_times"] = local_beats
            sc_params["bpm"] = rhythm.get("bpm", 0.0)
        sc["beat_times"] = local_beats

        sc_mp4 = work_dir / f"scene_{idx:02d}_{sc['style_id']}.mp4"
        has_media = any(sc.get(k) or sc_params.get(k)
                        for k in ("media_path", "media_url", "media"))
        if has_media or sc["style_id"] in MEDIA_STYLE_IDS:
            try:
                media_p = resolve_media(sc, media_base_dir)
            except ValueError as e:
                raise ValueError(f"Scène {idx} ({sc['style_id']}) : {e}") from e
            render_media_scene(media_p, sc_mp4, w, h, fps, dur,
                               audio_wav=padded_wav, params=sc_params, skin=skin,
                               style_id=sc["style_id"])
            scene_files.append(sc_mp4)
            actual_total_dur += dur
            continue
        render_single_style(
            sc["style_id"],
            sc_mp4,
            ratio=ratio,
            fps=fps,
            duration=dur,
            params=sc_params,
            audio_wav=padded_wav,
            run_qc=False,
            engine_override=sc.get("engine"),
            beat_sync=False,
            skin=skin,
        )
        scene_files.append(sc_mp4)
        actual_total_dur += dur

    if outro_text:
        outro_wav = work_dir / "outro_bed.wav"
        write_wav_stereo(outro_wav, make_ambient_bed(duration=2.0, pulse_times=[0.0]))
        outro_mp4 = work_dir / "scene_outro.mp4"
        render_single_style(
            "hook_conclusion", outro_mp4, ratio=ratio, fps=fps, duration=2.0,
            params={"title": outro_text, "eyebrow": "OUTRO"},
            audio_wav=outro_wav, run_qc=False, beat_sync=False, skin=skin,
        )
        scene_files.append(outro_mp4)
        actual_total_dur += 2.0

    # Concatenate all scenes with filter_complex for exact A/V sync across mixed engines
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    inputs: list[str] = []
    fc_parts: list[str] = []
    for i, p in enumerate(scene_files):
        inputs += ["-i", str(p)]
        fc_parts.append(f"[{i}:v][{i}:a]")

    ass_path = work_dir / "subtitles.ass"
    if burn_subtitles and scene_word_groups:
        build_ass_subtitles(scene_word_groups, ass_path, w, h, skin=skin)
        fc = "".join(fc_parts) + f"concat=n={len(scene_files)}:v=1:a=1[vcat][a];[vcat]{ass_filter_arg(ass_path)}[v]"
    else:
        fc = "".join(fc_parts) + f"concat=n={len(scene_files)}:v=1:a=1[v][a]"

    subprocess.run(
        [
            "ffmpeg", "-y",
            *inputs,
            "-filter_complex", fc,
            "-map", "[v]", "-map", "[a]",
            *vcodec_args(), "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart",
            str(out_mp4),
        ],
        capture_output=True, check=True,
    )

    if logo_path is not None:
        apply_logo(out_mp4, logo_path)
    sub_files = export_subtitle_files(
        subtitle_cues(scene_word_groups, plan["scenes"]), out_mp4)
    plan["actual_total_duration_s"] = round(actual_total_dur, 2)
    plan["beat_sync"] = {
        "enabled": beat_sync,
        "bpm": rhythm.get("bpm", 0.0),
        "total_beats": len(beats_s),
        "snapped_cuts_s": snapped_cuts_s,
        "music_source": str(music_path) if (music_path and music_path.exists()) else "ambient_bed_120bpm",
    }
    plan_out = out_mp4.with_suffix(".plan.json")
    plan_out.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")

    qc = verify_render(out_mp4, out_mp4.parent / "previews", w, h, fps,
                       expected_duration_s=actual_total_dur)
    qc["plan_file"] = str(plan_out)
    qc["total_scenes"] = len(scene_files)
    qc["subtitles_burned"] = bool(burn_subtitles and scene_word_groups)
    qc["beat_sync"] = plan["beat_sync"]
    qc["warnings"] = warnings + qc.get("warnings", [])
    qc["skin"] = get_skin(skin)["id"]
    qc.update(sub_files)
    plan["warnings"] = qc["warnings"]
    return qc


def main() -> None:
    ap = argparse.ArgumentParser(description="AB Motion Studio — Moteur Unifié")
    ap.add_argument("--style", help="ID d'un style parmi les 41 modèles du catalogue")
    ap.add_argument("--script", help="Chemin vers un script texte ou texte brut")
    ap.add_argument("--plan", help="Chemin vers un storyboard JSON personnalisé")
    ap.add_argument("--ratio", choices=["16:9", "9:16", "1:1", "4:5"], default="16:9")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--duration", type=float, default=None)
    ap.add_argument("--title", default=None)
    ap.add_argument("--subtitle", default=None)
    ap.add_argument("--music", default=None, help="Piste musicale (WAV/MP3) pour mixage & beat-sync")
    ap.add_argument("--no-beat-sync", action="store_true", help="Désactive l'alignement automatique sur les beats")
    ap.add_argument("--no-tts", action="store_true")
    ap.add_argument("--no-subs", action="store_true")
    ap.add_argument("--skin", choices=sorted(SKINS), default=None,
                    help="Skin global (palette + police + sous-titres)")
    ap.add_argument("--list-styles", action="store_true", help="Liste les 41 styles et quitte")
    ap.add_argument("--logo", default=None, help="Logo PNG à incruster en haut à droite")
    ap.add_argument("--outro-text", default=None, help="Texte de la scène de fin (mode script)")
    ap.add_argument("--voice", default=DEFAULT_EDGE_VOICE, help="Voix Edge-TTS (défaut Rémy)")
    ap.add_argument("--tts-engine", choices=["auto", "edge", "kokoro", "piper"], default="auto",
                    help="auto = Edge-TTS Rémy > Kokoro local > Piper local")
    ap.add_argument("--voice-preset", choices=sorted(VOICE_PRESETS), default=DEFAULT_PRESET,
                    help="Preset Rémy : remy-dynamique (défaut, +6%%/+4Hz enthousiaste), remy-naturel, remy-pose, remy-punchy")
    ap.add_argument("--pitch", default=None, help="Hauteur Edge-TTS, ex. +4Hz (surcharge le preset)")
    ap.add_argument("--kokoro-voice", default=DEFAULT_KOKORO_VOICE, help="Voix Kokoro (ff_siwis = français)")
    ap.add_argument("--media-dir", default=None, help="Dossier de base des media_path du plan (media_url = lien https direct, mis en cache)")
    ap.add_argument("--rate", default=None, help="Vitesse voix, ex. +6%% (surcharge le preset)")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    args.rate, args.pitch = resolve_preset(args.voice_preset, args.rate, args.pitch)

    if args.list_styles:
        print(list_styles())
        return
    if not args.out:
        ap.error("--out est requis (sauf avec --list-styles)")
    out_path = Path(args.out)
    logo_p = Path(args.logo) if args.logo else None
    music_p = Path(args.music) if args.music else None
    use_beat_sync = not args.no_beat_sync
    if args.plan:
        pl = json.loads(Path(args.plan).read_text(encoding="utf-8"))
        res = produce_from_script(
            "", out_path, ratio=args.ratio, fps=args.fps,
            use_tts=not args.no_tts, plan_override=pl, burn_subtitles=not args.no_subs,
            music_path=music_p, beat_sync=use_beat_sync, skin=args.skin,
            voice=args.voice, rate=args.rate, pitch=args.pitch, logo_path=logo_p, outro_text=args.outro_text,
            tts_engine=args.tts_engine, kokoro_voice=args.kokoro_voice,
            media_base_dir=Path(args.media_dir) if args.media_dir else Path(args.plan).resolve().parent,
        )
    elif args.script:
        sp = Path(args.script)
        txt = sp.read_text(encoding="utf-8") if sp.exists() else args.script
        res = produce_from_script(
            txt, out_path, ratio=args.ratio, fps=args.fps,
            use_tts=not args.no_tts, burn_subtitles=not args.no_subs,
            music_path=music_p, beat_sync=use_beat_sync, skin=args.skin,
            voice=args.voice, rate=args.rate, pitch=args.pitch, logo_path=logo_p, outro_text=args.outro_text,
            tts_engine=args.tts_engine, kokoro_voice=args.kokoro_voice,
            media_base_dir=Path(args.media_dir) if args.media_dir else None,
        )
    elif args.style:
        custom = {}
        if args.title:
            custom["title"] = args.title
        if args.subtitle:
            custom["subtitle"] = args.subtitle
            custom["highlight"] = args.subtitle
        res = render_single_style(
            args.style, out_path, ratio=args.ratio, fps=args.fps, duration=args.duration,
            params=custom, audio_wav=music_p, beat_sync=use_beat_sync,
            skin=args.skin, logo_path=logo_p,
        )
    else:
        raise SystemExit("Spécifiez --style, --script ou --plan")

    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
