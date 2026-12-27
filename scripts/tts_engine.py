"""Continuous Multi-Speaker Hindi Audio + Lip-Sync Envelope + Procedural Horror SFX Engine.
Uses Gemini TTS (gemini-2.5-flash-preview-tts, free with Gemini API key + acting directions),
with ElevenLabs / Edge-TTS fallbacks.
"""

from __future__ import annotations

import asyncio
import base64
import json
import math
import os
import random
import shutil
import struct
import subprocess
import time
import wave
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.json"
SR = 24000
FPS = 24


def find_ffmpeg() -> str:
    sys_ff = shutil.which("ffmpeg")
    if sys_ff:
        return sys_ff
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def mp3_to_pcm_samples(ffmpeg: str, mp3_path: Path) -> list[float]:
    wav_tmp = mp3_path.with_suffix(".tmp.wav")
    subprocess.run(
        [ffmpeg, "-y", "-i", str(mp3_path), "-ar", str(SR), "-ac", "1", "-f", "s16le", str(wav_tmp)],
        capture_output=True,
        check=True,
    )
    raw = wav_tmp.read_bytes()
    wav_tmp.unlink(missing_ok=True)
    count = len(raw) // 2
    ints = struct.unpack(f"<{count}h", raw)
    return [v / 32768.0 for v in ints]


def raw_pcm16_to_samples(raw: bytes) -> list[float]:
    count = len(raw) // 2
    ints = struct.unpack(f"<{count}h", raw[: count * 2])
    return [v / 32768.0 for v in ints]


def trim_silence(samples: list[float], thr: float = 0.01) -> list[float]:
    n = len(samples)
    start = 0
    while start < n and abs(samples[start]) < thr:
        start += 1
    end = n - 1
    while end > start and abs(samples[end]) < thr:
        end -= 1
    pad_a = max(0, start - int(0.02 * SR))
    pad_b = min(n, end + int(0.05 * SR))
    return samples[pad_a:pad_b] if pad_b > pad_a else samples


def compute_mouth_envelope(samples: list[float], fps: int = FPS) -> list[float]:
    hop = max(1, SR // fps)
    env = []
    for i in range(0, len(samples), hop):
        chunk = samples[i : i + hop]
        if not chunk:
            continue
        rms = math.sqrt(sum(x * x for x in chunk) / len(chunk))
        env.append(round(min(1.0, rms * 5.2), 3))
    return env


def synth_gemini_tts(text: str, speaker: str, api_key: str) -> list[float] | None:
    if not api_key:
        return None
    profiles = {
        "narrator": ("Charon", "Speak in a deep, natural, suspenseful Indian Hindi horror storyteller voice:"),
        "protagonist": ("Puck", "Speak in a natural, tense, anxious young Indian male Hindi voice:"),
        "friend": ("Fenrir", "Speak in an urgent, scared young Indian male Hindi voice:"),
        "female": ("Kore", "Speak in a calm, slightly eerie Indian female Hindi voice:"),
        "ghost": ("Orus", "Speak in a slow, chilling, ominous whispered Indian Hindi voice:"),
    }
    voice_name, direction = profiles.get(speaker, profiles["narrator"])
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-tts:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": f"{direction} {text}"}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice_name}}},
        },
    }
    for attempt in range(3):
        try:
            r = requests.post(url, json=payload, timeout=45)
            if r.status_code == 200:
                for pt in r.json()["candidates"][0]["content"]["parts"]:
                    if "inlineData" in pt:
                        raw = base64.b64decode(pt["inlineData"]["data"])
                        return trim_silence(raw_pcm16_to_samples(raw))
            elif r.status_code in (429, 500, 503):
                time.sleep(2.5 * (attempt + 1))
                continue
            else:
                print(f"[Gemini TTS] {r.status_code}: {r.text[:160]}")
                return None
        except Exception as e:
            print(f"[Gemini TTS] error: {e}")
            time.sleep(2)
    return None


async def _edge_tts_async(text: str, out_mp3: Path, voice: str, rate: str, pitch: str) -> None:
    import edge_tts
    comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)
    await comm.save(str(out_mp3))


def synth_edge_tts(text: str, out_mp3: Path, speaker: str) -> None:
    presets = {
        "narrator": ("hi-IN-MadhurNeural", "-8%", "-6Hz"),
        "protagonist": ("hi-IN-MadhurNeural", "+0%", "+0Hz"),
        "friend": ("hi-IN-MadhurNeural", "+4%", "+5Hz"),
        "female": ("hi-IN-SwaraNeural", "+0%", "+0Hz"),
        "ghost": ("hi-IN-MadhurNeural", "-16%", "-14Hz"),
    }
    voice, rate, pitch = presets.get(speaker, presets["protagonist"])
    for attempt in range(4):
        try:
            asyncio.run(_edge_tts_async(text, out_mp3, voice, rate, pitch))
            time.sleep(0.6)
            return
        except Exception as e:
            if attempt == 3:
                raise
            print(f"[Edge-TTS] retry {attempt + 1}: {e}")
            time.sleep(2.0 * (attempt + 1))


def generate_sfx_samples(cue: str, dur_s: float) -> list[float]:
    n = int(dur_s * SR)
    buf = [0.0] * n
    cue = (cue or "").lower()

    if "ping" in cue or "message" in cue or "notification" in cue:
        for i in range(min(n, int(0.35 * SR))):
            t = i / SR
            env = math.exp(-t * 14.0)
            buf[i] += 0.35 * env * (math.sin(2 * math.pi * 1175 * t) + 0.5 * math.sin(2 * math.pi * 1760 * t))

    if "heartbeat" in cue or "pulse" in cue:
        for beat_t in (0.05, 0.32):
            idx0 = int(beat_t * SR)
            for j in range(int(0.18 * SR)):
                if idx0 + j < n:
                    t = j / SR
                    buf[idx0 + j] += 0.45 * math.exp(-t * 18.0) * math.sin(2 * math.pi * 58 * t)

    if "sting" in cue or "shock" in cue or "horror" in cue:
        for i in range(min(n, int(1.6 * SR))):
            t = i / SR
            env = math.exp(-t * 2.2)
            buf[i] += 0.25 * env * (math.sin(2 * math.pi * 110 * t) + math.sin(2 * math.pi * 116.5 * t) + 0.4 * math.sin(2 * math.pi * 622 * t))

    if "tick" in cue or "clock" in cue:
        t_step = 0.0
        while t_step < dur_s - 0.05:
            idx0 = int(t_step * SR)
            for j in range(int(0.03 * SR)):
                if idx0 + j < n:
                    t = j / SR
                    buf[idx0 + j] += 0.16 * math.exp(-t * 95.0) * math.sin(2 * math.pi * 2400 * t)
            t_step += 1.0

    rng = random.Random(42)
    lp = 0.0
    for i in range(n):
        t = i / SR
        drone = 0.045 * math.sin(2 * math.pi * 52 * t) + 0.025 * math.sin(2 * math.pi * 78 * t)
        lp = lp * 0.96 + (rng.uniform(-1, 1) * 0.04) * 0.04
        buf[i] += drone + lp
    return buf


def write_wav(path: Path, samples: list[float]) -> None:
    peak = max((abs(x) for x in samples), default=1.0)
    scale = 0.9 / max(peak, 1e-6)
    pcm = struct.pack(f"<{len(samples)}h", *(max(-32767, min(32767, int(x * scale * 32767))) for x in samples))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm)


def build_audio_timeline(job_dir: Path, edge_only: bool = False) -> Path:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    gemini_key = "" if edge_only else (os.environ.get("GEMINI_API_KEY") or cfg.get("gemini_api_key", "")).strip()

    story = json.loads((job_dir / "story.json").read_text(encoding="utf-8"))
    data_dir = job_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    ffmpeg = find_ffmpeg()

    lead_s = 0.45
    narration_pcm: list[float] = [0.0] * int(lead_s * SR)
    sfx_pcm: list[float] = generate_sfx_samples("drone", lead_s)
    cursor_s = lead_s
    timeline_lines = []

    for idx, line in enumerate(story["lines"]):
        speaker = line.get("speaker", "narrator")
        text = line["text"]

        pcm = synth_gemini_tts(text, speaker, gemini_key) if gemini_key else None
        if pcm is None:
            mp3_path = data_dir / f"line_{idx:03d}.mp3"
            synth_edge_tts(text, mp3_path, speaker)
            pcm = trim_silence(mp3_to_pcm_samples(ffmpeg, mp3_path))
            mp3_path.unlink(missing_ok=True)

        dur_s = len(pcm) / SR
        gap_s = float(line.get("gap", 0.35))
        env = compute_mouth_envelope(pcm, FPS)

        narration_pcm.extend(pcm)
        narration_pcm.extend([0.0] * int(gap_s * SR))
        sfx_pcm.extend(generate_sfx_samples(line.get("sfx", ""), dur_s + gap_s))

        timeline_lines.append({
            "index": idx,
            "speaker": speaker,
            "caption": line.get("caption", text),
            "start": round(cursor_s, 3),
            "end": round(cursor_s + dur_s, 3),
            "gap_end": round(cursor_s + dur_s + gap_s, 3),
            "shot": line.get("shot", "pyre_wide"),
            "action": line.get("action", "talk"),
            "phone": line.get("phone"),
            "sfx": line.get("sfx", ""),
            "mouth_env": env,
        })
        cursor_s += dur_s + gap_s
        print(f"Line {idx:02d} [{speaker:11s}] {timeline_lines[-1]['start']:5.2f}s-{timeline_lines[-1]['end']:5.2f}s | {line.get('caption', text)[:45]}")

    outro_s = 2.0
    narration_pcm.extend([0.0] * int(outro_s * SR))
    sfx_pcm.extend(generate_sfx_samples("sting", outro_s))
    total_dur = len(narration_pcm) / SR

    write_wav(data_dir / "narration.wav", narration_pcm)
    write_wav(data_dir / "sfx.wav", sfx_pcm)

    tl_path = data_dir / "timeline.json"
    tl_path.write_text(
        json.dumps({
            "title": story["title"],
            "aspect": story.get("aspect", "9:16"),
            "fps": FPS,
            "duration": round(total_dur, 3),
            "lines": timeline_lines,
            "poll": story.get("poll"),
        }, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"Audio & timeline ready: {total_dur:.2f}s -> {tl_path}")
    return tl_path


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", required=True)
    ap.add_argument("--edge-only", action="store_true")
    args = ap.parse_args()
    build_audio_timeline(Path(args.job).resolve(), edge_only=args.edge_only)
