"""SolarSaathi 2.1 — FastAPI application entrypoint with RBAC, user isolation, and rate limiting."""

from __future__ import annotations

import asyncio
import io
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager

import pandas as pd
from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse

from .adoption import get_or_init_journey, save_journey
from .demo_data import get_demo_bundle
from .config import (
    APP_NAME,
    APP_VERSION,
    CORS_ORIGINS,
    MAX_CSV_COLS,
    MAX_CSV_ROWS,
    MAX_UPLOAD_MB,
    RATE_LIMIT_PER_MINUTE,
)
from .db import (
    clear_copilot_history,
    create_knowledge_submission,
    delete_scenario,
    get_copilot_history,
    get_logs_summary,
    get_report,
    init_db,
    list_assessments,
    list_copilot_sessions,
    list_knowledge_submissions,
    list_reports,
    list_scenarios,
    log_error,
    log_request,
    rename_copilot_session,
    review_knowledge_submission,
    save_assessment,
    save_copilot_feedback,
    save_copilot_message,
    save_report,
    save_scenario,
)
from .firebase_auth import (
    Identity,
    is_firebase_backend_ready,
    require_admin,
    require_personal_access,
    resolve_identity,
)
from .gdrive_sync import (
    mark_gdrive_sync_in_progress,
    should_sync_in_background,
    sync_required_files_from_gdrive,
)
from .knowledge_base import list_categories, search_knowledge
from .policy_registry import (
    create_policy_record,
    get_active_policy_map,
    get_policy_audit_log,
    list_policies,
    seed_policies_if_empty,
    transition_policy_status,
)
from .schemas import (
    AdoptionSaveRequest,
    AdvisorRequest,
    AssessmentSaveRequest,
    CopilotChatRequest,
    CopilotFeedbackRequest,
    CopilotRenameRequest,
    KnowledgeReviewRequest,
    KnowledgeSubmitRequest,
    PolicyCreateRequest,
    PolicyTransitionRequest,
    ReportGenerateRequest,
    ScenarioSaveRequest,
    SensitivityRequest,
    SimulatorRequest,
    SinglePredictRequest,
)
from .services import (
    build_report_csv,
    build_report_html,
    compute_advisor,
    copilot_answer,
    get_circle_peer_benchmark,
    get_combined_df,
    get_consumer_replay,
    get_dataset_overview,
    get_discom_anomalies,
    get_discom_summary,
    get_metrics,
    get_model_bundle,
    get_overview_payload,
    get_readiness_status,
    get_system_status,
    get_val_consumers_list,
    get_val_preds_df,
    get_validation_payload,
    predict_batch_csv,
    predict_single,
    run_sensitivity,
    run_simulator,
)

# In-memory sliding-window rate limiter (per client IP, reset on restart)
_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)


async def _run_sync_and_clear_caches() -> None:
    sync_result = await asyncio.to_thread(sync_required_files_from_gdrive)
    if sync_result.get("downloaded_count", 0) > 0:
        get_metrics.cache_clear()
        get_model_bundle.cache_clear()
        get_combined_df.cache_clear()
        get_val_preds_df.cache_clear()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    seed_policies_if_empty()
    sync_task: asyncio.Task[None] | None = None
    run_bg, req_missing = await asyncio.to_thread(should_sync_in_background)
    if run_bg:
        mark_gdrive_sync_in_progress(required_missing=req_missing)
        sync_task = asyncio.create_task(_run_sync_and_clear_caches())
    else:
        await _run_sync_and_clear_caches()
    try:
        yield
    finally:
        if sync_task is not None and not sync_task.done():
            sync_task.cancel()
            try:
                await sync_task
            except asyncio.CancelledError:
                pass


app = FastAPI(title=APP_NAME, version=APP_VERSION, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_and_audit_middleware(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/") and path not in {"/api/health", "/api/ready"} and RATE_LIMIT_PER_MINUTE > 0:
        client_ip = request.client.host if request.client else "unknown"
        now_ts = time.time()
        bucket = _RATE_BUCKETS[client_ip]
        while bucket and now_ts - bucket[0] > 60.0:
            bucket.popleft()
        if len(bucket) >= RATE_LIMIT_PER_MINUTE:
            return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded. Please retry shortly."})
        bucket.append(now_ts)

    t0 = time.perf_counter()
    try:
        response = await call_next(request)
        ms = (time.perf_counter() - t0) * 1000.0
        if path.startswith("/api/"):
            log_request(request.method, path, response.status_code, ms)
        return response
    except Exception as exc:
        log_error(path, type(exc).__name__, str(exc))
        raise


@app.exception_handler(ValueError)
async def value_error_handler(request, exc: ValueError):
    log_error(request.url.path, "ValueError", str(exc))
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.exception_handler(LookupError)
async def lookup_error_handler(request, exc: LookupError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(FileNotFoundError)
async def not_found_handler(request, exc: FileNotFoundError):
    log_error(request.url.path, "FileNotFoundError", str(exc))
    return JSONResponse(status_code=503, content={"detail": str(exc)})


# --- Health, Readiness & Auth ---
@app.get("/api/health")
def health():
    return {"status": "ok", "app": APP_NAME, "version": APP_VERSION}


@app.get("/api/ready")
def ready():
    payload = get_readiness_status()
    return JSONResponse(status_code=200 if payload["ready"] else 503, content=payload)


@app.get("/api/auth/me")
def auth_me(ident: Identity = Depends(resolve_identity)):
    if not ident.authenticated:
        if not is_firebase_backend_ready():
            raise HTTPException(status_code=503, detail="Firebase auth verifier not configured.")
        raise HTTPException(status_code=401, detail="Authentication required.")
    return ident.to_dict()


# --- Executive Overview ---
@app.get("/api/overview")
def overview():
    return get_overview_payload()


# --- Policy Registry (Central Source of Truth) ---
@app.get("/api/policies")
def policies_public(category: str | None = Query(default=None), as_of_date: str | None = Query(default=None)):
    return {"policies": list_policies(published_only=True, category=category, as_of_date=as_of_date)}


@app.get("/api/demo/bundle")
def demo_bundle():
    """Read-only synthetic Hackathon Demo Mode payload (never writes to user DB tables)."""
    return get_demo_bundle()


@app.get("/api/policies/active")
def policies_active_map(
    as_of_date: str | None = Query(default=None),
    consumer_category: str | None = Query(default=None),
):
    return {"active": get_active_policy_map(as_of_date=as_of_date, consumer_category=consumer_category)}


# --- Smart Household Solar Advisor & Saved Assessments ---
@app.post("/api/advisor/calculate")
def advisor_calculate(req: AdvisorRequest):
    return compute_advisor(req)


@app.get("/api/advisor/peer-benchmark")
def advisor_peer_benchmark(circle: str = Query(default="Bhubaneswar (Circle I)")):
    return get_circle_peer_benchmark(circle)


@app.get("/api/assessments")
def assessments_list(ident: Identity = Depends(require_personal_access)):
    return {"assessments": list_assessments(owner_uid=ident.uid)}


@app.post("/api/assessments")
def assessments_save(req: AssessmentSaveRequest, ident: Identity = Depends(require_personal_access)):
    res = compute_advisor(req.payload)
    aid = save_assessment(ident.uid, req.label, req.payload.model_dump(), res)
    return {"id": aid, "label": req.label, "owner_uid": ident.uid, "result": res}


# --- Solar Adoption Navigator (6 Stages + Readiness Completion) ---
@app.get("/api/adoption/journey")
def adoption_get(ident: Identity = Depends(require_personal_access)):
    return get_or_init_journey(ident.uid)


@app.put("/api/adoption/journey")
def adoption_save(req: AdoptionSaveRequest, ident: Identity = Depends(require_personal_access)):
    return save_journey(ident.uid, req.stages, req.assessment)


@app.post("/api/adoption/journey/reset")
def adoption_reset(ident: Identity = Depends(require_personal_access)):
    from .adoption import default_stages_state
    return save_journey(ident.uid, default_stages_state(), None)


# --- AI Prediction Laboratory ---
@app.get("/api/ml/metrics")
def ml_metrics():
    return get_metrics()


@app.get("/api/ml/dataset-overview")
def ml_dataset_overview():
    return get_dataset_overview()


@app.get("/api/ml/validation")
def ml_validation(model_key: str = Query(default="pred_solar_gen_kwh")):
    return get_validation_payload(model_key=model_key)


@app.get("/api/ml/consumers")
def ml_consumers():
    return {"consumers": get_val_consumers_list()}


@app.get("/api/ml/replay/{anon_id}")
def ml_replay(anon_id: str):
    return get_consumer_replay(anon_id)


@app.post("/api/ml/predict")
def ml_predict_single(req: SinglePredictRequest):
    return predict_single(req)


@app.post("/api/ml/predict-csv")
async def ml_predict_csv(
    file: UploadFile = File(...),
    deduplicate: bool = Query(default=True),
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a .csv file matching the test schema.")

    # Incremental chunked read: abort immediately if byte limit is exceeded
    max_bytes = max(1, int(MAX_UPLOAD_MB * 1024 * 1024))
    chunk_size = 64 * 1024
    total_bytes = 0
    buf_bytes = bytearray()
    try:
        while True:
            chunk = await file.read(chunk_size)
            if not chunk:
                break
            total_bytes += len(chunk)
            if total_bytes > max_bytes:
                raise HTTPException(
                    status_code=413,
                    detail=f"CSV upload exceeds limit of {MAX_UPLOAD_MB:.2f} MB (aborted during streaming read).",
                )
            buf_bytes.extend(chunk)
    finally:
        await file.close()

    if total_bytes == 0 or not buf_bytes.strip():
        raise HTTPException(status_code=400, detail="Uploaded CSV file is empty.")

    try:
        text = buf_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="Invalid file encoding: CSV must be valid UTF-8 text.")

    try:
        # Read header first to guard against excessive/unexpected columns before full parse
        header_df = pd.read_csv(io.StringIO(text), nrows=0)
        if len(header_df.columns) == 0:
            raise HTTPException(status_code=400, detail="CSV file contains no header columns.")
        if len(header_df.columns) > MAX_CSV_COLS:
            raise HTTPException(
                status_code=400,
                detail=f"CSV contains {len(header_df.columns)} columns (maximum allowed: {MAX_CSV_COLS}).",
            )
        required_cols = {"cons_code", "pstng_date_new", "tot_imp_units_kwh", "tot_exp_units_kwh"}
        missing_cols = sorted(required_cols - set(header_df.columns))
        if missing_cols:
            raise HTTPException(status_code=400, detail=f"Missing required columns: {missing_cols}")

        df = pd.read_csv(io.StringIO(text), nrows=MAX_CSV_ROWS + 1)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Malformed CSV content: {exc}")

    if len(df) == 0:
        raise HTTPException(status_code=400, detail="CSV contains a header row but zero data rows.")
    if len(df) > MAX_CSV_ROWS:
        raise HTTPException(
            status_code=400,
            detail=f"CSV exceeds maximum row limit of {MAX_CSV_ROWS:,} rows.",
        )

    for num_col in ("tot_imp_units_kwh", "tot_exp_units_kwh"):
        coerced = pd.to_numeric(df[num_col], errors="coerce")
        if coerced.isna().any() and df[num_col].notna().any():
            bad_rows = int((coerced.isna() & df[num_col].notna()).sum())
            raise HTTPException(
                status_code=400,
                detail=f"Column '{num_col}' contains {bad_rows} non-numeric value(s).",
            )
        df[num_col] = coerced

    preds = predict_batch_csv(df, deduplicate=deduplicate)
    out_buf = io.StringIO()
    preds.to_csv(out_buf, index=False)
    out_buf.seek(0)
    return StreamingResponse(
        iter([out_buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="TEAMID_S5_predictions.csv"'},
    )


# --- DISCOM Intelligence ---
@app.get("/api/discom/summary")
def discom_summary(
    circles: list[str] | None = Query(default=None, description="Repeat param for each circle name"),
    split: str = Query(default="all"),
    active_only: bool = Query(default=False),
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
):
    cir_list = [c.strip() for c in circles if c.strip()] if circles else None
    return get_discom_summary(circles=cir_list, split=split, active_only=active_only, date_from=date_from, date_to=date_to)


@app.get("/api/discom/anomalies")
def discom_anomalies(
    anomaly_type: str = Query(default="exp_no_gen"),
    circles: list[str] | None = Query(default=None),
):
    cir_list = [c.strip() for c in circles if c.strip()] if circles else None
    return get_discom_anomalies(anomaly_type=anomaly_type, circles=cir_list)


@app.get("/api/discom/export")
def discom_export(circles: list[str] | None = Query(default=None)):
    cir_list = [c.strip() for c in circles if c.strip()] if circles else None
    summary = get_discom_summary(circles=cir_list)
    csv_text = pd.DataFrame(summary["circles"]).to_csv(index=False)
    return StreamingResponse(
        iter([csv_text]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="discom_circle_summary_anonymised.csv"'},
    )


# --- Solar AI Copilot (User-Isolated) ---
@app.post("/api/copilot/chat")
def copilot_chat(req: CopilotChatRequest, ident: Identity = Depends(require_personal_access)):
    history = get_copilot_history(req.session_id, owner_uid=ident.uid, limit=12)
    save_copilot_message(req.session_id, "user", req.question, owner_uid=ident.uid)
    ans = copilot_answer(req.question, req.advisor_result, history=history, lang=req.lang)
    save_copilot_message(req.session_id, "assistant", ans["reply"], ans["mode"], owner_uid=ident.uid)
    return ans


@app.get("/api/copilot/sessions")
def copilot_sessions(ident: Identity = Depends(require_personal_access)):
    return {"sessions": list_copilot_sessions(owner_uid=ident.uid)}


@app.patch("/api/copilot/sessions/{session_id}")
def copilot_rename(session_id: str, req: CopilotRenameRequest, ident: Identity = Depends(require_personal_access)):
    rename_copilot_session(session_id, req.title, owner_uid=ident.uid)
    return {"ok": True, "session_id": session_id, "title": req.title}


@app.get("/api/copilot/history")
def copilot_history(session_id: str = Query(default="default"), ident: Identity = Depends(require_personal_access)):
    return {"session_id": session_id, "messages": get_copilot_history(session_id, owner_uid=ident.uid)}


@app.delete("/api/copilot/history")
def copilot_clear(session_id: str = Query(default="default"), ident: Identity = Depends(require_personal_access)):
    clear_copilot_history(session_id, owner_uid=ident.uid)
    return {"ok": True}


@app.post("/api/copilot/feedback")
def copilot_feedback(req: CopilotFeedbackRequest, ident: Identity = Depends(require_personal_access)):
    fid = save_copilot_feedback(ident.uid, req.session_id, req.message_index, req.rating, req.note)
    return {"ok": True, "id": fid}


# --- Solar Knowledge Hub ---
@app.get("/api/knowledge")
def knowledge(
    q: str = Query(default=""),
    category: str | None = Query(default=None),
    verification_status: str | None = Query(default=None),
    doc_type: str | None = Query(default=None),
):
    return {
        "categories": list_categories(),
        "items": search_knowledge(q, category, verification_status=verification_status, doc_type=doc_type),
    }


@app.post("/api/knowledge/submit")
def knowledge_submit(req: KnowledgeSubmitRequest, ident: Identity = Depends(require_personal_access)):
    sid = create_knowledge_submission(
        req.title, req.category, req.summary, req.source_url, req.publisher,
        submitted_by=ident.email or ident.uid,
    )
    return {"ok": True, "id": sid, "status": "pending"}


# --- What-If Simulator (User-Isolated Saved Scenarios) ---
@app.post("/api/simulator/compare")
def simulator_compare(req: SimulatorRequest):
    return run_simulator(req)


@app.post("/api/simulator/sensitivity")
def simulator_sensitivity(req: SensitivityRequest):
    return run_sensitivity(req)


@app.get("/api/simulator/scenarios")
def simulator_scenarios_list(ident: Identity = Depends(require_personal_access)):
    return {"scenarios": list_scenarios(owner_uid=ident.uid)}


@app.post("/api/simulator/scenarios")
def simulator_scenarios_save(req: ScenarioSaveRequest, ident: Identity = Depends(require_personal_access)):
    sid = save_scenario(req.name, req.payload, req.result, owner_uid=ident.uid)
    return {"id": sid, "name": req.name}


@app.delete("/api/simulator/scenarios/{scenario_id}")
def simulator_scenarios_delete(scenario_id: int, ident: Identity = Depends(require_personal_access)):
    ok = delete_scenario(scenario_id, owner_uid=ident.uid)
    if not ok:
        raise HTTPException(status_code=404, detail="Scenario not found.")
    return {"ok": True}


# --- Report Generator (User-Isolated SQLite Persistence) ---
@app.get("/api/reports")
def reports_list(ident: Identity = Depends(require_personal_access)):
    return {"reports": list_reports(owner_uid=ident.uid)}


@app.post("/api/reports/generate")
def reports_generate(req: ReportGenerateRequest, ident: Identity = Depends(require_personal_access)):
    if req.report_type == "household":
        if not req.advisor_payload:
            raise HTTPException(status_code=400, detail="advisor_payload is required for household report.")
        summary = compute_advisor(req.advisor_payload)
        title = req.title or f"Household Solar Estimate ({req.advisor_payload.capacity_kw:.1f} kW)"
    elif req.report_type == "readiness":
        summary = get_or_init_journey(ident.uid)
        title = req.title or f"Solar Adoption Readiness ({summary['readiness']['overall_pct']}%)"
    elif req.report_type == "scenario":
        if not req.scenario_payload:
            raise HTTPException(status_code=400, detail="scenario_payload is required for scenario report.")
        summary = req.scenario_payload
        title = req.title or "Scenario Comparison Report"
    elif req.report_type == "model":
        summary = get_metrics()
        title = req.title or f"ML Evaluation Report ({summary.get('selected_model', 'v3')})"
    elif req.report_type == "discom":
        summary = get_discom_summary(circles=req.circles)
        title = req.title or "DISCOM Anonymised Analytics Report"
    else:
        if not req.prediction_payload:
            raise HTTPException(status_code=400, detail="prediction_payload is required for prediction report.")
        summary = predict_single(req.prediction_payload)
        title = req.title or f"Solar Generation Prediction ({summary['pred_solar_gen_kwh']} kWh)"

    html_content = build_report_html(req.report_type, title, summary)
    report_id = save_report(req.report_type, title, summary, html_content, owner_uid=ident.uid)
    return {"id": report_id, "report_type": req.report_type, "title": title, "summary": summary}


@app.get("/api/reports/{report_id}/download")
def reports_download(report_id: int, ident: Identity = Depends(require_personal_access)):
    rec = get_report(report_id, owner_uid=ident.uid)
    if not rec:
        raise HTTPException(status_code=404, detail="Report not found.")
    return HTMLResponse(
        content=rec["html_content"],
        headers={"Content-Disposition": f'attachment; filename="solarsaathi_report_{report_id}.html"'},
    )


@app.get("/api/reports/{report_id}/csv")
def reports_download_csv(report_id: int, ident: Identity = Depends(require_personal_access)):
    rec = get_report(report_id, owner_uid=ident.uid)
    if not rec:
        raise HTTPException(status_code=404, detail="Report not found.")
    csv_text = build_report_csv(rec["report_type"], rec["summary"])
    return StreamingResponse(
        iter([csv_text]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="solarsaathi_report_{report_id}.csv"'},
    )


# --- Admin & Monitoring (Strictly RBAC-Protected Sensitive Operations) ---
@app.get("/api/admin/status")
def admin_status(ident: Identity = Depends(resolve_identity)):
    logs = get_logs_summary(limit=25)
    return {
        "system": get_system_status(),
        "readiness": get_readiness_status(),
        "admin_authorized": ident.is_admin,
        "role": ident.role,
        "monitoring": {
            "counts": logs["counts"],
            "recent_requests": logs["recent_requests"] if ident.is_admin else [],
            "recent_errors": logs["recent_errors"] if ident.is_admin else [],
            "logs_redacted": not ident.is_admin,
        },
        "knowledge_submissions": list_knowledge_submissions() if ident.is_admin else [],
    }


@app.get("/api/admin/logs")
def admin_logs(limit: int = Query(default=40, ge=1, le=200), _: Identity = Depends(require_admin)):
    return get_logs_summary(limit=limit)


@app.get("/api/admin/policies")
def admin_policies_list(_: Identity = Depends(require_admin)):
    return {"policies": list_policies(published_only=False), "audit_log": get_policy_audit_log()}


@app.post("/api/admin/policies")
def admin_policies_create(req: PolicyCreateRequest, ident: Identity = Depends(require_admin)):
    return create_policy_record(req.model_dump(), actor=ident.email or ident.uid)


@app.post("/api/admin/policies/{policy_id}/transition")
def admin_policies_transition(policy_id: int, req: PolicyTransitionRequest, ident: Identity = Depends(require_admin)):
    return transition_policy_status(policy_id, req.status, actor=ident.email or ident.uid, note=req.note)


@app.post("/api/admin/knowledge/{sub_id}/review")
def admin_knowledge_review(sub_id: int, req: KnowledgeReviewRequest, ident: Identity = Depends(require_admin)):
    ok = review_knowledge_submission(sub_id, req.status, reviewer=ident.email or ident.uid)
    if not ok:
        raise HTTPException(status_code=404, detail="Submission not found.")
    return {"ok": True}


@app.post("/api/admin/reload-caches")
def admin_reload_caches(_: Identity = Depends(require_admin)):
    get_metrics.cache_clear()
    return {"ok": True, "message": "Metrics cache cleared."}
