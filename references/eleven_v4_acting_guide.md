# Eleven v4 Hindi Horror Acting Tag Guide

When generating Male + Female Hindi audio on `elevenlabs.io` (`Model: Eleven v4`):

- **Recommended Male Voices:** `Bunty - Shaky male tone`, `Bunty - Emotional Drama Hero`
- **Recommended Female Voices:** `Prisha - Warm Indian Female Narrator` (apply walkie-talkie/radio bandpass when on phone/intercom)
- **Inline Acting Tags (`Eleven v4`):**
  - `[whisper]` — eerie narration, secrets, late-night tension
  - `[trembling]` — panic, fear, final warning
  - `[inhales deeply]` — sharp breath right before a scary reveal
- **Clean Splitting Rule:** Always place `...` pauses between scenes, and split on quiet RMS valleys with `0.70s` gaps + `25ms` fade-in/out so no word ever clips.
