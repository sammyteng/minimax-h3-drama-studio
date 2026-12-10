#!/usr/bin/env python3
"""
Reusable CLI pipeline for MiniMax H3 1080P live-action/cinematic AI short dramas.
Supports Ref2VA / T2VA / I2VA / audio-timbre locking, resumable clip rendering,
and cohesive theatrical 1920x1080 composition.

Examples:
  python3 h3_drama_pipeline.py --project-dir ./my_ep --dry-run
  python3 -u h3_drama_pipeline.py --project-dir ./my_ep --tunnel https://<your-tunnel>.trycloudflare.com --only-shot S02
  python3 -u h3_drama_pipeline.py --project-dir ./my_ep --tunnel https://<your-tunnel>.trycloudflare.com --title "Series · EP01"
  python3 -u h3_drama_pipeline.py --project-dir ./my_ep --compose-only --title "Series · EP01"
"""
import argparse
import json
import pathlib
import re
import shutil
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request
from PIL import Image, ImageDraw, ImageFont

DEFAULT_FONT_CANDIDATES = (
    # macOS
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    # Linux (CJK & fallback sans)
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    # Windows
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    "C:/Windows/Fonts/arial.ttf",
)


def resolve_font_path(custom_font: str = "") -> str | None:
    """Resolve an available TrueType/TTC font path across macOS, Linux, and Windows."""
    if custom_font:
        p = pathlib.Path(custom_font).expanduser()
        if not p.is_file():
            raise FileNotFoundError(f"Custom font file not found: {p}")
        return str(p)
    for candidate in DEFAULT_FONT_CANDIDATES:
        if pathlib.Path(candidate).is_file():
            return candidate
    return None


def load_font(font_path: str | None, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if font_path:
        return ImageFont.truetype(font_path, size)
    return ImageFont.load_default()


def resolve_shots_file(project_dir: pathlib.Path) -> pathlib.Path:
    primary = project_dir / "shots.json"
    if primary.exists():
        return primary
    matches = sorted(project_dir.glob("*_shots*.json"))
    if len(matches) == 1:
        return matches[0]
    raise FileNotFoundError(
        f"Cannot locate shots JSON (expected shots.json or single *_shots*.json) in {project_dir}"
    )


def resolve_clips_dir(project_dir: pathlib.Path) -> pathlib.Path:
    """Locate clips directory, preferring project_dir/clips with fallback to legacy subfolder."""
    default_dir = project_dir / "clips"
    legacy_dir = project_dir / "ep01_live_1080p" / "clips"
    if default_dir.is_dir():
        return default_dir
    if legacy_dir.is_dir():
        return legacy_dir
    return default_dir


def resolve_ref_assets(project_dir: pathlib.Path, shots: list[dict]) -> dict[str, pathlib.Path]:
    ref_dir = project_dir / "ref_assets"
    manifest = ref_dir / "ref_assets.json"
    asset_map: dict[str, pathlib.Path] = {}

    if manifest.exists():
        raw = json.loads(manifest.read_text(encoding="utf-8"))
        for k, rel in raw.items():
            p = (ref_dir / rel) if not pathlib.Path(rel).is_absolute() else pathlib.Path(rel)
            if not p.exists():
                raise FileNotFoundError(f"Missing asset {k} listed in ref_assets.json: {p}")
            asset_map[k] = p
        return asset_map

    needed_keys = []
    for s in shots:
        for k in list(s.get("refs", [])) + list(s.get("audio_refs", [])):
            if k not in needed_keys:
                needed_keys.append(k)
        for rk in (s.get("first_ref"), s.get("last_ref")):
            if rk and rk not in needed_keys:
                needed_keys.append(rk)

    if not needed_keys:
        return asset_map
    if not ref_dir.is_dir():
        raise FileNotFoundError(f"Missing ref_assets directory: {ref_dir}")

    all_files = sorted(p for p in ref_dir.iterdir() if p.is_file() and not p.name.startswith("."))
    for k in needed_keys:
        matches = [
            p for p in all_files
            if p.stem == k or p.stem.endswith(f"_{k}") or re.search(rf"(?:^|_){re.escape(k)}$", p.stem)
        ]
        if len(matches) != 1:
            raise FileNotFoundError(
                f"Expected exactly 1 file matching ref key '{k}' in {ref_dir}, found {[m.name for m in matches]}"
            )
        asset_map[k] = matches[0]
    return asset_map


def load_voice_map(voice_map_path: str) -> dict[str, tuple[str, str]]:
    if not voice_map_path:
        return {}
    raw = json.loads(pathlib.Path(voice_map_path).read_text(encoding="utf-8"))
    parsed: dict[str, tuple[str, str]] = {}
    for speaker, val in raw.items():
        if isinstance(val, dict):
            parsed[speaker] = (str(val.get("voice", "")), str(val.get("rate", "205")))
        elif isinstance(val, (list, tuple)) and len(val) >= 2:
            parsed[speaker] = (str(val[0]), str(val[1]))
    return parsed


def http_json(tunnel: str, path: str, payload: dict | None = None, timeout: int = 60):
    url = tunnel.rstrip("/") + path
    if payload is None:
        req = urllib.request.Request(url, method="GET")
    else:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url, data=data, method="POST", headers={"Content-Type": "application/json"}
        )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def upload_asset(tunnel: str, file_path: pathlib.Path) -> str:
    req = urllib.request.Request(
        tunnel.rstrip("/") + "/api/upload",
        data=file_path.read_bytes(),
        method="POST",
        headers={
            "Content-Type": "application/octet-stream",
            "X-Filename": urllib.parse.quote(file_path.name),
        },
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        res = json.loads(r.read().decode("utf-8"))
    return res["id"]


def build_generate_payload(shot: dict, asset_ids: dict[str, str]) -> dict:
    """Build /api/generate payload without final_prompt so server.py runs resolve_mentions()."""
    mode = shot.get("mode", "ref" if shot.get("refs") else "text")
    seconds = int(shot.get("seconds", 5))
    intensity = shot.get("intensity", "low")
    fast = bool(shot.get("fast", True))

    if mode == "ref":
        tray = [{"id": asset_ids[k]} for k in shot.get("refs", [])]
        for ak in shot.get("audio_refs", []):
            tray.append({"id": asset_ids[ak], "use_audio": True})
        return {
            "mode": "ref",
            "tray": tray,
            "prompt": shot["h3_prompt"],
            "aspect": "16:9",
            "resolution": "1080P",
            "seconds": seconds,
            "fast": fast,
            "intensity": intensity,
            "skill": shot.get("skill", ""),
            "first_id": None,
            "last_id": None,
        }
    if mode == "frames":
        first_id = asset_ids[shot["first_ref"]] if shot.get("first_ref") else None
        last_id = asset_ids[shot["last_ref"]] if shot.get("last_ref") else None
        return {
            "mode": "frames",
            "tray": [],
            "prompt": shot["h3_prompt"],
            "aspect": "16:9",
            "resolution": "1080P",
            "seconds": seconds,
            "fast": fast,
            "intensity": intensity,
            "skill": shot.get("skill", ""),
            "first_id": first_id,
            "last_id": last_id,
        }
    return {
        "mode": "text",
        "tray": [],
        "prompt": shot["h3_prompt"],
        "aspect": "16:9",
        "resolution": "1080P",
        "seconds": seconds,
        "fast": fast,
        "intensity": intensity,
        "skill": shot.get("skill", ""),
        "first_id": None,
        "last_id": None,
    }


def download_video(tunnel: str, video_meta: dict, dest: pathlib.Path):
    q = urllib.parse.urlencode(
        {
            "filename": video_meta["filename"],
            "subfolder": video_meta.get("subfolder", "H3Toybox"),
            "type": video_meta.get("type", "output"),
        }
    )
    url = f"{tunnel.rstrip('/')}/api/view?{q}"
    tmp_dest = dest.with_suffix(".part")
    subprocess.run(
        ["curl", "-fSL", "--retry", "3", "--retry-delay", "5", url, "-o", str(tmp_dest)],
        check=True,
    )
    tmp_dest.rename(dest)


def render_shot(tunnel: str, clips_dir: pathlib.Path, shot: dict, asset_ids: dict[str, str]) -> pathlib.Path:
    sid = shot["shot_id"]
    out_mp4 = clips_dir / f"{sid}.mp4"
    if out_mp4.exists() and out_mp4.stat().st_size > 1_000_000:
        print(f"[SKIP] {sid} already exists ({out_mp4.stat().st_size // 1024} KB)", flush=True)
        return out_mp4

    payload = build_generate_payload(shot, asset_ids)
    t0 = time.time()
    job = http_json(tunnel, "/api/generate", payload, timeout=120)
    job_id = job["id"]
    print(f"[{sid}] Queued job_id={job_id} ({job.get('task')} {job.get('width')}x{job.get('height')})", flush=True)

    while True:
        time.sleep(15)
        try:
            jobs = http_json(tunnel, "/api/jobs", timeout=60)
        except Exception as e:
            print(f"[{sid}] Poll transient error: {e}", flush=True)
            continue
        cur = next((j for j in jobs if j["id"] == job_id), None)
        if not cur:
            raise RuntimeError(f"[{sid}] Job {job_id} missing from /api/jobs")
        st = cur.get("status")
        elapsed = int(time.time() - t0)
        if st == "done":
            print(f"[{sid}] DONE in {elapsed}s -> downloading...", flush=True)
            download_video(tunnel, cur["video"], out_mp4)
            print(f"[{sid}] SAVED: {out_mp4} ({out_mp4.stat().st_size // 1024} KB)", flush=True)
            return out_mp4
        if st in ("error", "failed", "cancelled"):
            raise RuntimeError(f"[{sid}] Job failed: {cur}")
        if elapsed % 60 < 16:
            print(f"[{sid}] status={st} ({elapsed}s elapsed)...", flush=True)
        if elapsed > 1200:
            raise TimeoutError(f"[{sid}] Timed out after {elapsed}s")


def detect_mean_volume(mp4_path: pathlib.Path) -> float:
    res = subprocess.run(
        ["ffmpeg", "-i", str(mp4_path), "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    m = re.search(r"mean_volume:\s*([-+]?\d+(?:\.\d+)?)\s*dB", res.stderr)
    return float(m.group(1)) if m else -99.0


def make_theatrical_overlay_png(
    out_png: pathlib.Path,
    sub: str,
    title_text: str | None = None,
    font_path: str | None = None,
):
    """Render clean cinematic white subtitles with dark outline (no opaque black box)."""
    im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)

    if title_text:
        f_title = load_font(font_path, 30)
        draw.text(
            (54, 42),
            title_text,
            font=f_title,
            fill=(242, 245, 248, 225),
            stroke_width=2,
            stroke_fill=(0, 0, 0, 210),
        )

    if sub:
        f_sub = load_font(font_path, 44)
        fb = draw.textbbox((0, 0), sub, font=f_sub)
        fw = fb[2] - fb[0]
        x0 = (1920 - fw) // 2
        y0 = 985
        draw.text((x0 + 2, y0 + 2), sub, font=f_sub, fill=(0, 0, 0, 175))
        draw.text(
            (x0, y0),
            sub,
            font=f_sub,
            fill=(252, 252, 252, 255),
            stroke_width=3,
            stroke_fill=(0, 0, 0, 235),
        )

    im.save(out_png)


def synthesize_fallback_audio(
    tmp: pathlib.Path,
    sid: str,
    dur: float,
    sub: str,
    speaker: str,
    voice_map: dict[str, tuple[str, str]],
) -> pathlib.Path:
    """Generate fallback speech (macOS `say` if available) or clean silent stereo track."""
    fb_wav = tmp / f"{sid}_fb.wav"
    say_bin = shutil.which("say")
    if sub and say_bin:
        aiff = tmp / f"{sid}.aiff"
        cmd = [say_bin]
        if speaker in voice_map and voice_map[speaker][0]:
            vname, vrate = voice_map[speaker]
            cmd += ["-v", vname, "-r", vrate]
        else:
            cmd += ["-r", "205"]
        cmd += ["-o", str(aiff), sub]
        subprocess.run(cmd, check=True)
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(aiff),
                "-af", f"adelay=200|200,dynaudnorm=f=150:g=15,apad=whole_dur={dur}",
                "-t", str(dur), "-ar", "44100", "-ac", "2", str(fb_wav),
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        return fb_wav

    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "lavfi", "-t", str(dur),
            "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
            str(fb_wav),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return fb_wav


def compose_final(
    project_dir: pathlib.Path,
    shots: list[dict],
    title_text: str,
    out_mp4: pathlib.Path,
    font_path: str | None = None,
    voice_map: dict[str, tuple[str, str]] | None = None,
):
    clips_dir = resolve_clips_dir(project_dir)
    voice_map = voice_map or {}
    total_dur = sum(float(s.get("seconds", 5)) for s in shots)

    print(f"\n=== Composing Cohesive Theatrical 1080P ({len(shots)} shots, {total_dur:.0f}s) ===", flush=True)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="h3_pipeline_compose_"))
    try:
        segs = []
        amb_wav = tmp / "continuous_ambient.wav"
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-f", "lavfi", "-i", f"anoisesrc=color=pink:amplitude=0.04:duration={total_dur}",
                "-f", "lavfi", "-i", f"sine=frequency=55:duration={total_dur}",
                "-f", "lavfi", "-i", f"sine=frequency=82.5:duration={total_dur}",
                "-filter_complex",
                "[0:a]lowpass=f=1400,highpass=f=180,volume=0.38[rain];"
                "[1:a]volume=0.045,tremolo=f=0.22:d=0.45[sub1];"
                "[2:a]volume=0.025,tremolo=f=0.18:d=0.5[sub2];"
                f"[rain][sub1][sub2]amix=inputs=3:duration=shortest,afade=t=in:st=0:d=1.0,afade=t=out:st={max(0.0, total_dur - 1.5):.2f}:d=1.5[out]",
                "-map", "[out]", "-ar", "44100", "-ac", "2", str(amb_wav),
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )

        break_after = {i for i, s in enumerate(shots) if s.get("scene_break_after")}
        fade_in_idxs = {0} | {i + 1 for i in break_after if i + 1 < len(shots)}
        fade_out_idxs = break_after | {len(shots) - 1}

        for idx, s in enumerate(shots):
            sid = s["shot_id"]
            dur = float(s.get("seconds", 5))
            raw_mp4 = clips_dir / f"{sid}.mp4"
            assert raw_mp4.exists(), f"Missing clip: {raw_mp4}"

            ov_sub = tmp / f"{sid}_sub.png"
            sub = s.get("subtitle_zh", "").strip()
            make_theatrical_overlay_png(ov_sub, sub, title_text=None, font_path=font_path)

            fades = []
            if idx in fade_in_idxs:
                fades.append(f"fade=t=in:st=0:d={0.35 if idx == 0 else 0.15}")
            if idx in fade_out_idxs:
                d_out = 0.6 if idx == len(shots) - 1 else 0.15
                fades.append(f"fade=t=out:st={max(0.0, dur - d_out):.2f}:d={d_out}")
            fade_str = ("," + ",".join(fades)) if fades else ""

            grade = "scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,fps=24,eq=contrast=1.04:saturation=0.94,vignette=PI/6"

            if idx == 0 and title_text:
                ov_title = tmp / "S01_title.png"
                make_theatrical_overlay_png(ov_title, "", title_text=title_text, font_path=font_path)
                v_fc = (
                    f"[0:v]{grade}[bg];"
                    "[bg][1:v]overlay=0:0[withsub];"
                    f"[withsub][2:v]overlay=0:0:enable='between(t,0.2,3.7)'{fade_str}[vout]"
                )
                inputs = ["-i", str(raw_mp4), "-loop", "1", "-t", str(dur), "-i", str(ov_sub), "-loop", "1", "-t", str(dur), "-i", str(ov_title)]
                fb_idx = 3
            else:
                v_fc = f"[0:v]{grade}[bg];[bg][1:v]overlay=0:0{fade_str}[vout]"
                inputs = ["-i", str(raw_mp4), "-loop", "1", "-t", str(dur), "-i", str(ov_sub)]
                fb_idx = 2

            mean_vol = detect_mean_volume(raw_mp4)
            if mean_vol > -55.0:
                audio_fc = (
                    f"[0:a]aresample=44100,aformat=channel_layouts=stereo,"
                    f"loudnorm=I=-16:TP=-1.5:LRA=11,afade=t=in:st=0:d=0.15,afade=t=out:st={max(0.0, dur - 0.15):.2f}:d=0.15[aout]"
                )
                cmd = ["ffmpeg", "-y", *inputs]
            else:
                fb_wav = synthesize_fallback_audio(tmp, sid, dur, sub, s.get("subtitle_speaker", ""), voice_map)
                audio_fc = f"[{fb_idx}:a]aresample=44100,aformat=channel_layouts=stereo,afade=t=in:st=0:d=0.15,afade=t=out:st={max(0.0, dur - 0.15):.2f}:d=0.15[aout]"
                cmd = ["ffmpeg", "-y", *inputs, "-i", str(fb_wav)]

            seg_mp4 = tmp / f"{sid}_seg.mp4"
            cmd += [
                "-filter_complex", v_fc + ";" + audio_fc,
                "-map", "[vout]", "-map", "[aout]",
                "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-t", str(dur), str(seg_mp4),
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            segs.append(seg_mp4)
            print(f"[COMPOSE] Ready {sid} ({idx + 1}/{len(shots)})", flush=True)

        concat_txt = tmp / "concat.txt"
        concat_txt.write_text("\n".join(f"file '{p}'" for p in segs) + "\n", encoding="utf-8")
        merged = tmp / "merged.mp4"
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(merged)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(merged), "-i", str(amb_wav),
                "-filter_complex", "[0:a]volume=1.0[main];[1:a]volume=0.35[amb];[main][amb]amix=inputs=2:duration=first:normalize=0[aout]",
                "-map", "0:v:0", "-map", "[aout]",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out_mp4),
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )

        probe = subprocess.check_output(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate",
                "-of", "json", str(out_mp4),
            ]
        ).decode("utf-8")
        print("FINAL_1080P_MP4:", out_mp4)
        print(probe)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def run_dry_run(shots: list[dict], asset_map: dict[str, pathlib.Path], title_text: str, font_path: str | None):
    print("=== Running Reusable H3 Drama Pipeline Dry-Run ===")
    print(f"  [FONT] {font_path or 'Pillow default font'}")
    for key, p in asset_map.items():
        assert p.exists() and p.stat().st_size > 1000, f"Invalid asset {key}: {p}"
        print(f"  [ASSET OK] {key} -> {p.name} ({p.stat().st_size // 1024} KB)")

    dummy_ids = {k: f"dummy_{k}" for k in asset_map}
    for s in shots:
        payload = build_generate_payload(s, dummy_ids)
        assert "final_prompt" not in payload, f"{s['shot_id']} must not set final_prompt"
        assert payload["aspect"] == "16:9" and payload["resolution"] == "1080P"
        if payload["mode"] == "ref":
            img_refs = s.get("refs", [])
            mentions = [int(x) for x in re.findall(r"@Image(\d+)", payload["prompt"])]
            seen = []
            for m in mentions:
                if m not in seen:
                    seen.append(m)
            assert seen == list(range(1, len(img_refs) + 1)), f"{s['shot_id']} @Image order mismatch: {seen}"
            aud_refs = s.get("audio_refs", [])
            aud_mentions = [int(x) for x in re.findall(r"@Audio(\d+)", payload["prompt"])]
            aud_seen = []
            for m in aud_mentions:
                if m not in aud_seen:
                    aud_seen.append(m)
            assert aud_seen == list(range(1, len(aud_refs) + 1)), f"{s['shot_id']} @Audio order mismatch: {aud_seen}"
        print(f"  [PAYLOAD OK] {s['shot_id']} | mode={payload['mode']} | tray={len(payload['tray'])} | prompt_chars={len(payload['prompt'])}")

    tmp = pathlib.Path(tempfile.mkdtemp(prefix="h3_dry_ov_"))
    try:
        test_png = tmp / "overlay_test.png"
        sub = next((s.get("subtitle_zh", "") for s in shots if s.get("subtitle_zh")), "测试台词")
        make_theatrical_overlay_png(test_png, sub, title_text=title_text or "Series · EP01", font_path=font_path)
        im = Image.open(test_png)
        assert im.size == (1920, 1080)
        print(f"  [SUBTITLE OVERLAY OK] size={im.size}, bytes={test_png.stat().st_size}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("DRY_RUN_ALL_PASS")


def main():
    parser = argparse.ArgumentParser(description="MiniMax H3 1080P Short Drama Pipeline")
    parser.add_argument("--project-dir", required=True, help="Directory containing shots.json and ref_assets/")
    parser.add_argument("--tunnel", default="", help="H3 Toybox Cloudflare tunnel URL")
    parser.add_argument("--only-shot", default="", help="Render only one shot ID (e.g. S02)")
    parser.add_argument("--compose-only", action="store_true", help="Re-compose final 1080P MP4 from local clips")
    parser.add_argument("--title", default="", help="Optional opening title shown on top-left of shot 1")
    parser.add_argument("--output", default="", help="Optional custom output MP4 path")
    parser.add_argument("--font", default="", help="Optional custom TTF/TTC font file path for subtitles")
    parser.add_argument("--voice-map", default="", help="Optional JSON mapping speaker -> [voice, rate] for macOS fallback")
    parser.add_argument("--dry-run", action="store_true", help="Validate assets, payloads, and overlays offline")
    args = parser.parse_args()

    project_dir = pathlib.Path(args.project_dir).resolve()
    shots_file = resolve_shots_file(project_dir)
    shots = json.loads(shots_file.read_text(encoding="utf-8"))
    asset_map = resolve_ref_assets(project_dir, shots)
    font_path = resolve_font_path(args.font)
    voice_map = load_voice_map(args.voice_map)

    if args.dry_run:
        run_dry_run(shots, asset_map, args.title, font_path)
        return

    out_mp4 = pathlib.Path(args.output) if args.output else (project_dir / f"{project_dir.name}_h3_1080p_master.mp4")

    if not args.compose_only:
        if not args.tunnel:
            raise SystemExit("Error: --tunnel is required unless --dry-run or --compose-only is set.")
        clips_dir = project_dir / "clips"
        clips_dir.mkdir(parents=True, exist_ok=True)
        asset_ids = {k: upload_asset(args.tunnel, p) for k, p in asset_map.items()}
        print("Uploaded reference assets:", asset_ids, flush=True)

        target_shots = [s for s in shots if not args.only_shot or s["shot_id"] == args.only_shot]
        assert target_shots, f"No shot matching {args.only_shot}"
        for s in target_shots:
            render_shot(args.tunnel, clips_dir, s, asset_ids)
        if args.only_shot:
            return

    compose_final(project_dir, shots, args.title, out_mp4, font_path=font_path, voice_map=voice_map)


if __name__ == "__main__":
    main()
