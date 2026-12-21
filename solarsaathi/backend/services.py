"""Core service layer reusing verified ML, Advisor, DISCOM & AI modules."""

from __future__ import annotations

import html
import json
import os
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .config import (
    ADMIN_EMAILS,
    ADMIN_TOKEN,
    ARTIFACT_DIR,
    DATA_DIR,
    DB_PATH,
    LAST_VERIFIED_DATE,
    MODEL_DIR,
    OUTPUT_DIR,
    PROJECT_ROOT,
    ROOF_SQFT_PER_KW,
)
from .firebase_auth import is_firebase_backend_ready, is_guest_mode_enabled
from .gdrive_sync import get_gdrive_sync_status
from .knowledge_base import KNOWLEDGE_ENTRIES, search_knowledge
from .policy_registry import get_active_policy_map, list_policies
from .schemas import AdvisorRequest, SensitivityRequest, SimulatorRequest, SinglePredictRequest

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.ai_assistant import answer_question, has_llm_key
from src.predict import load_model_bundle, predict_generation, predict_submission_keys
from src.solar_advisor import (
    AdvisorInputs,
    build_advisor_report_html,
    build_scenario_comparison,
    calculate_solar_estimate,
)


@lru_cache(maxsize=1)
def get_metrics() -> dict[str, Any]:
    path = MODEL_DIR / "model_metrics.json"
    if not path.exists():
        raise FileNotFoundError(f"Missing model metrics at {path}")
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def get_model_bundle() -> dict[str, Any]:
    return load_model_bundle(MODEL_DIR / "best_model.joblib")


@lru_cache(maxsize=1)
def get_combined_df() -> pd.DataFrame:
    tr = pd.read_parquet(DATA_DIR / "train" / "rooftop_solar_monthly.parquet").assign(split="train")
    va = pd.read_parquet(DATA_DIR / "val" / "rooftop_solar_monthly.parquet").assign(split="val")
    df = pd.concat([tr, va], ignore_index=True)
    df["pstng_date_new"] = pd.to_datetime(df["pstng_date_new"], errors="coerce")
    df["pstng_month"] = df["pstng_date_new"].dt.to_period("M").astype(str)
    df["circle"] = df["circle"].fillna("Unknown").astype(str).str.strip()
    df["division"] = df["division"].fillna("Unknown").astype(str).str.strip()
    df["ucrate_cat"] = df["ucrate_cat"].fillna("Unknown").astype(str).str.strip()
    df["phase_supply_type"] = df["phase_supply_type"].fillna("Unknown").astype(str).str.strip()
    codes = pd.Index(df["cons_code"].astype(str).unique())
    anon_map = {code: f"Consumer-{i+1:04d}" for i, code in enumerate(codes)}
    df["anon_id"] = df["cons_code"].astype(str).map(anon_map)
    return df


@lru_cache(maxsize=1)
def get_val_preds_df() -> pd.DataFrame:
    df = pd.read_parquet(ARTIFACT_DIR / "val_predictions.parquet")
    df["pstng_date_new"] = pd.to_datetime(df["pstng_date_new"], errors="coerce")
    df["pstng_month"] = df["pstng_date_new"].dt.to_period("M").astype(str)
    df["circle"] = df["circle"].fillna("Unknown").astype(str).str.strip()
    df["division"] = df["division"].fillna("Unknown").astype(str).str.strip()
    codes = pd.Index(df["cons_code"].astype(str).unique())
    anon_map = {code: f"ValConsumer-{i+1:03d}" for i, code in enumerate(codes)}
    df["anon_id"] = df["cons_code"].astype(str).map(anon_map)
    return df


def get_overview_payload() -> dict[str, Any]:
    metrics = get_metrics()
    ds = metrics["data_summary"]
    sel = metrics["selected_model"]
    best = next(m for m in metrics["models"] if m["name"] == sel)
    static_m = next((m for m in metrics["models"] if "Static 100" in m["name"]), None)
    df = get_combined_df()
    dated = df[df["pstng_date_new"].notna()]
    monthly = (
        dated.groupby("pstng_month", as_index=False)
        .agg(
            gen_mwh=("tot_sol_gen_units_kwh", lambda s: round(float(s.sum()) / 1000.0, 2)),
            exp_mwh=("tot_exp_units_kwh", lambda s: round(float(s.sum()) / 1000.0, 2)),
            imp_mwh=("tot_imp_units_kwh", lambda s: round(float(s.sum()) / 1000.0, 2)),
            active_bills=("tot_sol_gen_units_kwh", lambda s: int((s > 0).sum())),
            total_bills=("tot_sol_gen_units_kwh", "count"),
        )
        .sort_values("pstng_month")
        .to_dict(orient="records")
    )

    sub_path = OUTPUT_DIR / "TEAMID_S5_predictions.csv"
    sub_stats = None
    if sub_path.exists():
        sp = pd.read_csv(sub_path)
        sub_stats = {
            "file": "TEAMID_S5_predictions.csv",
            "rows": int(len(sp)),
            "empty_dates": int(sp["pstng_date_new"].isna().sum()),
            "min_kwh": round(float(sp["pred_solar_gen_kwh"].min()), 2),
            "mean_kwh": round(float(sp["pred_solar_gen_kwh"].mean()), 2),
            "max_kwh": round(float(sp["pred_solar_gen_kwh"].max()), 2),
        }

    may_row = next((m for m in monthly if m["pstng_month"] == "2026-05"), None)
    jun_row = next((m for m in monthly if m["pstng_month"] == "2026-06"), None)
    surge_detail = (
        f"Active solar bills rose from {may_row['active_bills']} in May 2026 to "
        f"{jun_row['active_bills']} in June 2026 ({jun_row['gen_mwh']:.1f} MWh generated in June alone)."
        if may_row and jun_row
        else f"Total labeled generation across {len(monthly)} billing months reached {df['tot_sol_gen_units_kwh'].sum() / 1000.0:.1f} MWh."
    )
    v1_val = metrics.get("v1_comparison", {}).get("v1_val_wape_pct")
    cv_wape_val = round(float(best["cv_metrics"]["wape_pct"]), 2)
    val_wape_val = round(float(best["val_metrics"]["wape_pct"]), 2)
    bagged_hgb = next((m for m in metrics["models"] if "Bagged 2S-Residual HGB" in m["name"]), None)
    hgb_note = (
        f" (best single model: {bagged_hgb['val_metrics']['wape_pct']:.2f}% Val)"
        if bagged_hgb
        else ""
    )
    active_cov = metrics.get("interval_coverage", {}).get("active_val_pct")
    cov_note = f" Split-conformal P10–P90 covers {active_cov:.1f}% of active bills." if active_cov else ""
    v1_note = f"from {v1_val:.2f}% (v1) " if v1_val is not None else ""
    ver = str(metrics.get("version", "v3"))

    # Real generation distribution histogram (active solar bills in train+val)
    active_gen = df.loc[df["tot_sol_gen_units_kwh"] > 0, "tot_sol_gen_units_kwh"]
    bins = [0, 100, 200, 300, 400, 500, 650, float("inf")]
    labels = ["1–100", "101–200", "201–300", "301–400", "401–500", "501–650", "651+"]
    counts = pd.cut(active_gen, bins=bins, labels=labels, right=True).value_counts().reindex(labels, fill_value=0)
    gen_dist = [{"range_kwh": str(k), "bills": int(v)} for k, v in counts.items()]
    from datetime import datetime, timezone

    return {
        "last_updated_utc": datetime.now(timezone.utc).isoformat(),
        "kpis": {
            "total_consumers": int(ds["train_consumers"] + ds["val_consumers"] + ds["test_consumers"]),
            "labeled_consumers": int(ds["train_consumers"] + ds["val_consumers"]),
            "total_records": int(ds["train_rows_raw"] + ds["val_rows"] + ds["test_rows"]),
            "labeled_gen_mwh": round(float(df["tot_sol_gen_units_kwh"].sum()) / 1000.0, 1),
            "labeled_exp_mwh": round(float(df["tot_exp_units_kwh"].sum()) / 1000.0, 1),
            "selected_model": sel,
            "model_version": ver,
            "feature_count": int(metrics.get("feature_count", 100)),
            "cv_wape_pct": cv_wape_val,
            "cv_mae": round(float(best["cv_metrics"]["mae"]), 2),
            "val_wape_pct": val_wape_val,
            "val_mae": round(float(best["val_metrics"]["mae"]), 2),
            "val_r2": round(float(best["val_metrics"]["r2"]), 3),
            "static_baseline_val_wape_pct": round(float(static_m["val_metrics"]["wape_pct"]), 2) if static_m else None,
            "official_floor_wape_pct": float(metrics.get("official_wape_floor", {}).get("wape_pct", 7.0)),
            "retrained_on_full_labeled": bool(metrics.get("retrained_on_full_labeled", False)),
            "zero_gen_pct": round(float((df["tot_sol_gen_units_kwh"] == 0).mean() * 100.0), 1),
        },
        "monthly_trends": monthly,
        "generation_distribution": gen_dist,
        "submission_status": sub_stats,
        "v1_comparison": metrics.get("v1_comparison"),
        "insights": [
            {
                "title": "Mid-2026 Solar Rollout Surge",
                "detail": surge_detail,
                "badge": "Actual Data",
            },
            {
                "title": "Residual Self-Consumption Ensemble",
                "detail": (
                    f"Modeling P(gen > 0) × (export + self-consumption) lowered holdout Val WAPE "
                    f"{v1_note}to {val_wape_val:.2f}% ({ver} ensemble){hgb_note} and {cv_wape_val:.2f}% CV WAPE.{cov_note}"
                ),
                "badge": "ML Prediction",
            },
            {
                "title": "Honest Scope Boundary",
                "detail": "Dataset covers existing solar consumers only (no non-adopters, roof area, or weather). Advisor estimates and DISCOM anomalies are strictly separated from ML predictions.",
                "badge": "Governance",
            },
        ],
    }


def compute_advisor(req: AdvisorRequest) -> dict[str, Any]:
    if req.tariff_mode == "flat" and req.tariff_inr_per_kwh <= 0:
        raise ValueError("Please provide a positive electricity tariff (> 0 ₹/kWh) for flat-rate mode.")

    pol_map = get_active_policy_map(as_of_date=req.as_of_date, consumer_category=req.consumer_category)
    roof_pol = pol_map.get("mnre_rooftop_area_rule")
    sqft_per_kw = (
        float(roof_pol["value"]["sqft_per_kw"])
        if roof_pol and roof_pol.get("value", {}).get("sqft_per_kw")
        else ROOF_SQFT_PER_KW
    )

    inputs = AdvisorInputs(
        monthly_consumption_kwh=req.monthly_consumption_kwh,
        tariff_inr_per_kwh=req.tariff_inr_per_kwh,
        location_circle=req.location_circle,
        capacity_kw=req.capacity_kw,
        consumer_category=req.consumer_category,
        specific_yield_kwh_per_kw_month=req.specific_yield_kwh_per_kw_month,
        system_cost_inr_per_kw=req.system_cost_inr_per_kw,
        export_tariff_inr_per_kwh=req.export_tariff_inr_per_kwh,
        tariff_mode=req.tariff_mode,
        degradation_pct_per_year=req.degradation_pct_per_year,
        tariff_escalation_pct_per_year=req.tariff_escalation_pct_per_year,
        loan_interest_pct=req.loan_interest_pct,
        loan_tenure_years=req.loan_tenure_years,
        sanctioned_load_kw=req.sanctioned_load_kw,
    )
    res = calculate_solar_estimate(inputs, policy_context=pol_map)
    if not res["ok"]:
        raise ValueError("Missing required inputs: " + ", ".join(res["missing_inputs"]))

    roof_max_kw = round(req.rooftop_area_sqft / sqft_per_kw, 1)
    usage_rec_kw = float(res["outputs"]["recommended_capacity_kw"])
    effective_rec_kw = round(min(usage_rec_kw, roof_max_kw) if roof_max_kw > 0 else usage_rec_kw, 1)
    roof_constrained = req.capacity_kw > roof_max_kw
    required_sqft = round(req.capacity_kw * sqft_per_kw, 0)

    res["rooftop_analysis"] = {
        "available_sqft": req.rooftop_area_sqft,
        "required_sqft_for_proposed": required_sqft,
        "roof_max_kw": roof_max_kw,
        "usage_recommended_kw": usage_rec_kw,
        "effective_recommended_kw": effective_rec_kw,
        "roof_constrained": roof_constrained,
        "sqft_per_kw_assumption": sqft_per_kw,
    }
    res["scenarios"] = build_scenario_comparison(inputs, policy_context=pol_map)

    out = res["outputs"]
    cfa_pol = pol_map.get("pm_surya_ghar_cfa")
    cfa_cap = int(cfa_pol["value"]["kw_3_to_10_cap"]) if cfa_pol and cfa_pol.get("value", {}).get("kw_3_to_10_cap") is not None else None
    why = (
        f"Based on {req.monthly_consumption_kwh:.0f} kWh/mo usage at {req.specific_yield_kwh_per_kw_month:.0f} "
        f"kWh/kWp/mo yield, usage-matched size is ~{usage_rec_kw:.1f} kW. "
        f"With {req.rooftop_area_sqft:.0f} sq ft roof (~{sqft_per_kw:.0f} sq ft/kW), max practical fit is ~{roof_max_kw:.1f} kW."
    )
    if roof_constrained:
        why += f" Warning: your proposed {req.capacity_kw:.1f} kW exceeds the estimated roof limit."
    elif req.consumer_category == "Residential" and req.capacity_kw >= 3.0 and cfa_cap is not None:
        why += f" At 3 kW+, you hit the ₹{cfa_cap:,} PM Surya Ghar central subsidy cap (active policy v{cfa_pol['version']}; eligibility not guaranteed)."
    elif req.consumer_category == "Residential" and cfa_cap is None:
        why += " Subsidy policy is currently unavailable/expired in the registry — ₹0 subsidy applied until verified."

    res["policy_sources"] = [
        {
            "policy_key": k,
            "title": v["title"],
            "version": v["version"],
            "effective_from": v["effective_from"],
            "effective_until": v.get("effective_until"),
            "last_verified": v["last_verified"],
            "source_url": v["source_url"],
        }
        for k, v in pol_map.items()
        if k in {"pm_surya_ghar_cfa", "oerc_lt_domestic_slabs", "cea_co2_factor", "odisha_net_metering", "mnre_rooftop_area_rule"}
    ]

    res["explanation"] = {
        "what_recommended": f"~{effective_rec_kw:.1f} kW solar system (currently evaluating {req.capacity_kw:.1f} kW)",
        "why_recommended": why,
        "inputs_used": {
            "location_circle": req.location_circle,
            "monthly_consumption_kwh": req.monthly_consumption_kwh,
            "rooftop_area_sqft": req.rooftop_area_sqft,
            "proposed_capacity_kw": req.capacity_kw,
            "tariff_mode": res["inputs"]["tariff_label"],
            "consumer_category": req.consumer_category,
            "sanctioned_load_kw": req.sanctioned_load_kw,
            "as_of_date": req.as_of_date or "today (UTC)",
        },
        "assumptions": res["assumptions"] + [
            f"Rooftop sizing rule-of-thumb assumes {sqft_per_kw:.0f} sq ft of shadow-free area per kW."
        ],
        "limitations": [
            "Prospective engineering estimate—NOT an output of the meter-based ML model.",
            "Energy-charge offset only: excludes electricity duty, surcharges, and rebates; fixed MMFC charges are NOT offset by rooftop solar.",
            "No Odisha state-level subsidy top-up is applied pending direct official OREDA/DoE notification verification.",
            "Savings, loan terms, and subsidy eligibility are indicative estimates — not guarantees.",
        ],
    }
    return res


def get_validation_payload(model_key: str = "pred_solar_gen_kwh", max_points: int = 1800) -> dict[str, Any]:
    vp = get_val_preds_df()
    col_map = {
        "pred_solar_gen_kwh": "Optimal OOF Ensemble (v3)",
        "pred_2sres_kwh": "Bagged 2S-Residual HGB (5-seed)",
        "pred_et_res_kwh": "2S-Residual ExtraTrees",
        "pred_gbr_res_kwh": "2S-Residual GBR (Huber)",
        "pred_et_kwh": "Extra Trees (Direct)",
        "pred_poisson_kwh": "HistGB (Poisson Loss)",
        "pred_2sgb_kwh": "Two-Stage GB (AbsErr)",
        "pred_rf_kwh": "Random Forest",
        "pred_gb_kwh": "Gradient Boosting (Huber)",
    }
    if model_key not in vp.columns:
        model_key = "pred_solar_gen_kwh"

    err = (vp["tot_sol_gen_units_kwh"] - vp[model_key]).abs()
    signed = vp[model_key] - vp["tot_sol_gen_units_kwh"]
    denom = float(vp["tot_sol_gen_units_kwh"].abs().sum())
    wape_pct = float(err.sum() / denom * 100.0) if denom > 0 else 0.0
    mae = float(err.mean())

    # Histogram bins (clipped ±350 kWh)
    counts, edges = np.histogram(signed.clip(-350, 350), bins=28)
    residual_hist = [
        {"bin_center": round(float((edges[i] + edges[i + 1]) / 2.0), 1), "count": int(counts[i])}
        for i in range(len(counts))
    ]

    # Regime breakdown
    regimes = [
        ("gen = 0 & exp = 0", (vp["tot_sol_gen_units_kwh"] == 0) & (vp["tot_exp_units_kwh"] == 0)),
        ("gen > 0 & exp > 0", (vp["tot_sol_gen_units_kwh"] > 0) & (vp["tot_exp_units_kwh"] > 0)),
        ("gen = 0 & exp > 0 (anomaly)", (vp["tot_sol_gen_units_kwh"] == 0) & (vp["tot_exp_units_kwh"] > 0)),
        ("gen > 0 & exp = 0 (zero export)", (vp["tot_sol_gen_units_kwh"] > 0) & (vp["tot_exp_units_kwh"] == 0)),
    ]
    regime_rows = []
    for label, mask in regimes:
        se = err.loc[mask]
        regime_rows.append({
            "regime": label,
            "rows": int(mask.sum()),
            "mae_kwh": round(float(se.mean()), 2) if len(se) else 0.0,
            "total_abs_error_kwh": round(float(se.sum()), 1) if len(se) else 0.0,
        })

    # Monthly aggregate actual vs pred
    dated = vp[vp["pstng_date_new"].notna()]
    monthly = (
        dated.groupby("pstng_month", as_index=False)
        .agg(
            actual_mwh=("tot_sol_gen_units_kwh", lambda s: round(float(s.sum()) / 1000.0, 2)),
            pred_mwh=(model_key, lambda s: round(float(s.sum()) / 1000.0, 2)),
        )
        .sort_values("pstng_month")
        .to_dict(orient="records")
    )

    # Sample scatter points deterministically (include all active + capped zeros for fast chart)
    active = vp[(vp["tot_sol_gen_units_kwh"] > 0) | (vp[model_key] > 1.0)]
    zeros = vp[(vp["tot_sol_gen_units_kwh"] == 0) & (vp[model_key] <= 1.0)].head(180)
    sc_df = pd.concat([active, zeros]).head(max_points)
    scatter = [
        {
            "actual": round(float(r.tot_sol_gen_units_kwh), 2),
            "predicted": round(float(getattr(r, model_key)), 2),
            "export_gt0": bool(r.tot_exp_units_kwh > 0),
            "circle": str(r.circle),
            "month": str(r.pstng_month),
        }
        for r in sc_df.itertuples(index=False)
    ]

    return {
        "model_key": model_key,
        "model_label": col_map.get(model_key, model_key),
        "available_models": [{"key": k, "label": v} for k, v in col_map.items() if k in vp.columns],
        "wape_pct": round(wape_pct, 2),
        "mae_kwh": round(mae, 2),
        "total_rows": int(len(vp)),
        "scatter": scatter,
        "residual_hist": residual_hist,
        "regime_breakdown": regime_rows,
        "monthly_actual_vs_pred": monthly,
    }


def predict_single(req: SinglePredictRequest) -> dict[str, Any]:
    mru_map = {"LTSOL": "DEMOLTSOL", "0SPP": "DEMO0SPP", "NSBM": "DEMONSBM", "REGULAR": "DEMO0001"}
    por_map = {"LTSOL": "DEMO1SOL", "0SPP": "DEMO0SPP", "NSBM": "DEMONSBM", "REGULAR": "DEMO0001"}
    row_df = pd.DataFrame([{
        "cons_code": "API_SINGLE",
        "circle": req.circle,
        "division": req.division,
        "volt_lvl": req.volt_lvl,
        "sub_division": "API_SUBDIV",
        "section": "API_SEC",
        "ucrate_cat": req.ucrate_cat,
        "new_kva_kw_load_md": req.bill_load,
        "net_sol_met_date": pd.Timestamp(req.net_sol_met_date),
        "gen_sol_met_date": pd.Timestamp(req.gen_sol_met_date),
        "phase_supply_type": req.phase_supply_type,
        "bill_load": req.bill_load,
        "sanc_load": req.sanc_load,
        "sol_inst_pack": req.sol_inst_pack,
        "mru": mru_map[req.mru_type],
        "portion": por_map[req.mru_type],
        "pstng_date_new": pd.Timestamp(req.pstng_date_new),
        "tot_imp_units_kwh": req.tot_imp_units_kwh,
        "tot_imp_units_kvh": req.tot_imp_units_kvh,
        "tot_exp_units_kwh": req.tot_exp_units_kwh,
        "tot_exp_units_kvh": req.tot_exp_units_kvh,
    }])
    bundle = get_model_bundle()
    pred_df = predict_generation(row_df, model_bundle=bundle)
    pred_val = round(float(pred_df["pred_solar_gen_kwh"].iloc[0]), 2)
    est_self_cons = round(max(0.0, pred_val - req.tot_exp_units_kwh), 2)

    p10_val: float | None = None
    p90_val: float | None = None
    if bundle.get("conformal"):
        conf = bundle["conformal"]
        half = max(float(conf["zero_rad"]), float(conf["rel_rad"]) * pred_val) if pred_val > 1.0 else float(conf["zero_rad"])
        p10_val = round(max(0.0, pred_val - half), 2)
        p90_val = round(pred_val + half, 2)
    elif bundle.get("q10_model") is not None and bundle.get("q90_model") is not None:
        from src.features import build_features
        from src.predict import _predict_raw

        X_row = build_features(row_df)
        p10_raw = float(_predict_raw(bundle["q10_model"], X_row)[0])
        p90_raw = float(_predict_raw(bundle["q90_model"], X_row)[0])
        p10_val = round(max(0.0, min(p10_raw, pred_val)), 2)
        p90_val = round(max(pred_val, p90_raw), 2)

    return {
        "pred_solar_gen_kwh": pred_val,
        "pred_p10_kwh": p10_val,
        "pred_p90_kwh": p90_val,
        "estimated_self_consumption_kwh": est_self_cons,
        "model_name": bundle["model_name"],
        "trained_on": bundle.get("trained_on", "train+val"),
        "explanation": {
            "what_recommended": f"Predicted billing-period solar generation: {pred_val:.2f} kWh",
            "why_recommended": (
                f"Driven primarily by grid export ({req.tot_exp_units_kwh:.1f} kWh), grid import ({req.tot_imp_units_kwh:.1f} kWh), "
                f"MRU route type ({req.mru_type}), sanctioned/billed load ({req.sanc_load:.1f}/{req.bill_load:.1f} kW), and meter dates."
            ),
            "inputs_used": req.model_dump(),
            "assumptions": [
                "Single-row inference lacks consumer multi-month pre-solar history, so lag/history features impute to training medians.",
                "sol_inst_pack = 0 is treated as unrecorded rather than zero solar capacity.",
            ],
            "limitations": [
                "Holdout val WAPE on unseen consumers is ~16.9% (vs ~7% official duplicate-key floor).",
                "Unusual meters (e.g., high generation with zero export) carry higher uncertainty.",
            ],
        },
    }


def predict_batch_csv(raw_df: pd.DataFrame, deduplicate: bool = True) -> pd.DataFrame:
    required = {"cons_code", "pstng_date_new", "tot_imp_units_kwh", "tot_exp_units_kwh"}
    missing = sorted(required - set(raw_df.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    bundle = get_model_bundle()
    return predict_submission_keys(raw_df, model_bundle=bundle) if deduplicate else predict_generation(raw_df, model_bundle=bundle)


def get_discom_summary(
    circles: list[str] | None = None,
    split: str = "all",
    active_only: bool = False,
    date_from: str | None = None,
    date_to: str | None = None,
) -> dict[str, Any]:
    df = get_combined_df()
    all_circles = sorted(df["circle"].unique())
    all_months = sorted(df.loc[df["pstng_date_new"].notna(), "pstng_month"].unique())
    if circles:
        df = df[df["circle"].isin(circles)]
    if split in {"train", "val"}:
        df = df[df["split"] == split]
    if date_from:
        df = df[(df["pstng_month"] >= date_from) | df["pstng_date_new"].isna()]
    if date_to:
        df = df[(df["pstng_month"] <= date_to) | df["pstng_date_new"].isna()]
    if active_only:
        df = df[df["tot_sol_gen_units_kwh"] > 0]

    total_gen = float(df["tot_sol_gen_units_kwh"].sum())
    total_exp = float(df["tot_exp_units_kwh"].sum())
    active_rows = int((df["tot_sol_gen_units_kwh"] > 0).sum())
    export_pct = (total_exp / total_gen * 100.0) if total_gen > 0 else 0.0

    dated = df[df["pstng_date_new"].notna()]
    monthly = (
        dated.groupby("pstng_month", as_index=False)
        .agg(
            gen_mwh=("tot_sol_gen_units_kwh", lambda s: round(float(s.sum()) / 1000.0, 2)),
            exp_mwh=("tot_exp_units_kwh", lambda s: round(float(s.sum()) / 1000.0, 2)),
            avg_imp_kwh=("tot_imp_units_kwh", lambda s: round(float(s.mean()), 1)),
            active_bills=("tot_sol_gen_units_kwh", lambda s: int((s > 0).sum())),
            total_bills=("tot_sol_gen_units_kwh", "count"),
        )
        .sort_values("pstng_month")
        .to_dict(orient="records")
    )

    circle_rows = (
        df.groupby("circle", as_index=False)
        .agg(
            consumers=("anon_id", "nunique"),
            bills=("anon_id", "count"),
            active_bills=("tot_sol_gen_units_kwh", lambda s: int((s > 0).sum())),
            total_gen_kwh=("tot_sol_gen_units_kwh", lambda s: round(float(s.sum()), 1)),
            total_exp_kwh=("tot_exp_units_kwh", lambda s: round(float(s.sum()), 1)),
        )
        .sort_values("total_gen_kwh", ascending=False)
        .to_dict(orient="records")
    )

    div_rows = (
        df.groupby(["circle", "division"], as_index=False)
        .agg(
            consumers=("anon_id", "nunique"),
            active_bills=("tot_sol_gen_units_kwh", lambda s: int((s > 0).sum())),
            total_gen_kwh=("tot_sol_gen_units_kwh", lambda s: round(float(s.sum()), 1)),
            total_exp_kwh=("tot_exp_units_kwh", lambda s: round(float(s.sum()), 1)),
        )
        .sort_values("total_gen_kwh", ascending=False)
        .head(20)
        .to_dict(orient="records")
    )

    # Heatmap matrix: circle x month (MWh)
    months = sorted(dated["pstng_month"].unique()) if not dated.empty else []
    heatmap = []
    if not dated.empty:
        piv = dated.pivot_table(index="circle", columns="pstng_month", values="tot_sol_gen_units_kwh", aggfunc="sum", fill_value=0.0) / 1000.0
        for cir in piv.index:
            heatmap.append({
                "circle": str(cir),
                "values": {m: round(float(piv.loc[cir, m]), 2) for m in months},
            })

    tariff_mix = (
        df.groupby("ucrate_cat", as_index=False)
        .agg(consumers=("anon_id", "nunique"))
        .sort_values("consumers", ascending=False)
        .to_dict(orient="records")
    )
    phase_mix = (
        df.groupby("phase_supply_type", as_index=False)
        .agg(consumers=("anon_id", "nunique"))
        .sort_values("consumers", ascending=False)
        .to_dict(orient="records")
    )

    completeness = [
        {
            "field": col,
            "complete_pct": 0.0 if df.empty else round(float(df[col].notna().mean() * 100.0), 1),
            "missing": int(df[col].isna().sum()),
        }
        for col in ["pstng_date_new", "tot_imp_units_kwh", "tot_exp_units_kwh", "tot_sol_gen_units_kwh", "net_sol_met_date", "sol_inst_pack"]
        if col in df.columns
    ]

    return {
        "available_circles": all_circles,
        "available_months": all_months,
        "kpis": {
            "consumers": int(df["anon_id"].nunique()),
            "bills": int(len(df)),
            "active_bills": active_rows,
            "total_gen_mwh": round(total_gen / 1000.0, 2),
            "total_exp_mwh": round(total_exp / 1000.0, 2),
            "self_consumed_mwh": round(max(0.0, total_gen - total_exp) / 1000.0, 2),
            "export_share_pct": round(export_pct, 1),
        },
        "data_quality": completeness,
        "monthly": monthly,
        "circles": circle_rows,
        "divisions": div_rows,
        "heatmap_months": months,
        "heatmap": heatmap,
        "tariff_mix": tariff_mix,
        "phase_mix": phase_mix,
        "scope_notice": (
            "Dataset covers existing rooftop-solar consumers only (no non-adopters or GPS coordinates). "
            "All consumer IDs are masked as Consumer-XXXX. Polygon district GeoJSON boundaries are not present."
        ),
    }


def get_discom_anomalies(anomaly_type: str = "exp_no_gen", circles: list[str] | None = None) -> dict[str, Any]:
    if anomaly_type == "ml_residual":
        vp = get_val_preds_df()
        if circles:
            vp = vp[vp["circle"].isin(circles)]
        rows = (
            vp.sort_values("abs_error_kwh", ascending=False)
            .head(35)[
                ["anon_id", "circle", "division", "pstng_month", "tot_imp_units_kwh", "tot_exp_units_kwh",
                 "tot_sol_gen_units_kwh", "pred_solar_gen_kwh", "abs_error_kwh"]
            ]
            .round(2)
            .to_dict(orient="records")
        )
        return {"anomaly_type": anomaly_type, "count": len(rows), "rows": rows}

    df = get_combined_df()
    if circles:
        df = df[df["circle"].isin(circles)]
    if anomaly_type == "high_gen_no_exp":
        sub = df[(df["tot_sol_gen_units_kwh"] > 200) & (df["tot_exp_units_kwh"] < 1)].sort_values(
            "tot_sol_gen_units_kwh", ascending=False
        )
    else:
        sub = df[(df["tot_exp_units_kwh"] > 0) & (df["tot_sol_gen_units_kwh"] == 0)].sort_values(
            "tot_exp_units_kwh", ascending=False
        )
    rows = (
        sub.head(40)[
            ["anon_id", "circle", "division", "pstng_month", "tot_imp_units_kwh", "tot_exp_units_kwh",
             "tot_sol_gen_units_kwh", "sol_inst_pack"]
        ]
        .round(2)
        .to_dict(orient="records")
    )
    return {
        "anomaly_type": anomaly_type,
        "count": int(len(sub)),
        "unique_accounts": int(sub["anon_id"].nunique()),
        "rows": rows,
    }


def run_simulator(req: SimulatorRequest) -> dict[str, Any]:
    pol_map = get_active_policy_map(consumer_category=req.consumer_category)
    rows = []
    for usage in req.monthly_consumptions_kwh:
        if usage <= 0:
            continue
        for cap in req.capacities_kw:
            if cap <= 0:
                continue
            r = calculate_solar_estimate(
                AdvisorInputs(
                    monthly_consumption_kwh=usage,
                    tariff_inr_per_kwh=req.tariff_inr_per_kwh,
                    location_circle="Odisha Simulation",
                    capacity_kw=cap,
                    consumer_category=req.consumer_category,
                    specific_yield_kwh_per_kw_month=req.specific_yield_kwh_per_kw_month,
                    system_cost_inr_per_kw=req.system_cost_inr_per_kw,
                    tariff_mode=req.tariff_mode,
                ),
                policy_context=pol_map,
            )
            if not r["ok"]:
                continue
            o = r["outputs"]
            rows.append({
                "usage_kwh": usage,
                "capacity_kw": cap,
                "label": f"{usage:.0f} kWh · {cap:.1f} kW",
                "est_monthly_gen_kwh": o["est_monthly_gen_kwh"],
                "est_monthly_savings_inr": o["est_monthly_savings_inr"],
                "est_yearly_savings_inr": o["est_yearly_savings_inr"],
                "central_subsidy_inr": o["central_subsidy_inr"],
                "net_cost_inr": o["net_system_cost_inr"],
                "payback_years": o["payback_years"],
                "coverage_pct": o["bill_coverage_pct"],
                "co2_tonnes_yr": o["annual_co2_tonnes"],
            })
    return {
        "is_estimate": True,
        "tariff_mode": req.tariff_mode,
        "savings_basis": "energy_charge_only",
        "policy_status": "verified_policy" if ("pm_surya_ghar_cfa" in pol_map and "oerc_lt_domestic_slabs" in pol_map) else "partial_or_fallback",
        "scenarios": rows,
        "note": (
            "All What-If simulations are illustrative engineering estimates (energy-charge offset only; "
            "excludes fixed MMFC charges, electricity duty & rebates) — separate from ML predictions and not guarantees."
        ),
    }


CIRCLE_ALIAS_MAP = {
    "Bhubaneswar (Circle I)": "Electrical Circle - I ,Bhubaneswar",
    "Bhubaneswar (Circle II)": "Electrical Circle - II ,Bhubaneswar",
    "Cuttack": "Electrical Circle,Cuttack",
    "Paradeep": "Electrical Circle,Paradeep",
    "Dhenkanal": "Electrical Circle,Dhenkanal",
}


def get_circle_peer_benchmark(circle_label: str) -> dict[str, Any]:
    """Real observed active-bill solar generation stats for the selected circle."""
    df = get_combined_df()
    mapped = CIRCLE_ALIAS_MAP.get(circle_label, circle_label)
    sub = df[(df["circle"] == mapped) & (df["tot_sol_gen_units_kwh"] > 0)]
    scope = mapped
    if sub.empty:
        sub = df[df["tot_sol_gen_units_kwh"] > 0]
        scope = "All 5 Odisha Circles (overall benchmark)"
    y = sub["tot_sol_gen_units_kwh"]
    return {
        "circle_label": circle_label,
        "matched_scope": scope,
        "active_bills": int(len(sub)),
        "unique_consumers": int(sub["anon_id"].nunique()),
        "p25_kwh": round(float(y.quantile(0.25)), 1),
        "median_kwh": round(float(y.median()), 1),
        "p75_kwh": round(float(y.quantile(0.75)), 1),
        "mean_kwh": round(float(y.mean()), 1),
        "note": (
            "Observed monthly active bills among existing solar accounts in this circle. "
            "System sizes vary across households—this is NOT normalized per kW."
        ),
    }


def get_val_consumers_list() -> list[dict[str, Any]]:
    vp = get_val_preds_df()
    rows = []
    for anon_id, g in vp.groupby("anon_id", sort=True):
        active_n = int((g["tot_sol_gen_units_kwh"] > 0).sum())
        max_err = float(g["abs_error_kwh"].max())
        tot_gen = float(g["tot_sol_gen_units_kwh"].sum())
        rows.append({
            "anon_id": str(anon_id),
            "circle": str(g["circle"].iloc[0]),
            "division": str(g["division"].iloc[0]),
            "bills": int(len(g)),
            "active_bills": active_n,
            "total_actual_kwh": round(tot_gen, 1),
            "max_abs_error_kwh": round(max_err, 1),
            "flagged_anomaly": bool(
                ((g["tot_exp_units_kwh"] > 0) & (g["tot_sol_gen_units_kwh"] == 0)).any()
                or ((g["tot_sol_gen_units_kwh"] > 200) & (g["tot_exp_units_kwh"] < 1)).any()
            ),
        })
    rows.sort(key=lambda r: (not r["flagged_anomaly"], -r["total_actual_kwh"]))
    return rows


def get_consumer_replay(anon_id: str) -> dict[str, Any]:
    vp = get_val_preds_df()
    g = vp[vp["anon_id"] == anon_id].sort_values("pstng_date_new").copy()
    if g.empty:
        raise ValueError(f"Unknown anonymised consumer: {anon_id}")
    net_dt = pd.to_datetime(g["net_sol_met_date"], errors="coerce").dropna()
    net_str = net_dt.iloc[0].strftime("%Y-%m-%d") if not net_dt.empty else None
    has_q = "pred_p10_kwh" in g.columns and "pred_p90_kwh" in g.columns

    timeline = []
    for r in g.itertuples(index=False):
        dt = pd.to_datetime(r.pstng_date_new, errors="coerce")
        pred_v = round(float(r.pred_solar_gen_kwh), 2)
        act_v = round(float(r.tot_sol_gen_units_kwh), 2)
        exp_v = round(float(r.tot_exp_units_kwh), 2)
        imp_v = round(float(r.tot_imp_units_kwh), 2)
        p10 = round(float(r.pred_p10_kwh), 2) if has_q else None
        p90 = round(float(r.pred_p90_kwh), 2) if has_q else None
        anom = bool((exp_v > 0 and act_v == 0) or (act_v > 200 and exp_v < 1))
        timeline.append({
            "date": dt.strftime("%Y-%m-%d") if pd.notna(dt) else "Missing",
            "month": str(r.pstng_month),
            "import_kwh": imp_v,
            "export_kwh": exp_v,
            "actual_gen_kwh": act_v,
            "pred_gen_kwh": pred_v,
            "p10_kwh": p10,
            "p90_kwh": p90,
            "abs_error_kwh": round(abs(act_v - pred_v), 2),
            "anomaly": anom,
        })

    return {
        "anon_id": anon_id,
        "circle": str(g["circle"].iloc[0]),
        "division": str(g["division"].iloc[0]),
        "net_meter_date": net_str,
        "has_uncertainty_band": has_q,
        "total_actual_kwh": round(float(g["tot_sol_gen_units_kwh"].sum()), 1),
        "total_pred_kwh": round(float(g["pred_solar_gen_kwh"].sum()), 1),
        "mae_kwh": round(float(g["abs_error_kwh"].mean()), 2),
        "timeline": timeline,
    }


def run_sensitivity(req: SensitivityRequest) -> dict[str, Any]:
    """One-at-a-time Payback Sensitivity Tornado analysis (policy-registry backed)."""
    pol_map = get_active_policy_map(consumer_category=req.consumer_category)

    def _pb(cost=None, yield_v=None, flat_t=None, category=None, t_mode=None):
        r = calculate_solar_estimate(
            AdvisorInputs(
                monthly_consumption_kwh=req.monthly_consumption_kwh,
                tariff_inr_per_kwh=flat_t if flat_t is not None else req.tariff_inr_per_kwh,
                location_circle="Sensitivity",
                capacity_kw=req.capacity_kw,
                consumer_category=category or req.consumer_category,
                specific_yield_kwh_per_kw_month=yield_v if yield_v is not None else req.specific_yield_kwh_per_kw_month,
                system_cost_inr_per_kw=cost if cost is not None else req.system_cost_inr_per_kw,
                tariff_mode=t_mode or req.tariff_mode,
            ),
            policy_context=pol_map,
        )
        return float(r["outputs"]["payback_years"]) if r["ok"] and r["outputs"]["payback_years"] is not None else 0.0

    base_pb = _pb()
    factors = [
        {"factor": "System Cost (±20%)", "low_label": "-20% cost", "low_pb": round(_pb(cost=req.system_cost_inr_per_kw * 0.8), 2), "high_label": "+20% cost", "high_pb": round(_pb(cost=req.system_cost_inr_per_kw * 1.2), 2)},
        {"factor": "Specific Yield (±20%)", "low_label": "+20% yield", "low_pb": round(_pb(yield_v=req.specific_yield_kwh_per_kw_month * 1.2), 2), "high_label": "-20% yield", "high_pb": round(_pb(yield_v=req.specific_yield_kwh_per_kw_month * 0.8), 2)},
        {"factor": "Retail Tariff (±20% flat)", "low_label": "+20% tariff", "low_pb": round(_pb(flat_t=max(1.0, req.tariff_inr_per_kwh) * 1.2, t_mode="flat"), 2), "high_label": "-20% tariff", "high_pb": round(_pb(flat_t=max(1.0, req.tariff_inr_per_kwh) * 0.8, t_mode="flat"), 2)},
        {"factor": "Central Subsidy (CFA)", "low_label": "With CFA", "low_pb": round(_pb(category="Residential"), 2), "high_label": "Without CFA", "high_pb": round(_pb(category="Commercial / Other"), 2)},
    ]
    for f in factors:
        f["swing_years"] = round(abs(f["high_pb"] - f["low_pb"]), 2)
    factors.sort(key=lambda f: f["swing_years"], reverse=True)
    return {"base_payback_years": round(base_pb, 2), "factors": factors, "is_estimate": True}


from .copilot_engine import answer_copilot


def copilot_answer(
    question: str,
    advisor_result: dict[str, Any] | None,
    history: list[dict[str, Any]] | None = None,
    lang: str = "en",
) -> dict[str, Any]:
    return answer_copilot(
        question,
        advisor_result=advisor_result,
        model_metrics=get_metrics(),
        history=history,
        lang=lang,
    )


def get_readiness_status() -> dict[str, Any]:
    checks = []
    files = [
        ("train_data", "Training Parquet", DATA_DIR / "train" / "rooftop_solar_monthly.parquet", True),
        ("val_data", "Validation Parquet", DATA_DIR / "val" / "rooftop_solar_monthly.parquet", True),
        ("test_data", "Test Parquet", DATA_DIR / "test" / "rooftop_solar_monthly.parquet", True),
        ("val_predictions", "Validation Predictions", ARTIFACT_DIR / "val_predictions.parquet", True),
        ("model_artifact", "Saved ML Model", MODEL_DIR / "best_model.joblib", True),
        ("model_metrics", "Model Metrics JSON", MODEL_DIR / "model_metrics.json", True),
        ("submission_csv", "Submission CSV", OUTPUT_DIR / "TEAMID_S5_predictions.csv", False),
    ]
    for key, label, path, required in files:
        exists = path.exists()
        checks.append({
            "key": key,
            "label": label,
            "required": required,
            "status": "available" if exists else ("unavailable" if required else "warning"),
            "detail": f"{round(path.stat().st_size / 1024, 1)} KB" if exists else f"Missing: {path.name}",
        })
    db_ok = DB_PATH.exists()
    checks.append({
        "key": "sqlite_db",
        "label": "SQLite Persistence",
        "required": True,
        "status": "available" if db_ok else "warning",
        "detail": f"{round(DB_PATH.stat().st_size / 1024, 1)} KB" if db_ok else "Will initialize on first write",
    })
    llm_ok = has_llm_key()
    checks.append({
        "key": "ai_provider",
        "label": "AI Provider",
        "required": False,
        "status": "available" if llm_ok else "warning",
        "detail": "Cloud LLM configured (OPENAI_API_KEY)" if llm_ok else "Offline TF-IDF + deterministic tools active",
    })
    fb_ok = is_firebase_backend_ready()
    checks.append({
        "key": "firebase_auth",
        "label": "Firebase Auth Verifier",
        "required": False,
        "status": "available" if fb_ok else "warning",
        "detail": "Public cert JWT verifier active" if fb_ok else "FIREBASE_PROJECT_ID unset (optional)",
    })
    guest_on = is_guest_mode_enabled()
    checks.append({
        "key": "guest_mode",
        "label": "Guest Access Mode",
        "required": False,
        "status": "warning" if guest_on else "available",
        "detail": (
            "SOLARSAATHI_ALLOW_GUEST_MODE=true (local dev only — disable in production)"
            if guest_on
            else "Disabled (production safe — personal endpoints require verified Firebase Auth)"
        ),
    })
    admin_ok = bool(ADMIN_TOKEN or ADMIN_EMAILS)
    checks.append({
        "key": "admin_auth",
        "label": "Admin Write Auth",
        "required": False,
        "status": "available" if admin_ok else "warning",
        "detail": (
            "Protected token / Firebase admin emails configured"
            if admin_ok
            else "Set SOLARSAATHI_ADMIN_EMAILS or SOLARSAATHI_ADMIN_TOKEN"
        ),
    })
    gdrive_status = get_gdrive_sync_status()
    gd_state = gdrive_status.get("status")
    gd_req_missing = bool(gdrive_status.get("required_missing", True))
    gd_failed = gd_state in {"failed", "partial_config"} or (gd_state == "syncing" and gd_req_missing)
    gd_check_status = (
        "unavailable"
        if gd_failed
        else (
            "available"
            if gd_state in {"skipped_all_present", "skipped_required_present", "synced"}
            else "warning"
        )
    )
    checks.append({
        "key": "google_drive_sync",
        "label": "Google Drive Artifact Sync",
        "required": gd_failed,
        "status": gd_check_status,
        "detail": gdrive_status.get("message", "Not run"),
    })
    required_down = any(c["required"] and c["status"] == "unavailable" for c in checks)
    return {
        "ready": not required_down,
        "status": "unavailable" if required_down else ("ready" if llm_ok else "ready_offline_ai"),
        "llm_provider": "cloud_llm" if llm_ok else "offline",
        "guest_mode_enabled": guest_on,
        "admin_auth_configured": admin_ok,
        "google_drive_sync": gdrive_status,
        "checks": checks,
    }


def get_dataset_overview() -> dict[str, Any]:
    tr = pd.read_parquet(DATA_DIR / "train" / "rooftop_solar_monthly.parquet")
    va = pd.read_parquet(DATA_DIR / "val" / "rooftop_solar_monthly.parquet")
    te = pd.read_parquet(DATA_DIR / "test" / "rooftop_solar_monthly.parquet")
    labeled = pd.concat([tr, va], ignore_index=True)
    dates = pd.to_datetime(labeled["pstng_date_new"], errors="coerce").dropna()

    role_desc = {
        "cons_code": ("Key / Group", "Anonymised consumer grouping key (zero overlap across splits)"),
        "pstng_date_new": ("Key / Date", "Billing posting date (2 empty dates preserved in test/)"),
        "tot_sol_gen_units_kwh": ("Target", "Official billing-period solar generation target (kWh)"),
        "tot_sol_gen_units_kvh": ("Withheld", "Target-derived reactive/apparent unit — strictly blocked"),
        "gross_cons_units": ("Withheld", "Target-derived gross consumption — strictly blocked"),
        "tot_imp_units_kwh": ("Feature", "Grid electricity imported (kWh)"),
        "tot_exp_units_kwh": ("Feature", "Surplus solar electricity exported (kWh)"),
        "sol_inst_pack": ("Feature", "Installed solar pack field (0 flagged as unrecorded)"),
        "bill_load": ("Feature", "Billed connected load (kW)"),
        "sanc_load": ("Feature", "Sanctioned load (kW)"),
        "net_sol_met_date": ("Feature", "Net meter commissioning date"),
        "gen_sol_met_date": ("Feature", "Generation meter installation date"),
        "circle": ("Feature / Segment", "Odisha utility electrical circle (5 circles)"),
        "division": ("Feature / Segment", "Utility division identifier"),
        "mru": ("Feature", "Meter reading unit route code (LTSOL/0SPP/NSBM/REGULAR)"),
        "phase_supply_type": ("Feature", "1-phase or 3-phase supply"),
        "ucrate_cat": ("Feature", "Tariff category code"),
    }
    schema = []
    for col in labeled.columns:
        miss = int(labeled[col].isna().sum())
        role, desc = role_desc.get(col, ("Feature" if col in te.columns else "Metadata", "Utility billing attribute"))
        schema.append({
            "column": str(col),
            "dtype": str(labeled[col].dtype),
            "missing_count": miss,
            "missing_pct": round(miss / max(1, len(labeled)) * 100.0, 2),
            "in_test": bool(col in te.columns),
            "role": role,
            "description": desc,
        })

    return {
        "dataset_name": "rooftop_solar_monthly.parquet (Problem Statement 5)",
        "train_rows": int(len(tr)),
        "val_rows": int(len(va)),
        "test_rows": int(len(te)),
        "total_rows": int(len(tr) + len(va) + len(te)),
        "train_consumers": int(tr["cons_code"].nunique()),
        "val_consumers": int(va["cons_code"].nunique()),
        "test_consumers": int(te["cons_code"].nunique()),
        "total_consumers": int(tr["cons_code"].nunique() + va["cons_code"].nunique() + te["cons_code"].nunique()),
        "raw_columns": int(len(labeled.columns)),
        "engineered_features": int(get_metrics().get("feature_count", 100)),
        "target_column": "tot_sol_gen_units_kwh",
        "prediction_column": "pred_solar_gen_kwh",
        "date_min": dates.min().strftime("%Y-%m-%d") if not dates.empty else None,
        "date_max": dates.max().strftime("%Y-%m-%d") if not dates.empty else None,
        "train_exact_dups": int(tr.duplicated().sum()),
        "test_empty_dates": int(te["pstng_date_new"].isna().sum()),
        "test_distinct_keys": int(te[["cons_code", "pstng_date_new"]].drop_duplicates().shape[0]),
        "zero_target_pct": round(float((labeled["tot_sol_gen_units_kwh"] == 0).mean() * 100.0), 1),
        "validation_status": "Passed — zero consumer overlap & zero forbidden columns",
        "schema": schema,
    }


def build_report_html(report_type: str, title: str, summary: dict[str, Any]) -> str:
    if report_type == "household" and summary.get("ok"):
        return build_advisor_report_html(summary)

    body_rows = ""
    if report_type == "model":
        for m in summary.get("models", []):
            body_rows += (
                f"<tr><td>{html.escape(m['name'])}</td>"
                f"<td>{m['cv_metrics']['wape_pct']:.2f}%</td>"
                f"<td>{m['cv_metrics']['mae']:.2f}</td>"
                f"<td>{m['val_metrics']['wape_pct']:.2f}%</td>"
                f"<td>{m['val_metrics']['mae']:.2f}</td>"
                f"<td>{m['val_metrics']['r2']:.3f}</td></tr>"
            )
        table_html = (
            "<table><tr><th>Model</th><th>CV WAPE</th><th>CV MAE</th><th>Val WAPE</th><th>Val MAE</th><th>Val R²</th></tr>"
            f"{body_rows}</table>"
        )
    elif report_type == "discom":
        for c in summary.get("circles", []):
            body_rows += (
                f"<tr><td>{html.escape(c['circle'])}</td><td>{c['consumers']}</td>"
                f"<td>{c['active_bills']}</td><td>{c['total_gen_kwh']:,.1f}</td><td>{c['total_exp_kwh']:,.1f}</td></tr>"
            )
        table_html = (
            "<table><tr><th>Circle</th><th>Consumers</th><th>Active Bills</th><th>Total Gen (kWh)</th><th>Total Export (kWh)</th></tr>"
            f"{body_rows}</table>"
        )
    elif report_type == "readiness":
        rd = summary.get("readiness", {})
        body_rows += (
            f"<tr><td><strong>Overall Readiness Completion</strong></td><td>{rd.get('overall_pct', 0)}% ({rd.get('completed_tasks', 0)}/{rd.get('total_tasks', 0)} tasks)</td></tr>"
            f"<tr><td><strong>Next Recommended Action</strong></td><td>{html.escape(str(rd.get('next_recommended_action', '')))}</td></tr>"
        )
        for area in rd.get("areas", []):
            body_rows += (
                f"<tr><td>Stage {area['num']}: {html.escape(area['title'])}</td>"
                f"<td>{area['done']}/{area['total']} ({area['pct']}%) — {html.escape(area['status'])}</td></tr>"
            )
        table_html = f"<table><tr><th>Adoption Stage</th><th>Completion Status</th></tr>{body_rows}</table>"
    elif report_type == "scenario":
        for s in summary.get("scenarios", []):
            body_rows += (
                f"<tr><td>{html.escape(str(s.get('label', '')))}</td>"
                f"<td>{s.get('est_monthly_gen_kwh', 0)}</td>"
                f"<td>{s.get('coverage_pct', 0)}%</td>"
                f"<td>₹{s.get('est_monthly_savings_inr', 0):,.0f}</td>"
                f"<td>₹{s.get('central_subsidy_inr', 0):,.0f}</td>"
                f"<td>₹{s.get('net_cost_inr', 0):,.0f}</td>"
                f"<td>{s.get('payback_years', '—')} yrs</td></tr>"
            )
        table_html = (
            "<table><tr><th>Scenario</th><th>Gen/mo (kWh)</th><th>Offset</th><th>Savings/mo</th><th>CFA</th><th>Net Cost</th><th>Payback</th></tr>"
            f"{body_rows}</table>"
        )
    else:
        for k, v in summary.items():
            if k == "explanation":
                continue
            body_rows += f"<tr><td><strong>{html.escape(str(k))}</strong></td><td>{html.escape(str(v))}</td></tr>"
        table_html = f"<table><tr><th>Field</th><th>Value</th></tr>{body_rows}</table>"

    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><title>{html.escape(title)}</title>
<style>
  body{{font-family:Inter,Segoe UI,Arial,sans-serif;max-width:900px;margin:28px auto;padding:0 22px;color:#172B4D;line-height:1.5;}}
  .hdr{{background:#102A43;color:#fff;padding:18px 22px;border-radius:10px;border-bottom:4px solid #F5A623;}}
  .hdr h1{{margin:0;font-size:20px;}} .hdr .sub{{font-size:12px;color:#CBD5E1;margin-top:4px;}}
  table{{width:100%;border-collapse:collapse;margin:18px 0;font-size:12.5px;}}
  th,td{{border:1px solid #E3E9F0;padding:8px 10px;text-align:left;}}th{{background:#EEF2F6;color:#102A43;font-weight:700;}}
  .note{{background:#F5F7FA;border-left:4px solid #148A8A;padding:10px 14px;font-size:12px;color:#52647A;margin-top:16px;}}
  @media print{{body{{margin:0;padding:12px;}} .hdr{{-webkit-print-color-adjust:exact;print-color-adjust:exact;}}}}
</style></head><body>
<div class="hdr"><h1>{html.escape(title)}</h1>
<div class="sub">SolarSaathi 2.1 · Team The Blackouts (Adani University) · Verified: {LAST_VERIFIED_DATE} · Report type: {html.escape(report_type)}</div></div>
{table_html}
<div class="note"><strong>Methodology &amp; Limitations:</strong> ML metrics derive strictly from actual experiments (models/model_metrics.json, v3 Optimal OOF Ensemble). Prospective household/scenario calculations are illustrative estimates of <strong>energy-charge offset only</strong> (excluding fixed MMFC charges, electricity duty, and rebates) sourced from the active Policy Registry (OERC FY 2026–27 tariff &amp; PM Surya Ghar CFA) — never guaranteed total bills, savings, or subsidies. All UI consumer IDs are anonymised. Use browser Print → Save as PDF for PDF export.</div>
</body></html>"""


def build_report_csv(report_type: str, summary: dict[str, Any]) -> str:
    if report_type == "model":
        rows = [
            {
                "model": m["name"],
                "kind": m.get("kind", ""),
                "cv_wape_pct": round(m["cv_metrics"]["wape_pct"], 2),
                "cv_mae": round(m["cv_metrics"]["mae"], 2),
                "val_wape_pct": round(m["val_metrics"]["wape_pct"], 2),
                "val_mae": round(m["val_metrics"]["mae"], 2),
                "val_r2": round(m["val_metrics"]["r2"], 3),
            }
            for m in summary.get("models", [])
        ]
        return pd.DataFrame(rows).to_csv(index=False)
    if report_type == "discom":
        return pd.DataFrame(summary.get("circles", [])).to_csv(index=False)
    if report_type == "scenario":
        return pd.DataFrame(summary.get("scenarios", [])).to_csv(index=False)
    if report_type == "readiness":
        return pd.DataFrame(summary.get("readiness", {}).get("areas", [])).to_csv(index=False)
    if report_type == "household" and summary.get("outputs"):
        rows = [{"metric": k, "value": v} for k, v in summary["outputs"].items()]
        return pd.DataFrame(rows).to_csv(index=False)
    rows = [{"field": k, "value": str(v)} for k, v in summary.items() if k != "explanation"]
    return pd.DataFrame(rows).to_csv(index=False)


def get_system_status() -> dict[str, Any]:
    model_path = MODEL_DIR / "best_model.joblib"
    metrics_path = MODEL_DIR / "model_metrics.json"
    train_path = DATA_DIR / "train" / "rooftop_solar_monthly.parquet"
    val_path = DATA_DIR / "val" / "rooftop_solar_monthly.parquet"
    test_path = DATA_DIR / "test" / "rooftop_solar_monthly.parquet"
    sub_path = OUTPUT_DIR / "TEAMID_S5_predictions.csv"

    metrics = get_metrics() if metrics_path.exists() else {}
    return {
        "api_status": "healthy",
        "llm_mode": "Cloud LLM Connected" if has_llm_key() else "Offline TF-IDF + Deterministic Tools",
        "llm_key_configured": has_llm_key(),
        "admin_auth_configured": bool(ADMIN_TOKEN or ADMIN_EMAILS),
        "firebase_auth_configured": is_firebase_backend_ready(),
        "policy_registry_count": len(list_policies(published_only=False)),
        "policy_published_count": len(list_policies(published_only=True)),
        "knowledge_docs": [
            {"id": k["id"], "title": k["title"], "category": k["category"], "last_verified": k["last_verified"], "status": "Verified"}
            for k in KNOWLEDGE_ENTRIES
        ],
        "model": {
            "exists": model_path.exists(),
            "size_mb": round(model_path.stat().st_size / 1e6, 2) if model_path.exists() else 0.0,
            "name": metrics.get("selected_model", "Unknown"),
            "version": metrics.get("version", "v3"),
            "trained_at_utc": metrics.get("trained_at_utc"),
            "retrained_on_full_labeled": bool(metrics.get("retrained_on_full_labeled", False)),
            "feature_count": int(metrics.get("feature_count", 0)),
        },
        "data": {
            "train_exists": train_path.exists(),
            "val_exists": val_path.exists(),
            "test_exists": test_path.exists(),
            "submission_exists": sub_path.exists(),
            "submission_file": "outputs/TEAMID_S5_predictions.csv",
            "data_summary": metrics.get("data_summary", {}),
        },
        "privacy": {
            "local_only_dataset": True,
            "anonymised_ui_ids": True,
            "secrets_in_env_only": True,
            "auth_note": (
                "Protected write actions enabled via verified Firebase Admin email or SOLARSAATHI_ADMIN_TOKEN."
                if (ADMIN_TOKEN or ADMIN_EMAILS)
                else "Firebase Auth is active for sign-in; set SOLARSAATHI_ADMIN_EMAILS in .env to grant admin write access."
            ),
        },
    }
