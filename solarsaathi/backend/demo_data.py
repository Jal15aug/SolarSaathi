"""Isolated Synthetic Hackathon Demo Mode bundle (READ-ONLY — zero DB writes).

All records returned here are strictly synthetic illustration inputs computed through
live deterministic backend calculators and the active Policy Registry. They NEVER write
to or overwrite any real user's SQLite rows and are clearly tagged 'SYNTHETIC DEMO'.
"""

from __future__ import annotations

from typing import Any

from .adoption import build_stage_templates, compute_readiness_breakdown
from .copilot_engine import answer_copilot
from .schemas import AdvisorRequest
from .services import compute_advisor, get_metrics


def get_demo_bundle() -> dict[str, Any]:
    h1_payload = AdvisorRequest(
        monthly_consumption_kwh=300,
        tariff_mode="oerc_slabs",
        location_circle="Bhubaneswar (Circle I)",
        consumer_category="Residential",
        rooftop_area_sqft=350,
        capacity_kw=3.0,
        sanctioned_load_kw=3.0,
    )
    h2_payload = AdvisorRequest(
        monthly_consumption_kwh=480,
        tariff_mode="oerc_slabs",
        location_circle="Cuttack",
        consumer_category="Residential",
        rooftop_area_sqft=450,
        capacity_kw=4.0,
        sanctioned_load_kw=4.0,
    )
    h1_res = compute_advisor(h1_payload)
    h2_res = compute_advisor(h2_payload)

    metrics = get_metrics()
    sample_q1 = "I have a 350 sqft roof and use 300 units — what size, energy-charge savings and subsidy?"
    sample_q2 = "Explain OERC FY 2026–27 domestic slabs and fixed charges."
    a1 = answer_copilot(sample_q1, h1_res, metrics)
    a2 = answer_copilot(sample_q2, h1_res, metrics)

    # Synthetic read-only Adoption Navigator preview (Stage 1 complete, Stage 2 partial)
    templates = build_stage_templates()
    demo_stages = [
        {
            "id": st["id"],
            "notes": (
                "SYNTHETIC DEMO NOTE — Roof sketch reviewed; sample vendor quote comparison pending."
                if st["id"] == "stage-1"
                else ("SYNTHETIC DEMO NOTE — Reading pmsuryaghar.gov.in eligibility checklist." if st["id"] == "stage-2" else "")
            ),
            "updated_at": "2026-12-21T00:00:00+00:00" if st["id"] in {"stage-1", "stage-2"} else None,
            "tasks": {
                t["id"]: (st["id"] == "stage-1" or t["id"] in {"s2-t1", "s2-t2", "s2-t3"})
                for t in st["tasks"]
            },
        }
        for st in templates
    ]
    demo_readiness = compute_readiness_breakdown(demo_stages, templates=templates)

    return {
        "is_synthetic_demo": True,
        "badge": "SYNTHETIC DEMO DATA — Isolated from Real User Records & Dataset Metrics",
        "disclaimer": (
            "Sample household assessments, Copilot threads, adoption checklist progress, and ML input preset "
            "below are read-only synthetic examples for hackathon demonstration. They are NEVER saved to real "
            "user SQLite tables, and all ML metrics / DISCOM charts always display actual hackathon dataset results."
        ),
        "sample_households": [
            {
                "id": "demo-bbsr-3kw",
                "label": "SYNTHETIC DEMO · Bhubaneswar Home (300 kWh · 3 kW)",
                "payload": h1_payload.model_dump(),
                "result": h1_res,
            },
            {
                "id": "demo-ctc-4kw",
                "label": "SYNTHETIC DEMO · Cuttack Family Home (480 kWh · 4 kW)",
                "payload": h2_payload.model_dump(),
                "result": h2_res,
            },
        ],
        "sample_copilot_conversations": [
            {
                "session_id": "demo-readonly-sizing",
                "title": "SYNTHETIC DEMO · Sizing & Subsidy Walkthrough",
                "messages": [
                    {"role": "user", "content": sample_q1},
                    {
                        "role": "assistant",
                        "content": a1["reply"],
                        "mode": f"DEMO SNAPSHOT · {a1['mode']}",
                        "provider": "demo_synthetic",
                        "citations": a1["citations"],
                        "tools_used": a1["tools_used"],
                        "tool_outputs": a1["tool_outputs"],
                    },
                ],
            },
            {
                "session_id": "demo-readonly-tariff",
                "title": "SYNTHETIC DEMO · OERC FY 2026–27 Tariff & MMFC",
                "messages": [
                    {"role": "user", "content": sample_q2},
                    {
                        "role": "assistant",
                        "content": a2["reply"],
                        "mode": f"DEMO SNAPSHOT · {a2['mode']}",
                        "provider": "demo_synthetic",
                        "citations": a2["citations"],
                        "tools_used": a2["tools_used"],
                        "tool_outputs": a2["tool_outputs"],
                    },
                ],
            },
        ],
        "sample_adoption_journey": {
            "is_synthetic_demo": True,
            "owner_uid": "demo-readonly-isolated",
            "assessment": {
                "capacity_kw": 3.0,
                "monthly_consumption_kwh": 300,
                "location_circle": "SYNTHETIC DEMO · Bhubaneswar (Circle I)",
                "net_system_cost_inr": h1_res["outputs"]["net_system_cost_inr"],
                "central_subsidy_inr": h1_res["outputs"]["central_subsidy_inr"],
            },
            "templates": templates,
            "stages": demo_stages,
            "readiness": demo_readiness,
            "updated_at": None,
            "official_tracking_integrated": False,
            "limitation": "SYNTHETIC DEMO PREVIEW (read-only) — real user checklist progress is untouched.",
        },
        "sample_ml_input": {
            "label": "SYNTHETIC DEMO INPUT (LTSOL Billing Record)",
            "note": "Model metrics & validation charts still reflect actual hackathon dataset experiments (models/model_metrics.json).",
            "input": {
                "circle": "Electrical Circle - I ,Bhubaneswar",
                "tot_imp_units_kwh": 265,
                "tot_exp_units_kwh": 155,
                "bill_load": 2.0,
                "sanc_load": 3.0,
                "sol_inst_pack": 3.0,
                "mru_type": "LTSOL",
                "pstng_date_new": "2026-07-15",
                "net_sol_met_date": "2026-05-08",
            },
        },
    }
