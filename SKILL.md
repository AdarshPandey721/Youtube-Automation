---
name: bhootiya-files-horror-studio
description: Portable end-to-end Hindi Horror YouTube Automation Skill for @BhootiyaFiles (works on Antigravity, Claude Code, Codex, and Gemini CLI). Supports 3 production modes — Option 1 (100% Auto Local 2D PyCairo + Eleven v4 + Whisper), Option 2 (Gemini Web Prompt-Pack -> Auto Watermark, Shorts Split & YouTube Upload), and Option 3 (Google Flow MCP 2D Anime Horror).
---

# Bhootiya Files — Hindi Horror Studio Skill

Use this skill whenever the user wants to ideate, script, voice, animate, package, or upload **Hindi/Hinglish 2D horror story videos (2–3 min `16:9` full stories + `9:16` cliffhanger Shorts)** for YouTube.

---

## Interactive 2-Prompt Flow (Keep Interaction Minimal)

1. **Prompt 1 — Mode & Ideas:**
   Ask the user once:
   - Which mode to use: **Option 1 (Full Auto Local)**, **Option 2 (Gemini Web Prompt-Pack + Auto Packaging)**, or **Option 3 (Google Flow MCP)**?
   - Whether they want to give **4–5 story ideas**, or have the agent propose **4–5 viral Hindi horror ideas**.
2. **Autonomous Production** (no unnecessary interruptions in between).
3. **Prompt 2 — Upload Confirmation:**
   Show all generated previews (`16:9` full video + `Part 1..N` Shorts + thumbnail + SEO title/tags) and ask which ones to upload (`Public` / `Unlisted` / `Scheduled`).

---

## Production Modes

### Option 1: 100% Auto Local Engine (`PyCairo` + `Eleven v4` + `Whisper`)
1. **Dual Script:**
   - **Devanagari Hindi** with acting tags (`[whisper]`, `[trembling]`, `[inhales deeply]`) and Male/Female speaker turns for TTS.
   - **Roman Hinglish** (`1–4` words per beat) for on-screen pill captions (zero broken matras).
2. **Voiceover:**
   - **Primary:** Browser agent on signed-in `elevenlabs.io` (`Eleven v4`, e.g. `Bunty - Shaky male tone` + `Prisha` female Hindi) -> download `.mp3`.
   - **Fallback:** `gemini-2.5-flash-preview-tts` (Multi-Speaker + key rotation). Never use robotic Edge-TTS.
   - Split cleanly at quiet valleys with `0.72s` breathing gaps + `25ms` fades; mix `sfx_engine.py` + `assets/sfx_library/` and normalize to `-14 LUFS`.
3. **Word-Synced Captions:** Run `openai-whisper` (`base`) to get exact word timestamps.
4. **Fast Cached 2D Render (`scripts/horror_engine.py`):**
   - Pre-cache static room/sky/vignette Cairo surfaces (`make_cached`) while keeping rain, trains/cars, swinging lanterns, lip-sync, and particles animated at **30fps `1920x1080`**.
   - Use **16–20 micro-shots** (1 dedicated visual every 3–5 seconds matching the exact spoken line).
   - **No A/B quiz** in the main `16:9` 2–3 min story — deliver a complete ending.
5. **Shorts Cut (`9:16`):**
   - 2-min video -> **Part 1 & Part 2** | 3-min video -> **Part 1–4**.
   - Fast dark pad layout (`scale=1080:608,pad=1080:1920:0:656:color=#07090F`, no slow `boxblur`), ending on a natural cliffhanger.

### Option 2: Gemini Web Hybrid (Prompt-Pack -> Auto Shorts + Watermark + Upload)
1. **First-Time / New Google Account Setup:** Give the user `horror2d_skill.zip` (included in this repo) and tell them to upload it to their **Gemini Web (`gemini.google.com`) Task / Skill section** (or attach it in a new Gemini chat with the import instruction inside `README_IMPORT.txt`) so `/horror2d` (`@horror2d`) is installed on their Google account.
2. Agent generates **4–5 complete copy-paste Gemini prompt packs** (using `references/gemini_web_prompt_template.md`, prefixed with `/horror2d` or `@horror2d`) with full story, dialogues, props, and 2–3 min `16:9` render instructions.
3. User pastes them into Gemini Web (`Neon` / `Pro`) and saves the rendered `16:9` MP4s into `gemini_inbox/`.
4. Agent automatically processes every MP4 in `gemini_inbox/`:
   - Adds subtle `@BhootiyaFiles` watermark + end Subscribe CTA.
   - Cuts `Part 1..N` cliffhanger `9:16` Shorts (`2` parts for ~2 min, `4` parts for ~3 min).
   - Generates high-CTR thumbnails (`scripts/thumbnail.py`) + viral Hindi/Hinglish SEO Title, Description, Tags.
   - Uploads to YouTube (`scripts/upload.py`) after final user confirmation.

### Option 3: Google Flow MCP (`flow-mcp`)
- Run `python scripts/bootstrap.py --with-flow-mcp` (auto-installs `GTAI-1/flow-mcp` via git/npm or `gflow-cli` fallback), then generate 2D anime/cinematic horror clips with a locked Character Sheet and overlay continuous Hindi narration (`Eleven v4`) + SFX + `Whisper` pill captions + `FFmpeg` Shorts split.

---

## Setup (New Machine / Other Agent — Zero Manual Copy-Paste)
Run automatically based on the mode chosen in **Prompt 1**:
- **Option 2 (Gemini Web Hybrid):** `python scripts/bootstrap.py` *(installs Python deps + FFmpeg + `config.json`)*
- **Option 1 (Full Auto Local):** `python scripts/bootstrap.py --full-sfx` *(also downloads the full `250 MB` / `1,002`-file audio library from `kaomei/stickman-video-director`)*
- **Option 3 (Flow MCP):** `python scripts/bootstrap.py --full-sfx --with-flow-mcp` *(also installs `GTAI-1/flow-mcp` / `gflow-cli`)*

Then ask the user for any missing API keys (`config.json`) and YouTube OAuth `client_secret.json`.
