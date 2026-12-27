# 👻 Bhootiya Files — Hindi Horror Video & YouTube Automation Studio

[![Portable Skill](https://img.shields.io/badge/Agent%20Skill-Antigravity%20%7C%20Claude%20%7C%20Codex%20%7C%20Gemini-blueviolet)](#quickstart)
[![Engine](https://img.shields.io/badge/2D%20Engine-PyCairo%2030fps%201080p-red)](#production-modes)
[![Audio](https://img.shields.io/badge/Voice-Eleven%20v4%20%2B%20Whisper%20Sync-orange)](#production-modes)
[![Output](https://img.shields.io/badge/Format-16%3A9%20Full%20%2B%209%3A16%20Shorts-success)](#visual-previews)

> End-to-end **Hindi/Hinglish 2D Horror Story Automation Skill** for YouTube (`16:9` 2–3 min full stories + `9:16` zoomed cliffhanger Shorts + high-CTR thumbnails + scheduled YouTube upload).

---

## Visual Previews

| `16:9` Full Story (`1920x1080 @ 30fps`) | `9:16` Zoomed Cliffhanger Short (`1080x1920`) |
| :---: | :---: |
| ![16:9 Horror Story Preview](assets/previews/preview_16_9_landscape.jpg) | ![9:16 Zoomed Short Preview](assets/previews/preview_9_16_short.jpg) |
| *Custom 2D dark-vector scenes, rain/lantern FX, Roman Hinglish pill captions, `@BhootiyaFiles` badge* | *Center-zoomed `4:3 → 9:16` framing, Whisper-aligned cliffhanger cuts, Part banner & CTA* |

---

## Pipeline Architecture

```mermaid
flowchart LR
    A["Story Idea (2-Prompt Flow)"] --> B{"Choose Mode"}
    B -->|"Option 1: Full Auto Local"| C["PyCairo 2D Engine + Eleven v4 + Whisper"]
    B -->|"Option 2: Gemini Web Hybrid"| D["Gemini Prompt-Pack -> gemini_inbox/"]
    C --> E["FFmpeg Packaging"]
    D --> E
    E --> F["16:9 Watermarked + -14 LUFS"]
    E --> G["3-4x Zoomed 9:16 Cliffhanger Shorts"]
    E --> H["1280x720 High-CTR Thumbnail"]
    F & G & H --> I["YouTube Data API v3 Scheduled Upload"]
```

---

## Production Modes

### Option 1 — 100% Auto Local Engine (`PyCairo` + `Eleven v4` + `Whisper`)
- **Dual-Script System:** Devanagari Hindi with acting tags (`[whisper]`, `[trembling]`, `[inhales deeply]`) for Male/Female TTS + Roman Hinglish (`1–4` words/beat) for crisp on-screen pill captions.
- **Voiceover:** Browser-automated `Eleven v4` on `elevenlabs.io` (`Bunty` / `Prisha` Hindi acting voices) with `gemini-2.5-flash-preview-tts` fallback + `1,000+` SFX library (`-14 LUFS` normalized).
- **Fast Cached 2D Vector Render (`scripts/horror_engine.py`):** Pre-cached backgrounds (`make_cached`) + live rain, trains/cars, swinging lanterns, lip-sync, and 18–22 micro-shots at `1920x1080 @ 30fps`.

### Option 2 — Gemini Web Hybrid (Prompt-Pack → Auto Shorts & Upload)
- **One-Time Gemini Skill Setup:** Repo includes `horror2d_skill.zip` (`50 KB`) — when Option 2 is chosen on a new Google account, the agent hands this zip to the user to upload into **Gemini Web's Task / Skill section** (`@horror2d` / `/horror2d`).
- Agent outputs ready-to-paste `/horror2d` Gemini Web prompt-packs (`references/gemini_web_prompt_template.md`) with a **0–3s Cold-Open Hook**, 18–22 micro-shots, and complete ending.
- Drop rendered `16:9` MP4s into `gemini_inbox/` → Agent runs Whisper transcription for zero-cut cliffhanger boundaries, adds `@BhootiyaFiles` watermark + Subscribe CTA, cuts **zoomed `4:3 → 9:16` Shorts**, generates `1280x720` thumbnails, writes Hindi/Hinglish SEO metadata, and schedules uploads via YouTube API.

### Option 3 — Google Flow MCP (`flow-mcp`)
- Generates 2D anime/cinematic horror clips with a locked Character Sheet, then overlays continuous Hindi narration, SFX, Whisper captions, and Shorts splitting.

---

## What Gets Installed & Quickstart

When you give this skill (`.zip` or GitHub repo URL) to an AI coding agent (**Antigravity, Claude Code, Codex, or Gemini CLI**), the agent reads `SKILL.md` and runs the **zero-manual-copy bootstrap**:

1. **One-Command Auto-Setup (Option 1 & 2):**
   ```bash
   python scripts/bootstrap.py
   ```
   Automatically installs Python dependencies (`pycairo`, `openai-whisper`, `torch`, `pillow`, `requests`, Google API client), installs/checks `FFmpeg`, synthesizes starter horror SFX WAVs into `assets/sfx_library/` (so Option 1 works out-of-the-box without copying a `250 MB` folder), and creates `config.json`.
2. **Optional Flow MCP (Option 3):**
   ```bash
   python scripts/bootstrap.py --with-flow-mcp
   ```
   Automatically clones & builds `GTAI-1/flow-mcp` (or installs `gflow-cli` fallback).
3. **Credentials (Zero keys are stored in this repo):**
   - Fill in your Gemini / ElevenLabs keys in `config.json` and place Google Cloud OAuth `client_secret.json` in the project root.

---

## Repository Structure

```text
bhootiya-files-horror-studio/
├── SKILL.md                          # Agent instructions (Option 1, 2, 3 workflows)
├── README.md                         # Project overview & previews
├── horror2d_skill.zip                # Portable Gemini Web Task/Skill zip (@horror2d) for Option 2
├── config.example.json               # Safe template for API keys & schedule
├── .gitignore                        # Excludes secrets, tokens, heavy binaries & MP4s
├── assets/
│   ├── fonts/                        # Anton, ArchivoBlack, Caveat, NotoSans, Nunito
│   └── previews/                     # Sample 16:9 & 9:16 output frames
├── references/
│   ├── eleven_v4_acting_guide.md     # Acting tags & Hindi voice casting guide
│   └── gemini_web_prompt_template.md # Option 2 copy-paste prompt template
└── scripts/
    ├── horror_engine.py              # Pure 2D PyCairo vector & puppet engine
    ├── helper.js                     # Scene & caption helper utilities
    ├── story_gen.py                  # Dual-script generator
    ├── tts_engine.py                 # TTS + breath-gap splitter
    ├── sfx_engine.py                 # SFX layering & -14 LUFS loudness mix
    ├── assemble.py                   # Clip assembly & Shorts cutter
    ├── thumbnail.py                  # High-CTR 1280x720 horror thumbnail maker
    └── upload.py                     # YouTube Data API v3 scheduled uploader
```

---

## Disclaimer
Zero API keys, OAuth credentials, or generated `.mp4` files are included in this repository. All stories are original/adapted fictional horror narratives.
