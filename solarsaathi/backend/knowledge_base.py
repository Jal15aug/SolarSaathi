"""Curated, source-linked Solar Knowledge Hub (no fabricated policies or tariffs)."""

from __future__ import annotations

from typing import Any

KNOWLEDGE_ENTRIES: list[dict[str, Any]] = [
    {
        "id": "pm-surya-ghar-cfa",
        "title": "PM Surya Ghar: Muft Bijli Yojana — Central Subsidy Slabs",
        "category": "Subsidy & Policy",
        "summary": "Residential Central Financial Assistance (CFA) provides ₹30,000 for 1 kW, ₹60,000 for 2 kW, and ₹78,000 capped at 3 kW–10 kW.",
        "details": [
            "1 kW residential system: ₹30,000 DBT subsidy (General Category states incl. Odisha).",
            "2 kW residential system: ₹60,000 DBT subsidy.",
            "3 kW to 10 kW residential system: ₹78,000 maximum cap (additional kW above 3 kW receives no extra central CFA).",
            "Special Category States/UTs (hilly/NE/J&K/Ladakh) have higher caps (₹33k / ₹66k / ₹85.8k) — NOT applicable to Odisha.",
            "No Odisha state-level top-up is applied in SolarSaathi until a direct official OREDA/DoE Odisha order PDF is verified and published in the Policy Registry.",
        ],
        "source_name": "PIB India / pmsuryaghar.gov.in (MNRE)",
        "source_url": "https://pmsuryaghar.gov.in/",
        "last_verified": "2026-12-21",
        "tags": ["subsidy", "cfa", "pm surya ghar", "residential", "dbt", "3 kw", "odisha"],
    },
    {
        "id": "subsidy-eligibility",
        "title": "Subsidy Eligibility & 6-Step Application Process",
        "category": "Subsidy & Policy",
        "summary": "Requires a valid residential DISCOM connection, shadow-free roof, ALMM/DCR modules, and installation via an empanelled vendor.",
        "details": [
            "1. Register on the PM Surya Ghar national portal with Odisha DISCOM (TPCODL/TPNODL/TPSODL/TPWODL) and consumer account number.",
            "2. Submit technical feasibility request.",
            "3. Install ALMM-approved and DCR-compliant panels and inverter via a registered empanelled vendor.",
            "4. Submit plant installation details and apply for net metering.",
            "5. Receive DISCOM inspection and commissioning certificate.",
            "6. Submit bank details on the portal for direct subsidy transfer (DBT).",
        ],
        "source_name": "PM Surya Ghar National Portal / myScheme.gov.in",
        "source_url": "https://pmsuryaghar.gov.in/",
        "last_verified": "2026-12-21",
        "tags": ["eligibility", "apply", "almm", "dcr", "vendor", "tpcodl", "oreda"],
    },
    {
        "id": "oerc-domestic-tariffs",
        "title": "OERC Odisha LT Domestic Tariff Order (FY 2026–27)",
        "category": "Tariffs & Billing",
        "summary": "Progressive 4-slab domestic energy charges remain ₹2.90–₹6.10/kWh (effective 1 Apr 2026 – 31 Mar 2027), plus ₹20/kW/mo MMFC fixed charge.",
        "details": [
            "0–50 units/month: ₹2.90 / kWh (290 paise/unit).",
            "51–200 units/month: ₹4.70 / kWh (470 paise/unit).",
            "201–400 units/month: ₹5.70 / kWh (570 paise/unit).",
            "Above 400 units/month: ₹6.10 / kWh (610 paise/unit).",
            "Fixed charge (non-Kutir Jyoti): ₹20/kW/month on sanctioned load (NOT offset by rooftop solar). Kutir Jyoti (BPL ≤30 units): ₹70/mo MMFC.",
            "Reference rebates (excluded from conservative savings): prompt payment ₹0.10/kWh, digital payment 4%, e-bill ₹10/bill. Electricity duty is excluded.",
        ],
        "source_name": "OERC Common Retail Supply Tariff Order FY 2026–27 (24 Mar 2026)",
        "source_url": "https://www.orierc.org/",
        "last_verified": "2026-12-21",
        "tags": ["tariff", "oerc", "slabs", "odisha", "tpcodl", "energy charge", "fixed charge", "bill", "2026-27"],
    },
    {
        "id": "odisha-net-metering",
        "title": "Odisha Net Metering Framework (OERC Regulations)",
        "category": "Net Metering",
        "summary": "Net metering allows solar households to export surplus daytime generation to the grid and offset imported electricity units.",
        "details": [
            "Bidirectional net meter records both grid import (kWh) and grid export (kWh).",
            "A separate solar generation meter tracks gross PV generation (tot_sol_gen_units_kwh in the hackathon dataset).",
            "Systems up to 10 kW benefit from streamlined feasibility processes under national rooftop solar guidelines.",
            "Always confirm current settlement/excess export rates with your local Odisha DISCOM before finalizing commercial contracts.",
        ],
        "source_name": "OERC / OREDA Solar Regulations",
        "source_url": "https://www.oredaodisha.com/",
        "last_verified": "2026-12-20",
        "tags": ["net metering", "export", "import", "discom", "oreda", "generation meter"],
    },
    {
        "id": "cea-co2-factor",
        "title": "Grid CO₂ Emission Factor — CEA Baseline Database v22.0",
        "category": "Environmental Impact",
        "summary": "FY 2025–26 All-India Weighted Average grid emission factor is 0.675 kg CO₂/kWh (0.675 tCO₂/MWh).",
        "details": [
            "FY 2025–26 (CEA Version 22.0): Weighted Average = 0.675 tCO₂/MWh (0.675 kg CO₂/kWh).",
            "FY 2024–25 (CEA Version 21.0): Weighted Average = 0.710 tCO₂/MWh (reference).",
            "SolarSaathi uses 0.675 kg CO₂/kWh to align directly with the dataset period (Oct 2025 – Sep 2026).",
            "Tree-equivalence figures (~21 kg CO₂/tree/year) are explicitly labeled as illustrative rules of thumb.",
        ],
        "source_name": "Central Electricity Authority (CEA) CO₂ Baseline Database",
        "source_url": "https://cea.nic.in/cdm-co2-baseline-database/",
        "last_verified": "2026-12-20",
        "tags": ["co2", "carbon", "emission", "cea", "environment", "sustainability"],
    },
    {
        "id": "roof-sizing-efficiency",
        "title": "Rooftop Area Sizing & Solar Panel Efficiency Guide",
        "category": "Technical & Sizing",
        "summary": "Roughly ~100 sq ft of shadow-free roof area per kW is a common rule of thumb for modern monocrystalline/TOPCon panels.",
        "details": [
            "Actual area depends on module efficiency, tilt angle, inter-row spacing, water tanks, parapets, and daytime shading.",
            "SolarSaathi flags when a proposed system exceeds the roof-area-limited capacity (~area_sqft / 100).",
            "Typical panel output degrades gradually over time (SolarSaathi exposes an editable 0.5%/yr default).",
            "Always request an on-site shadow audit from an empanelled vendor before purchase.",
        ],
        "source_name": "MNRE Rooftop Solar Technical Guidance (Rule-of-Thumb)",
        "source_url": "https://mnre.gov.in/",
        "last_verified": "2026-12-20",
        "tags": ["roof", "area", "sizing", "efficiency", "shading", "panel", "kw"],
    },
    {
        "id": "installation-maintenance",
        "title": "Installation Quality & Routine Maintenance Checklist",
        "category": "Installation & O&M",
        "summary": "Proper earthing, surge protection, structural anchoring for coastal winds, and gentle panel cleaning protect long-term yield.",
        "details": [
            "Ensure wind-load rated mounting structures—especially critical in coastal Odisha circles (Paradeep, Puri, Cuttack, Bhubaneswar).",
            "Check AC/DC surge protection devices (SPDs), isolators, and proper earthing before commissioning.",
            "Clean dust/bird droppings periodically with soft water during early morning or evening (never harsh chemicals or high-pressure sprays on hot glass).",
            "Compare monthly net-meter export vs generation meter readings; anomalies like export > 0 with gen = 0 warrant DISCOM/vendor inspection.",
        ],
        "source_name": "MNRE / DISCOM Rooftop Solar Best Practices",
        "source_url": "https://mnre.gov.in/",
        "last_verified": "2026-12-20",
        "tags": ["installation", "maintenance", "cleaning", "cyclone", "coastal", "inverter", "anomaly"],
    },
    {
        "id": "financial-calculations",
        "title": "How SolarSaathi Computes Savings, Payback & 25-Year Value",
        "category": "Financial Methodology",
        "summary": "Transparent formulas separating verified tariffs/subsidies from user-editable cost, yield, degradation, and loan inputs.",
        "details": [
            "Estimated monthly generation (kWh) = capacity_kW × specific_yield_kWh_per_kW_month (default 120, user-editable).",
            "OERC slab savings = bill(consumption) − bill(max(0, consumption − generation)) + excess × optional export rate.",
            "Net system cost = (capacity_kW × cost_per_kW) − verified PM Surya Ghar CFA.",
            "Simple payback (years) = net system cost ÷ annual savings (excludes loan interest, maintenance, and inverter replacement).",
            "25-year cumulative savings apply editable annual panel degradation and tariff escalation.",
        ],
        "source_name": "SolarSaathi Methodology Documentation",
        "source_url": "https://www.orierc.org/",
        "last_verified": "2026-12-21",
        "tags": ["finance", "payback", "roi", "emi", "loan", "formula", "methodology"],
    },
]


STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "do", "does", "for",
    "from", "get", "how", "i", "in", "is", "it", "me", "my", "of", "on", "or",
    "should", "the", "this", "to", "what", "when", "where", "which", "will", "with",
}


def _enrich_metadata(item: dict[str, Any]) -> dict[str, Any]:
    doc_type_map = {
        "Subsidy & Policy": "Government Scheme",
        "Tariffs & Billing": "Regulatory Order",
        "Net Metering": "Regulation",
        "Environmental Impact": "Baseline Database",
        "Technical & Sizing": "Technical Guide",
        "Installation & O&M": "Best Practice",
        "Financial Methodology": "Platform Spec",
    }
    return {
        **item,
        "publisher": item.get("publisher", item["source_name"]),
        "doc_type": item.get("doc_type", doc_type_map.get(item["category"], "Reference")),
        "verification_status": item.get("verification_status", "Verified"),
    }


def search_knowledge(
    query: str = "",
    category: str | None = None,
    verification_status: str | None = None,
    doc_type: str | None = None,
) -> list[dict[str, Any]]:
    import re
    raw_tokens = re.findall(r"[a-z0-9]+", query.lower())
    tokens = [t for t in raw_tokens if t not in STOPWORDS and len(t) >= 2]
    cat = (category or "").strip().lower()
    ver = (verification_status or "").strip().lower()
    dtype = (doc_type or "").strip().lower()
    scored: list[tuple[int, dict[str, Any]]] = []
    for raw_item in KNOWLEDGE_ENTRIES:
        item = _enrich_metadata(raw_item)
        if cat and cat != "all" and item["category"].lower() != cat:
            continue
        if ver and ver != "all" and item["verification_status"].lower() != ver:
            continue
        if dtype and dtype != "all" and item["doc_type"].lower() != dtype:
            continue
        if not tokens:
            scored.append((1, item))
            continue
        haystack = " ".join([
            item["title"],
            item["category"],
            item["summary"],
            " ".join(item["details"]),
            " ".join(item["tags"]),
            item["source_name"],
            item["doc_type"],
        ]).lower()
        hits = sum(1 for tok in tokens if tok in haystack)
        if hits > 0:
            title_hits = sum(1 for tok in tokens if tok in item["title"].lower())
            scored.append((hits + title_hits * 2, item))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in scored]


def list_categories() -> list[str]:
    return sorted({item["category"] for item in KNOWLEDGE_ENTRIES})
