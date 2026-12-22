"""Integration test suite for SolarSaathi 2.0 FastAPI backend."""

from __future__ import annotations

import io
import os
import sys
import tempfile
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

# Isolate test DB from MVP DB
_tmp_db = Path(tempfile.gettempdir()) / "solarsaathi_test_api.db"
if _tmp_db.exists():
    _tmp_db.unlink()
os.environ["SOLARSAATHI_DB_PATH"] = str(_tmp_db)
os.environ["SOLARSAATHI_ALLOW_GUEST_MODE"] = "true"

from solarsaathi.backend.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_overview(client):
    r = client.get("/api/overview")
    assert r.status_code == 200
    d = r.json()
    assert d["kpis"]["total_consumers"] == 1100
    assert d["kpis"]["cv_wape_pct"] < 15.0
    assert len(d["monthly_trends"]) == 12
    assert d["submission_status"]["rows"] == 1732
    assert d["submission_status"]["empty_dates"] == 2


def test_advisor_valid_and_roof_constraint(client):
    r = client.post(
        "/api/advisor/calculate",
        json={
            "monthly_consumption_kwh": 300,
            "tariff_mode": "oerc_slabs",
            "rooftop_area_sqft": 200,
            "capacity_kw": 3.0,
            "consumer_category": "Residential",
        },
    )
    assert r.status_code == 200
    d = r.json()
    assert d["ok"] is True
    assert d["outputs"]["central_subsidy_inr"] == 78000.0
    assert d["rooftop_analysis"]["roof_constrained"] is True
    assert d["rooftop_analysis"]["roof_max_kw"] == 2.0
    assert "explanation" in d and d["explanation"]["limitations"]


def test_advisor_invalid_inputs(client):
    r = client.post(
        "/api/advisor/calculate",
        json={"monthly_consumption_kwh": -10},
    )
    assert r.status_code == 422

    r2 = client.post(
        "/api/advisor/calculate",
        json={"monthly_consumption_kwh": 300, "tariff_mode": "flat", "tariff_inr_per_kwh": 0},
    )
    assert r2.status_code == 400


def test_ml_metrics_validation_and_predict(client):
    rm = client.get("/api/ml/metrics")
    assert rm.status_code == 200
    assert rm.json()["selected_model"]

    rv = client.get("/api/ml/validation?model_key=pred_solar_gen_kwh")
    assert rv.status_code == 200
    assert rv.json()["total_rows"] == 1800
    assert len(rv.json()["regime_breakdown"]) == 4

    rp = client.post(
        "/api/ml/predict",
        json={
            "tot_imp_units_kwh": 260,
            "tot_exp_units_kwh": 150,
            "bill_load": 2.0,
            "sanc_load": 3.0,
            "mru_type": "LTSOL",
        },
    )
    assert rp.status_code == 200
    assert rp.json()["pred_solar_gen_kwh"] >= 0
    assert "explanation" in rp.json()


def test_ml_predict_csv_batch(client):
    sample = pd.read_parquet(ROOT / "statement_5" / "test" / "rooftop_solar_monthly.parquet").head(25)
    buf = io.BytesIO()
    sample.to_csv(buf, index=False)
    buf.seek(0)
    r = client.post(
        "/api/ml/predict-csv?deduplicate=true",
        files={"file": ("sample.csv", buf.getvalue(), "text/csv")},
    )
    assert r.status_code == 200
    out = pd.read_csv(io.StringIO(r.text))
    assert list(out.columns) == ["cons_code", "pstng_date_new", "pred_solar_gen_kwh"]
    assert len(out) > 0


def test_ml_predict_minimal_4col_csv_batch(client):
    minimal = pd.DataFrame([
        {"cons_code": "SYNTH-01", "pstng_date_new": "2026-07-15", "tot_imp_units_kwh": 240.0, "tot_exp_units_kwh": 130.0},
        {"cons_code": "SYNTH-01", "pstng_date_new": "2026-08-15", "tot_imp_units_kwh": 210.0, "tot_exp_units_kwh": 115.0},
        {"cons_code": "SYNTH-02", "pstng_date_new": "", "tot_imp_units_kwh": 180.0, "tot_exp_units_kwh": 0.0},
    ])
    buf = io.BytesIO()
    minimal.to_csv(buf, index=False)
    buf.seek(0)
    r = client.post(
        "/api/ml/predict-csv?deduplicate=true",
        files={"file": ("minimal.csv", buf.getvalue(), "text/csv")},
    )
    assert r.status_code == 200
    out = pd.read_csv(io.StringIO(r.text))
    assert list(out.columns) == ["cons_code", "pstng_date_new", "pred_solar_gen_kwh"]
    assert len(out) == 3
    assert out["pred_solar_gen_kwh"].isna().sum() == 0
    assert (out["pred_solar_gen_kwh"] >= 0).all()
    assert out["pstng_date_new"].isna().sum() == 1


def test_discom_and_anomalies(client):
    rs = client.get("/api/discom/summary?split=all")
    assert rs.status_code == 200
    assert rs.json()["kpis"]["consumers"] == 936
    assert len(rs.json()["circles"]) == 5

    ra = client.get("/api/discom/anomalies?anomaly_type=exp_no_gen")
    assert ra.status_code == 200
    assert "rows" in ra.json()
    for row in ra.json()["rows"][:5]:
        assert row["anon_id"].startswith("Consumer-")

    # Regression test: circle names contain commas ("Electrical Circle,Cuttack")
    rcut = client.get("/api/discom/summary", params=[("circles", "Electrical Circle,Cuttack"), ("split", "all")])
    assert rcut.status_code == 200
    assert rcut.json()["kpis"]["consumers"] == 246

    re = client.get("/api/discom/export")
    assert re.status_code == 200
    assert "circle" in re.text


def test_copilot_and_knowledge(client):
    rc = client.post(
        "/api/copilot/chat",
        json={"session_id": "test-s1", "question": "What PM Surya Ghar subsidy do I get?"},
    )
    assert rc.status_code == 200
    assert "78,000" in rc.json()["reply"]
    assert len(rc.json()["citations"]) >= 1

    rh = client.get("/api/copilot/history?session_id=test-s1")
    assert rh.status_code == 200
    assert len(rh.json()["messages"]) == 2

    rk = client.get("/api/knowledge?q=oerc")
    assert rk.status_code == 200
    assert len(rk.json()["items"]) >= 1


def test_simulator_reports_and_admin(client):
    rsim = client.post(
        "/api/simulator/compare",
        json={"monthly_consumptions_kwh": [200, 350], "capacities_kw": [1, 2, 3]},
    )
    assert rsim.status_code == 200
    assert len(rsim.json()["scenarios"]) == 6

    rgen = client.post("/api/reports/generate", json={"report_type": "model"})
    assert rgen.status_code == 200
    rid = rgen.json()["id"]

    rdl = client.get(f"/api/reports/{rid}/download")
    assert rdl.status_code == 200
    assert "<table" in rdl.text

    rlist = client.get("/api/reports")
    assert rlist.status_code == 200
    assert len(rlist.json()["reports"]) >= 1

    radm = client.get("/api/admin/status")
    assert radm.status_code == 200
    assert radm.json()["system"]["api_status"] == "healthy"
    assert radm.json()["monitoring"]["counts"]["requests"] >= 1


def test_v21_peer_replay_and_sensitivity(client):
    rpb = client.get("/api/advisor/peer-benchmark?circle=Cuttack")
    assert rpb.status_code == 200
    assert rpb.json()["median_kwh"] > 0 and rpb.json()["active_bills"] > 0

    rc = client.get("/api/ml/consumers")
    assert rc.status_code == 200
    consumers = rc.json()["consumers"]
    assert len(consumers) == 166
    cid = consumers[0]["anon_id"]

    rr = client.get(f"/api/ml/replay/{cid}")
    assert rr.status_code == 200
    assert len(rr.json()["timeline"]) >= 1

    rs = client.post(
        "/api/simulator/sensitivity",
        json={"monthly_consumption_kwh": 300, "capacity_kw": 3.0},
    )
    assert rs.status_code == 200
    assert len(rs.json()["factors"]) == 4

    rc2 = client.post(
        "/api/copilot/chat",
        json={
            "session_id": "test-composite",
            "question": "I have a 350 sqft roof and use 400 units — what size, savings and subsidy do I get?",
        },
    )
    assert rc2.status_code == 200
    txt = rc2.json()["reply"]
    assert "350 sq ft" in txt and "400 kWh/mo" in txt and "78,000" in txt
    assert len(rc2.json()["citations"]) >= 1
    assert "tools_used" in rc2.json() and "tool_outputs" in rc2.json()


def test_readiness_dataset_overview_sessions_scenarios_and_admin_gate(client):
    rr = client.get("/api/ready")
    assert rr.status_code == 200
    rd = rr.json()
    assert rd["ready"] is True
    assert any(c["key"] == "model_artifact" and c["status"] == "available" for c in rd["checks"])

    rdo = client.get("/api/ml/dataset-overview")
    assert rdo.status_code == 200
    d = rdo.json()
    assert d["total_rows"] == 11869
    assert d["target_column"] == "tot_sol_gen_units_kwh"
    assert len(d["schema"]) >= 10

    rsess = client.get("/api/copilot/sessions")
    assert rsess.status_code == 200
    assert len(rsess.json()["sessions"]) >= 1

    rsave = client.post(
        "/api/simulator/scenarios",
        json={
            "name": "Synthetic 3kW Test",
            "payload": {"capacity_kw": 3.0, "monthly_consumption_kwh": 300},
            "result": {"est_monthly_savings_inr": 1420},
        },
    )
    assert rsave.status_code == 200
    sid = rsave.json()["id"]
    rlist = client.get("/api/simulator/scenarios")
    assert any(x["id"] == sid for x in rlist.json()["scenarios"])
    rdel = client.delete(f"/api/simulator/scenarios/{sid}")
    assert rdel.status_code == 200

    # Report CSV export
    rep = client.post("/api/reports/generate", json={"report_type": "model"}).json()
    rcsv = client.get(f"/api/reports/{rep['id']}/csv")
    assert rcsv.status_code == 200
    assert "cv_wape_pct" in rcsv.text

    # Scenario report type
    srep = client.post(
        "/api/reports/generate",
        json={
            "report_type": "scenario",
            "scenario_payload": {
                "scenarios": [
                    {
                        "label": "300 kWh · 3.0 kW",
                        "est_monthly_gen_kwh": 360,
                        "coverage_pct": 100,
                        "est_monthly_savings_inr": 1420,
                        "central_subsidy_inr": 78000,
                        "net_cost_inr": 102000,
                        "payback_years": 5.99,
                    }
                ]
            },
        },
    )
    assert srep.status_code == 200

    # Admin protected action must fail closed (403) when token is unset/wrong
    rpadm = client.post("/api/admin/reload-caches")
    assert rpadm.status_code == 403
    rpadm2 = client.post("/api/admin/reload-caches", headers={"Authorization": "Bearer fake-token"})
    assert rpadm2.status_code in {401, 403}

    # Firebase auth verifier endpoint must fail closed (401) on missing/invalid bearer token
    rauth1 = client.get("/api/auth/me")
    assert rauth1.status_code in {401, 503}
    rauth2 = client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"})
    assert rauth2.status_code in {401, 503}


def test_policy_registry_adoption_navigator_and_two_user_isolation(client):
    from solarsaathi.backend.firebase_auth import Identity, resolve_identity

    # 1. Public policy registry returns verified seeded records (FY 2026-27 active, FY 2025-26 expired)
    rp = client.get("/api/policies")
    assert rp.status_code == 200
    pols = rp.json()["policies"]
    keys = {p["policy_key"] for p in pols}
    assert {"pm_surya_ghar_cfa", "oerc_lt_domestic_slabs", "cea_co2_factor"}.issubset(keys)
    active = client.get("/api/policies/active").json()["active"]
    assert active["oerc_lt_domestic_slabs"]["version"] == 2
    assert active["oerc_lt_domestic_slabs"]["effective_from"] == "2026-04-01"
    assert "odisha_state_topup" not in active  # under_review must NOT enter active calculations

    # 2. Protected admin policy & logs endpoints fail closed without admin role
    assert client.get("/api/admin/logs").status_code == 403
    assert client.get("/api/admin/policies").status_code == 403

    # 3. Redacted logs in /api/admin/status for non-admin
    rstat = client.get("/api/admin/status").json()
    assert rstat["admin_authorized"] is False
    assert rstat["monitoring"]["logs_redacted"] is True
    assert rstat["monitoring"]["recent_requests"] == []

    # 4. Synthetic two-user isolation (User A vs User B) via FastAPI dependency override
    user_a = Identity(uid="synth-user-a", email="a@test.local", name="User A", role="household", email_verified=True, authenticated=True)
    user_b = Identity(uid="synth-user-b", email="b@test.local", name="User B", role="household", email_verified=True, authenticated=True)
    admin_u = Identity(uid="synth-admin", email="admin@test.local", name="Admin", role="admin", email_verified=True, authenticated=True)

    try:
        # User A creates scenario, copilot session, assessment, and adoption journey
        app.dependency_overrides[resolve_identity] = lambda: user_a
        sc_a = client.post(
            "/api/simulator/scenarios",
            json={"name": "UserA Private 3kW", "payload": {"k": 1}, "result": {"est_monthly_savings_inr": 1420}},
        ).json()
        client.post("/api/copilot/chat", json={"session_id": "priv-s1", "question": "Show adoption journey steps and subsidy"})
        client.patch("/api/copilot/sessions/priv-s1", json={"title": "User A Renamed"})
        client.post("/api/copilot/feedback", json={"session_id": "priv-s1", "message_index": 0, "rating": "up"})
        rep_a = client.post("/api/reports/generate", json={"report_type": "readiness"}).json()
        jr_a = client.get("/api/adoption/journey").json()
        assert jr_a["official_tracking_integrated"] is False
        assert any(t["item_type"] == "user_recorded" for st in jr_a["templates"] for t in st["tasks"])
        stages = jr_a["stages"]
        stages[0]["tasks"]["s1-t1"] = True
        stages[0]["tasks"]["s1-t2"] = True
        saved_j = client.put("/api/adoption/journey", json={"stages": stages, "assessment": {"capacity_kw": 3.0}}).json()
        assert saved_j["readiness"]["completed_tasks"] == 2
        assert saved_j["readiness"]["overall_pct"] > 0

        # User B MUST NOT see User A's scenario, session, report, or journey progress
        app.dependency_overrides[resolve_identity] = lambda: user_b
        assert all(s["id"] != sc_a["id"] for s in client.get("/api/simulator/scenarios").json()["scenarios"])
        assert client.delete(f"/api/simulator/scenarios/{sc_a['id']}").status_code == 404
        assert all(s["session_id"] != "priv-s1" for s in client.get("/api/copilot/sessions").json()["sessions"])
        assert client.get(f"/api/reports/{rep_a['id']}/download").status_code == 404
        assert client.get("/api/adoption/journey").json()["readiness"]["completed_tasks"] == 0

        # Admin CAN view logs, create & strictly transition policy lifecycle, and review knowledge submission
        app.dependency_overrides[resolve_identity] = lambda: admin_u
        assert client.get("/api/admin/logs").status_code == 200

        # Direct creation as published MUST fail (400)
        bad_direct = client.post(
            "/api/admin/policies",
            json={
                "policy_key": "synthetic_bad_direct",
                "title": "Blocked Direct Publish",
                "category": "Test",
                "publisher": "Unit Test",
                "source_url": "https://example.com/",
                "value": {"k": 1},
                "effective_from": "2026-01-01",
                "status": "published",
            },
        )
        assert bad_direct.status_code == 400

        created_p = client.post(
            "/api/admin/policies",
            json={
                "policy_key": "synthetic_test_policy",
                "title": "Synthetic Unit Test Policy",
                "category": "Test",
                "publisher": "Unit Test",
                "source_url": "https://example.com/",
                "value": {"note": "synthetic"},
                "effective_from": "2026-01-01",
                "status": "draft",
            },
        )
        assert created_p.status_code == 200
        pid = created_p.json()["id"]
        # Draft MUST NOT jump straight to published!
        assert client.post(f"/api/admin/policies/{pid}/transition", json={"status": "published", "note": "skip"}).status_code == 400
        assert client.post(f"/api/admin/policies/{pid}/transition", json={"status": "under_review", "note": "review"}).status_code == 200
        assert client.post(f"/api/admin/policies/{pid}/transition", json={"status": "verified", "note": "checked"}).status_code == 200
        pub = client.post(f"/api/admin/policies/{pid}/transition", json={"status": "published", "note": "approved"})
        assert pub.status_code == 200 and pub.json()["status"] == "published"
        assert client.post(f"/api/admin/policies/{pid}/transition", json={"status": "archived", "note": "test done"}).status_code == 200
        audit = client.get("/api/admin/policies").json()["audit_log"]
        assert any(a["policy_id"] == pid for a in audit)

        sub = client.post(
            "/api/knowledge/submit",
            json={
                "title": "Synthetic Guide",
                "category": "Solar Basics",
                "summary": "Synthetic test knowledge submission for workflow verification.",
                "source_url": "https://mnre.gov.in/",
                "publisher": "Test",
            },
        ).json()
        assert client.post(f"/api/admin/knowledge/{sub['id']}/review", json={"status": "approved"}).status_code == 200
    finally:
        app.dependency_overrides.clear()


def test_policy_registry_drives_advisor_expiry_future_and_bill_breakdown(client):
    from solarsaathi.backend.firebase_auth import Identity, resolve_identity

    # 1. Bill breakdown separates energy charge vs fixed MMFC vs duty vs rebates
    r = client.post(
        "/api/advisor/calculate",
        json={
            "monthly_consumption_kwh": 300,
            "tariff_mode": "oerc_slabs",
            "rooftop_area_sqft": 350,
            "capacity_kw": 3.0,
            "sanctioned_load_kw": 3.0,
            "consumer_category": "Residential",
        },
    )
    assert r.status_code == 200
    d = r.json()
    assert d["policy_status"] == "verified_policy"
    bb = d["bill_breakdown"]
    assert bb["basis"] == "energy_charge_only"
    assert bb["complete_bill_available"] is False
    assert bb["energy_charge_before_inr"] == 1420.0
    assert bb["fixed_charge_before_inr"] == 60.0  # 3 kW * ₹20/kW/mo (OERC FY 2026-27)

    # 2. Expired/future date: no active published FY 2026-27 order on 2027-06-01 -> illustrative_fallback!
    rfut = client.post(
        "/api/advisor/calculate",
        json={
            "monthly_consumption_kwh": 300,
            "tariff_mode": "oerc_slabs",
            "capacity_kw": 3.0,
            "as_of_date": "2027-06-01",
            "consumer_category": "Residential",
        },
    )
    assert rfut.status_code == 200
    assert rfut.json()["policy_status"] == "illustrative_fallback"
    assert len(rfut.json()["policy_warnings"]) >= 1

    # 3. Admin publishes new CFA version -> Advisor immediately reflects updated amount; future version ignored
    admin_u = Identity(uid="pol-admin", email="admin@test.local", name="Admin", role="admin", email_verified=True, authenticated=True)
    app.dependency_overrides[resolve_identity] = lambda: admin_u
    try:
        # Future-dated CFA v2 must NOT apply today
        v_fut = client.post(
            "/api/admin/policies",
            json={
                "policy_key": "pm_surya_ghar_cfa",
                "title": "Future Test CFA",
                "category": "Subsidy",
                "publisher": "Test",
                "source_url": "https://pmsuryaghar.gov.in/",
                "value": {"kw_1": 40000, "kw_2": 70000, "kw_3_to_10_cap": 99000},
                "effective_from": "2029-01-01",
                "status": "draft",
            },
        ).json()
        client.post(f"/api/admin/policies/{v_fut['id']}/transition", json={"status": "under_review", "note": "r"})
        client.post(f"/api/admin/policies/{v_fut['id']}/transition", json={"status": "verified", "note": "v"})
        client.post(f"/api/admin/policies/{v_fut['id']}/transition", json={"status": "published", "note": "p"})
        check_today = client.post("/api/advisor/calculate", json={"monthly_consumption_kwh": 300, "capacity_kw": 3.0}).json()
        assert check_today["outputs"]["central_subsidy_inr"] == 78000.0  # future policy ignored!
        client.post(f"/api/admin/policies/{v_fut['id']}/transition", json={"status": "archived", "note": "cleanup"})

        # Active-dated CFA v3 MUST immediately drive Advisor calculation
        v_now = client.post(
            "/api/admin/policies",
            json={
                "policy_key": "pm_surya_ghar_cfa",
                "title": "Active Test CFA",
                "category": "Subsidy",
                "publisher": "Test",
                "source_url": "https://pmsuryaghar.gov.in/",
                "value": {"kw_1": 31000, "kw_2": 62000, "kw_3_to_10_cap": 82000},
                "effective_from": "2026-01-01",
                "status": "draft",
            },
        ).json()
        client.post(f"/api/admin/policies/{v_now['id']}/transition", json={"status": "under_review", "note": "r"})
        client.post(f"/api/admin/policies/{v_now['id']}/transition", json={"status": "verified", "note": "v"})
        client.post(f"/api/admin/policies/{v_now['id']}/transition", json={"status": "published", "note": "p"})
        check_new = client.post("/api/advisor/calculate", json={"monthly_consumption_kwh": 300, "capacity_kw": 3.0}).json()
        assert check_new["outputs"]["central_subsidy_inr"] == 82000.0
        # Cleanup: archive v_now so active returns to ₹78,000
        client.post(f"/api/admin/policies/{v_now['id']}/transition", json={"status": "archived", "note": "cleanup"})
        check_restored = client.post("/api/advisor/calculate", json={"monthly_consumption_kwh": 300, "capacity_kw": 3.0}).json()
        assert check_restored["outputs"]["central_subsidy_inr"] == 78000.0
    finally:
        app.dependency_overrides.clear()


def test_guest_mode_disabled_blocks_personal_endpoints(client, monkeypatch):
    monkeypatch.setenv("SOLARSAATHI_ALLOW_GUEST_MODE", "false")
    # Personal-data endpoints MUST return 401 when guest mode is disabled
    assert client.get("/api/assessments").status_code == 401
    assert client.get("/api/adoption/journey").status_code == 401
    assert client.get("/api/copilot/sessions").status_code == 401
    assert client.post("/api/copilot/chat", json={"session_id": "g1", "question": "hello"}).status_code == 401
    assert client.get("/api/simulator/scenarios").status_code == 401
    assert client.get("/api/reports").status_code == 401
    assert client.post("/api/reports/generate", json={"report_type": "model"}).status_code == 401
    assert client.post("/api/knowledge/submit", json={"title": "Test Title", "category": "Solar", "summary": "Long enough summary text.", "source_url": "https://mnre.gov.in/", "publisher": "Test"}).status_code == 401

    # Public aggregate/calculator endpoints MUST remain accessible (200)
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/overview").status_code == 200
    assert client.get("/api/policies").status_code == 200
    assert client.post("/api/advisor/calculate", json={"monthly_consumption_kwh": 300, "capacity_kw": 3.0}).status_code == 200
    assert client.get("/api/discom/summary?split=all").status_code == 200


def test_csv_upload_incremental_safety_cases(client, monkeypatch):
    from solarsaathi.backend import main as main_mod

    # 1. Empty file
    assert client.post("/api/ml/predict-csv", files={"file": ("empty.csv", b"", "text/csv")}).status_code == 400
    # 2. Invalid non-UTF-8 binary content
    assert client.post("/api/ml/predict-csv", files={"file": ("bin.csv", b"\xff\xfe\x00\x01", "text/csv")}).status_code == 400
    # 3. Missing required columns
    assert client.post("/api/ml/predict-csv", files={"file": ("miss.csv", b"cons_code,foo\nA,1\n", "text/csv")}).status_code == 400
    # 4. Non-numeric energy values
    bad_num = b"cons_code,pstng_date_new,tot_imp_units_kwh,tot_exp_units_kwh\nA,2026-07-01,abc,10\n"
    assert client.post("/api/ml/predict-csv", files={"file": ("badnum.csv", bad_num, "text/csv")}).status_code == 400
    # 5. Duplicate keys deduplicated cleanly
    dup_csv = (
        b"cons_code,pstng_date_new,tot_imp_units_kwh,tot_exp_units_kwh\n"
        b"DUP1,2026-07-15,200,100\n"
        b"DUP1,2026-07-15,220,110\n"
    )
    rdup = client.post("/api/ml/predict-csv?deduplicate=true", files={"file": ("dup.csv", dup_csv, "text/csv")})
    assert rdup.status_code == 200
    assert len(pd.read_csv(io.StringIO(rdup.text))) == 1
    # 6. Oversized file aborted during streaming read (413)
    monkeypatch.setattr(main_mod, "MAX_UPLOAD_MB", 0.0005)  # ~512 bytes
    big_csv = b"cons_code,pstng_date_new,tot_imp_units_kwh,tot_exp_units_kwh\n" + (b"X,2026-07-01,100,50\n" * 60)
    assert client.post("/api/ml/predict-csv", files={"file": ("big.csv", big_csv, "text/csv")}).status_code == 413
    # 7. Too many rows (400)
    monkeypatch.setattr(main_mod, "MAX_UPLOAD_MB", 10.0)
    monkeypatch.setattr(main_mod, "MAX_CSV_ROWS", 3)
    many_rows = b"cons_code,pstng_date_new,tot_imp_units_kwh,tot_exp_units_kwh\n" + (b"X,2026-07-01,100,50\n" * 6)
    assert client.post("/api/ml/predict-csv", files={"file": ("rows.csv", many_rows, "text/csv")}).status_code == 400
    # 8. Excessive columns (400)
    monkeypatch.setattr(main_mod, "MAX_CSV_ROWS", 1000)
    monkeypatch.setattr(main_mod, "MAX_CSV_COLS", 5)
    wide_hdr = ",".join(["cons_code", "pstng_date_new", "tot_imp_units_kwh", "tot_exp_units_kwh", "c5", "c6", "c7"])
    wide_csv = (wide_hdr + "\nA,2026-07-01,100,50,1,2,3\n").encode("utf-8")
    assert client.post("/api/ml/predict-csv", files={"file": ("wide.csv", wide_csv, "text/csv")}).status_code == 400


def test_copilot_unsupported_question_and_fy2627_consistency(client):
    r_unsup = client.post(
        "/api/copilot/chat",
        json={"session_id": "test-unsup", "question": "What is the weather forecast on Mars tomorrow?"},
    )
    assert r_unsup.status_code == 200
    assert "don't have verified" in r_unsup.json()["reply"].lower()
    assert "not autonomous" in r_unsup.json()["mode"].lower()

    r_tar = client.post(
        "/api/copilot/chat",
        json={"session_id": "test-tar", "question": "Explain OERC domestic tariff slabs"},
    )
    assert r_tar.status_code == 200
    assert "2026–27" in r_tar.json()["reply"] or "2026-27" in r_tar.json()["reply"]
    assert "20" in r_tar.json()["reply"]  # fixed charge ₹20/kW/mo from registry


def test_official_source_verification_and_isolated_demo_bundle(client):
    from solarsaathi.backend.firebase_auth import Identity, resolve_identity
    from solarsaathi.backend.policy_registry import classify_source_url

    # 1. No seeded generic homepage may ever be labelled directly_verified / verified_official_page
    pols = client.get("/api/policies").json()["policies"]
    for p in pols:
        if classify_source_url(p["source_url"]) == "portal_homepage":
            assert p["verification_status"] not in {"directly_verified", "verified_official_page"}
    cea = next(p for p in pols if p["policy_key"] == "cea_co2_factor")
    assert cea["source_type"] == "direct_document_page"
    assert cea["verification_status"] == "verified_official_page"

    # 2. Admin creating a policy with root homepage labelled 'directly_verified' MUST fail (400)
    admin_u = Identity(uid="ver-admin", email="admin@test.local", name="Admin", role="admin", email_verified=True, authenticated=True)
    app.dependency_overrides[resolve_identity] = lambda: admin_u
    try:
        bad = client.post(
            "/api/admin/policies",
            json={
                "policy_key": "homepage_fraud_test",
                "title": "Bad Verification Claim",
                "category": "Test",
                "publisher": "Test",
                "source_url": "https://www.orierc.org/",
                "verification_status": "directly_verified",
                "value": {"k": 1},
                "effective_from": "2026-04-01",
                "status": "draft",
            },
        )
        assert bad.status_code == 400
    finally:
        app.dependency_overrides.clear()

    # 3. Demo Mode bundle is isolated, synthetic-labelled, and performs zero writes to real user records
    before_reports = len(client.get("/api/reports").json()["reports"])
    before_journey = client.get("/api/adoption/journey").json()["readiness"]["completed_tasks"]
    demo = client.get("/api/demo/bundle")
    assert demo.status_code == 200
    d = demo.json()
    assert d["is_synthetic_demo"] is True
    assert len(d["sample_households"]) == 2
    assert len(d["sample_copilot_conversations"]) == 2
    assert d["sample_adoption_journey"]["owner_uid"] == "demo-readonly-isolated"
    assert d["sample_adoption_journey"]["readiness"]["completed_tasks"] > 0
    assert "input" in d["sample_ml_input"]
    # Real user rows untouched!
    assert len(client.get("/api/reports").json()["reports"]) == before_reports
    assert client.get("/api/adoption/journey").json()["readiness"]["completed_tasks"] == before_journey


def test_copilot_external_llm_never_receives_challenge_stats(monkeypatch):
    """Data Guide p. 16: ML metrics, DISCOM stats, and prior protected turns must never reach Gemini/OpenAI."""
    import json
    from unittest.mock import MagicMock

    from solarsaathi.backend import copilot_engine

    monkeypatch.setenv("GEMINI_API_KEY", "test-dummy-gemini-key")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    calls: list[dict] = []

    def fake_post(url, headers=None, data=None, json_body=None, timeout=25, **kwargs):
        calls.append({"url": url, "data": data or json.dumps(json_body or {})})
        resp = MagicMock()
        resp.status_code = 200
        resp.json.return_value = {"choices": [{"message": {"content": "Clean subsidy explanation."}}]}
        return resp

    monkeypatch.setattr(copilot_engine.requests, "post", fake_post)

    metrics = json.loads((ROOT / "models" / "model_metrics.json").read_text(encoding="utf-8"))

    # 1. ML metrics question -> external LLM bypassed completely
    r_ml = copilot_engine.answer_copilot("What is the ML model WAPE accuracy?", None, metrics)
    assert len(calls) == 0
    assert r_ml["provider"] == "offline_local_nda_guard"
    assert "11.62%" in r_ml["reply"]

    # 2. DISCOM analytics question -> external LLM bypassed completely
    r_dis = copilot_engine.answer_copilot("Show DISCOM rollout trend in Cuttack", None, metrics)
    assert len(calls) == 0
    assert r_dis["provider"] == "offline_local_nda_guard"
    assert "1,100 solar accounts" in r_dis["reply"]

    # 3. General subsidy question WITH poisoned history -> LLM called, but prior ML/DISCOM turns stripped
    poisoned_history = [
        {"role": "user", "content": "What is the WAPE of the model?"},
        {"role": "assistant", "content": "CV WAPE = 11.62% and 1,100 solar accounts in Cuttack."},
        {"role": "user", "content": "How much solar subsidy exists?"},
    ]
    r_sub = copilot_engine.answer_copilot("Explain PM Surya Ghar CFA subsidy", None, metrics, history=poisoned_history)
    assert len(calls) == 1
    assert r_sub["provider"] == "cloud_llm"
    sent_payload = calls[0]["data"]
    assert "11.62%" not in sent_payload
    assert "1,100 solar accounts" not in sent_payload
    assert "Cuttack" not in sent_payload
    assert "WAPE" not in sent_payload
