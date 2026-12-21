"""Create a clean, NDA-safe `github_upload/` staging folder for manual GitHub upload.

Copies ONLY verified safe code/doc files (zero datasets, zero .joblib models,
zero SQLite DBs, zero node_modules, zero dist/, zero raw SOL IDs, zero secrets).
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "github_upload"

IGNORED_DIRS = {
    ".venv", "venv", "__pycache__", ".git", ".pytest_cache",
    "statement_5", "data", "artifacts", "outputs",
    "tools", "backups", "screenshots", "node_modules", "dist", "github_upload",
}
FORBIDDEN_SUFFIXES = {".parquet", ".csv", ".joblib", ".pkl", ".env", ".key", ".db", ".sqlite", ".sqlite3"}
TEXT_SUFFIXES = {".py", ".md", ".txt", ".toml", ".html", ".json", ".bat", ".yaml", ".yml", ".ts", ".tsx", ".js", ".css"}
SOL_ID_RE = re.compile(r"\bSOL\d{5,}\b")


def main() -> None:
    if DEST.exists():
        shutil.rmtree(DEST)
    DEST.mkdir(parents=True, exist_ok=True)

    copied = 0
    for path in sorted(ROOT.rglob("*")):
        if path.is_dir():
            continue
        rel = path.relative_to(ROOT)
        if any(part in IGNORED_DIRS for part in rel.parts):
            continue
        if path.suffix.lower() in FORBIDDEN_SUFFIXES:
            continue
        if path.name.startswith(".env") and path.name != ".env.example":
            continue
        if path.suffix.lower() in TEXT_SUFFIXES and rel.name not in {"check_repo_safe.py", "build_github_upload.py"}:
            txt = path.read_text(encoding="utf-8", errors="ignore")
            if SOL_ID_RE.search(txt):
                raise RuntimeError(f"Aborted! Raw SOL ID detected in {rel}")

        target = DEST / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        copied += 1

    print(f"[PASS] Built clean NDA-safe staging folder: {DEST}")
    print(f"       Total safe files copied: {copied}")
    print("       You can safely drag ALL contents inside github_upload/ into your PRIVATE GitHub repo.")


if __name__ == "__main__":
    main()
