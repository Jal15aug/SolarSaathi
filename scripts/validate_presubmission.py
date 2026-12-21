"""Automated Windows-compatible pre-submission validation for SolarSaathi 2.1.

Checks every critical area honestly and generates docs/FINAL_READINESS_REPORT.md
containing actual PASS, FAIL, and BLOCKED results (never fabricating success when
private data, artifacts, or optional dependencies are absent).

Usage:
    .venv\\Scripts\\python.exe scripts\\validate_presubmission.py
"""

from __future__ import annotations

import importlib
import json
import os
import platform
import py_compile
import shutil
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

Status = Literal["PASS", "FAIL", "BLOCKED"]


@dataclass
class CheckResult:
    category: str
    name: str
    status: Status
    detail: str
    command: str = ""


def _run(cmd: list[str], cwd: Path = ROOT, timeout: int = 180, env: dict[str, str] | None = None) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        out = proc.stdout.strip() if proc.returncode == 0 and proc.stdout.strip() else (proc.stdout + "\n" + proc.stderr).strip()
        return proc.returncode, out
    except FileNotFoundError:
        return 127, f"Command not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return 124, f"Timed out after {timeout}s"


def _tail(text: str, lines: int = 4) -> str:
    parts = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return " | ".join(parts[-lines:]) if parts else "(no output)"


def main() -> int:
    results: list[CheckResult] = []
    py = sys.executable
    ts_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    # 1. Python dependencies
    required_pkgs = [
        ("pandas", "pandas"),
        ("numpy", "numpy"),
        ("scipy", "scipy"),
        ("sklearn", "scikit-learn"),
        ("joblib", "joblib"),
        ("pyarrow", "pyarrow"),
        ("plotly", "plotly"),
        ("streamlit", "streamlit"),
        ("requests", "requests"),
        ("fastapi", "fastapi"),
        ("uvicorn", "uvicorn"),
        ("pydantic", "pydantic"),
        ("multipart", "python-multipart"),
        ("google.oauth2.id_token", "google-auth"),
        ("rsa", "rsa"),
        ("pytest", "pytest"),
        ("httpx", "httpx"),
    ]
    missing_pkgs = []
    for mod, pkg in required_pkgs:
        try:
            importlib.import_module(mod)
        except Exception:
            missing_pkgs.append(pkg)
    if missing_pkgs:
        results.append(CheckResult("Environment", "Python Dependencies", "FAIL", f"Missing: {', '.join(missing_pkgs)}"))
    else:
        results.append(
            CheckResult(
                "Environment",
                "Python Dependencies",
                "PASS",
                f"All {len(required_pkgs)}/{len(required_pkgs)} core packages importable (Python {platform.python_version()})",
            )
        )

    # 2. Backend & Python syntax compilation
    skip_dirs = {".venv", "node_modules", "github_upload", "backups", "__pycache__", "tools", "dist"}
    py_files = [p for p in ROOT.rglob("*.py") if not any(part in skip_dirs for part in p.parts)]
    bad_py = []
    for pf in py_files:
        try:
            py_compile.compile(str(pf), doraise=True)
        except py_compile.PyCompileError as exc:
            bad_py.append(f"{pf.relative_to(ROOT)}: {exc.msg}")
    if bad_py:
        results.append(CheckResult("Backend", "Python Syntax (py_compile)", "FAIL", f"{len(bad_py)} error(s): {bad_py[0]}"))
    else:
        results.append(CheckResult("Backend", "Python Syntax (py_compile)", "PASS", f"{len(py_files)}/{len(py_files)} .py files compiled cleanly"))

    # 3. Private dataset & model availability
    artifacts = [
        ("Training Parquet", ROOT / "statement_5" / "train" / "rooftop_solar_monthly.parquet", True),
        ("Validation Parquet", ROOT / "statement_5" / "val" / "rooftop_solar_monthly.parquet", True),
        ("Test Parquet", ROOT / "statement_5" / "test" / "rooftop_solar_monthly.parquet", True),
        ("Validation Predictions", ROOT / "artifacts" / "val_predictions.parquet", True),
        ("Trained ML Model", ROOT / "models" / "best_model.joblib", True),
        ("Model Metrics JSON", ROOT / "models" / "model_metrics.json", True),
        ("Submission CSV", ROOT / "outputs" / "TEAMID_S5_predictions.csv", False),
    ]
    missing_req = [name for name, p, req in artifacts if req and not p.exists()]
    missing_opt = [name for name, p, req in artifacts if not req and not p.exists()]
    data_available = len(missing_req) == 0
    if not data_available:
        results.append(
            CheckResult(
                "Data & Models",
                "Local Dataset & Model Artifacts",
                "BLOCKED",
                f"Private/local files missing: {', '.join(missing_req)} (expected outside Git)",
            )
        )
    else:
        extra = f"; optional missing: {', '.join(missing_opt)}" if missing_opt else ""
        results.append(
            CheckResult(
                "Data & Models",
                "Local Dataset & Model Artifacts",
                "PASS",
                f"All 6 required private/local artifacts present{extra}",
            )
        )

    # 4. Environment configuration check (no secret values printed!)
    env_example = ROOT / ".env.example"
    env_local = ROOT / ".env"
    fe_env_local = ROOT / "solarsaathi" / "frontend" / ".env.local"
    if not env_example.exists():
        results.append(CheckResult("Config", ".env.example Template", "FAIL", ".env.example missing"))
    else:
        ex_text = env_example.read_text(encoding="utf-8", errors="ignore")
        guest_safe = "solarsaathi_allow_guest_mode=false" in ex_text.lower().replace(" ", "")
        if guest_safe:
            notes = [
                f".env={'present' if env_local.exists() else 'absent'}",
                f"frontend/.env.local={'present' if fe_env_local.exists() else 'absent'}",
                "production guest default=false",
            ]
            if env_local.exists() and "SOLARSAATHI_ALLOW_GUEST_MODE=true" in env_local.read_text(encoding="utf-8", errors="ignore").lower():
                notes.append("local .env enables guest mode for dev demo only")
            results.append(CheckResult("Config", "Environment Configuration", "PASS", "; ".join(notes)))
        else:
            results.append(
                CheckResult("Config", "Environment Configuration", "FAIL", ".env.example must default SOLARSAATHI_ALLOW_GUEST_MODE=false")
            )

    # 5. Policy Registry official source-verification audit (generic homepage guard!)
    try:
        from solarsaathi.backend.db import init_db
        from solarsaathi.backend.policy_registry import classify_source_url, list_policies

        init_db()
        pols = list_policies(published_only=False)
        bad_claims = [
            f"{p['policy_key']} v{p['version']}"
            for p in pols
            if classify_source_url(p.get("source_url")) == "portal_homepage"
            and p.get("verification_status") in {"directly_verified", "verified_official_page"}
        ]
        direct_n = sum(1 for p in pols if p.get("verification_status") in {"directly_verified", "verified_official_page"})
        portal_n = sum(1 for p in pols if p.get("verification_status") == "portal_reference_only")
        pending_n = sum(1 for p in pols if p.get("verification_status") == "pending_official_order")
        if bad_claims:
            results.append(
                CheckResult("Policy", "Official Source Verification", "FAIL", f"Homepage wrongly marked verified: {bad_claims}")
            )
        else:
            results.append(
                CheckResult(
                    "Policy",
                    "Official Source Verification",
                    "PASS",
                    f"{len(pols)} records ({direct_n} official page/doc verified, {portal_n} portal ref only, {pending_n} pending); 0 mislabelled homepages",
                )
            )
    except Exception as exc:
        results.append(CheckResult("Policy", "Official Source Verification", "FAIL", str(exc)))

    # 6. Automated backend tests (pytest)
    if not data_available:
        results.append(
            CheckResult(
                "Tests",
                "Backend Integration Suite (pytest)",
                "BLOCKED",
                "Skipped/blocked because required local dataset/model artifacts are absent",
                f"{py} -m pytest solarsaathi/tests/test_api.py -v",
            )
        )
        results.append(
            CheckResult(
                "Tests",
                "Legacy Streamlit Smoke Tests",
                "BLOCKED",
                "Skipped/blocked because required local dataset/model artifacts are absent",
                f"{py} tests/smoke_test.py",
            )
        )
    else:
        rc, out = _run([py, "-m", "pytest", "solarsaathi/tests/test_api.py", "-v"], timeout=180)
        results.append(
            CheckResult(
                "Tests",
                "Backend Integration Suite (pytest)",
                "PASS" if rc == 0 else "FAIL",
                _tail(out, 2),
                f"{py} -m pytest solarsaathi/tests/test_api.py -v",
            )
        )
        rc_s, out_s = _run([py, "tests/smoke_test.py"], timeout=120)
        results.append(
            CheckResult(
                "Tests",
                "Legacy Streamlit Smoke Tests",
                "PASS" if rc_s == 0 else "FAIL",
                _tail(out_s, 2),
                f"{py} tests/smoke_test.py",
            )
        )

    # 7. Frontend TypeScript & production build
    env_fe = os.environ.copy()
    bundled_node = ROOT / "tools" / "node"
    if bundled_node.exists():
        env_fe["PATH"] = f"{bundled_node}{os.pathsep}{env_fe.get('PATH', '')}"
    npm_cmd = shutil.which("npm.cmd" if os.name == "nt" else "npm", path=env_fe["PATH"])
    npx_cmd = shutil.which("npx.cmd" if os.name == "nt" else "npx", path=env_fe["PATH"])
    fe_dir = ROOT / "solarsaathi" / "frontend"
    if not (fe_dir / "node_modules").exists() or not npm_cmd or not npx_cmd:
        results.append(
            CheckResult(
                "Frontend",
                "TypeScript Check (tsc --noEmit)",
                "BLOCKED",
                "Node.js or solarsaathi/frontend/node_modules missing",
            )
        )
        results.append(
            CheckResult(
                "Frontend",
                "Production Build (npm run build)",
                "BLOCKED",
                "Node.js or solarsaathi/frontend/node_modules missing",
            )
        )
    else:
        rc_ts, out_ts = _run([npx_cmd, "tsc", "--noEmit"], cwd=fe_dir, env=env_fe, timeout=120)
        results.append(
            CheckResult(
                "Frontend",
                "TypeScript Check (tsc --noEmit)",
                "PASS" if rc_ts == 0 else "FAIL",
                "0 TypeScript errors" if rc_ts == 0 else _tail(out_ts, 3),
                "npx tsc --noEmit",
            )
        )
        rc_bd, out_bd = _run([npm_cmd, "run", "build"], cwd=fe_dir, env=env_fe, timeout=180)
        results.append(
            CheckResult(
                "Frontend",
                "Production Build (npm run build)",
                "PASS" if rc_bd == 0 else "FAIL",
                _tail(out_bd, 2),
                "npm run build",
            )
        )

    # 8. Repository NDA safety check (also refresh safe upload folder only if check exists)
    check_script = ROOT / "scripts" / "check_repo_safe.py"
    if not check_script.exists():
        results.append(CheckResult("Security", "Repository NDA Safety", "BLOCKED", "scripts/check_repo_safe.py not found"))
    else:
        rc_safe, out_safe = _run([py, str(check_script)], timeout=60)
        results.append(
            CheckResult(
                "Security",
                "Repository NDA Safety",
                "PASS" if rc_safe == 0 else "FAIL",
                _tail(out_safe, 2),
                f"{py} scripts/check_repo_safe.py",
            )
        )

    # Summary & Markdown report generation
    pass_n = sum(1 for r in results if r.status == "PASS")
    fail_n = sum(1 for r in results if r.status == "FAIL")
    blk_n = sum(1 for r in results if r.status == "BLOCKED")
    overall = "FAIL" if fail_n > 0 else ("PASS_WITH_BLOCKED" if blk_n > 0 else "PASS")

    rows_md = "\n".join(
        f"| {r.category} | {r.name} | **{r.status}** | {r.detail.replace('|', ' / ')} |"
        for r in results
    )
    report_path = ROOT / "docs" / "FINAL_READINESS_REPORT.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_md = f"""# SolarSaathi 2.1 — Final Pre-Submission Readiness Report

**Generated:** `{ts_utc}`  
**Environment:** `{platform.system()} {platform.release()}` · **Python `{platform.python_version()}`**  
**Script:** `scripts/validate_presubmission.py`  
**Overall Result:** **`{overall}`** (`PASS: {pass_n}` · `FAIL: {fail_n}` · `BLOCKED: {blk_n}`)

---

## Automated Validation Matrix

| Category | Check | Result | Actual Output / Evidence |
|---|---|---|---|
{rows_md}

---

## Important Notes
- Checks marked **`BLOCKED`** reflect missing private hackathon datasets, trained `.joblib` artifacts, or Node.js modules — they are **never** falsely reported as `PASS`.
- Production deployments **must** keep `SOLARSAATHI_ALLOW_GUEST_MODE=false` (default in `.env.example` and `config.py`).
- Never commit `statement_5/`, `outputs/`, `artifacts/`, `models/*.joblib`, `*.db`, `backups/`, `.env`, or `.env.local` to GitHub.
- Delete local hackathon dataset files and trained `.joblib` models by **31 January 2027**.

## Launch Commands (Windows)
```bat
:: Recommended: Start FastAPI (:8000) + React/Vite (:5173)
run_solarsaathi.bat

:: Run this pre-submission validator anytime
run_validation.bat

:: Optional backup Streamlit interface (:8501)
run_app.bat
```
"""
    report_path.write_text(report_md, encoding="utf-8")

    print("=" * 68)
    print(f"SOLARSAATHI 2.1 PRE-SUBMISSION VALIDATION — {overall}")
    print("=" * 68)
    for r in results:
        print(f"  [{r.status:7s}] {r.category:13s} | {r.name}: {r.detail}")
    print("-" * 68)
    print(f"Report written: {report_path}")
    print(f"Counts: PASS={pass_n}, FAIL={fail_n}, BLOCKED={blk_n}")
    return 1 if fail_n > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
