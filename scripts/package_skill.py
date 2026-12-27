"""Package this project into an installable Antigravity skill .zip (excluding jobs/secrets)."""

from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent.parent
OUT_ZIP = ROOT / "hindi-horror-automation-skill.zip"
EXCLUDE_DIRS = {"jobs", "__pycache__", ".git", ".venv"}
EXCLUDE_FILES = {"client_secret.json", "token.json", "hindi-horror-automation-skill.zip"}

with zipfile.ZipFile(OUT_ZIP, "w", zipfile.ZIP_DEFLATED) as zf:
    for p in ROOT.rglob("*"):
        if p.is_dir():
            continue
        rel = p.relative_to(ROOT)
        if any(part in EXCLUDE_DIRS for part in rel.parts) or p.name in EXCLUDE_FILES:
            continue
        zf.write(p, Path("hindi-horror-automation") / rel)

print(f"Packaged skill zip: {OUT_ZIP}")
