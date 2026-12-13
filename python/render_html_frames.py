#!/usr/bin/env python3
"""
Moteur de rendu déterministe HTML5/GSAP/Three.js -> MP4 (Playwright Chromium -> FFmpeg pipe).
Conforme à studio-video-ultime : jamais de record_video_dir, rendu image par image exact.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import subprocess
import threading
import urllib.parse
from pathlib import Path
from playwright.sync_api import sync_playwright


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def has_nvenc() -> bool:
    try:
        res = subprocess.run(
            ["ffmpeg", "-hide_banner", "-encoders"],
            capture_output=True,
            text=True,
            timeout=8,
        )
        return "h264_nvenc" in res.stdout
    except Exception:
        return False


def render_html_to_mp4(
    html_path: Path,
    out_mp4: Path,
    width: int,
    height: int,
    fps: int,
    duration: float,
    audio_wav: Path | None = None,
    params: dict | None = None,
) -> Path:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    total_frames = max(1, int(round(duration * fps)))

    use_nvenc = has_nvenc()
    vcodec_args = (
        ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "18"]
        if use_nvenc
        else ["-c:v", "libx264", "-preset", "medium", "-crf", "18"]
    )

    cmd = [
        "ffmpeg",
        "-y",
        "-f", "image2pipe",
        "-vcodec", "png",
        "-framerate", str(fps),
        "-i", "pipe:0",
    ]
    if audio_wav and audio_wav.exists():
        cmd += ["-i", str(audio_wav), "-c:a", "aac", "-b:a", "192k", "-shortest"]
    else:
        cmd += ["-an"]

    cmd += [
        *vcodec_args,
        "-pix_fmt", "yuv420p",
        "-r", str(fps),
        "-movflags", "+faststart",
        str(out_mp4),
    ]

    # Find studio root (containing 'assets') regardless of HTML nesting depth
    resolved_html = html_path.resolve()
    root_dir = resolved_html.parent.parent
    for parent in resolved_html.parents:
        if (parent / "assets").is_dir():
            root_dir = parent
            break
    rel_url = resolved_html.relative_to(root_dir).as_posix()
    handler = functools.partial(_QuietHandler, directory=str(root_dir))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    srv_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    srv_thread.start()

    query_dict = {"w": str(width), "h": str(height), "dur": str(duration)}
    if params:
        for k, v in params.items():
            query_dict[k] = json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else str(v)
    full_url = f"http://127.0.0.1:{port}/{rel_url}?{urllib.parse.urlencode(query_dict)}"

    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert ff.stdin is not None

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=[
                    "--use-gl=angle",
                    "--use-angle=swiftshader",
                    "--enable-webgl",
                    "--ignore-gpu-blocklist",
                ],
            )
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            page.on("pageerror", lambda err: print("PAGEERROR:", err))
            page.goto(full_url, wait_until="networkidle")
            page.wait_for_function("() => window.__STUDIO_READY === true", timeout=15000)

            for frame_idx in range(total_frames):
                t = frame_idx / float(fps)
                page.evaluate("(t) => window.__renderAtTime(t)", t)
                png_bytes = page.screenshot(type="png")
                ff.stdin.write(png_bytes)

            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()

    ff.stdin.close()
    _, err = ff.communicate()
    if ff.returncode != 0:
        raise RuntimeError(f"FFmpeg error ({ff.returncode}): {err.decode('utf-8', errors='replace')[-800:]}")
    return out_mp4


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--html", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--duration", type=float, default=6.0)
    parser.add_argument("--audio", default=None)
    parser.add_argument("--params", default="{}")
    args = parser.parse_args()

    render_html_to_mp4(
        Path(args.html),
        Path(args.out),
        args.width,
        args.height,
        args.fps,
        args.duration,
        Path(args.audio) if args.audio else None,
        json.loads(args.params),
    )
    print("Rendered:", args.out)
