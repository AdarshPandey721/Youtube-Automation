"""Generate a complete 2-minute Hindi horror story job (character sheets, 10s Omni 1.1 Flash scene prompts, and YouTube metadata)."""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.json"
HISTORY_PATH = ROOT / "history.json"
JOBS_DIR = ROOT / "jobs"

SYSTEM_PROMPT = """You are an expert Hindi horror YouTube storyteller and AI video director.
Create a complete, chilling, original 2-minute Hindi horror story designed for 12 clips of 10 seconds each (120 seconds total) using Google Flow (Nano Banana 2 character sheets + Omni 1.1 Flash 10s video clips).

Rules:
1. Visual style: Dark atmospheric 2D comic-illustrated / hand-drawn horror animation (inspired by Khooni Monday / Indian night horror: deep shadows, lantern light, moody blue/amber palette, expressive Indian characters).
2. Avoid repeating any topic in the used_topics list.
3. Keep characters to 2-3 main recurring characters so character reference sheets stay consistent.
4. Each 10-second scene prompt MUST be self-contained and explicitly specify:
   - Character(s) present & continuity
   - Visual action & camera motion (e.g., slow push-in, handheld pan)
   - Hindi Narration / Dialogue (written clearly in Romanized Hindi or Devanagari with exact voice tone, e.g., whispered, trembling, deep narrator)
   - Sound Design / SFX & Horror Ambience (e.g., crickets, creaking wood, thunder, tense low drone)
5. Output STRICT valid JSON only (no markdown fences) matching this exact schema:
{
  "topic": "Short English/Hinglish topic name",
  "title_hi": "Viral Hindi/Hinglish YouTube Title (max 70 chars)",
  "story_summary": "2-sentence summary",
  "characters": [
    {
      "name": "CHAR_NAME",
      "role": "protagonist / ghost / villager",
      "sheet_prompt": "Multi-angle character turnaround sheet (front, side, back, close-up) on plain white background, character name 'CHAR_NAME' at top, dark 2D comic-illustrated horror style, ..."
    }
  ],
  "scenes": [
    {
      "scene_number": 1,
      "characters_used": ["CHAR_NAME"],
      "omni_prompt": "2D dark comic horror animation, 16:9. [Visual & camera]. Narration (deep tense Hindi male voice): '...'. Sound design: ...",
      "hindi_narration": "Hindi narration line for captions/fallback TTS",
      "sfx_cue": "crickets, eerie wind"
    }
  ],
  "youtube": {
    "title": "Viral YouTube title with #HorrorStory #HindiHorror",
    "description": "Engaging 3-paragraph Hindi/Hinglish description + hashtags",
    "tags": ["hindi horror story", "bhootiya kahani", "animated horror", "khooni kahani"],
    "thumbnail_hook": "2-3 WORD HINDI/HINGLISH HOOK (e.g. RAAT 2 BAJE!)",
    "shorts_hooks": ["Part 1 Hook", "Part 2 Hook", "Part 3 Hook"]
  }
}"""


def load_json(path: Path, default: dict) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def call_gemini(api_key: str, model: str, user_prompt: str) -> dict:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": 0.9,
            "responseMimeType": "application/json",
        },
    }
    import time
    for attempt in range(4):
        resp = requests.post(url, json=payload, timeout=90)
        if resp.status_code in (429, 500, 502, 503, 504) and attempt < 3:
            time.sleep(3 * (attempt + 1))
            continue
        resp.raise_for_status()
        break
    data = resp.json()
    text = data["candidates"][0]["content"]["parts"][0]["text"]
    text = re.sub(r"^```json\s*|\s*```$", "", text.strip())
    return json.loads(text)


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return slug[:40] or "horror-story"


def write_job_bundle(project: dict) -> Path:
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    job_id = f"{stamp}_{slugify(project.get('topic', 'story'))}"
    job_dir = JOBS_DIR / job_id
    (job_dir / "clips").mkdir(parents=True, exist_ok=True)
    (job_dir / "characters").mkdir(parents=True, exist_ok=True)
    (job_dir / "renders").mkdir(parents=True, exist_ok=True)

    project["job_id"] = job_id
    save_json(job_dir / "project.json", project)

    # Also write an easy copy-paste reference sheet for Flow Agent Mode
    lines = [
        f"JOB: {job_id}",
        f"TITLE: {project['youtube']['title']}",
        "",
        "=== 1. CHARACTER SHEETS (Nano Banana 2 / Pro, 16:9) ===",
    ]
    for ch in project["characters"]:
        lines.append(f"\n[{ch['name']}]\n{ch['sheet_prompt']}")

    lines.append("\n\n=== 2. FLOW AGENT MODE PROMPT (Paste with character sheets) ===")
    lines.append(
        "I am giving you 12 video prompts for a 2-minute Hindi horror story. "
        "Generate all scenes in order using the uploaded character sheets for strict consistency. "
        "Use 16:9, x1, Omni 1.1 Flash."
    )
    lines.append("\n=== 3. SCENE PROMPTS (10s each) ===")
    for sc in project["scenes"]:
        lines.append(f"\nScene {sc['scene_number']} (Characters: {', '.join(sc.get('characters_used', []))}):\n{sc['omni_prompt']}")

    (job_dir / "prompts_for_flow.txt").write_text("\n".join(lines), encoding="utf-8")

    # Update history.json
    history = load_json(HISTORY_PATH, {"used_topics": []})
    topic = project.get("topic", "")
    if topic and topic not in history["used_topics"]:
        history["used_topics"].append(topic)
        save_json(HISTORY_PATH, history)

    return job_dir


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", default="auto", help="Horror topic or 'auto'")
    ap.add_argument("--scenes", type=int, default=12, help="Number of 10s scenes (default 12 = 2 mins)")
    ap.add_argument("--from-json", help="Load pre-authored project JSON instead of calling Gemini API")
    args = ap.parse_args()

    cfg = load_json(CONFIG_PATH, {})
    if args.from_json:
        project = json.loads(Path(args.from_json).read_text(encoding="utf-8"))
    else:
        api_key = os.environ.get("GEMINI_API_KEY") or cfg.get("gemini_api_key", "")
        if not api_key:
            raise SystemExit(
                "Missing Gemini API key! Set 'gemini_api_key' in config.json or GEMINI_API_KEY env var, "
                "or pass --from-json <file>."
            )
        history = load_json(HISTORY_PATH, {"used_topics": []})
        used = ", ".join(history.get("used_topics", [])[-30:]) or "none"
        topic_req = (
            "Pick a fresh, chilling Indian horror story topic (e.g., haunted highway, cursed village well, "
            "2 AM railway station, abandoned haveli, tantrik mirror)."
            if args.topic == "auto"
            else f"Topic: {args.topic}"
        )
        prompt = (
            f"{topic_req}\n"
            f"Generate exactly {args.scenes} scenes (10 seconds each).\n"
            f"Do NOT repeat any of these previously used topics: {used}."
        )
        project = call_gemini(api_key, cfg.get("gemini_model", "gemini-2.5-flash"), prompt)

    job_dir = write_job_bundle(project)
    print(f"Created job: {job_dir}")
    print(f"Next: run 'python scripts/bridge_server.py --job {job_dir}' or open {job_dir / 'prompts_for_flow.txt'}")


if __name__ == "__main__":
    main()
