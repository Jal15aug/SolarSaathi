"""Solar Adoption Navigator (6 Stages) & Transparent Readiness Completion Score.

Reads policy amounts, rooftop sizing rules, and official source links dynamically from
the central Policy Registry — zero duplicated hardcoded subsidy/area numbers.
Explicitly distinguishes:
- guidance (informational steps)
- user_recorded (self-reported completion; NOT verified government status)
- official_status_unavailable (live govt/DISCOM tracking is NOT integrated)
"""

from __future__ import annotations

from typing import Any

from .db import get_adoption_journey_row, upsert_adoption_journey
from .policy_registry import get_active_policy_map


def build_stage_templates(policy_map: dict[str, dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    pols = policy_map if policy_map is not None else get_active_policy_map(consumer_category="Residential")
    cfa = pols.get("pm_surya_ghar_cfa")
    roof = pols.get("mnre_rooftop_area_rule")
    netm = pols.get("odisha_net_metering")
    oerc = pols.get("oerc_lt_domestic_slabs")
    loan = pols.get("pm_surya_ghar_loan_info")

    sqft_per_kw = int(round(float(roof["value"]["sqft_per_kw"]))) if roof and roof.get("value", {}).get("sqft_per_kw") else None
    roof_label = (
        f"Confirm usable shadow-free rooftop area (~{sqft_per_kw} sq ft/kW per active policy)"
        if sqft_per_kw is not None
        else "Confirm usable shadow-free rooftop area with an empanelled vendor (rule policy unavailable)"
    )

    if cfa and cfa.get("value"):
        v = cfa["value"]
        cfa_task = (
            f"Read active PM Surya Ghar CFA slabs (₹{int(v['kw_1']):,} / ₹{int(v['kw_2']):,} / "
            f"₹{int(v['kw_3_to_10_cap']):,} cap; verified {cfa.get('last_verified', '')})"
        )
        cfa_url = cfa["source_url"]
        cfa_src = cfa["publisher"]
    else:
        cfa_task = "Verify current PM Surya Ghar CFA amounts on pmsuryaghar.gov.in (no active published policy loaded)"
        cfa_url = "https://pmsuryaghar.gov.in/"
        cfa_src = "PM Surya Ghar National Portal"

    tariff_task = (
        f"Review monthly usage (kWh) & active {oerc.get('doc_ref', 'OERC tariff')} energy-charge slabs"
        if oerc
        else "Review monthly electricity usage (kWh) & active DISCOM bill (no published tariff loaded)"
    )
    loan_note = (
        f"Optional: review concessional loan guidance (collateral-free={loan['value'].get('collateral_free')}; rates set by banks, not guaranteed)"
        if loan and loan.get("value")
        else "Optional: verify current bank solar loan terms directly with participating lenders"
    )

    return [
        {
            "id": "stage-1",
            "num": 1,
            "title": "Household Readiness",
            "summary": "Review your solar estimate, usable rooftop space, and electricity usage before approaching vendors.",
            "source_name": roof["publisher"] if roof else "MNRE Rooftop Solar Guidance",
            "source_url": roof["source_url"] if roof else "https://mnre.gov.in/",
            "source_verified": roof["last_verified"] if roof else None,
            "status_type": "guidance",
            "documents": ["Latest 3–6 months DISCOM electricity bills", "Approx. shadow-free roof sketch"],
            "tasks": [
                {"id": "s1-t1", "item_type": "guidance", "label": "Review SolarSaathi recommendation & sizing alternatives"},
                {"id": "s1-t2", "item_type": "user_recorded", "label": roof_label},
                {"id": "s1-t3", "item_type": "guidance", "label": tariff_task},
                {"id": "s1-t4", "item_type": "user_recorded", "label": "Check roof structural condition & shade obstacles"},
                {"id": "s1-t5", "item_type": "guidance", "label": "Review energy-charge-only savings vs fixed charges, duty & rebates"},
                {"id": "s1-t6", "item_type": "guidance", "label": loan_note},
            ],
        },
        {
            "id": "stage-2",
            "num": 2,
            "title": "Scheme & Application Guidance",
            "summary": "Understand PM Surya Ghar eligibility, required documents, and official application steps (you submit directly).",
            "source_name": cfa_src,
            "source_url": cfa_url,
            "source_verified": cfa["last_verified"] if cfa else None,
            "status_type": "user_recorded",
            "documents": ["DISCOM consumer account number", "Identity proof & active mobile number", "Cancelled cheque / bank passbook (for DBT)"],
            "tasks": [
                {"id": "s2-t1", "item_type": "guidance", "label": cfa_task},
                {"id": "s2-t2", "item_type": "guidance", "label": "Confirm residential connection & DCR/ALMM eligibility (not guaranteed)"},
                {"id": "s2-t3", "item_type": "guidance", "label": "Locate official portal (pmsuryaghar.gov.in)"},
                {"id": "s2-t4", "item_type": "user_recorded", "label": "Prepare electricity bill & bank details checklist"},
                {"id": "s2-t5", "item_type": "user_recorded", "label": "Record portal registration / feasibility submission (user-recorded only)"},
            ],
        },
        {
            "id": "stage-3",
            "num": 3,
            "title": "DISCOM & Vendor Guidance",
            "summary": "Identify your Odisha DISCOM and verify empanelled vendors on official portals. No vendors are invented here.",
            "source_name": netm["publisher"] if netm else "OREDA / OERC Odisha",
            "source_url": netm["source_url"] if netm else "https://www.oredaodisha.com/",
            "source_verified": netm["last_verified"] if netm else None,
            "status_type": "guidance",
            "documents": ["Written vendor quotations (minimum 2–3)", "ALMM / DCR module compliance sheet"],
            "tasks": [
                {"id": "s3-t1", "item_type": "user_recorded", "label": "Confirm Odisha DISCOM (TPCODL / TPNODL / TPSODL / TPWODL)"},
                {"id": "s3-t2", "item_type": "guidance", "label": "Check official empanelled vendor directory on PM Surya Ghar portal"},
                {"id": "s3-t3", "item_type": "user_recorded", "label": "Request itemized quotes (panels, inverter, structure, earthing)"},
                {"id": "s3-t4", "item_type": "user_recorded", "label": "Verify ALMM-approved & DCR-compliant solar modules"},
            ],
        },
        {
            "id": "stage-4",
            "num": 4,
            "title": "Installation Preparation",
            "summary": "Confirm final technical specifications, coastal wind-load mounting, surge protection & electrical safety.",
            "source_name": "MNRE Safety & Quality Best Practices",
            "source_url": "https://mnre.gov.in/",
            "source_verified": roof["last_verified"] if roof else None,
            "status_type": "user_recorded",
            "documents": ["Single-line electrical diagram", "Panel/inverter warranty certificates", "Work agreement"],
            "tasks": [
                {"id": "s4-t1", "item_type": "user_recorded", "label": "Confirm final plant capacity (kW) matches feasibility approval"},
                {"id": "s4-t2", "item_type": "guidance", "label": "Verify wind-load rated mounting structure (important in coastal Odisha)"},
                {"id": "s4-t3", "item_type": "guidance", "label": "Confirm AC/DC surge protection devices (SPDs), isolators & earthing"},
                {"id": "s4-t4", "item_type": "user_recorded", "label": "Save installation invoices & warranty documents"},
            ],
        },
        {
            "id": "stage-5",
            "num": 5,
            "title": "Inspection & Commissioning",
            "summary": "Track DISCOM inspection, bidirectional net meter installation, and commissioning certificate (user-recorded — no live DISCOM sync).",
            "source_name": oerc["publisher"] if oerc else "OERC Net Metering Regulations",
            "source_url": oerc["source_url"] if oerc else "https://www.orierc.org/",
            "source_verified": oerc["last_verified"] if oerc else None,
            "status_type": "official_status_unavailable",
            "documents": ["Plant commissioning certificate", "Net-metering agreement copy"],
            "tasks": [
                {"id": "s5-t1", "item_type": "user_recorded", "label": "Submit installation completion details on the official portal"},
                {"id": "s5-t2", "item_type": "user_recorded", "label": "Record DISCOM technical inspection outcome (not live-verified here)"},
                {"id": "s5-t3", "item_type": "user_recorded", "label": "Verify bidirectional net meter & solar generation meter installation"},
                {"id": "s5-t4", "item_type": "user_recorded", "label": "Record commissioning certificate date"},
            ],
        },
        {
            "id": "stage-6",
            "num": 6,
            "title": "Subsidy & Post-Installation",
            "summary": "Submit bank details for DBT review, verify net-metered billing statements, and plan routine maintenance.",
            "source_name": cfa_src,
            "source_url": "https://www.myscheme.gov.in/",
            "source_verified": cfa["last_verified"] if cfa else None,
            "status_type": "official_status_unavailable",
            "documents": ["Commissioning certificate", "First net-metered electricity bill"],
            "tasks": [
                {"id": "s6-t1", "item_type": "user_recorded", "label": "Upload bank details on official portal for CFA DBT review"},
                {"id": "s6-t2", "item_type": "official_status_unavailable", "label": "Check DBT status directly on pmsuryaghar.gov.in (no live tracking integration)"},
                {"id": "s6-t3", "item_type": "user_recorded", "label": "Compare first monthly net-meter export vs generation meter reading"},
                {"id": "s6-t4", "item_type": "guidance", "label": "Schedule gentle morning/evening panel cleaning & inverter checks"},
            ],
        },
    ]


def default_stages_state() -> list[dict[str, Any]]:
    templates = build_stage_templates()
    return [
        {
            "id": st["id"],
            "notes": "",
            "updated_at": None,
            "tasks": {t["id"]: False for t in st["tasks"]},
        }
        for st in templates
    ]


def compute_readiness_breakdown(
    stages_state: list[dict[str, Any]],
    templates: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    use_templates = templates if templates is not None else build_stage_templates()
    state_map = {s["id"]: s for s in stages_state}
    areas = []
    total_tasks = 0
    done_tasks = 0
    next_action = None

    for tmpl in use_templates:
        st_state = state_map.get(tmpl["id"], {"tasks": {}, "notes": ""})
        tasks_dict = st_state.get("tasks", {})
        t_total = len(tmpl["tasks"])
        t_done = sum(1 for t in tmpl["tasks"] if tasks_dict.get(t["id"]))
        total_tasks += t_total
        done_tasks += t_done
        pct = round(t_done / t_total * 100.0, 1) if t_total else 0.0
        status = "complete" if t_done == t_total else ("partial" if t_done > 0 else "not_started")
        if next_action is None and t_done < t_total:
            first_open = next(t["label"] for t in tmpl["tasks"] if not tasks_dict.get(t["id"]))
            next_action = f"Stage {tmpl['num']} ({tmpl['title']}): {first_open}"
        areas.append({
            "id": tmpl["id"],
            "num": tmpl["num"],
            "title": tmpl["title"],
            "done": t_done,
            "total": t_total,
            "pct": pct,
            "status": status,
        })

    overall_pct = round(done_tasks / total_tasks * 100.0, 1) if total_tasks else 0.0
    return {
        "label": "Readiness Completion (User-Recorded Checklist)",
        "disclaimer": (
            "Self-reported checklist indicator only — NOT an ML probability of adoption, "
            "NOT government verification, and NOT live application tracking."
        ),
        "overall_pct": overall_pct,
        "completed_tasks": done_tasks,
        "total_tasks": total_tasks,
        "completed_stages": sum(1 for a in areas if a["status"] == "complete"),
        "total_stages": len(use_templates),
        "areas": areas,
        "next_recommended_action": next_action or "All checklist items marked complete — continue routine O&M monitoring.",
    }


def get_or_init_journey(owner_uid: str) -> dict[str, Any]:
    templates = build_stage_templates()
    row = get_adoption_journey_row(owner_uid)
    stages = row["stages"] if row else default_stages_state()
    assessment = row["assessment"] if row else None
    readiness = compute_readiness_breakdown(stages, templates=templates)
    return {
        "owner_uid": owner_uid,
        "assessment": assessment,
        "templates": templates,
        "stages": stages,
        "readiness": readiness,
        "updated_at": row["updated_at"] if row else None,
        "official_tracking_integrated": False,
        "status_legend": {
            "guidance": "Informational guidance derived from active Policy Registry & official guidelines.",
            "user_recorded": "Self-reported by you — NOT verified by DISCOM or government portal.",
            "official_status_unavailable": "No live government/DISCOM tracking API is integrated; check official portal directly.",
        },
        "limitation": (
            "Process-guidance & user-recorded tracker only. Does not submit government applications, "
            "approve DISCOM requests, or track live DBT payouts."
        ),
    }


def save_journey(owner_uid: str, stages: list[dict[str, Any]], assessment: dict[str, Any] | None = None) -> dict[str, Any]:
    templates = build_stage_templates()
    readiness = compute_readiness_breakdown(stages, templates=templates)
    saved = upsert_adoption_journey(owner_uid, assessment, stages, readiness["overall_pct"])
    return {
        "owner_uid": owner_uid,
        "assessment": saved["assessment"],
        "templates": templates,
        "stages": saved["stages"],
        "readiness": readiness,
        "updated_at": saved["updated_at"],
        "official_tracking_integrated": False,
        "status_legend": {
            "guidance": "Informational guidance derived from active Policy Registry & official guidelines.",
            "user_recorded": "Self-reported by you — NOT verified by DISCOM or government portal.",
            "official_status_unavailable": "No live government/DISCOM tracking API is integrated; check official portal directly.",
        },
        "limitation": (
            "Process-guidance & user-recorded tracker only. Does not submit government applications, "
            "approve DISCOM requests, or track live DBT payouts."
        ),
    }
