# Option 2 — Gemini Web Copy-Paste Prompt Template

Use this template when the user chooses **Option 2** (generating 2–3 min `16:9` horror videos in Gemini Web, then dropping the MP4s into `gemini_inbox/` for auto-watermarking, Shorts splitting, thumbnails, and YouTube upload).

Give the user one clean code block per story:

```text
Create a complete 2 to 3 minute 16:9 (1920x1080 @ 30fps) Hindi Horror 2D animated story video using horror_engine.py and helper.js.

Title: <STORY_TITLE>
Characters: <MALE_NAME> (Male), <FEMALE_NAME> (Female)

STRICT RULES:
1. Format: 16:9 Landscape (1920x1080), 2–3 minutes complete story. NO Option A/B quiz at the end — deliver a complete chilling ending.
2. Audio: Natural whispered/dramatic Indian Hindi Male + Female acting with inhale/exhale breath foley, horror ambience, and SFX. Zero mid-word cuts.
3. Visuals: 18–22 distinct micro-shots (1 new visual every 3–5 seconds matching the exact spoken line). Include exterior establishing shots, custom room/UI props (clocks, registers, CCTV, phones, vehicles), full-body characters, and zero bare-circle faces.
4. Captions: Clean Roman Hinglish pill-bar captions at bottom (white text + #FF4D2E active word + #FBBF24 keywords).

Story Outline:
- Act 1 (Setup): ...
- Act 2 (Rising Dread): ...
- Act 3 (Climax & Complete Ending): ...
```
