"""Procedural + Library Horror SFX & Ambience Mixer for Bhootiya Files."""

from __future__ import annotations

import math
import random
from pathlib import Path

SR = 24000


def gen_horror_sfx(kind: str, duration: float = 1.0, sr: int = SR) -> list[float]:
    n = int(sr * duration)
    out = [0.0] * n
    if kind == "ping":
        for i in range(n):
            t = i / sr
            out[i] = math.exp(-t * 8.0) * (
                0.55 * math.sin(2 * math.pi * 1318 * t) + 0.35 * math.sin(2 * math.pi * 1975 * t)
            )
    elif kind == "beep":
        for i in range(n):
            t = i / sr
            out[i] = math.exp(-t * 14.0) * 0.6 * math.sin(2 * math.pi * 880 * t)
    elif kind == "chime":
        for i in range(n):
            t = i / sr
            f = 784.0 if t < 0.25 else 523.25
            tl = t if t < 0.25 else (t - 0.25)
            out[i] = math.exp(-tl * 5.0) * 0.5 * math.sin(2 * math.pi * f * tl)
    elif kind == "heartbeat":
        for i in range(n):
            t = i / sr
            b1 = math.exp(-((t - 0.08) ** 2) / 0.0012) * math.sin(2 * math.pi * 54 * t)
            b2 = 0.75 * math.exp(-((t - 0.30) ** 2) / 0.0012) * math.sin(2 * math.pi * 48 * t)
            out[i] = b1 + b2
    elif kind == "footstep":
        rng = random.Random(42)
        for i in range(n):
            t = i / sr
            thud = math.sin(2 * math.pi * (95 - 40 * min(t * 4, 1.0)) * t)
            out[i] = math.exp(-t * 18.0) * (0.8 * thud + (rng.random() * 2 - 1) * 0.25)
    elif kind == "static":
        rng = random.Random(99)
        for i in range(n):
            t = i / sr
            out[i] = math.sin(math.pi * min(t / duration, 1.0)) * (rng.random() * 2 - 1) * 0.35
    elif kind == "door_creak":
        for i in range(n):
            t = i / sr
            freq = 180 + 90 * math.sin(2 * math.pi * 3.5 * t)
            out[i] = math.sin(math.pi * min(t / duration, 1.0)) * 0.35 * (
                math.sin(2 * math.pi * freq * t) + 0.4 * math.sin(2 * math.pi * freq * 2.02 * t)
            )
    elif kind == "lift_rumble":
        rng = random.Random(7)
        for i in range(n):
            t = i / sr
            out[i] = math.sin(math.pi * min(t / duration, 1.0)) * (
                0.45 * math.sin(2 * math.pi * 44 * t) + 0.15 * (rng.random() * 2 - 1)
            )
    elif kind == "riser":
        rng = random.Random(13)
        for i in range(n):
            t = i / sr
            p = min(t / duration, 1.0)
            freq = 90 + 420 * (p ** 2)
            out[i] = (p ** 1.4) * (0.45 * math.sin(2 * math.pi * freq * t) + 0.15 * (rng.random() * 2 - 1))
    elif kind == "sting":
        rng = random.Random(108)
        for i in range(n):
            t = i / sr
            tone = (
                0.50 * math.sin(2 * math.pi * 110 * t)
                + 0.35 * math.sin(2 * math.pi * 116.5 * t)
                + 0.30 * math.sin(2 * math.pi * 466 * t)
            )
            out[i] = math.exp(-t * 2.2) * (tone + 0.15 * (rng.random() * 2 - 1))
    elif kind == "drone_swell":
        for i in range(n):
            t = i / sr
            out[i] = 0.25 * math.sin(2 * math.pi * 48 * t) * (0.6 + 0.4 * math.sin(2 * math.pi * 0.4 * t))
    elif kind == "inhale":
        rng = random.Random(31)
        for i in range(n):
            t = i / sr
            env = math.sin(math.pi * min(t / duration, 1.0)) ** 1.5
            out[i] = env * 0.18 * (rng.random() * 2 - 1)
    return out
