"""Unit and integration tests for secure Google Drive startup synchronization."""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import pickle
import sys
import tempfile
from pathlib import Path
from typing import Any

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

# Isolate test DB from MVP DB
_tmp_db = Path(tempfile.gettempdir()) / "solarsaathi_test_gdrive.db"
if _tmp_db.exists():
    _tmp_db.unlink()
os.environ["SOLARSAATHI_DB_PATH"] = str(_tmp_db)
os.environ["SOLARSAATHI_ALLOW_GUEST_MODE"] = "true"

from solarsaathi.backend import gdrive_sync
from solarsaathi.backend import main as main_mod


def _make_parquet_bytes(rows: list[dict[str, Any]]) -> bytes:
    table = pa.Table.from_pandas(pd.DataFrame(rows), preserve_index=False)
    buf = io.BytesIO()
    pq.write_table(table, buf)
    return buf.getvalue()


def _make_six_synthetic_files() -> dict[str, bytes]:
    train_bytes = _make_parquet_bytes([
        {"cons_code": "SYN_TR_1", "pstng_date_new": "2026-01-01", "tot_sol_gen_units_kwh": 111.0},
    ])
    val_bytes = _make_parquet_bytes([
        {"cons_code": "SYN_VA_1", "pstng_date_new": "2026-02-01", "tot_sol_gen_units_kwh": 222.0},
    ])
    test_bytes = _make_parquet_bytes([
        {"cons_code": "SYN_TE_1", "pstng_date_new": "2026-03-01"},
    ])
    val_preds_bytes = _make_parquet_bytes([
        {"cons_code": "SYN_VA_1", "pstng_date_new": "2026-02-01", "tot_sol_gen_units_kwh": 222.0},
    ])
    joblib_bytes = pickle.dumps({"synthetic_model": "x" * 2048}, protocol=4)
    csv_bytes = (
        "cons_code,pstng_date_new,pred_solar_gen_kwh\n"
        "SYN_TE_1,2026-03-01,150.25\n"
    ).encode("utf-8")
    return {
        "statement_5/train/rooftop_solar_monthly.parquet": train_bytes,
        "statement_5/val/rooftop_solar_monthly.parquet": val_bytes,
        "statement_5/test/rooftop_solar_monthly.parquet": test_bytes,
        "models/best_model.joblib": joblib_bytes,
        "artifacts/val_predictions.parquet": val_preds_bytes,
        "outputs/TEAMID_S5_predictions.csv": csv_bytes,
    }


def _make_sa_b64(overrides: dict[str, Any] | None = None) -> tuple[str, dict[str, Any]]:
    info: dict[str, Any] = {
        "type": "service_account",
        "project_id": "synthetic-proj",
        "client_email": "secret-sa@synthetic-proj.iam.gserviceaccount.com",
        "private_key": "-----BEGIN PRIVATE KEY-----\nSYNTHETIC_SECRET_KEY\n-----END PRIVATE KEY-----\n",
        "token_uri": "https://oauth2.googleapis.com/token",
    }
    if overrides:
        info.update(overrides)
    raw = json.dumps(info).encode("utf-8")
    return base64.b64encode(raw).decode("ascii"), info


class _FakeResponse:
    def __init__(
        self,
        status_code: int = 200,
        json_data: dict[str, Any] | None = None,
        body: bytes = b"",
        headers: dict[str, str] | None = None,
    ):
        self.status_code = status_code
        self._json = json_data
        self._body = body
        self.headers = headers or {"Content-Type": "application/octet-stream"}

    def json(self) -> dict[str, Any]:
        assert self._json is not None
        return self._json

    def iter_content(self, chunk_size: int = 1024):
        for i in range(0, len(self._body), chunk_size):
            yield self._body[i : i + chunk_size]

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


class _FakeDriveSession:
    """In-memory Google Drive v3 API mock supporting nested folder trees."""

    def __init__(
        self,
        root_id: str,
        file_map: dict[str, bytes],
        *,
        list_status: int = 200,
        duplicate_path: str | None = None,
        corrupt_md5_for: str | None = None,
        html_for: str | None = None,
        sheet_mime_for: str | None = None,
    ):
        self.root_id = root_id
        self.list_status = list_status
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.folders: dict[str, list[dict[str, Any]]] = {root_id: []}
        self.blobs: dict[str, bytes] = {}

        folder_ids: dict[str, str] = {"": root_id}
        seq = 0

        def ensure_folder(parts: tuple[str, ...]) -> str:
            nonlocal seq
            cur_path = ""
            parent_id = root_id
            for part in parts:
                cur_path = f"{cur_path}/{part}" if cur_path else part
                if cur_path in folder_ids:
                    parent_id = folder_ids[cur_path]
                    continue
                seq += 1
                fid = f"folder_{seq}"
                folder_ids[cur_path] = fid
                self.folders[fid] = []
                self.folders[parent_id].append({
                    "id": fid,
                    "name": part,
                    "mimeType": gdrive_sync.FOLDER_MIME,
                })
                parent_id = fid
            return parent_id

        for rel_path, content in file_map.items():
            parts = tuple(rel_path.split("/"))
            parent_id = ensure_folder(parts[:-1])
            count = 2 if duplicate_path == rel_path else 1
            for _ in range(count):
                seq += 1
                file_id = f"file_{seq}"
                self.blobs[file_id] = b"<html>error</html>" if html_for == rel_path else content
                md5 = hashlib.md5(content).hexdigest()
                if corrupt_md5_for == rel_path:
                    md5 = "0" * 32
                mime = (
                    "application/vnd.google-apps.spreadsheet"
                    if sheet_mime_for == rel_path
                    else "application/octet-stream"
                )
                self.folders[parent_id].append({
                    "id": file_id,
                    "name": parts[-1],
                    "mimeType": mime,
                    "size": str(len(self.blobs[file_id])),
                    "md5Checksum": md5,
                })
        self._html_for_ids = {
            fid for fid, blob in self.blobs.items() if blob.startswith(b"<html>")
        }

    def get(self, url: str, params: dict[str, Any] | None = None, stream: bool = False, timeout=None):
        p = params or {}
        self.calls.append((url, p))
        if url.endswith("/files"):
            if self.list_status != 200:
                return _FakeResponse(status_code=self.list_status)
            q = p.get("q", "")
            # Extract '<folder_id>' from query
            parent_id = q.split("'")[1]
            return _FakeResponse(status_code=200, json_data={"files": self.folders.get(parent_id, [])})

        file_id = url.rsplit("/", 1)[-1]
        if file_id not in self.blobs:
            return _FakeResponse(status_code=404)
        ctype = "text/html; charset=utf-8" if file_id in self._html_for_ids else "application/octet-stream"
        return _FakeResponse(status_code=200, body=self.blobs[file_id], headers={"Content-Type": ctype})

    def close(self):
        return None


def test_downloads_all_six_files_by_exact_folder_path(tmp_path, monkeypatch):
    files = _make_six_synthetic_files()
    sa_b64, _ = _make_sa_b64()
    fake_folder_id = "RootFolder1234567890"
    monkeypatch.setenv("GOOGLE_SERVICE_ACCOUNT_JSON_B64", sa_b64)
    monkeypatch.setenv("GOOGLE_DRIVE_FOLDER_ID", fake_folder_id)

    fake_session = _FakeDriveSession(fake_folder_id, files)
    res = gdrive_sync.sync_required_files_from_gdrive(
        target_root=tmp_path,
        session_factory=lambda _info: fake_session,
    )
    assert res["ok"] is True
    assert res["status"] == "synced"
    assert res["downloaded_count"] == 6
    assert res["skipped_count"] == 0
    assert res["failed_count"] == 0

    # Ensure each identically named parquet landed in its exact split directory!
    tr = pd.read_parquet(tmp_path / "statement_5/train/rooftop_solar_monthly.parquet")
    va = pd.read_parquet(tmp_path / "statement_5/val/rooftop_solar_monthly.parquet")
    te = pd.read_parquet(tmp_path / "statement_5/test/rooftop_solar_monthly.parquet")
    assert tr["cons_code"].iloc[0] == "SYN_TR_1"
    assert va["cons_code"].iloc[0] == "SYN_VA_1"
    assert te["cons_code"].iloc[0] == "SYN_TE_1"
    assert "tot_sol_gen_units_kwh" not in te.columns
    assert (tmp_path / "models/best_model.joblib").read_bytes() == files["models/best_model.joblib"]
    assert (tmp_path / "artifacts/val_predictions.parquet").exists()
    assert (tmp_path / "outputs/TEAMID_S5_predictions.csv").exists()

    # Running a second time must skip ALL downloads with ZERO Drive API calls!
    called = False

    def fail_if_called(_info):
        nonlocal called
        called = True
        raise AssertionError("Drive session should not be built when all 6 valid files exist!")

    res2 = gdrive_sync.sync_required_files_from_gdrive(target_root=tmp_path, session_factory=fail_if_called)
    assert res2["ok"] is True
    assert res2["status"] == "skipped_all_present"
    assert res2["downloaded_count"] == 0
    assert res2["skipped_count"] == 6
    assert called is False


def test_skips_valid_existing_and_redownloads_corrupt_or_swapped_file(tmp_path, monkeypatch):
    files = _make_six_synthetic_files()
    sa_b64, _ = _make_sa_b64()
    fake_folder_id = "RootFolder1234567890"
    monkeypatch.setenv("GOOGLE_SERVICE_ACCOUNT_JSON_B64", sa_b64)
    monkeypatch.setenv("GOOGLE_DRIVE_FOLDER_ID", fake_folder_id)

    # Pre-populate 4 valid files, put a SWAPPED test file in train/, and leave CSV missing
    for rel, content in files.items():
        if rel in {"statement_5/train/rooftop_solar_monthly.parquet", "outputs/TEAMID_S5_predictions.csv"}:
            continue
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content)
    swapped_train = tmp_path / "statement_5/train/rooftop_solar_monthly.parquet"
    swapped_train.parent.mkdir(parents=True, exist_ok=True)
    swapped_train.write_bytes(files["statement_5/test/rooftop_solar_monthly.parquet"])

    fake_session = _FakeDriveSession(fake_folder_id, files)
    res = gdrive_sync.sync_required_files_from_gdrive(
        target_root=tmp_path,
        session_factory=lambda _info: fake_session,
    )
    assert res["ok"] is True
    assert res["downloaded_count"] == 2
    assert res["skipped_count"] == 4
    tr_after = pd.read_parquet(swapped_train)
    assert tr_after["cons_code"].iloc[0] == "SYN_TR_1"


def test_rejects_duplicates_bad_md5_html_and_google_sheets(tmp_path, monkeypatch):
    files = _make_six_synthetic_files()
    sa_b64, _ = _make_sa_b64()
    fake_folder_id = "RootFolder1234567890"
    monkeypatch.setenv("GOOGLE_SERVICE_ACCOUNT_JSON_B64", sa_b64)
    monkeypatch.setenv("GOOGLE_DRIVE_FOLDER_ID", fake_folder_id)

    s_dup = _FakeDriveSession(fake_folder_id, files, duplicate_path="statement_5/val/rooftop_solar_monthly.parquet")
    r_dup = gdrive_sync.sync_required_files_from_gdrive(target_root=tmp_path / "d1", session_factory=lambda _: s_dup)
    assert r_dup["ok"] is False
    assert r_dup["failed_count"] == 1
    assert "duplicate" in r_dup["message"].lower() or any("duplicate" in f["detail"].lower() for f in r_dup["files"])

    s_md5 = _FakeDriveSession(fake_folder_id, files, corrupt_md5_for="models/best_model.joblib")
    r_md5 = gdrive_sync.sync_required_files_from_gdrive(target_root=tmp_path / "d2", session_factory=lambda _: s_md5)
    assert r_md5["ok"] is False
    assert not (tmp_path / "d2/models/best_model.joblib").exists()

    s_html = _FakeDriveSession(fake_folder_id, files, html_for="models/best_model.joblib")
    r_html = gdrive_sync.sync_required_files_from_gdrive(target_root=tmp_path / "d3", session_factory=lambda _: s_html)
    assert r_html["ok"] is False
    assert not (tmp_path / "d3/models/best_model.joblib").exists()

    s_sheet = _FakeDriveSession(fake_folder_id, files, sheet_mime_for="outputs/TEAMID_S5_predictions.csv")
    r_sheet = gdrive_sync.sync_required_files_from_gdrive(target_root=tmp_path / "d4", session_factory=lambda _: s_sheet)
    # outputs/TEAMID_S5_predictions.csv is optional: backend stays ready with a warning
    assert r_sheet["ok"] is True
    assert r_sheet["status"] == "synced_with_warnings"
    assert r_sheet["failed_count"] == 0
    assert r_sheet["optional_failed_count"] == 1
    assert any("google workspace" in f["detail"].lower() for f in r_sheet["files"])


def test_interrupted_download_preserves_existing_valid_file(tmp_path):
    files = _make_six_synthetic_files()
    dest = tmp_path / "models/best_model.joblib"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(files["models/best_model.joblib"])

    class _InterruptedResp:
        status_code = 200
        headers = {"Content-Type": "application/octet-stream"}

        def iter_content(self, chunk_size: int = 1024):
            yield b"\x80\x04partial"
            raise ConnectionResetError("simulated mid-stream disconnect")

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

    class _InterruptedSession:
        def get(self, *args, **kwargs):
            return _InterruptedResp()

    spec = next(s for s in gdrive_sync.REQUIRED_FILES if s.rel_path == "models/best_model.joblib")
    with pytest.raises(ConnectionResetError):
        gdrive_sync.download_drive_file(
            _InterruptedSession(),
            {"id": "file_1", "mimeType": "application/octet-stream", "size": str(len(files["models/best_model.joblib"]))},
            dest,
            spec,
            tmp_path,
        )
    # Valid existing file must remain byte-for-byte untouched and no temp files left behind
    assert dest.read_bytes() == files["models/best_model.joblib"]
    assert list(dest.parent.glob(".gdrive_*.tmp")) == []


def test_safe_diagnostics_and_zero_secret_leakage(tmp_path, monkeypatch):
    sa_b64, sa_info = _make_sa_b64()
    secret_folder_id = "SuperSecretFolderId999"

    def _assert_no_secrets(payload: dict[str, Any]):
        blob = json.dumps(payload)
        assert sa_b64 not in blob
        assert sa_info["private_key"] not in blob
        assert "SYNTHETIC_SECRET_KEY" not in blob
        assert sa_info["client_email"] not in blob
        assert secret_folder_id not in blob

    # 1. Partial env config
    monkeypatch.setenv("GOOGLE_SERVICE_ACCOUNT_JSON_B64", sa_b64)
    monkeypatch.delenv("GOOGLE_DRIVE_FOLDER_ID", raising=False)
    r_part = gdrive_sync.sync_required_files_from_gdrive(target_root=tmp_path / "p1")
    assert r_part["status"] == "partial_config" and r_part["ok"] is False
    _assert_no_secrets(r_part)

    # 2. Invalid base64
    monkeypatch.setenv("GOOGLE_SERVICE_ACCOUNT_JSON_B64", "not-valid-base64!!!")
    monkeypatch.setenv("GOOGLE_DRIVE_FOLDER_ID", secret_folder_id)
    r_b64 = gdrive_sync.sync_required_files_from_gdrive(target_root=tmp_path / "p2")
    assert r_b64["status"] == "failed" and r_b64["ok"] is False
    assert "base64" in r_b64["message"].lower()
    _assert_no_secrets(r_b64)

    # 3. Raw JSON pasted instead of base64
    monkeypatch.setenv("GOOGLE_SERVICE_ACCOUNT_JSON_B64", json.dumps(sa_info))
    r_raw = gdrive_sync.sync_required_files_from_gdrive(target_root=tmp_path / "p3")
    assert r_raw["status"] == "failed" and "base64-encoded" in r_raw["message"].lower()
    _assert_no_secrets(r_raw)

    # 4. Full URL pasted as folder ID
    monkeypatch.setenv("GOOGLE_SERVICE_ACCOUNT_JSON_B64", sa_b64)
    monkeypatch.setenv("GOOGLE_DRIVE_FOLDER_ID", f"https://drive.google.com/drive/folders/{secret_folder_id}")
    r_url = gdrive_sync.sync_required_files_from_gdrive(target_root=tmp_path / "p4")
    assert r_url["status"] == "failed" and "not a url" in r_url["message"].lower()
    _assert_no_secrets(r_url)

    # 5. Drive 403 access denied
    monkeypatch.setenv("GOOGLE_DRIVE_FOLDER_ID", secret_folder_id)
    s_403 = _FakeDriveSession(secret_folder_id, {}, list_status=403)
    r_403 = gdrive_sync.sync_required_files_from_gdrive(target_root=tmp_path / "p5", session_factory=lambda _: s_403)
    assert r_403["status"] == "failed" and "403" in r_403["message"]
    _assert_no_secrets(r_403)

    # 6. Missing credentials JSON field
    bad_b64, _ = _make_sa_b64({"private_key": ""})
    monkeypatch.setenv("GOOGLE_SERVICE_ACCOUNT_JSON_B64", bad_b64)
    r_miss = gdrive_sync.sync_required_files_from_gdrive(target_root=tmp_path / "p6")
    assert r_miss["status"] == "failed" and "private_key" in r_miss["message"]
    _assert_no_secrets(r_miss)


def test_fastapi_startup_hook_and_ready_fails_closed_on_drive_error(monkeypatch):
    calls: list[int] = []
    real_sync = gdrive_sync.sync_required_files_from_gdrive

    def spy_sync():
        calls.append(1)
        return real_sync()

    monkeypatch.setattr(main_mod, "sync_required_files_from_gdrive", spy_sync)
    with TestClient(main_mod.app) as client:
        assert len(calls) == 1
        assert client.get("/api/health").status_code == 200
        assert client.get("/docs").status_code == 200
        r_ok = client.get("/api/ready")
        assert r_ok.status_code == 200
        assert r_ok.json()["ready"] is True
        assert r_ok.json()["google_drive_sync"]["status"] == "skipped_all_present"

        # Simulate optional submission CSV warning: /api/ready MUST remain 200 (ready: true)
        gdrive_sync.set_gdrive_sync_status_for_test({
            "configured": True,
            "status": "synced_with_warnings",
            "ok": True,
            "required_missing": False,
            "downloaded_count": 5,
            "skipped_count": 0,
            "failed_count": 0,
            "optional_failed_count": 1,
            "message": "Google Drive sync ready with optional warning: outputs/TEAMID_S5_predictions.csv unavailable.",
            "checked_at_utc": "2026-12-21T00:00:00+00:00",
            "files": [{"path": "outputs/TEAMID_S5_predictions.csv", "required": False, "status": "failed", "size_bytes": 0, "detail": "missing"}],
        })
        r_opt = client.get("/api/ready")
        assert r_opt.status_code == 200
        assert r_opt.json()["ready"] is True
        assert any(c["key"] == "google_drive_sync" and c["status"] == "warning" for c in r_opt.json()["checks"])

        # Simulate background sync still downloading required files: /api/ready MUST return 503
        gdrive_sync.mark_gdrive_sync_in_progress(required_missing=True)
        r_syncing = client.get("/api/ready")
        assert r_syncing.status_code == 503
        assert r_syncing.json()["ready"] is False
        assert r_syncing.json()["google_drive_sync"]["status"] == "syncing"
        assert client.get("/api/health").status_code == 200

        # Simulate a REQUIRED file Drive sync failure: /api/ready MUST return 503
        gdrive_sync.set_gdrive_sync_status_for_test({
            "configured": True,
            "status": "failed",
            "ok": False,
            "required_missing": True,
            "downloaded_count": 4,
            "skipped_count": 0,
            "failed_count": 1,
            "optional_failed_count": 0,
            "message": "Google Drive sync incomplete: models/best_model.joblib failed.",
            "checked_at_utc": "2026-12-21T00:00:00+00:00",
            "files": [{"path": "models/best_model.joblib", "required": True, "status": "failed", "size_bytes": 0, "detail": "missing"}],
        })
        r_bad = client.get("/api/ready")
        assert r_bad.status_code == 503
        assert r_bad.json()["ready"] is False
        assert r_bad.json()["status"] == "unavailable"
        assert any(c["key"] == "google_drive_sync" and c["status"] == "unavailable" for c in r_bad.json()["checks"])
        # /api/health and /docs remain reachable so Render diagnostics still work
        assert client.get("/api/health").status_code == 200
        assert client.get("/docs").status_code == 200

    # Restore real sync status
    real_sync()
