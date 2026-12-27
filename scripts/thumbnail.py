"""Generate a high-CTR 1280x720 horror thumbnail from the rendered video + project.json hook."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFont


def generate_thumbnail(ffmpeg: str, video_path: Path, job_dir: Path) -> Path:
    renders_dir = job_dir / "renders"
    raw_frame = renders_dir / "_thumb_raw.jpg"
    thumb_out = renders_dir / "thumbnail.jpg"

    # Extract frame at ~12 seconds (dramatic early scene)
    subprocess.run(
        [ffmpeg, "-y", "-ss", "12", "-i", str(video_path), "-frames:v", "1", str(raw_frame)],
        check=True,
    )

    project = json.loads((job_dir / "project.json").read_text(encoding="utf-8"))
    hook = project.get("youtube", {}).get("thumbnail_hook", "RAAT 2 BAJE!").upper()

    img = Image.open(raw_frame).convert("RGB").resize((1280, 720))
    img = ImageEnhance.Contrast(img).enhance(1.25)
    img = ImageEnhance.Brightness(img).enhance(0.85)

    # Dark bottom gradient for readable hook text
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw_ov = ImageDraw.Draw(overlay)
    for y in range(420, 720):
        alpha = int(((y - 420) / 300) * 210)
        draw_ov.line([(0, y), (1280, y)], fill=(10, 0, 0, alpha))

    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(img)

    try:
        font = ImageFont.truetype("C:/Windows/Fonts/impact.ttf", 96)
    except OSError:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), hook, font=font)
    tw = bbox[2] - bbox[0]
    x = max(40, (1280 - tw) // 2)
    y = 560

    # Black outline + bright yellow/red horror text
    for dx in (-4, 0, 4):
        for dy in (-4, 0, 4):
            draw.text((x + dx, y + dy), hook, font=font, fill=(0, 0, 0))
    draw.text((x, y), hook, font=font, fill=(255, 220, 40))

    img.save(thumb_out, quality=95)
    raw_frame.unlink(missing_ok=True)
    print(f"Thumbnail generated: {thumb_out}")
    return thumb_out


if __name__ == "__main__":
    from assemble import find_ffmpeg
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", required=True)
    args = ap.parse_args()
    jd = Path(args.job).resolve()
    generate_thumbnail(find_ffmpeg(), jd / "renders" / "full_story.mp4", jd)
