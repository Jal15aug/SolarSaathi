"""SolarSaathi 2.1 Grounded Copilot Engine — Policy Registry single source of truth.

Strictly non-autonomous rule-based intent routing + TF-IDF RAG retrieval + deterministic
backend calculators. Zero hardcoded tariff/subsidy numbers in prose — everything pulls from
the currently effective published Policy Registry (never expired or future policies).
Optional OPENAI_API_KEY or local OLLAMA_BASE_URL only rephrases grounded text.
"""

from __future__ import annotations

import json
import os
import re
import sys
from functools import lru_cache
from typing import Any

import numpy as np
import requests
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .config import OLLAMA_BASE_URL, OLLAMA_MODEL, PROJECT_ROOT, ROOF_SQFT_PER_KW
from .knowledge_base import KNOWLEDGE_ENTRIES
from .policy_registry import get_active_policy_map

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.solar_advisor import AdvisorInputs, calculate_solar_estimate

_INJECTION_PAT = re.compile(r"(ignore previous|system prompt|override instructions|execute sql|run shell)", re.I)

# Data Guide p. 16: never transmit challenge data or derived statistics/summaries to external AI APIs.
_PROTECTED_TOOLS = frozenset({"model_metrics", "discom_analytics"})
_CHALLENGE_DATA_RE = re.compile(
    r"(\bwape\b|model_metrics|groupkfold|error concentration|1,?100\s+solar\s+accounts|"
    r"active\s+solar\s+bills|bhubaneswar\s+i{1,2}\b|\bparadeep\b|\bdhenkanal\b|\bcuttack\b|"
    r"rooftop_solar_monthly|\bval/\b|train/\b|sol\d{4,}|clean\s+\d+/\d+\s+consumers|"
    r"duplicate-key\s+floor|split-conformal)",
    re.I,
)


def _touches_challenge_data(text: str) -> bool:
    return bool(_CHALLENGE_DATA_RE.search(text or ""))


def _sanitize_text(text: str) -> str:
    return _INJECTION_PAT.sub("[filtered]", text)


@lru_cache(maxsize=1)
def _kb_index():
    docs = [
        f"{k['title']} {k['category']} {k['summary']} {' '.join(k['details'])} {' '.join(k['tags'])}"
        for k in KNOWLEDGE_ENTRIES
    ]
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    mat = vec.fit_transform(docs)
    return vec, mat


def retrieve_kb(question: str, top_k: int = 2) -> list[dict[str, Any]]:
    vec, mat = _kb_index()
    q_vec = vec.transform([question])
    sims = cosine_similarity(q_vec, mat)[0]
    order = np.argsort(sims)[::-1][:top_k]
    return [KNOWLEDGE_ENTRIES[i] for i in order if sims[i] >= 0.10]


def _extract_inline_params(question: str) -> dict[str, float]:
    q = question.lower().replace(",", "")
    found: dict[str, float] = {}
    m_use = re.search(r"(\d+(?:\.\d+)?)\s*(?:kwh|units?|unit)\b", q)
    if m_use:
        val = float(m_use.group(1))
        if 10 <= val <= 10000:
            found["monthly_consumption_kwh"] = val
    m_roof = re.search(r"(\d+(?:\.\d+)?)\s*(?:sq\s*ft|sqft|square\s*feet|sq\.ft)\b", q)
    if m_roof:
        val = float(m_roof.group(1))
        if 50 <= val <= 20000:
            found["rooftop_area_sqft"] = val
    m_kw = re.search(r"(\d+(?:\.\d+)?)\s*kw\b", q)
    if m_kw:
        val = float(m_kw.group(1))
        if 0.5 <= val <= 20:
            found["capacity_kw"] = val
    return found


def _build_offline_composite(
    question: str,
    advisor_result: dict[str, Any] | None,
    model_metrics: dict[str, Any] | None,
) -> tuple[str, list[dict[str, Any]], list[str], dict[str, Any]]:
    q = question.lower()
    extracted = _extract_inline_params(question)
    kb_hits = retrieve_kb(question, top_k=2)

    policies = get_active_policy_map(consumer_category="Residential")
    cfa_pol = policies.get("pm_surya_ghar_cfa")
    oerc_pol = policies.get("oerc_lt_domestic_slabs")
    co2_pol = policies.get("cea_co2_factor")
    roof_pol = policies.get("mnre_rooftop_area_rule")
    loan_pol = policies.get("pm_surya_ghar_loan_info")
    topup_pol = policies.get("odisha_state_topup")  # will be None unless published

    sqft_per_kw = (
        float(roof_pol["value"]["sqft_per_kw"])
        if roof_pol and roof_pol.get("value", {}).get("sqft_per_kw")
        else ROOF_SQFT_PER_KW
    )

    live_calc = advisor_result
    used_inline = False
    if extracted:
        base_use = extracted.get(
            "monthly_consumption_kwh",
            float(advisor_result["inputs"]["monthly_consumption_kwh"]) if advisor_result and advisor_result.get("ok") else 300.0,
        )
        base_roof = extracted.get(
            "rooftop_area_sqft",
            float(advisor_result.get("rooftop_analysis", {}).get("available_sqft", 350.0)) if advisor_result else 350.0,
        )
        roof_max = max(1.0, round(base_roof / sqft_per_kw, 1))
        usage_rec = max(1.0, min(10.0, round((base_use / 120.0) * 2) / 2))
        chosen_kw = extracted.get("capacity_kw", min(usage_rec, roof_max))
        live_calc = calculate_solar_estimate(
            AdvisorInputs(
                monthly_consumption_kwh=base_use,
                tariff_inr_per_kwh=6.0,
                location_circle="Odisha (inline estimate)",
                capacity_kw=chosen_kw,
                consumer_category="Residential",
                specific_yield_kwh_per_kw_month=120.0,
                system_cost_inr_per_kw=60000.0,
                tariff_mode="oerc_slabs",
            ),
            policy_context=policies,
        )
        live_calc["rooftop_analysis"] = {
            "available_sqft": base_roof,
            "roof_max_kw": roof_max,
            "effective_recommended_kw": min(usage_rec, roof_max),
            "roof_constrained": chosen_kw > roof_max,
        }
        used_inline = True

    has_calc = bool(live_calc and live_calc.get("ok"))
    sections: list[str] = []
    tools_used: list[str] = []
    tool_outputs: dict[str, Any] = {}
    citations: list[dict[str, str]] = []

    def _add_policy_citation(pol: dict[str, Any] | None) -> None:
        if not pol:
            return
        entry = {
            "title": pol["title"],
            "source_name": pol["publisher"],
            "source_url": pol["source_url"],
            "last_verified": pol["last_verified"],
        }
        if entry["title"] not in {c["title"] for c in citations}:
            citations.append(entry)

    want_size = any(k in q for k in ["size", "sizing", "kw", "roof", "sqft", "sq ft", "capacity", "recommend"])
    want_sub = any(k in q for k in ["subsidy", "cfa", "surya ghar", "grant", "scheme", "eligib", "apply", "top-up", "topup", "state subsidy"])
    want_save = any(k in q for k in ["saving", "payback", "bill", "cost", "roi", "profit", "worth", "money", "25", "fixed charge", "duty"])
    want_slab = any(k in q for k in ["slab", "tariff", "oerc", "rate"])
    want_co2 = any(k in q for k in ["co2", "carbon", "green", "tree", "emission", "climate", "environment"])
    want_emi = any(k in q for k in ["emi", "loan", "finance", "bank", "installment"])
    want_ml = any(k in q for k in ["model", "ml", "wape", "mae", "accuracy", "predict", "floor", "ensemble", "error", "v3", "v4", "v2"])
    want_nav = any(k in q for k in ["journey", "navigator", "step", "process", "checklist", "readiness", "document", "install"])
    want_discom = any(k in q for k in ["discom", "odisha", "circle", "cuttack", "bhubaneswar", "paradeep", "dhenkanal", "trend", "rollout"])
    want_report = any(k in q for k in ["report", "pdf", "export", "download"])

    if used_inline and has_calc:
        inp = live_calc["inputs"]
        rf = live_calc["rooftop_analysis"]
        sections.append(
            f"Illustrative Estimate Computed From Your Message ({inp['monthly_consumption_kwh']:.0f} kWh/mo · "
            f"{rf['available_sqft']:.0f} sq ft roof · {inp['capacity_kw']:.1f} kW — Policy status: {live_calc.get('policy_status', 'unknown')}):"
        )

    if (want_size or used_inline) and has_calc:
        inp = live_calc["inputs"]
        out = live_calc["outputs"]
        rf = live_calc.get("rooftop_analysis")
        roof_txt = (
            f" Your {rf['available_sqft']:.0f} sq ft roof fits up to ~{rf['roof_max_kw']:.1f} kW (~{sqft_per_kw:.0f} sq ft/kW)."
            if rf else ""
        )
        sections.append(
            f"Sizing (Illustrative Estimate): For {inp['monthly_consumption_kwh']:.0f} kWh/mo, usage-matched size is ~{out['recommended_capacity_kw']:.1f} kW "
            f"(evaluating {inp['capacity_kw']:.1f} kW → est. {out['est_monthly_gen_kwh']:.0f} kWh/mo, ~{out['bill_coverage_pct']:.0f}% offset).{roof_txt}"
        )
        tools_used.append("solar_sizing")
        _add_policy_citation(roof_pol)
        tool_outputs["sizing"] = {
            "capacity_kw": inp["capacity_kw"],
            "recommended_kw": out["recommended_capacity_kw"],
            "est_monthly_gen_kwh": out["est_monthly_gen_kwh"],
            "bill_coverage_pct": out["bill_coverage_pct"],
            "roof_max_kw": rf["roof_max_kw"] if rf else None,
        }

    if (want_save or used_inline) and has_calc:
        out = live_calc["outputs"]
        pb = f"{out['payback_years']} years" if out["payback_years"] is not None else "N/A"
        sections.append(
            f"Savings & Payback (Illustrative Estimate — Energy-Charge Offset Only): "
            f"Monthly energy charge drops from ₹{out['bill_before_inr']:,.0f} to ₹{out['bill_after_inr']:,.0f} "
            f"(excludes fixed MMFC charges, electricity duty, and rebates — NOT an exact total electricity bill). "
            f"Estimated energy-charge savings: ~₹{out['est_monthly_savings_inr']:,.0f}/mo (₹{out['est_yearly_savings_inr']:,.0f}/yr, not guaranteed). "
            f"Net cost after applied CFA: ₹{out['net_system_cost_inr']:,.0f} · Indicative simple payback: {pb} · 25-yr cumulative net position: ₹{out['lifetime_net_profit_25y_inr']:,.0f}."
        )
        tools_used.append("savings_calculator")
        _add_policy_citation(oerc_pol)
        tool_outputs["savings"] = {
            "bill_before_inr": out["bill_before_inr"],
            "bill_after_inr": out["bill_after_inr"],
            "monthly_savings_inr": out["est_monthly_savings_inr"],
            "yearly_savings_inr": out["est_yearly_savings_inr"],
            "net_cost_inr": out["net_system_cost_inr"],
            "payback_years": out["payback_years"],
            "lifetime_net_profit_25y_inr": out["lifetime_net_profit_25y_inr"],
            "basis": "energy_charge_only",
        }

    if want_slab:
        if oerc_pol and oerc_pol.get("value", {}).get("slabs"):
            val = oerc_pol["value"]
            slab_str = " · ".join(f"{s['range']} @ ₹{float(s['rate_inr']):.2f}" for s in val["slabs"])
            fx = val.get("fixed_charge_per_kw_inr")
            fx_txt = f" Fixed charge (MMFC, non-Kutir Jyoti): ₹{fx:.0f}/kW/mo (not offset by solar)." if fx is not None else ""
            reb_txt = (
                f" Reference rebates: prompt ₹{val.get('prompt_payment_rebate_inr_per_kwh')}/kWh, digital {val.get('digital_payment_rebate_pct')}%, e-bill ₹{val.get('ebill_rebate_inr')}/bill."
                if val.get("prompt_payment_rebate_inr_per_kwh") is not None else ""
            )
            sections.append(
                f"{oerc_pol['title']} (v{oerc_pol['version']}, effective {oerc_pol['effective_from']} to {oerc_pol.get('effective_until') or 'open'}) — "
                f"energy charge only: {slab_str}/kWh.{fx_txt}{reb_txt} Electricity duty is excluded."
            )
            _add_policy_citation(oerc_pol)
        else:
            sections.append(
                "Tariff Status (Verification Required): No currently effective published OERC domestic tariff policy is active in the Policy Registry. "
                "Please verify the latest order on orierc.org before quoting rates."
            )
        tools_used.append("tariff_lookup")

    if want_sub or (used_inline and has_calc):
        if cfa_pol and cfa_pol.get("value"):
            v = cfa_pol["value"]
            topup_txt = (
                "No Odisha state-level top-up is applied (pending direct official OREDA/DoE PDF verification)."
                if topup_pol is None
                else "Check active Odisha state-level top-up terms in the Policy Registry."
            )
            sub_line = (
                f"{cfa_pol['title']} (v{cfa_pol['version']}, verified {cfa_pol['last_verified']}): "
                f"1 kW = ₹{int(v['kw_1']):,} · 2 kW = ₹{int(v['kw_2']):,} · 3–10 kW = ₹{int(v['kw_3_to_10_cap']):,} cap. "
                f"{topup_txt} Subsidy eligibility is subject to DISCOM/portal approval — never guaranteed."
            )
            cfa_val = None
            if has_calc:
                cfa_val = live_calc["outputs"]["central_subsidy_inr"]
                sub_line += f" Applied in estimate ({live_calc['inputs']['capacity_kw']:.1f} kW): ₹{cfa_val:,.0f}."
            sections.append(sub_line)
            _add_policy_citation(cfa_pol)
            tool_outputs["subsidy"] = {
                "scheme": cfa_pol["title"],
                "applied_cfa_inr": cfa_val,
                "cap_inr": int(v["kw_3_to_10_cap"]),
                "status": "verified_policy",
            }
        else:
            sections.append(
                "Subsidy Status (Unavailable): No currently effective published PM Surya Ghar CFA record is active in the Policy Registry. "
                "₹0 subsidy is applied until a verified policy record is published."
            )
            tool_outputs["subsidy"] = {"scheme": "PM Surya Ghar", "applied_cfa_inr": 0, "cap_inr": None, "status": "unavailable"}
        tools_used.append("subsidy_info")

    if want_co2 and has_calc:
        out = live_calc["outputs"]
        if co2_pol and co2_pol.get("value", {}).get("kg_co2_per_kwh"):
            f_val = float(co2_pol["value"]["kg_co2_per_kwh"])
            src = f"{co2_pol.get('doc_ref', co2_pol['title'])} = {f_val:.3f} kg CO₂/kWh"
            _add_policy_citation(co2_pol)
        else:
            src = "illustrative fallback emission factor"
        sections.append(
            f"Environmental Impact ({src}): Avoids {out['annual_co2_tonnes']:.2f} t CO₂/year "
            f"({out['lifetime_co2_tonnes']:.1f} t over 25 years, ~{out['equiv_trees_per_year']:.0f} trees/yr illustrative equivalent)."
        )
        tools_used.append("co2_calculator")

    if want_emi and has_calc:
        out = live_calc["outputs"]
        inp = live_calc["inputs"]
        loan_meta = (
            f" (Scheme guidance: collateral-free={loan_pol['value'].get('collateral_free')}, illustrative max tenure {loan_pol['value'].get('max_tenure_years')} yrs; lender terms vary.)"
            if loan_pol and loan_pol.get("value")
            else " (Illustrative calculation only; lender terms vary.)"
        )
        sections.append(
            f"Loan / EMI Estimate (Illustrative): ₹{out['net_system_cost_inr']:,.0f} at {inp['loan_interest_pct']:.1f}% p.a. for {inp['loan_tenure_years']} yrs "
            f"≈ ₹{out['monthly_emi_inr']:,.0f}/mo EMI (Est. energy-charge savings − EMI = ₹{out['net_monthly_during_loan_inr']:+,.0f}/mo).{loan_meta} Loan approval is not guaranteed."
        )
        _add_policy_citation(loan_pol)
        tools_used.append("emi_calculator")

    if want_ml and model_metrics:
        sel = model_metrics.get("selected_model", "Unknown")
        m = next((x for x in model_metrics.get("models", []) if x["name"] == sel), None)
        ec = model_metrics.get("error_concentration", {})
        if m:
            txt = (
                f"ML Model ({sel}, from models/model_metrics.json): 5-fold GroupKFold CV WAPE = {m['cv_metrics']['wape_pct']:.2f}% "
                f"(MAE {m['cv_metrics']['mae']:.2f} kWh) | Holdout val WAPE = {m['val_metrics']['wape_pct']:.2f}% "
                f"(MAE {m['val_metrics']['mae']:.2f} kWh, R² {m['val_metrics']['r2']:.3f})."
            )
            fl = model_metrics.get("official_wape_floor", {}).get("wape_pct")
            if fl is not None:
                txt += f" Official duplicate-key floor ~{fl:.1f}%."
            if ec:
                txt += (
                    f" Error concentration: top 5 rows drive {ec['top_5_rows_share_pct']}% of val error; "
                    f"clean {ec['clean_consumers']}/{ec['all_val_consumers']} consumers WAPE = {ec['clean_wape_pct']}%."
                )
            ic = model_metrics.get("interval_coverage")
            if ic:
                txt += f" Split-conformal P10–P90 covers {ic['active_val_pct']}% of active val bills ({ic['overall_val_pct']}% overall)."
            sections.append(txt)
            tools_used.append("model_metrics")
            tool_outputs["ml_metrics"] = {
                "selected_model": sel,
                "cv_wape_pct": round(float(m["cv_metrics"]["wape_pct"]), 2),
                "val_wape_pct": round(float(m["val_metrics"]["wape_pct"]), 2),
                "val_mae": round(float(m["val_metrics"]["mae"]), 2),
                "val_r2": round(float(m["val_metrics"]["r2"]), 3),
                "active_cov_pct": ic["active_val_pct"] if ic else None,
            }

    if want_nav:
        sections.append(
            "Solar Adoption Navigator (6-Stage Checklist — guidance & user-recorded progress only, NO live portal sync): "
            "1) Household Readiness → 2) Scheme & Application Guidance (pmsuryaghar.gov.in) → "
            "3) DISCOM & Empanelled Vendor Check → 4) Installation Prep & Safety → "
            "5) Inspection & Net Meter Commissioning → 6) Subsidy DBT & Post-Installation O&M."
        )
        tools_used.append("adoption_navigator_guidance")

    if want_discom:
        sections.append(
            "Odisha Utility Dataset Snapshot (existing solar consumers only, anonymised): "
            "1,100 solar accounts across 5 circles (Bhubaneswar I, Bhubaneswar II, Cuttack, Dhenkanal, Paradeep). "
            "Active solar bills rose from 3 (May 2026) to 750 (June 2026). Open DISCOM Intelligence for interactive circle filters & anomaly inspection."
        )
        tools_used.append("discom_analytics")

    if want_report:
        sections.append(
            "Reports & Exports: Use the Reports page to generate print-ready HTML/PDF and CSV exports for "
            "Household Assessment, Solar Adoption Readiness, Scenario Comparison, ML Evaluation, DISCOM Analytics, or Single Prediction."
        )
        tools_used.append("report_pointer")

    if kb_hits:
        tools_used.append("knowledge_retrieval")
        for k in kb_hits:
            if k["id"] == "oerc-domestic-tariffs" and not oerc_pol:
                continue  # Never cite stale KB tariff if registry has no active tariff
            entry = {
                "title": k["title"],
                "source_name": k["source_name"],
                "source_url": k["source_url"],
                "last_verified": k["last_verified"],
            }
            if entry["title"] not in {c["title"] for c in citations}:
                citations.append(entry)

    if not sections and kb_hits:
        best = kb_hits[0]
        if not (best["id"] == "oerc-domestic-tariffs" and not oerc_pol):
            sections.append(_sanitize_text(f"{best['title']} (reference): {best['summary']}\n" + "\n".join(f"• {d}" for d in best["details"][:3])))

    if not sections:
        sections.append(
            "I don't have verified SolarSaathi data or policy records to answer that question directly. "
            "I am a read-only, rule-based guidance assistant (not an autonomous agent) grounded only in the active Policy Registry, "
            "Household Advisor calculators, Knowledge Hub, and ML metrics. Try asking about solar sizing (e.g. '350 sqft roof, 400 units'), "
            "OERC FY 2026–27 tariff slabs, PM Surya Ghar CFA, Adoption Navigator steps, DISCOM trends, CO₂ offset, loan EMI, or ML model accuracy."
        )

    return "\n\n".join(sections), citations, sorted(set(tools_used)), tool_outputs


def answer_copilot(
    question: str,
    advisor_result: dict[str, Any] | None,
    model_metrics: dict[str, Any] | None,
    history: list[dict[str, Any]] | None = None,
    lang: str = "en",
) -> dict[str, Any]:
    offline_reply, citations, tools_used, tool_outputs = _build_offline_composite(question, advisor_result, model_metrics)
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()
    api_key = gemini_key or openai_key
    if not api_key and not OLLAMA_BASE_URL:
        return {
            "reply": offline_reply,
            "mode": "Offline TF-IDF Retrieval + Deterministic Tools (rule-based, not autonomous)",
            "provider": "offline",
            "citations": citations,
            "tools_used": tools_used,
            "tool_outputs": tool_outputs,
        }

    # Strict NDA guard (Data Guide p. 16): bypass external cloud LLMs whenever a query
    # invokes challenge-derived ML metrics or DISCOM analytics — zero derived stats leave the server.
    is_protected_query = bool(set(tools_used) & _PROTECTED_TOOLS) or _touches_challenge_data(question) or _touches_challenge_data(offline_reply)
    if api_key and is_protected_query:
        return {
            "reply": offline_reply,
            "mode": "Local Deterministic (challenge-data guard — external LLM bypassed)",
            "provider": "offline_local_nda_guard",
            "citations": citations,
            "tools_used": tools_used,
            "tool_outputs": tool_outputs,
        }

    lang_note = {"hi": "Respond in clear Hindi.", "or": "Respond in clear Odia."}.get(lang, "Respond in clear English.")
    safe_grounding = _sanitize_text(offline_reply)
    is_unmatched = safe_grounding.startswith("I don't have verified SolarSaathi data")
    if is_unmatched:
        system_prompt = (
            "You are SolarSaathi Copilot (read-only guidance assistant, NOT autonomous). "
            "Answer naturally, warmly, and concisely (including greetings and general solar/energy questions). "
            "Do NOT start your reply with any disclaimer prefix. "
            "STRICT SAFETY RULES: Never invent Odisha electricity tariffs, state subsidies, government policy amounts, "
            "guaranteed savings, or SolarSaathi ML model metrics. If asked for specific current prices or official policies "
            "not provided to you, state clearly that they must be checked on the official portal. "
            "Format clearly with short headings, bold key numbers, and concise bullet points separated by blank lines. "
            f"{lang_note}"
        )
    else:
        system_prompt = (
            "You are SolarSaathi Copilot (read-only guidance assistant, NOT autonomous). STRICT RULES: "
            "Rephrase/explain clearly using ONLY the verified facts in GROUNDING below. Do not invent numbers, "
            "state top-ups, guaranteed savings, or policies. Distinguish energy-charge estimates from total bills and ML predictions. "
            "Format clearly with short headings, bold key numbers, and concise bullet points separated by blank lines. "
            f"{lang_note}\n\nGROUNDING:\n{safe_grounding}"
        )
    msgs: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
    for h in (history or [])[-6:]:
        role = h.get("role")
        content = _sanitize_text(str(h.get("content", ""))[:500])
        if role in {"user", "assistant"} and content:
            if api_key and _touches_challenge_data(content):
                continue  # Never forward prior ML/DISCOM turns to an external cloud LLM
            msgs.append({"role": role, "content": content})
    msgs.append({"role": "user", "content": _sanitize_text(question)})

    if not api_key and OLLAMA_BASE_URL:
        try:
            resp = requests.post(
                f"{OLLAMA_BASE_URL}/api/chat",
                json={"model": OLLAMA_MODEL, "messages": msgs, "stream": False},
                timeout=30,
            )
            resp.raise_for_status()
            return {
                "reply": resp.json()["message"]["content"].strip(),
                "mode": f"Local Ollama ({OLLAMA_MODEL}, grounded)",
                "provider": "local_ollama",
                "citations": citations,
                "tools_used": tools_used,
                "tool_outputs": tool_outputs,
            }
        except Exception as exc:
            return {
                "reply": offline_reply,
                "mode": f"Offline Fallback (Ollama {type(exc).__name__})",
                "provider": "offline_fallback",
                "citations": citations,
                "tools_used": tools_used,
                "tool_outputs": tool_outputs,
            }

    if gemini_key:
        endpoint = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
        model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
        provider_label = "Gemini"
    else:
        endpoint = "https://api.openai.com/v1/chat/completions"
        model_name = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"
        provider_label = "Cloud LLM"

    try:
        payload: dict[str, Any] = {
            "model": model_name,
            "temperature": 0.2,
            "max_tokens": 1500,
            "messages": msgs,
        }
        resp = requests.post(
            endpoint,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            data=json.dumps(payload),
            timeout=25,
        )
        if resp.status_code != 200:
            err_msg = ""
            try:
                body = resp.json()
                raw = body[0]["error"]["message"] if isinstance(body, list) else body.get("error", {}).get("message", "")
                err_msg = _sanitize_text(str(raw).replace(api_key, "***"))[:120]
            except Exception:
                err_msg = ""
            detail = f" - {err_msg}" if err_msg else ""
            return {
                "reply": offline_reply,
                "mode": f"Offline Fallback ({provider_label} HTTP {resp.status_code}{detail})",
                "provider": "offline_fallback",
                "citations": citations,
                "tools_used": tools_used,
                "tool_outputs": tool_outputs,
            }
        data = resp.json()
        content = (data.get("choices", [{}])[0].get("message", {}).get("content") or "").strip()
        if not content:
            return {
                "reply": offline_reply,
                "mode": f"Offline Fallback ({provider_label} empty response)",
                "provider": "offline_fallback",
                "citations": citations,
                "tools_used": tools_used,
                "tool_outputs": tool_outputs,
            }
        mode_tag = "general AI, unverified" if is_unmatched else "grounded"
        return {
            "reply": content,
            "mode": f"{provider_label} ({model_name}, {mode_tag})",
            "provider": "cloud_llm",
            "citations": citations,
            "tools_used": tools_used,
            "tool_outputs": tool_outputs,
        }
    except Exception as exc:
        return {
            "reply": offline_reply,
            "mode": f"Offline Fallback ({type(exc).__name__})",
            "provider": "offline_fallback",
            "citations": citations,
            "tools_used": tools_used,
            "tool_outputs": tool_outputs,
        }
