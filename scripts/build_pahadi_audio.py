"""Build Pahadi Gaon audio with Whisper-guided split, 0.7s breathing gaps,
25ms smooth fades, horror SFX mix, and Roman Hinglish caption alignment.
"""

from __future__ import annotations

import json
import math
import random
import shutil
import subprocess
import sys
from pathlib import Path

import whisper

ROOT = Path(__file__).resolve().parent.parent
PROJ_DIR = ROOT / "projects" / "pahadi_gaon"
AUDIO_DIR = PROJ_DIR / "audio"
PLAN_PATH = PROJ_DIR / "story_plan.json"

sys.path.insert(0, str(ROOT / "scripts"))
from sfx_engine import gen_horror_sfx  # noqa: E402
from tts_engine import SR, find_ffmpeg, mp3_to_pcm_samples, trim_silence, write_wav  # noqa: E402

KABIR_SRC = Path(
    r"C:\Users\Adarsh\.gemini\antigravity\brain\3bbf8b8c-6aa9-4a3e-a53f-f4671a149d02\browser_sandbox\downloads\ElevenLabs_2026-12-13T10_54_47_Bunty_-_Shaky_male_tone_pvc_s50_sim75_v4.mp3"
)
MEERA_SRC = Path(
    r"C:\Users\Adarsh\.gemini\antigravity\brain\3bbf8b8c-6aa9-4a3e-a53f-f4671a149d02\browser_sandbox\downloads\ElevenLabs_2026-12-13T10_55_40_Prisha_-_Warm_Indian_Female_Narrator_pvc_s50_sim75_v4.mp3"
)


def apply_fade(samples: list[float], fade_ms: int = 25) -> list[float]:
    n_fade = min(len(samples) // 4, int(SR * (fade_ms / 1000.0)))
    out = list(samples)
    for i in range(n_fade):
        g = i / max(1, n_fade)
        out[i] *= g
        out[-1 - i] *= g
    return out


def split_by_whisper_ratios(mp3_path: Path, samples: list[float], texts: list[str], model) -> list[list[float]]:
    if len(texts) == 1:
        return [apply_fade(trim_silence(samples, thr=0.010))]
    res = model.transcribe(str(mp3_path), language="hi", word_timestamps=True, verbose=False)
    words = [
        {"w": w["word"].strip(), "s": float(w["start"]), "e": float(w["end"])}
        for seg in res.get("segments", [])
        for w in seg.get("words", [])
    ]
    if not words:
        step = len(samples) // len(texts)
        return [apply_fade(samples[k * step : (k + 1) * step]) for k in range(len(texts))]

    total_chars = sum(len(t) for t in texts)
    t0, t1 = words[0]["s"], words[-1]["e"]
    span = max(1.0, t1 - t0)
    candidates = [(0.5 * (words[i]["e"] + words[i + 1]["s"]), words[i + 1]["s"] - words[i]["e"]) for i in range(len(words) - 1)]

    cut_times = [0.0]
    cum = 0
    for idx in range(len(texts) - 1):
        cum += len(texts[idx])
        target_t = t0 + span * (cum / total_chars)
        best = min(candidates, key=lambda c: abs(c[0] - target_t) - min(c[1], 0.8) * 1.4)
        cut_times.append(max(cut_times[-1] + 0.5, best[0]))
    cut_times.append(len(samples) / SR)

    parts = []
    for k in range(len(texts)):
        i0, i1 = int(cut_times[k] * SR), int(cut_times[k + 1] * SR)
        parts.append(apply_fade(trim_silence(samples[i0:i1], thr=0.010)))
    return parts


def gen_sfx(kind: str, dur: float = 1.0) -> list[float]:
    if kind == "door_knock":
        out = [0.0] * int(SR * 0.9)
        for off in [0.0, 0.24, 0.48]:
            s0 = int(off * SR)
            for j in range(int(0.14 * SR)):
                t = j / SR
                if s0 + j < len(out):
                    out[s0 + j] += math.exp(-t * 28) * 0.85 * math.sin(2 * math.pi * 125 * t)
        return out
    if kind == "door_slam":
        rng = random.Random(33)
        n = int(SR * 0.45)
        return [math.exp(-(i / SR) * 14) * (0.7 * math.sin(2 * math.pi * 75 * (i / SR)) + 0.3 * (rng.random() * 2 - 1)) for i in range(n)]
    if kind == "car_rumble":
        n = int(SR * 3.0)
        return [math.sin(math.pi * min((i / SR) / 3.0, 1.0)) * 0.28 * math.sin(2 * math.pi * 52 * (i / SR)) for i in range(n)]
    return gen_horror_sfx(kind, dur)


def align_hinglish(whisper_words: list[dict], scenes_meta: list[dict]) -> list[dict]:
    aligned = []
    for sc in scenes_meta:
        s0, s1 = sc["start"], sc["start"] + sc["duration"]
        win = [w for w in whisper_words if w["end"] > s0 + 0.02 and w["start"] < s1 - 0.02]
        hw = sc["hinglish"].split()
        if not hw:
            continue
        t_start = max(s0, win[0]["start"]) if win else s0
        t_end = min(s1, win[-1]["end"]) if win else (s1 - 0.35)
        span = max(0.3, t_end - t_start)
        weights = [max(2, len(x.strip(".,!?—"))) for x in hw]
        wsum = sum(weights)
        cur = t_start
        hot_set = set(sc.get("highlight", []))
        for word, wt in zip(hw, weights):
            d = span * (wt / wsum)
            aligned.append({
                "scene_id": sc["id"],
                "word": word,
                "start": round(cur, 3),
                "end": round(cur + d, 3),
                "hot": word.strip(".,!?—") in hot_set or word in hot_set,
            })
            cur += d
    return aligned


def main() -> None:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(KABIR_SRC, AUDIO_DIR / "kabir_raw.mp3")
    shutil.copy2(MEERA_SRC, AUDIO_DIR / "meera_raw.mp3")

    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    ffmpeg = find_ffmpeg()
    model = whisper.load_model("base")

    kabir_samples = mp3_to_pcm_samples(ffmpeg, AUDIO_DIR / "kabir_raw.mp3")
    meera_samples = mp3_to_pcm_samples(ffmpeg, AUDIO_DIR / "meera_raw.mp3")

    kabir_texts = [s["hindi_tts"] for s in plan["scenes"] if s["speaker"] == "kabir"]
    meera_texts = [s["hindi_tts"] for s in plan["scenes"] if s["speaker"] == "meera"]

    kabir_parts = split_by_whisper_ratios(AUDIO_DIR / "kabir_raw.mp3", kabir_samples, kabir_texts, model)
    meera_parts = split_by_whisper_ratios(AUDIO_DIR / "meera_raw.mp3", meera_samples, meera_texts, model)

    print("Kabir parts:", [round(len(p) / SR, 2) for p in kabir_parts])
    print("Meera parts:", [round(len(p) / SR, 2) for p in meera_parts])

    k_idx, m_idx = 0, 0
    master: list[float] = []
    sfx_events: list[tuple[float, str, float]] = []
    scenes_meta: list[dict] = []

    for sc in plan["scenes"]:
        if sc["speaker"] == "kabir":
            part = kabir_parts[k_idx]
            k_idx += 1
        else:
            part = meera_parts[m_idx]
            m_idx += 1

        st = len(master) / SR
        dur = len(part) / SR
        master.extend(part)
        # 0.70s breathing gap so voices never cut into each other
        gap = 0.70
        master.extend([0.0] * int(gap * SR))

        for sx in sc.get("sfx", []):
            sfx_events.append((st + sx["rel"], sx["kind"], sx["gain"]))

        scenes_meta.append({
            "id": sc["id"],
            "speaker": sc["speaker"],
            "start": round(st, 3),
            "duration": round(dur + gap, 3),
            "hinglish": sc["hinglish"],
            "highlight": sc["highlight"],
        })

    voice_wav = AUDIO_DIR / "voice_only.wav"
    write_wav(voice_wav, master)
    total_dur = round(len(master) / SR, 3)

    res = model.transcribe(str(voice_wav), language="hi", word_timestamps=True, verbose=False)
    ww = [
        {"word": w["word"].strip(), "start": float(w["start"]), "end": float(w["end"])}
        for seg in res.get("segments", [])
        for w in seg.get("words", [])
    ]
    aligned = align_hinglish(ww, scenes_meta)

    n = len(master)
    mixed = list(master)
    rng = random.Random(202)
    lp = 0.0
    for i in range(n):
        t = i / SR
        drone = 0.06 * math.sin(2 * math.pi * 44 * t) + 0.025 * math.sin(2 * math.pi * 66 * t)
        lp = 0.94 * lp + 0.06 * (rng.random() * 2 - 1)
        mixed[i] += drone + 0.04 * lp

    for abs_t, kind, gain in sfx_events:
        sfx = gen_sfx(kind)
        s_idx = int(abs_t * SR)
        for j, v in enumerate(sfx):
            pos = s_idx + j
            if 0 <= pos < n:
                mixed[pos] += v * gain

    peak = max((abs(x) for x in mixed), default=1.0)
    scale = 0.92 / max(peak, 0.01)
    mixed = [math.tanh(x * scale * 1.12) * 0.94 for x in mixed]

    raw_mix = AUDIO_DIR / "mixed_raw.wav"
    write_wav(raw_mix, mixed)
    final_wav = AUDIO_DIR / "audio_master.wav"
    subprocess.run(
        [ffmpeg, "-y", "-v", "error", "-i", str(raw_mix), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), str(final_wav)],
        check=True,
    )
    raw_mix.unlink(missing_ok=True)

    chunks = []
    by_sc: dict[str, list[dict]] = {}
    for w in aligned:
        by_sc.setdefault(w["scene_id"], []).append(w)
    for sc_id, wlist in by_sc.items():
        i = 0
        while i < len(wlist):
            grp = wlist[i : i + 4]
            c0, c1 = grp[0]["start"], grp[-1]["end"]
            if i + 4 < len(wlist):
                c1 = max(c1, wlist[i + 4]["start"] - 0.01)
            chunks.append({"start": round(c0, 3), "end": round(c1 + 0.06, 3), "words": grp})
            i += 4

    timeline = {
        "title": plan["title"],
        "total_duration": total_dur,
        "scenes": scenes_meta,
        "chunks": chunks,
        "audio_wav": str(final_wav),
    }
    (PROJ_DIR / "timeline.json").write_text(json.dumps(timeline, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {final_wav} & timeline.json ({total_dur:.2f}s, {len(chunks)} chunks)")


if __name__ == "__main__":
    main()
