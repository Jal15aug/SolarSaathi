"""Versioned Policy, Tariff & Subsidy Registry — actual single source of truth.

Strictly seeded with verified official values only (no unverified Odisha state top-ups applied).
Enforces:
- Direct official URL classification: generic root homepages (/) can NEVER be labelled
  'directly_verified' — programmatically classified as 'portal_homepage' / 'portal_reference_only'.
- Effective-date filtering (excludes expired AND future-dated records).
- Consumer-category matching.
- Strict lifecycle state machine: draft -> under_review -> verified -> published -> expired -> archived.
- Immutable approval/transition audit log.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

from .db import _connect, _now

VALID_STATUSES = {"draft", "under_review", "verified", "published", "expired", "archived"}

VALID_VERIFICATION_STATUSES = {
    "directly_verified",
    "verified_official_page",
    "portal_reference_only",
    "pending_official_order",
}

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "draft": {"under_review", "archived"},
    "under_review": {"verified", "draft", "archived"},
    "verified": {"published", "under_review", "archived"},
    "published": {"expired", "archived"},
    "expired": {"archived"},
    "archived": set(),
}

_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_HTTP_URL_RE = re.compile(r"^https?://[^\s/$.?#].[^\s]*$", re.I)


def classify_source_url(url: str | None) -> str:
    """Classify URL strictly so generic homepages are never mislabelled as direct documents."""
    raw = (url or "").strip()
    if not raw or not _HTTP_URL_RE.match(raw):
        return "invalid_url"
    parsed = urlparse(raw)
    path = (parsed.path or "").strip("/")
    if not path and not parsed.query:
        return "portal_homepage"
    if path.lower().endswith(".pdf"):
        return "direct_pdf"
    return "direct_document_page"


def enforce_verification_status(source_url: str, requested_status: str | None, policy_status: str = "published") -> tuple[str, str]:
    """Return (source_type, verification_status) preventing generic homepages from claiming direct verification."""
    stype = classify_source_url(source_url)
    if policy_status == "under_review" and requested_status == "pending_official_order":
        return ("pending_document", "pending_official_order")
    if stype == "invalid_url":
        raise ValueError("source_url must be a valid http(s) URL.")
    if stype == "portal_homepage":
        if requested_status in {"directly_verified", "verified_official_page"}:
            raise ValueError(
                "A generic homepage URL cannot be labelled 'directly_verified' or 'verified_official_page'. "
                "Provide a direct official PDF/document URL, or use 'portal_reference_only'."
            )
        return (stype, "pending_official_order" if requested_status == "pending_official_order" else "portal_reference_only")
    if stype == "direct_pdf":
        return (stype, requested_status if requested_status in VALID_VERIFICATION_STATUSES else "directly_verified")
    # direct_document_page
    return (stype, requested_status if requested_status in VALID_VERIFICATION_STATUSES else "verified_official_page")


SEED_POLICIES: list[dict[str, Any]] = [
    {
        "policy_key": "pm_surya_ghar_cfa",
        "title": "PM Surya Ghar: Muft Bijli Yojana — Central Subsidy (General States)",
        "category": "Subsidy",
        "publisher": "MNRE / myScheme.gov.in / PIB India",
        "source_url": "https://www.myscheme.gov.in/schemes/pmsgmb",
        "source_type": "direct_document_page",
        "verification_status": "verified_official_page",
        "page_ref": "PMSGMBY Scheme Page & PIB PRID 2010133 (General States CFA schedule: 1/2/3+ kW); application portal: pmsuryaghar.gov.in",
        "region": "India — General States (including Odisha)",
        "consumer_category": "Residential",
        "value": {
            "kw_1": 30000,
            "kw_2": 60000,
            "kw_3_to_10_cap": 78000,
            "state_topup_assumed": 0,
            "requires_dcr_almm": True,
            "portal_url": "https://pmsuryaghar.gov.in/",
            "eligibility_note": "Valid grid-connected residential connection, shadow-free roof, ALMM/DCR modules, registered vendor.",
        },
        "units": "INR",
        "effective_from": "2024-02-13",
        "effective_until": None,
        "publication_date": "2024-02-13",
        "last_verified": "2026-12-21",
        "status": "published",
        "version": 1,
        "doc_ref": "MNRE PM Surya Ghar Residential CFA Guidelines (General Category)",
        "reviewed_by": "Official Scheme Page Verified",
    },
    {
        "policy_key": "pm_surya_ghar_special_cfa",
        "title": "PM Surya Ghar — Special Category States/UTs Higher CFA (Reference Only)",
        "category": "Subsidy",
        "publisher": "MNRE (India)",
        "source_url": "https://mnre.gov.in/",
        "source_type": "portal_homepage",
        "verification_status": "portal_reference_only",
        "page_ref": "MNRE Grid Connected Rooftop Solar Programme portal — Special Category States/UTs (reference only; NOT Odisha)",
        "region": "Special Category States / Hilly & NE UTs (NOT Odisha)",
        "consumer_category": "Residential",
        "value": {
            "kw_1": 33000,
            "kw_2": 66000,
            "kw_3_to_10_cap": 85800,
            "applies_to_odisha": False,
            "note": "Reference record only — Odisha is a General Category state and uses pm_surya_ghar_cfa.",
        },
        "units": "INR",
        "effective_from": "2024-02-13",
        "effective_until": None,
        "publication_date": "2024-02-13",
        "last_verified": "2026-12-21",
        "status": "published",
        "version": 1,
        "doc_ref": "MNRE PM Surya Ghar CFA (Special Category States)",
        "reviewed_by": "Portal Reference (Direct PDF pending)",
    },
    {
        "policy_key": "pm_surya_ghar_loan_info",
        "title": "PM Surya Ghar — Collateral-Free Concessional Loan Guidance",
        "category": "Financing",
        "publisher": "MNRE / myScheme.gov.in / Participating PSBs",
        "source_url": "https://www.myscheme.gov.in/schemes/pmsgmb",
        "source_type": "direct_document_page",
        "verification_status": "verified_official_page",
        "page_ref": "PMSGMBY Benefits section — Collateral-free concessional loans (illustrative ~6.75%–7% p.a.; lender terms apply)",
        "region": "India (including Odisha)",
        "consumer_category": "Residential",
        "value": {
            "collateral_free": True,
            "illustrative_interest_pct": 7.0,
            "max_tenure_years": 10,
            "rate_guaranteed": False,
            "note": "Loan interest rates vary by bank & RBI repo spread. Approval is subject to lender underwriting — never guaranteed.",
        },
        "units": "% p.a. (illustrative)",
        "effective_from": "2024-02-13",
        "effective_until": None,
        "publication_date": "2024-02-13",
        "last_verified": "2026-12-21",
        "status": "published",
        "version": 1,
        "doc_ref": "PM Surya Ghar Financing Provisions (myScheme / PIB)",
        "reviewed_by": "Official Scheme Page Verified",
    },
    {
        "policy_key": "odisha_state_topup",
        "title": "Odisha State Top-Up Subsidy (Pending Official Order Verification)",
        "category": "Subsidy",
        "publisher": "OREDA / Dept. of Energy, Govt. of Odisha",
        "source_url": "https://www.oredaodisha.com/",
        "source_type": "pending_document",
        "verification_status": "pending_official_order",
        "page_ref": "Direct official OREDA / Odisha Energy Dept. notification PDF not yet ingested — ₹0 applied",
        "region": "Odisha",
        "consumer_category": "Residential",
        "value": {
            "state_topup_applied_inr": 0,
            "status_note": (
                "Regional summaries cite possible state top-ups, but SolarSaathi has NOT ingested a direct official "
                "OREDA/DoE Odisha PDF notification. ₹0 state top-up is applied until an official order is verified & published."
            ),
        },
        "units": "INR",
        "effective_from": "2025-01-01",
        "effective_until": None,
        "publication_date": None,
        "last_verified": "2026-12-21",
        "status": "under_review",
        "version": 1,
        "doc_ref": "Pending Official OREDA / DoE Odisha Notification PDF",
        "reviewed_by": "Awaiting Official Document",
    },
    {
        "policy_key": "oerc_lt_domestic_slabs",
        "title": "OERC LT Domestic Energy Charges (FY 2025–26 — Historical)",
        "category": "Electricity Tariff",
        "publisher": "Odisha Electricity Regulatory Commission (OERC)",
        "source_url": "https://www.orierc.org/",
        "source_type": "portal_homepage",
        "verification_status": "portal_reference_only",
        "page_ref": "OERC Tariff Orders portal (FY 2025–26, superseded 2026-04-01; direct RST PDF filename not archived locally)",
        "region": "Odisha",
        "consumer_category": "Residential",
        "value": {
            "slabs": [
                {"range": "0–50 units", "width": 50, "rate_inr": 2.90},
                {"range": "51–200 units", "width": 150, "rate_inr": 4.70},
                {"range": "201–400 units", "width": 200, "rate_inr": 5.70},
                {"range": "401+ units", "width": None, "rate_inr": 6.10},
            ],
            "fixed_charge_per_kw_inr": 20.0,
            "note": "Superseded by FY 2026–27 Retail Supply Tariff Order effective 2026-04-01.",
        },
        "units": "INR/kWh",
        "effective_from": "2025-04-01",
        "effective_until": "2026-03-31",
        "publication_date": "2025-03-24",
        "last_verified": "2026-12-20",
        "status": "expired",
        "version": 1,
        "doc_ref": "OERC Retail Supply Tariff Order FY 2025–26",
        "reviewed_by": "Superseded by v2 (FY 2026–27)",
    },
    {
        "policy_key": "oerc_lt_domestic_slabs",
        "title": "OERC LT Domestic Energy Charges (FY 2026–27)",
        "category": "Electricity Tariff",
        "publisher": "Odisha Electricity Regulatory Commission (OERC)",
        "source_url": "https://www.orierc.org/",
        "source_type": "portal_homepage",
        "verification_status": "portal_reference_only",
        "page_ref": "Case Nos. 124, 128, 132 & 136 of 2025 — Common RST Order FY 2026–27 (passed 24 Mar 2026; attach direct RST PDF URL once archived)",
        "region": "Odisha",
        "consumer_category": "Residential",
        "value": {
            "slabs": [
                {"range": "0–50 units", "width": 50, "rate_inr": 2.90},
                {"range": "51–200 units", "width": 150, "rate_inr": 4.70},
                {"range": "201–400 units", "width": 200, "rate_inr": 5.70},
                {"range": "401+ units", "width": None, "rate_inr": 6.10},
            ],
            "fixed_charge_per_kw_inr": 20.0,
            "kutir_jyoti_mmfc_inr": 70.0,
            "prompt_payment_rebate_inr_per_kwh": 0.10,
            "digital_payment_rebate_pct": 4.0,
            "ebill_rebate_inr": 10.0,
            "electricity_duty_included": False,
            "note": (
                "Energy charge unchanged per OERC Common RST Order FY 2026–27 (passed 2026-03-24, eff. 2026-04-01). "
                "URL points to OERC portal root (not direct RST PDF), so marked 'portal_reference_only' honestly."
            ),
        },
        "units": "INR/kWh",
        "effective_from": "2026-04-01",
        "effective_until": "2027-03-31",
        "publication_date": "2026-03-24",
        "last_verified": "2026-12-21",
        "status": "published",
        "version": 2,
        "doc_ref": "OERC Common Retail Supply Tariff Order FY 2026–27 (24 Mar 2026)",
        "reviewed_by": "Portal Reference Verified (Direct PDF pending archive)",
    },
    {
        "policy_key": "cea_co2_factor",
        "title": "All-India Grid CO₂ Weighted Average Emission Factor",
        "category": "Environmental Factor",
        "publisher": "Central Electricity Authority (CEA)",
        "source_url": "https://cea.nic.in/cdm-co2-baseline-database/",
        "source_type": "direct_document_page",
        "verification_status": "verified_official_page",
        "page_ref": "CO2 Baseline Database v22.0 (FY 2025–26) — Weighted Average incl. RES & cross-border = 0.675 tCO2/MWh",
        "region": "India",
        "consumer_category": "All",
        "value": {"kg_co2_per_kwh": 0.675, "reference_prev_fy_24_25": 0.710},
        "units": "kg CO2/kWh",
        "effective_from": "2025-04-01",
        "effective_until": None,
        "publication_date": "2026-03-01",
        "last_verified": "2026-12-21",
        "status": "published",
        "version": 22,
        "doc_ref": "CEA CO2 Baseline Database v22.0 (FY 2025–26)",
        "reviewed_by": "Official CEA Database Page Verified",
    },
    {
        "policy_key": "odisha_net_metering",
        "title": "Odisha Net Metering Framework & Export Settlement",
        "category": "Net Metering",
        "publisher": "OERC / OREDA",
        "source_url": "https://www.orierc.org/",
        "source_type": "portal_homepage",
        "verification_status": "portal_reference_only",
        "page_ref": "Order No. OERC-Engg. 02/2022/1448 (27 Nov 2025) amending OERC-Engg. 02/2022/468 (05 May 2022) & 2016 Order — Renewable Energy section",
        "region": "Odisha",
        "consumer_category": "Residential",
        "value": {
            "default_excess_export_credit_inr": 0.0,
            "note": "Conservative ₹0 excess credit default unless user supplies an active DISCOM settlement tariff.",
        },
        "units": "INR/kWh",
        "effective_from": "2025-11-27",
        "effective_until": None,
        "publication_date": "2025-11-27",
        "last_verified": "2026-12-21",
        "status": "published",
        "version": 1,
        "doc_ref": "OERC Net Metering Amendment Order No. 02/2022/1448 (27 Nov 2025)",
        "reviewed_by": "Portal Reference (Direct PDF filename pending)",
    },
    {
        "policy_key": "mnre_rooftop_area_rule",
        "title": "Shadow-Free Rooftop Area Sizing Rule-of-Thumb",
        "category": "Technical Guidance",
        "publisher": "MNRE Rooftop Solar Technical Guidance",
        "source_url": "https://mnre.gov.in/",
        "source_type": "portal_homepage",
        "verification_status": "portal_reference_only",
        "page_ref": "General engineering rule-of-thumb (~100 sq ft/kW shadow-free); verify via site audit",
        "region": "India",
        "consumer_category": "All",
        "value": {"sqft_per_kw": 100.0, "note": "Varies by panel efficiency, tilt & shading; verify via vendor site audit."},
        "units": "sq ft/kW",
        "effective_from": "2024-01-01",
        "effective_until": None,
        "publication_date": None,
        "last_verified": "2026-12-21",
        "status": "published",
        "version": 1,
        "doc_ref": "MNRE Rule-of-Thumb Guidance",
        "reviewed_by": "Portal Reference (Rule-of-Thumb)",
    },
]


def _validate_iso_date(value: str | None, field: str, required: bool = False) -> None:
    if not value:
        if required:
            raise ValueError(f"{field} is required (YYYY-MM-DD).")
        return
    if not _ISO_DATE_RE.match(value):
        raise ValueError(f"{field} must be YYYY-MM-DD format, got '{value}'.")
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError(f"Invalid calendar date for {field}: '{value}'.") from exc


def _validate_policy_value(policy_key: str, value: dict[str, Any]) -> None:
    if not isinstance(value, dict) or not value:
        raise ValueError("Policy 'value' must be a non-empty JSON object.")
    if policy_key == "oerc_lt_domestic_slabs":
        slabs = value.get("slabs")
        if not isinstance(slabs, list) or len(slabs) == 0:
            raise ValueError("Tariff policy must contain a non-empty 'slabs' list.")
        for s in slabs:
            if not isinstance(s, dict) or "rate_inr" not in s or float(s["rate_inr"]) < 0:
                raise ValueError("Each tariff slab requires a non-negative numeric 'rate_inr'.")
    elif policy_key in {"pm_surya_ghar_cfa", "pm_surya_ghar_special_cfa"}:
        for req_k in ("kw_1", "kw_2", "kw_3_to_10_cap"):
            if req_k not in value or float(value[req_k]) < 0:
                raise ValueError(f"Subsidy policy requires non-negative numeric '{req_k}'.")
    elif policy_key == "cea_co2_factor":
        if "kg_co2_per_kwh" not in value or float(value["kg_co2_per_kwh"]) <= 0:
            raise ValueError("CO₂ factor policy requires positive numeric 'kg_co2_per_kwh'.")
    elif policy_key == "mnre_rooftop_area_rule":
        if "sqft_per_kw" not in value or float(value["sqft_per_kw"]) <= 0:
            raise ValueError("Rooftop rule policy requires positive numeric 'sqft_per_kw'.")


def _insert_policy(conn, p: dict[str, Any], now: str, action: str, actor: str, detail: str) -> int:
    stype, vstatus = enforce_verification_status(
        p["source_url"], p.get("verification_status"), policy_status=p["status"]
    )
    cur = conn.execute(
        """
        INSERT INTO policy_registry
        (policy_key, title, category, publisher, source_url, region, consumer_category,
         value_json, units, effective_from, effective_until, publication_date,
         last_verified, status, version, doc_ref, source_type, verification_status, page_ref, reviewed_by, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            p["policy_key"], p["title"], p["category"], p["publisher"], p["source_url"],
            p["region"], p["consumer_category"], json.dumps(p["value"]), p["units"],
            p["effective_from"], p["effective_until"], p["publication_date"],
            p["last_verified"], p["status"], p["version"], p["doc_ref"],
            stype, vstatus, p.get("page_ref"), p["reviewed_by"], now,
        ),
    )
    pid = int(cur.lastrowid)
    conn.execute(
        "INSERT INTO policy_audit_log (policy_id, policy_key, action, actor, detail, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (pid, p["policy_key"], action, actor, detail, now),
    )
    return pid


def seed_policies_if_empty() -> None:
    """Idempotently seed official policies and backfill direct-source verification metadata."""
    with _connect() as conn:
        now = _now()
        existing = conn.execute(
            "SELECT id, policy_key, version, status, effective_until, page_ref FROM policy_registry"
        ).fetchall()
        if not existing:
            for p in SEED_POLICIES:
                _insert_policy(conn, p, now, f"seed_{p['status']}", "system", f"Initial seed v{p['version']} ({p['status']})")
            return

        seed_map = {(p["policy_key"], int(p["version"])): p for p in SEED_POLICIES}
        existing_kv = {(r["policy_key"], int(r["version"])) for r in existing}
        for r in existing:
            kv = (r["policy_key"], int(r["version"]))
            if (
                r["policy_key"] == "oerc_lt_domestic_slabs"
                and int(r["version"]) == 1
                and r["effective_until"] == "2026-03-31"
                and r["status"] == "published"
            ):
                conn.execute(
                    "UPDATE policy_registry SET status = 'expired', reviewed_by = ?, updated_at = ? WHERE id = ?",
                    ("System Upgrade (superseded by FY 2026–27 v2)", now, int(r["id"])),
                )
                conn.execute(
                    "INSERT INTO policy_audit_log (policy_id, policy_key, action, actor, detail, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (int(r["id"]), r["policy_key"], "status->expired", "system", "Auto-expired FY 2025–26 tariff on upgrade to FY 2026–27 v2", now),
                )
            # Backfill official source metadata on seeded rows missing page_ref
            if kv in seed_map and not r["page_ref"]:
                sp = seed_map[kv]
                stype, vstatus = enforce_verification_status(
                    sp["source_url"], sp.get("verification_status"), policy_status=r["status"]
                )
                conn.execute(
                    """
                    UPDATE policy_registry
                    SET source_url = ?, source_type = ?, verification_status = ?, page_ref = ?,
                        doc_ref = COALESCE(?, doc_ref), publication_date = COALESCE(?, publication_date)
                    WHERE id = ?
                    """,
                    (sp["source_url"], stype, vstatus, sp.get("page_ref"), sp.get("doc_ref"), sp.get("publication_date"), int(r["id"])),
                )

        for p in SEED_POLICIES:
            if (p["policy_key"], int(p["version"])) not in existing_kv:
                _insert_policy(conn, p, now, f"upgrade_seed_{p['status']}", "system", f"Added verified record v{p['version']} ({p['status']})")


def _row_to_dict(r, as_of_date: str | None = None) -> dict[str, Any]:
    d = dict(r)
    d["value"] = json.loads(d.pop("value_json"))
    ref_date = as_of_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    eff_from = d.get("effective_from")
    eff_until = d.get("effective_until")
    d["is_future"] = bool(eff_from and eff_from > ref_date)
    d["is_expired_by_date"] = bool(eff_until and eff_until < ref_date)
    d["is_currently_effective"] = bool(d["status"] == "published" and not d["is_future"] and not d["is_expired_by_date"])
    d["allowed_next_statuses"] = sorted(ALLOWED_TRANSITIONS.get(d["status"], set()))
    actual_type = classify_source_url(d.get("source_url"))
    if d.get("status") == "under_review" and d.get("verification_status") == "pending_official_order":
        d["source_type"] = "pending_document"
    else:
        d["source_type"] = actual_type
        # Never report a generic homepage as directly verified even if stale DB row had old text
        if actual_type == "portal_homepage" and d.get("verification_status") in {"directly_verified", "verified_official_page"}:
            d["verification_status"] = "portal_reference_only"
    return d


def list_policies(
    published_only: bool = False,
    category: str | None = None,
    as_of_date: str | None = None,
) -> list[dict[str, Any]]:
    seed_policies_if_empty()
    clauses = []
    params: list[Any] = []
    if published_only:
        clauses.append("status = 'published'")
    if category and category != "all":
        clauses.append("LOWER(category) = LOWER(?)")
        params.append(category)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with _connect() as conn:
        rows = conn.execute(
            f"SELECT * FROM policy_registry {where} ORDER BY policy_key ASC, version DESC, effective_from DESC",
            tuple(params),
        ).fetchall()
    return [_row_to_dict(r, as_of_date=as_of_date) for r in rows]


def create_policy_record(payload: dict[str, Any], actor: str) -> dict[str, Any]:
    seed_policies_if_empty()
    status = str(payload.get("status", "draft")).lower().strip()
    if status not in {"draft", "under_review"}:
        raise ValueError(
            f"New policy records must start as 'draft' or 'under_review' (got '{status}'). "
            "Complete review -> verified -> published transitions via the lifecycle endpoint."
        )
    source_url = str(payload.get("source_url", "")).strip()
    stype, vstatus = enforce_verification_status(
        source_url, payload.get("verification_status"), policy_status=status
    )
    eff_from = str(payload.get("effective_from", "")).strip()
    eff_until = payload.get("effective_until")
    if eff_until is not None:
        eff_until = str(eff_until).strip() or None
    pub_date = payload.get("publication_date")
    if pub_date is not None:
        pub_date = str(pub_date).strip() or None
    _validate_iso_date(eff_from, "effective_from", required=True)
    _validate_iso_date(eff_until, "effective_until", required=False)
    _validate_iso_date(pub_date, "publication_date", required=False)
    if eff_until and eff_until < eff_from:
        raise ValueError("effective_until cannot be earlier than effective_from.")

    key = str(payload["policy_key"]).strip()
    value = payload.get("value", {})
    _validate_policy_value(key, value)

    now = _now()
    with _connect() as conn:
        max_ver = conn.execute(
            "SELECT COALESCE(MAX(version), 0) FROM policy_registry WHERE policy_key = ?", (key,)
        ).fetchone()[0]
        ver = int(max_ver) + 1
        pid = _insert_policy(
            conn,
            {
                "policy_key": key,
                "title": str(payload["title"]).strip(),
                "category": str(payload["category"]).strip(),
                "publisher": str(payload["publisher"]).strip(),
                "source_url": source_url,
                "region": str(payload.get("region") or "Odisha").strip(),
                "consumer_category": str(payload.get("consumer_category") or "Residential").strip(),
                "value": value,
                "units": str(payload.get("units") or "").strip(),
                "effective_from": eff_from,
                "effective_until": eff_until,
                "publication_date": pub_date,
                "last_verified": payload.get("last_verified") or now[:10],
                "status": status,
                "version": ver,
                "doc_ref": payload.get("doc_ref"),
                "source_type": stype,
                "verification_status": vstatus,
                "page_ref": payload.get("page_ref"),
                "reviewed_by": actor,
            },
            now,
            "created",
            actor,
            f"Created v{ver} ({status}, {vstatus}); eff {eff_from} → {eff_until or 'open'}",
        )
        row = conn.execute("SELECT * FROM policy_registry WHERE id = ?", (pid,)).fetchone()
    return _row_to_dict(row)


def transition_policy_status(policy_id: int, new_status: str, actor: str, note: str = "") -> dict[str, Any]:
    seed_policies_if_empty()
    st = new_status.lower().strip()
    if st not in VALID_STATUSES:
        raise ValueError(f"Invalid status '{new_status}'. Allowed: {sorted(VALID_STATUSES)}")
    now = _now()
    with _connect() as conn:
        row = conn.execute("SELECT * FROM policy_registry WHERE id = ?", (policy_id,)).fetchone()
        if not row:
            raise LookupError(f"Policy record {policy_id} not found.")
        cur_status = str(row["status"])
        allowed = ALLOWED_TRANSITIONS.get(cur_status, set())
        if st not in allowed:
            raise ValueError(
                f"Invalid lifecycle transition '{cur_status}' -> '{st}'. "
                f"Allowed from '{cur_status}': {sorted(allowed) or ['none (terminal)']}"
            )
        if st in {"verified", "published"}:
            if not _HTTP_URL_RE.match(str(row["source_url"] or "")):
                raise ValueError("Cannot verify/publish a policy without a valid http(s) source_url.")
            _validate_iso_date(row["effective_from"], "effective_from", required=True)
            _validate_iso_date(row["effective_until"], "effective_until", required=False)
            _validate_policy_value(row["policy_key"], json.loads(row["value_json"]))
            if not (note or "").strip():
                raise ValueError(f"Approval note is required when transitioning to '{st}'.")

        last_ver = now[:10] if st == "verified" else row["last_verified"]
        conn.execute(
            "UPDATE policy_registry SET status = ?, reviewed_by = ?, last_verified = ?, updated_at = ? WHERE id = ?",
            (st, actor, last_ver, now, policy_id),
        )
        conn.execute(
            "INSERT INTO policy_audit_log (policy_id, policy_key, action, actor, detail, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                policy_id,
                row["policy_key"],
                f"{cur_status}->{st}",
                actor,
                note.strip()[:300] or f"Changed from {cur_status} to {st}",
                now,
            ),
        )
        updated = conn.execute("SELECT * FROM policy_registry WHERE id = ?", (policy_id,)).fetchone()
    return _row_to_dict(updated)


def get_policy_audit_log(limit: int = 50) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM policy_audit_log ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def get_active_policy_map(
    as_of_date: str | None = None,
    consumer_category: str | None = None,
) -> dict[str, dict[str, Any]]:
    """Return latest published, NON-EXPIRED, NON-FUTURE policy per policy_key."""
    ref_date = as_of_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if as_of_date:
        _validate_iso_date(as_of_date, "as_of_date", required=True)
    cat_norm = (consumer_category or "").strip().lower()
    out: dict[str, dict[str, Any]] = {}
    for p in list_policies(published_only=True, as_of_date=ref_date):
        if p["is_future"] or p["is_expired_by_date"]:
            continue
        if cat_norm:
            p_cat = str(p.get("consumer_category") or "All").strip().lower()
            if p_cat not in {cat_norm, "all"}:
                continue
        key = p["policy_key"]
        if key not in out:
            out[key] = p
    return out
