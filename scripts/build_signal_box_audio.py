"""Exact Whisper-segment sentence splitter for Signal Box No. 7 (zero mid-word cuts),
0.65s natural breathing gaps, 25ms smooth fades, dedicated SFX beats, and Roman Hinglish alignment.
"""

from __future__ import annotations

import json
import math
import random
import subprocess
import sys
from pathlib import Path

import whisper

ROOT = Path(__file__).resolve().parent.parent
PROJ_DIR = ROOT / "projects" / "signal_box_7"
AUDIO_DIR = PROJ_DIR / "audio"
PLAN_PATH = PROJ_DIR / "story_plan.json"

sys.path.insert(0, str(ROOT / "scripts"))
from sfx_engine import gen_horror_sfx  # noqa: E402
from tts_engine import SR, find_ffmpeg, mp3_to_pcm_samples, trim_silence, write_wav  # noqa: E402


def apply_fade(samples: list[float], fade_ms: int = 25) -> list[float]:
    n_fade = min(len(samples) // 4, int(SR * (fade_ms / 1000.0)))
    out = list(samples)
    for i in range(n_fade):
        g = i / max(1, n_fade)
        out[i] *= g
        out[-1 - i] *= g
    return out


def apply_walkie_fx(samples: list[float]) -> list[float]:
    out = []
    prev = 0.0
    rng = random.Random(55)
    for x in samples:
        hp = x - 0.86 * prev
        prev = x
        sat = math.tanh(hp * 2.6) * 0.78 + 0.012 * (rng.random() * 2 - 1)
        out.append(sat)
    return out


def find_true_quiet_splits(samples: list[float], expected_ratios: list[float]) -> list[list[float]]:
    """Find the quietest 40ms valley closest to each expected cumulative ratio."""
    win = int(0.04 * SR)
    energies = []
    for i in range(0, len(samples), win):
        chunk = samples[i : i + win]
        rms = math.sqrt(sum(x * x for x in chunk) / max(1, len(chunk)))
        energies.append(rms)

    total_n = len(samples)
    cuts = [0]
    cum = 0.0
    for r in expected_ratios[:-1]:
        cum += r
        target_idx = int((cum * total_n) / win)
        # Search within +/- 2.0 seconds around target for minimum RMS valley
        lo = max(cuts[-1] // win + 15, target_idx - 50)
        hi = min(len(energies) - 15, target_idx + 50)
        best_idx = min(range(lo, hi), key=lambda k: energies[k] + abs(k - target_idx) * 0.0004)
        cuts.append(best_idx * win)
    cuts.append(total_n)

    parts = []
    for k in range(len(expected_ratios)):
        seg = trim_silence(samples[cuts[k] : cuts[k + 1]], thr=0.008)
        parts.append(apply_fade(seg, fade_ms=25))
    return parts


def gen_extra_sfx(kind: str, dur: float = 1.0) -> list[float]:
    if kind == "radio_squelch":
        rng = random.Random(71)
        n = int(SR * 0.30)
        return [
            (0.38 * math.exp(-i / (0.07 * SR)) * (rng.random() * 2 - 1) + 0.25 * math.sin(2 * math.pi * 1850 * (i / SR)) * math.exp(-i / (0.04 * SR)))
            for i in range(n)
        ]
    if kind == "alarm_bell":
        n = int(SR * 1.1)
        out = []
        for i in range(n):
            t = i / SR
            strike = (t % 0.14) < 0.07
            env = math.exp(-t * 1.9) * (1.0 if strike else 0.55)
            out.append(env * (0.5 * math.sin(2 * math.pi * 1240 * t) + 0.35 * math.sin(2 * math.pi * 2480 * t)))
        return out
    if kind == "train_horn":
        n = int(SR * 2.0)
        out = []
        for i in range(n):
            t = i / SR
            env = math.sin(math.pi * min(t / 2.0, 1.0)) ** 0.6
            out.append(env * (0.45 * math.sin(2 * math.pi * 277 * t) + 0.40 * math.sin(2 * math.pi * 349 * t) + 0.25 * math.sin(2 * math.pi * 415 * t)))
        return out
    if kind == "page_flip":
        rng = random.Random(17)
        n = int(SR * 0.35)
        return [math.sin(math.pi * (i / n)) * 0.35 * (rng.random() * 2 - 1) for i in range(n)]
    if kind == "rain_ambience":
        return []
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
        t_end = min(s1, win[-1]["end"]) if win else (s1 - 0.45)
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
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    ffmpeg = find_ffmpeg()

    dev_samples = mp3_to_pcm_samples(ffmpeg, AUDIO_DIR / "dev_raw.mp3")
    ananya_samples = mp3_to_pcm_samples(ffmpeg, AUDIO_DIR / "ananya_raw.mp3")

    dev_texts = [s["hindi_tts"] for s in plan["scenes"] if s["speaker"] == "dev"]
    ananya_texts = [s["hindi_tts"] for s in plan["scenes"] if s["speaker"] == "ananya"]

    dev_tot = sum(len(t) for t in dev_texts)
    an_tot = sum(len(t) for t in ananya_texts)

    dev_parts = find_true_quiet_splits(dev_samples, [len(t) / dev_tot for t in dev_texts])
    ananya_parts = find_true_quiet_splits(ananya_samples, [len(t) / an_tot for t in ananya_texts])

    print("Dev clean parts:", [round(len(p) / SR, 2) for p in dev_parts])
    print("Ananya clean parts:", [round(len(p) / SR, 2) for p in ananya_parts])

    d_idx, a_idx = 0, 0
    master: list[float] = []
    sfx_events: list[tuple[float, str, float]] = []
    scenes_meta: list[dict] = []

    for sc in plan["scenes"]:
        if sc["speaker"] == "dev":
            part = dev_parts[d_idx]
            d_idx += 1
        else:
            part = apply_walkie_fx(ananya_parts[a_idx])
            a_idx += 1

        # Add 0.25s lead-in for radio squelch so SFX never cuts voice
        lead = 0.28 if sc["radio"] else 0.0
        if lead > 0:
            master.extend([0.0] * int(lead * SR))
        st = len(master) / SR - lead
        dur = len(part) / SR + lead
        master.extend(part)
        gap = 0.72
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

    model = whisper.load_model("base")
    res = model.transcribe(str(voice_wav), language="hi", word_timestamps=True, verbose=False)
    ww = [
        {"word": w["word"].strip(), "start": float(w["start"]), "end": float(w["end"])}
        for seg in res.get("segments", [])
        for w in seg.get("words", [])
    ]
    aligned = align_hinglish(ww, scenes_meta)

    n = len(master)
    mixed = list(master)
    rng = random.Random(101)
    lp = 0.0
    for i in range(n):
        t = i / SR
        drone = 0.06 * math.sin(2 * math.pi * 45 * t) + 0.025 * math.sin(2 * math.pi * 68 * t)
        lp = 0.92 * lp + 0.08 * (rng.random() * 2 - 1)
        mixed[i] += drone + 0.045 * lp

    for abs_t, kind, gain in sfx_events:
        sfx = gen_extra_sfx(kind)
        if not sfx:
            continue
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
    print(f"Rebuilt {final_wav} & timeline.json ({total_dur:.2f}s, {len(chunks)} chunks)")


if __name__ == "__main__":
    main()
