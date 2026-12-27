"""Zero-manual-copy bootstrap installer for Bhootiya Files Horror Studio.

Installs Python dependencies, checks/installs FFmpeg, synthesizes starter horror
SFX WAVs into assets/sfx_library/ if missing, and optionally installs Flow MCP
(Option 3) on a fresh machine.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import wave
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SFX_DIR = ROOT / "assets" / "sfx_library"
BIN_DIR = ROOT / "bin"

PY_PACKAGES = [
    "pycairo",
    "openai-whisper",
    "torch",
    "pillow",
    "requests",
    "google-api-python-client",
    "google-auth-oauthlib",
    "google-auth-httplib2",
    "imageio-ffmpeg",
]


def install_python_deps() -> None:
    print("[1/4] Installing Python dependencies...")
    subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"], check=False)
    subprocess.run([sys.executable, "-m", "pip", "install", *PY_PACKAGES], check=True)


def ensure_ffmpeg() -> None:
    print("[2/4] Checking FFmpeg...")
    if shutil.which("ffmpeg") or (BIN_DIR / "ffmpeg.exe").exists():
        print("  FFmpeg ready.")
        return
    if sys.platform == "win32" and shutil.which("winget"):
        print("  Installing FFmpeg via winget (Gyan.FFmpeg)...")
        subprocess.run(
            ["winget", "install", "-e", "--id", "Gyan.FFmpeg", "--accept-source-agreements", "--accept-package-agreements"],
            check=False,
        )
    else:
        print("  FFmpeg not in PATH; scripts will fall back to imageio-ffmpeg or ask you to install ffmpeg.")


def ensure_sfx_library() -> None:
    print("[3/4] Checking Horror SFX Library...")
    SFX_DIR.mkdir(parents=True, exist_ok=True)
    existing = list(SFX_DIR.rglob("*.wav")) + list(SFX_DIR.rglob("*.mp3"))
    if existing:
        print(f"  Found {len(existing)} SFX files in {SFX_DIR}.")
        return

    sys.path.insert(0, str(ROOT / "scripts"))
    from sfx_engine import SR, gen_horror_sfx

    presets = [
        ("heartbeat", 1.2),
        ("footstep", 0.5),
        ("door_creak", 1.8),
        ("static", 1.2),
        ("riser", 3.0),
        ("sting", 2.0),
        ("drone_swell", 6.0),
        ("inhale", 0.8),
        ("chime", 0.9),
        ("ping", 0.8),
        ("beep", 0.5),
        ("lift_rumble", 4.0),
    ]
    for kind, dur in presets:
        samples = gen_horror_sfx(kind, duration=dur, sr=SR)
        out_wav = SFX_DIR / f"{kind}.wav"
        with wave.open(str(out_wav), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            frames = bytearray()
            for s in samples:
                val = max(-32767, min(32767, int(s * 32767)))
                frames.extend(struct.pack("<h", val))
            wf.writeframes(bytes(frames))
    print(f"  Synthesized {len(presets)} starter horror SFX WAVs into {SFX_DIR}.")


def install_flow_mcp() -> None:
    print("[4/4] Installing Google Flow MCP (Option 3)...")
    target = ROOT.parent / "flow-mcp"
    if target.exists():
        print(f"  flow-mcp already exists at {target}.")
        return
    if shutil.which("git") and shutil.which("npm"):
        subprocess.run(["git", "clone", "https://github.com/GTAI-1/flow-mcp.git", str(target)], check=True)
        subprocess.run(["npm", "install"], cwd=str(target), check=True)
        subprocess.run(["npm", "run", "build"], cwd=str(target), check=False)
        print(f"  Installed flow-mcp at {target}. Register {target / 'dist' / 'index.js'} in your MCP config.")
    else:
        print("  git/npm not found; falling back to PyPI gflow-cli...")
        subprocess.run([sys.executable, "-m", "pip", "install", "gflow-cli"], check=True)


def install_full_sfx_from_stickman_repo() -> None:
    """Download the 250 MB B-audio-library (~1,002 CC0/CC-BY SFX & horror BGM) from kaomei/stickman-video-director."""
    print("[3b] Downloading full 250 MB SFX library from kaomei/stickman-video-director...")
    if not shutil.which("git"):
        print("  git not found; keeping synthesized starter SFX WAVs.")
        return
    tmp = ROOT / "_tmp_sfx_clone"
    shutil.rmtree(tmp, ignore_errors=True)
    subprocess.run(
        ["git", "clone", "--depth", "1", "https://github.com/kaomei/stickman-video-director.git", str(tmp)],
        check=True,
    )
    matches = [p for p in tmp.rglob("catalog.json") if (p.parent / "audio").exists()]
    if matches:
        src_lib = matches[0].parent
        shutil.rmtree(SFX_DIR, ignore_errors=True)
        shutil.copytree(src_lib, SFX_DIR)
        print(f"  Installed full SFX library into {SFX_DIR}.")
    shutil.rmtree(tmp, ignore_errors=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--with-flow-mcp", action="store_true", help="Also install Flow MCP for Option 3")
    ap.add_argument("--full-sfx", action="store_true", help="Download full 250 MB SFX library from kaomei/stickman-video-director")
    args = ap.parse_args()

    install_python_deps()
    ensure_ffmpeg()
    ensure_sfx_library()
    if args.full_sfx:
        install_full_sfx_from_stickman_repo()
    if args.with_flow_mcp:
        install_flow_mcp()
    else:
        print("[4/4] Skipping Flow MCP (pass --with-flow-mcp if using Option 3).")

    cfg = ROOT / "config.json"
    ex = ROOT / "config.example.json"
    if not cfg.exists() and ex.exists():
        cfg.write_text(ex.read_text(encoding="utf-8"), encoding="utf-8")
        print(f"Created {cfg} from config.example.json — fill in your API keys / client_secret.json.")
    print("BOOTSTRAP_COMPLETE")


if __name__ == "__main__":
    main()
