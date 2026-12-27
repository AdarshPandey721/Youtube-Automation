"""Assemble Flow 10s clips into 1 full 16:9 Hindi horror video + auto-cut 9:16 Shorts + watermark branding."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.json"


def find_ffmpeg() -> str:
    sys_ff = shutil.which("ffmpeg")
    if sys_ff:
        return sys_ff
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise SystemExit("FFmpeg not found. Run setup_windows.ps1 or 'pip install imageio-ffmpeg'.")


def natural_key(p: Path) -> list:
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p.stem)]


def run(cmd: list[str]) -> None:
    print("RUN:", " ".join(cmd[:8]), "...")
    subprocess.run(cmd, check=True)


def get_duration(ffmpeg_bin: str, video_path: Path) -> float:
    res = subprocess.run(
        [ffmpeg_bin, "-i", str(video_path)],
        capture_output=True,
        text=True,
    )
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", res.stderr)
    if not m:
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def assemble_full_video(ffmpeg: str, job_dir: Path, cfg: dict) -> Path:
    clips_dir = job_dir / "clips"
    renders_dir = job_dir / "renders"
    renders_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir = job_dir / "_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    clips = sorted(
        [p for p in clips_dir.iterdir() if p.suffix.lower() in {".mp4", ".mov", ".webm"}],
        key=natural_key,
    )
    if not clips:
        raise SystemExit(f"No video clips found in {clips_dir}")

    watermark = cfg.get("watermark_text", "@RaatKaSaaya").replace(":", "\\:")
    norm_clips = []
    for idx, clip in enumerate(clips, start=1):
        out_c = tmp_dir / f"norm_{idx:03d}.mp4"
        # Normalize to 1920x1080 30fps, stereo 44.1kHz, loudnorm, and cover bottom-right Gemini watermark
        vf = (
            "scale=1920:1080:force_original_aspect_ratio=decrease,"
            "pad=1920:1080:(ow-iw)/2:(oh-ih)/2:black,"
            "fps=30,format=yuv420p,"
            "drawbox=x=1660:y=990:w=245:h=72:color=black@0.85:t=fill,"
            f"drawtext=text='{watermark}':fontcolor=white:fontsize=26:x=1678:y=1014"
        )
        run([
            ffmpeg, "-y", "-i", str(clip),
            "-vf", vf,
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100",
            "-c:v", "libx264", "-preset", "fast", "-crf", "20",
            "-c:a", "aac", "-b:a", "192k", "-ac", "2",
            str(out_c),
        ])
        norm_clips.append(out_c)

    concat_file = tmp_dir / "concat.txt"
    concat_file.write_text(
        "\n".join(f"file '{p.as_posix()}'" for p in norm_clips),
        encoding="utf-8",
    )

    full_out = renders_dir / "full_story.mp4"
    run([
        ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
        "-c", "copy",
        str(full_out),
    ])

    # Optional subtle BGM mix if assets/bgm/*.mp3 exists
    bgm_files = list((ROOT / "assets" / "bgm").glob("*.mp3")) if (ROOT / "assets" / "bgm").exists() else []
    if bgm_files:
        mixed_out = renders_dir / "full_story_bgm.mp4"
        run([
            ffmpeg, "-y", "-i", str(full_out), "-stream_loop", "-1", "-i", str(bgm_files[0]),
            "-filter_complex", "[1:a]volume=0.14[bgm];[0:a][bgm]amix=inputs=2:duration=first:dropout_transition=2[a]",
            "-map", "0:v", "-map", "[a]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            str(mixed_out),
        ])
        mixed_out.replace(full_out)

    shutil.rmtree(tmp_dir, ignore_errors=True)
    print(f"Full story rendered: {full_out}")
    return full_out


def cut_shorts(ffmpeg: str, full_video: Path, job_dir: Path, cfg: dict) -> list[Path]:
    renders_dir = job_dir / "renders"
    total_dur = get_duration(ffmpeg, full_video)
    count = int(cfg.get("shorts_count", 3))
    short_dur = int(cfg.get("shorts_duration_seconds", 40))
    if total_dur <= 5:
        return []

    step = min(short_dur, total_dur / max(count, 1))
    shorts = []
    for i in range(count):
        start = i * step
        if start >= total_dur - 3:
            break
        dur = min(short_dur, total_dur - start)
        out_short = renders_dir / f"short_{i + 1}.mp4"
        # Blurred 9:16 vertical background + centered 16:9 story + Part badge
        vf = (
            "split[bg][fg];"
            "[bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=25:8[bgb];"
            "[fg]scale=1080:-2[fgb];"
            "[bgb][fgb]overlay=(W-w)/2:(H-h)/2,"
            f"drawtext=text='PART {i + 1}':fontcolor=yellow:fontsize=64:box=1:boxcolor=black@0.7:boxborderw=18:x=(w-text_w)/2:y=240"
        )
        run([
            ffmpeg, "-y", "-ss", f"{start:.2f}", "-t", f"{dur:.2f}", "-i", str(full_video),
            "-vf", vf,
            "-c:v", "libx264", "-preset", "fast", "-crf", "21",
            "-c:a", "aac", "-b:a", "160k",
            str(out_short),
        ])
        shorts.append(out_short)
        print(f"Short rendered: {out_short}")
    return shorts


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", required=True, help="Path to jobs/<job_id>")
    args = ap.parse_args()

    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    job_dir = Path(args.job).resolve()
    ffmpeg = find_ffmpeg()

    full_video = assemble_full_video(ffmpeg, job_dir, cfg)
    cut_shorts(ffmpeg, full_video, job_dir, cfg)

    # Also generate thumbnail
    from thumbnail import generate_thumbnail
    generate_thumbnail(ffmpeg, full_video, job_dir)


if __name__ == "__main__":
    main()
