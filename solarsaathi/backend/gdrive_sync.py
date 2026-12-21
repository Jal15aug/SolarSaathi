"""Secure, path-aware Google Drive startup downloader for official hackathon artifacts.

Uses only `google-auth` and `requests` (already listed in requirements.txt).
- Credentials are decoded from GOOGLE_SERVICE_ACCOUNT_JSON_B64 strictly in memory.
- Uses read-only Drive scope (`drive.readonly`).
- Matches files strictly by relative folder path (never filename-only), preventing
  train/val/test `rooftop_solar_monthly.parquet` collisions.
- Skips downloads whenever valid local copies already exist.
- Streams downloads to temp files, verifies byte size, MD5 checksum (when provided),
  and file format/schema integrity before atomic replacement.
- Never logs or exposes credentials, emails, folder IDs, or Drive file IDs.
"""

from __future__ import annotations

import base64
import binascii
import csv
import hashlib
import json
import logging
import os
import re
import tempfile
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import pyarrow.parquet as pq
import requests
from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import AuthorizedSession
from google.oauth2 import service_account

from .config import PROJECT_ROOT

logger = logging.getLogger("solarsaathi.gdrive_sync")

DRIVE_API_BASE = "https://www.googleapis.com/drive/v3"
DRIVE_SCOPE = ("https://www.googleapis.com/auth/drive.readonly",)
FOLDER_MIME = "application/vnd.google-apps.folder"
GOOGLE_APPS_MIME_PREFIX = "application/vnd.google-apps."
_SAFE_DRIVE_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_DOWNLOAD_CHUNK_BYTES = 1024 * 1024  # 1 MiB streaming chunks (handles 100+ MB joblib cleanly)
_META_TIMEOUT = (10, 30)
_DOWNLOAD_TIMEOUT = (15, 300)

_JOBLIB_MAGICS = (
    b"\x80\x02",  # pickle protocol 2
    b"\x80\x03",  # pickle protocol 3
    b"\x80\x04",  # pickle protocol 4
    b"\x80\x05",  # pickle protocol 5
    b"\x78\x9c",  # zlib default
    b"\x78\x01",  # zlib fast
    b"\x78\xda",  # zlib best
    b"\x1f\x8b",  # gzip
    b"BZh",       # bz2
    b"\xfd7zXZ\x00",  # xz
    b"\x04\x22\x4d\x18",  # lz4
)


@dataclass(frozen=True)
class RequiredFileSpec:
    rel_path: str
    kind: str  # "parquet" | "joblib" | "csv"
    min_bytes: int
    required_cols: tuple[str, ...] = ()
    forbidden_cols: tuple[str, ...] = ()
    required: bool = True


REQUIRED_FILES: tuple[RequiredFileSpec, ...] = (
    RequiredFileSpec(
        rel_path="statement_5/train/rooftop_solar_monthly.parquet",
        kind="parquet",
        min_bytes=12,
        required_cols=("cons_code", "pstng_date_new", "tot_sol_gen_units_kwh"),
    ),
    RequiredFileSpec(
        rel_path="statement_5/val/rooftop_solar_monthly.parquet",
        kind="parquet",
        min_bytes=12,
        required_cols=("cons_code", "pstng_date_new", "tot_sol_gen_units_kwh"),
    ),
    RequiredFileSpec(
        rel_path="statement_5/test/rooftop_solar_monthly.parquet",
        kind="parquet",
        min_bytes=12,
        required_cols=("cons_code", "pstng_date_new"),
        forbidden_cols=("tot_sol_gen_units_kwh",),
    ),
    RequiredFileSpec(
        rel_path="models/best_model.joblib",
        kind="joblib",
        min_bytes=1024,
    ),
    RequiredFileSpec(
        rel_path="artifacts/val_predictions.parquet",
        kind="parquet",
        min_bytes=12,
        required_cols=("cons_code", "pstng_date_new", "tot_sol_gen_units_kwh"),
    ),
    RequiredFileSpec(
        rel_path="outputs/TEAMID_S5_predictions.csv",
        kind="csv",
        min_bytes=32,
        required_cols=("cons_code", "pstng_date_new", "pred_solar_gen_kwh"),
        required=False,  # Optional in original readiness contract (used only for overview summary card)
    ),
)

_STATUS_LOCK = threading.Lock()
_SYNC_LOCK = threading.Lock()

_LAST_SYNC_STATUS: dict[str, Any] = {
    "configured": False,
    "status": "not_run",
    "ok": None,
    "required_missing": False,
    "downloaded_count": 0,
    "skipped_count": 0,
    "failed_count": 0,
    "optional_failed_count": 0,
    "message": "Google Drive startup sync has not run yet.",
    "checked_at_utc": None,
    "files": [],
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _has_drive_env() -> tuple[bool, bool]:
    b64 = bool(os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON_B64", "").strip())
    fid = bool(os.getenv("GOOGLE_DRIVE_FOLDER_ID", "").strip())
    return b64, fid


def _copy_status(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        **payload,
        "files": [dict(item) for item in payload.get("files", [])],
    }


def _set_status(payload: dict[str, Any]) -> dict[str, Any]:
    global _LAST_SYNC_STATUS
    copied = _copy_status(payload)
    with _STATUS_LOCK:
        _LAST_SYNC_STATUS = copied
    return _copy_status(copied)


def get_gdrive_sync_status() -> dict[str, Any]:
    """Return sanitized diagnostic summary of the most recent startup sync."""
    with _STATUS_LOCK:
        return _copy_status(_LAST_SYNC_STATUS)


def set_gdrive_sync_status_for_test(payload: dict[str, Any]) -> None:
    """Allow automated tests to simulate sync status without mutating real Drive."""
    _set_status(payload)


def should_sync_in_background(target_root: Path | None = None) -> tuple[bool, bool]:
    """Return (should_run_in_background, required_missing) without network calls."""
    has_b64, has_fid = _has_drive_env()
    if not (has_b64 and has_fid):
        return False, False
    root = (target_root or PROJECT_ROOT).resolve()
    any_missing = False
    required_missing = False
    for spec in REQUIRED_FILES:
        dest = (root / spec.rel_path).resolve()
        if not dest.is_relative_to(root):
            raise ValueError(f"Unsafe target path configured: {spec.rel_path}")
        valid, _ = is_valid_local_file(dest, spec)
        if not valid:
            any_missing = True
            if spec.required:
                required_missing = True
    return any_missing, required_missing


def mark_gdrive_sync_in_progress(*, required_missing: bool) -> dict[str, Any]:
    """Record in-progress sync state so /api/ready stays 503 while required files download."""
    msg = (
        "Google Drive artifact download in progress (required files not ready yet)."
        if required_missing
        else "Google Drive optional artifact download in progress."
    )
    return _set_status({
        "configured": True,
        "status": "syncing",
        "ok": None,
        "required_missing": required_missing,
        "downloaded_count": 0,
        "skipped_count": 0,
        "failed_count": 0,
        "optional_failed_count": 0,
        "message": msg,
        "checked_at_utc": _utc_now(),
        "files": [],
    })


def is_valid_local_file(path: Path, spec: RequiredFileSpec) -> tuple[bool, str]:
    """Fast local integrity check (size, format magic/footer, and schema headers)."""
    if not path.exists() or not path.is_file():
        return False, "missing"
    try:
        size = path.stat().st_size
    except OSError:
        return False, "unreadable"
    if size < spec.min_bytes:
        return False, f"file too small ({size} bytes)"

    try:
        if spec.kind == "parquet":
            with path.open("rb") as fh:
                head = fh.read(4)
                fh.seek(-4, os.SEEK_END)
                tail = fh.read(4)
            if head != b"PAR1" or tail != b"PAR1":
                return False, "invalid parquet header/footer"
            pf = pq.ParquetFile(path)
            if pf.metadata is None or pf.metadata.num_rows <= 0:
                return False, "parquet contains zero rows"
            cols = set(pf.schema_arrow.names)
            missing_cols = [c for c in spec.required_cols if c not in cols]
            if missing_cols:
                return False, f"parquet missing required columns: {', '.join(missing_cols)}"
            bad_cols = [c for c in spec.forbidden_cols if c in cols]
            if bad_cols:
                return False, f"parquet contains unexpected split columns: {', '.join(bad_cols)}"
            return True, "valid"

        if spec.kind == "csv":
            with path.open("rb") as fh:
                sample = fh.read(16).lstrip()
            if sample.startswith(b"<"):
                return False, "file appears to be HTML rather than CSV"
            with path.open("r", encoding="utf-8-sig", newline="") as fh:
                reader = csv.reader(fh)
                header = next(reader, None)
                if not header:
                    return False, "csv header missing"
                header_set = {col.strip() for col in header}
                missing_cols = [c for c in spec.required_cols if c not in header_set]
                if missing_cols:
                    return False, f"csv missing required columns: {', '.join(missing_cols)}"
                first_row = next(reader, None)
                if not first_row:
                    return False, "csv contains zero data rows"
            return True, "valid"

        if spec.kind == "joblib":
            with path.open("rb") as fh:
                magic = fh.read(16)
            stripped = magic.lstrip().lower()
            if stripped.startswith((b"<html", b"<!doc", b"<?xml", b'{"err')):
                return False, "file appears to be an HTML/JSON error page rather than a joblib artifact"
            if not any(magic.startswith(sig) for sig in _JOBLIB_MAGICS):
                return False, "unrecognized joblib/pickle binary header"
            return True, "valid"

        return False, "unsupported file specification"
    except Exception:
        return False, f"corrupt or unreadable {spec.kind} file"


def decode_service_account_info(b64_value: str) -> dict[str, Any]:
    """Decode GOOGLE_SERVICE_ACCOUNT_JSON_B64 strictly in memory without leaking secrets."""
    cleaned = "".join(b64_value.split())
    if not cleaned:
        raise ValueError("GOOGLE_SERVICE_ACCOUNT_JSON_B64 is empty.")
    if cleaned.startswith("{"):
        raise ValueError("GOOGLE_SERVICE_ACCOUNT_JSON_B64 must be base64-encoded JSON, not raw JSON.")
    try:
        raw_bytes = base64.b64decode(cleaned, validate=True)
    except (binascii.Error, ValueError):
        raise ValueError("Invalid base64 encoding in GOOGLE_SERVICE_ACCOUNT_JSON_B64.") from None

    try:
        info = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("Decoded GOOGLE_SERVICE_ACCOUNT_JSON_B64 is not valid UTF-8 JSON.") from None

    if not isinstance(info, dict):
        raise ValueError("Decoded service account credentials must be a JSON object.")
    if info.get("type") != "service_account":
        raise ValueError("Decoded Google credentials must have type='service_account'.")
    for req_key in ("client_email", "private_key", "token_uri"):
        if not info.get(req_key) or not isinstance(info.get(req_key), str):
            raise ValueError(f"Service account JSON is missing required field '{req_key}'.")
    return info


def build_drive_session(service_account_info: dict[str, Any]) -> AuthorizedSession:
    """Create a read-only authorized Google Drive session in memory."""
    creds = service_account.Credentials.from_service_account_info(
        service_account_info,
        scopes=DRIVE_SCOPE,
    )
    return AuthorizedSession(creds)


def _validate_folder_id(raw_folder_id: str) -> str:
    folder_id = raw_folder_id.strip()
    if not folder_id or not _SAFE_DRIVE_ID_RE.match(folder_id):
        raise ValueError("GOOGLE_DRIVE_FOLDER_ID must contain only a valid Drive folder ID (not a URL).")
    return folder_id


def _http_error_message(status_code: int, context: str) -> str:
    if status_code == 401:
        return f"Google Drive authentication failed ({context}, HTTP 401). Check GOOGLE_SERVICE_ACCOUNT_JSON_B64."
    if status_code == 403:
        return (
            f"Google Drive access denied ({context}, HTTP 403). Ensure the Drive API is enabled "
            "and the private folder is shared (Viewer) with the service account."
        )
    if status_code == 404:
        return (
            f"Google Drive resource not found ({context}, HTTP 404). Verify GOOGLE_DRIVE_FOLDER_ID "
            "and confirm the folder is shared with the service account."
        )
    if status_code == 429:
        return f"Google Drive rate limit exceeded ({context}, HTTP 429). Retry startup shortly."
    return f"Google Drive request failed ({context}, HTTP {status_code})."


def _list_folder_children(session: Any, folder_id: str) -> list[dict[str, Any]]:
    children: list[dict[str, Any]] = []
    page_token: str | None = None
    while True:
        params: dict[str, Any] = {
            "q": f"'{folder_id}' in parents and trashed = false",
            "fields": "nextPageToken, files(id, name, mimeType, size, md5Checksum)",
            "pageSize": 1000,
            "supportsAllDrives": "true",
            "includeItemsFromAllDrives": "true",
        }
        if page_token:
            params["pageToken"] = page_token
        resp = session.get(f"{DRIVE_API_BASE}/files", params=params, timeout=_META_TIMEOUT)
        if resp.status_code != 200:
            raise RuntimeError(_http_error_message(resp.status_code, "listing folder"))
        payload = resp.json()
        children.extend(payload.get("files") or [])
        page_token = payload.get("nextPageToken")
        if not page_token:
            break
    return children


def index_drive_folder(
    session: Any,
    root_folder_id: str,
    *,
    max_depth: int = 6,
) -> dict[str, list[dict[str, Any]]]:
    """Recursively index Drive files strictly by normalized relative POSIX path."""
    safe_root_id = _validate_folder_id(root_folder_id)
    path_index: dict[str, list[dict[str, Any]]] = {}
    visited_folders: set[str] = {safe_root_id}
    queue: list[tuple[str, str, int]] = [(safe_root_id, "", 0)]

    while queue:
        parent_id, prefix, depth = queue.pop(0)
        if depth > max_depth:
            continue
        for item in _list_folder_children(session, parent_id):
            name = str(item.get("name") or "")
            item_id = str(item.get("id") or "")
            mime = str(item.get("mimeType") or "")
            if not name or not item_id or not _SAFE_DRIVE_ID_RE.match(item_id):
                continue
            if name in {".", ".."} or "/" in name or "\\" in name:
                continue
            rel = f"{prefix}/{name}" if prefix else name
            if mime == FOLDER_MIME:
                if depth < max_depth and item_id not in visited_folders:
                    visited_folders.add(item_id)
                    queue.append((item_id, rel, depth + 1))
            else:
                path_index.setdefault(rel, []).append(item)
    return path_index


def download_drive_file(
    session: Any,
    file_meta: dict[str, Any],
    dest_path: Path,
    spec: RequiredFileSpec,
    target_root: Path,
) -> int:
    """Stream-download a Drive file to a temp path, verify integrity, and atomically move."""
    file_id = str(file_meta.get("id") or "")
    mime = str(file_meta.get("mimeType") or "")
    if not file_id or not _SAFE_DRIVE_ID_RE.match(file_id):
        raise ValueError(f"Invalid Drive file metadata for {spec.rel_path}.")
    if mime.startswith(GOOGLE_APPS_MIME_PREFIX):
        raise ValueError(
            f"{spec.rel_path} is stored as a Google Workspace doc/sheet; upload the raw {spec.kind} file instead."
        )

    resolved_root = target_root.resolve()
    resolved_dest = dest_path.resolve()
    if not resolved_dest.is_relative_to(resolved_root):
        raise ValueError(f"Refusing to write outside project root: {spec.rel_path}")

    resolved_dest.parent.mkdir(parents=True, exist_ok=True)
    expected_size: int | None = None
    if file_meta.get("size") is not None:
        try:
            expected_size = int(file_meta["size"])
        except (TypeError, ValueError):
            expected_size = None
    expected_md5 = str(file_meta.get("md5Checksum") or "").strip().lower() or None

    tmp_path: Path | None = None
    bytes_written = 0
    md5_hasher = hashlib.md5()

    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=resolved_dest.parent,
            prefix=".gdrive_",
            suffix=".tmp",
            delete=False,
        ) as tmp_fh:
            tmp_path = Path(tmp_fh.name)
            with session.get(
                f"{DRIVE_API_BASE}/files/{file_id}",
                params={"alt": "media", "supportsAllDrives": "true"},
                stream=True,
                timeout=_DOWNLOAD_TIMEOUT,
            ) as resp:
                if resp.status_code != 200:
                    raise RuntimeError(_http_error_message(resp.status_code, f"downloading {spec.rel_path}"))
                ctype = str(resp.headers.get("Content-Type") or "").lower()
                if "text/html" in ctype:
                    raise ValueError(f"Received unexpected HTML response while downloading {spec.rel_path}.")
                for chunk in resp.iter_content(chunk_size=_DOWNLOAD_CHUNK_BYTES):
                    if not chunk:
                        continue
                    tmp_fh.write(chunk)
                    bytes_written += len(chunk)
                    md5_hasher.update(chunk)

        if expected_size is not None and bytes_written != expected_size:
            raise ValueError(
                f"Downloaded size mismatch for {spec.rel_path} (got {bytes_written} bytes, expected {expected_size})."
            )
        if expected_md5 and md5_hasher.hexdigest().lower() != expected_md5:
            raise ValueError(f"Checksum verification failed for {spec.rel_path}.")

        valid, reason = is_valid_local_file(tmp_path, spec)
        if not valid:
            raise ValueError(f"Downloaded file failed validation for {spec.rel_path}: {reason}.")

        os.replace(tmp_path, resolved_dest)
        tmp_path = None
        return bytes_written
    finally:
        if tmp_path is not None and tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass


def sync_required_files_from_gdrive(
    target_root: Path | None = None,
    *,
    session_factory: Callable[[dict[str, Any]], Any] | None = None,
) -> dict[str, Any]:
    """Download any missing/invalid hackathon files from private Google Drive.

    Never raises on failure so FastAPI can still serve /api/health and /docs while
    /api/ready strictly reports HTTP 503 if any required artifact is unavailable.
    Optional files (e.g. outputs/TEAMID_S5_predictions.csv) emit warnings without
    falsely marking the backend unavailable.
    """
    with _SYNC_LOCK:
        return _sync_required_files_locked(target_root=target_root, session_factory=session_factory)


def _sync_required_files_locked(
    target_root: Path | None = None,
    *,
    session_factory: Callable[[dict[str, Any]], Any] | None = None,
) -> dict[str, Any]:
    root = (target_root or PROJECT_ROOT).resolve()
    has_b64, has_fid = _has_drive_env()
    configured = has_b64 and has_fid
    checked_at = _utc_now()

    file_results: list[dict[str, Any]] = []
    missing_specs: list[RequiredFileSpec] = []

    for spec in REQUIRED_FILES:
        dest = (root / spec.rel_path).resolve()
        if not dest.is_relative_to(root):
            raise ValueError(f"Unsafe target path configured: {spec.rel_path}")
        valid, reason = is_valid_local_file(dest, spec)
        if valid:
            file_results.append({
                "path": spec.rel_path,
                "required": spec.required,
                "status": "present_valid",
                "size_bytes": dest.stat().st_size,
                "detail": "Valid local copy already exists; download skipped.",
            })
        else:
            missing_specs.append(spec)
            file_results.append({
                "path": spec.rel_path,
                "required": spec.required,
                "status": "missing",
                "size_bytes": dest.stat().st_size if dest.exists() else 0,
                "detail": f"Needs download ({reason}).",
            })

    missing_required = [s for s in missing_specs if s.required]
    missing_optional = [s for s in missing_specs if not s.required]
    skipped_count = len(REQUIRED_FILES) - len(missing_specs)

    def _finish(
        *,
        cfg: bool,
        status: str,
        ok: bool,
        req_missing: bool,
        downloaded: int,
        req_failed: int,
        opt_failed: int,
        message: str,
        level: str = "info",
    ) -> dict[str, Any]:
        payload = {
            "configured": cfg,
            "status": status,
            "ok": ok,
            "required_missing": req_missing,
            "downloaded_count": downloaded,
            "skipped_count": skipped_count,
            "failed_count": req_failed,
            "optional_failed_count": opt_failed,
            "message": message,
            "checked_at_utc": checked_at,
            "files": file_results,
        }
        getattr(logger, level)(message)
        return _set_status(payload)

    if not missing_specs:
        return _finish(
            cfg=configured,
            status="skipped_all_present",
            ok=True,
            req_missing=False,
            downloaded=0,
            req_failed=0,
            opt_failed=0,
            message="All 6 hackathon files already exist locally and passed validation; Drive download skipped.",
        )

    if not has_b64 and not has_fid:
        if not missing_required:
            opt_names = ", ".join(s.rel_path for s in missing_optional)
            return _finish(
                cfg=False,
                status="skipped_required_present",
                ok=True,
                req_missing=False,
                downloaded=0,
                req_failed=0,
                opt_failed=len(missing_optional),
                message=(
                    f"All 5 required files already exist locally; optional file(s) absent "
                    f"and Google Drive env vars are not configured ({opt_names})."
                ),
                level="warning",
            )
        missing_names = ", ".join(s.rel_path for s in missing_required)
        return _finish(
            cfg=False,
            status="not_configured",
            ok=False,
            req_missing=True,
            downloaded=0,
            req_failed=len(missing_required),
            opt_failed=len(missing_optional),
            message=(
                f"{len(missing_required)} required file(s) missing and Google Drive env vars are not configured "
                f"({missing_names})."
            ),
            level="warning",
        )

    if has_b64 != has_fid:
        missing_var = "GOOGLE_DRIVE_FOLDER_ID" if has_b64 else "GOOGLE_SERVICE_ACCOUNT_JSON_B64"
        if not missing_required:
            return _finish(
                cfg=False,
                status="synced_with_warnings",
                ok=True,
                req_missing=False,
                downloaded=0,
                req_failed=0,
                opt_failed=len(missing_optional),
                message=(
                    f"All 5 required files are valid locally; optional file download skipped because "
                    f"{missing_var} is not set."
                ),
                level="warning",
            )
        return _finish(
            cfg=False,
            status="partial_config",
            ok=False,
            req_missing=True,
            downloaded=0,
            req_failed=len(missing_required),
            opt_failed=len(missing_optional),
            message=f"Incomplete Google Drive configuration: {missing_var} is not set.",
            level="error",
        )

    # Both env vars are present and at least one file needs downloading.
    raw_b64 = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON_B64", "")
    raw_folder_id = os.getenv("GOOGLE_DRIVE_FOLDER_ID", "")
    result_by_path = {entry["path"]: entry for entry in file_results}
    downloaded_count = 0
    req_failed = 0
    opt_failed = 0
    session = None

    def _fail_init(msg: str) -> dict[str, Any]:
        for spec in missing_specs:
            result_by_path[spec.rel_path].update({"status": "failed", "detail": msg})
        has_req = bool(missing_required)
        return _finish(
            cfg=True,
            status="failed" if has_req else "synced_with_warnings",
            ok=not has_req,
            req_missing=has_req,
            downloaded=0,
            req_failed=len(missing_required),
            opt_failed=len(missing_optional),
            message=f"Google Drive sync {'failed' if has_req else 'warning (optional file only)'}: {msg}",
            level="error" if has_req else "warning",
        )

    try:
        sa_info = decode_service_account_info(raw_b64)
        folder_id = _validate_folder_id(raw_folder_id)
        factory = session_factory or build_drive_session
        session = factory(sa_info)
        path_index = index_drive_folder(session, folder_id)
    except (ValueError, RuntimeError) as exc:
        return _fail_init(str(exc))
    except GoogleAuthError:
        return _fail_init(
            "Google Drive authentication failed. Verify service account credentials and Drive API enablement."
        )
    except requests.RequestException:
        return _fail_init(
            "Network error while contacting Google Drive API. Verify outbound connectivity and retry."
        )
    except Exception:
        return _fail_init("Unexpected error while initializing Google Drive sync.")

    def _record_failure(spec: RequiredFileSpec, detail: str) -> None:
        nonlocal req_failed, opt_failed
        if spec.required:
            req_failed += 1
        else:
            opt_failed += 1
        result_by_path[spec.rel_path].update({"status": "failed", "detail": detail})

    try:
        for spec in missing_specs:
            matches = path_index.get(spec.rel_path, [])
            if len(matches) == 0:
                _record_failure(spec, f"Exact path not found inside Google Drive folder: {spec.rel_path}")
                continue
            if len(matches) > 1:
                _record_failure(
                    spec,
                    f"Multiple duplicate files ({len(matches)}) found at path: {spec.rel_path}",
                )
                continue
            dest = root / spec.rel_path
            try:
                written = download_drive_file(session, matches[0], dest, spec, root)
                downloaded_count += 1
                result_by_path[spec.rel_path].update({
                    "status": "downloaded",
                    "size_bytes": written,
                    "detail": "Downloaded from Google Drive and validated.",
                })
            except (ValueError, RuntimeError) as exc:
                _record_failure(spec, str(exc))
            except GoogleAuthError:
                _record_failure(spec, f"Authentication error while downloading {spec.rel_path}.")
            except requests.RequestException:
                _record_failure(spec, f"Network error while downloading {spec.rel_path}.")
            except OSError:
                _record_failure(spec, f"Filesystem write error for {spec.rel_path}.")
    finally:
        close_fn = getattr(session, "close", None)
        if callable(close_fn):
            try:
                close_fn()
            except Exception:
                pass

    if req_failed > 0:
        failed_paths = [f["path"] for f in file_results if f["status"] == "failed" and f.get("required", True)]
        return _finish(
            cfg=True,
            status="failed",
            ok=False,
            req_missing=True,
            downloaded=downloaded_count,
            req_failed=req_failed,
            opt_failed=opt_failed,
            message=(
                f"Google Drive sync incomplete: {downloaded_count} downloaded, {skipped_count} already valid, "
                f"{req_failed} required failed ({', '.join(failed_paths)})."
            ),
            level="error",
        )

    if opt_failed > 0:
        opt_paths = [f["path"] for f in file_results if f["status"] == "failed" and not f.get("required", True)]
        return _finish(
            cfg=True,
            status="synced_with_warnings",
            ok=True,
            req_missing=False,
            downloaded=downloaded_count,
            req_failed=0,
            opt_failed=opt_failed,
            message=(
                f"Google Drive sync ready with optional warning: {downloaded_count} downloaded, "
                f"{skipped_count} already valid, {opt_failed} optional unavailable ({', '.join(opt_paths)})."
            ),
            level="warning",
        )

    return _finish(
        cfg=True,
        status="synced",
        ok=True,
        req_missing=False,
        downloaded=downloaded_count,
        req_failed=0,
        opt_failed=0,
        message=f"Google Drive sync complete: {downloaded_count} downloaded, {skipped_count} already valid.",
    )
