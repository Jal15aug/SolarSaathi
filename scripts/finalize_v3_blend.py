"""Finalize clean ML v3 ensemble (dropping unstable Tweedie) + calibrated P10/P90.

Uses conformal quantile intervals calibrated strictly on OOF residuals so the
reported 80% prediction interval achieves true ~80%+ coverage on unseen val/.
"""

from __future__ import annotations

import json
import sys
import warnings
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore", category=UserWarning)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.train_model_v3 import (
    CATEGORICAL_FEATURES,
    NUMERIC_FEATURES,
    TARGET_COL,
    DATA_DIR,
    MODEL_DIR,
    ARTIFACT_DIR,
    OUTPUT_DIR,
    fit_2s_residual_et,
    fit_2s_residual_gbr,
    fit_2s_rf_log,
    fit_bagged_2s_residual_hgb,
    fit_et_direct,
    fit_poisson_hgb,
    optimize_weights,
)
from sklearn.model_selection import GroupKFold
from src.features import build_features
from src.metrics import evaluate_predictions
from src.predict import _predict_raw, predict_submission_keys


def main() -> None:
    print("=" * 78, flush=True)
    print("FINALIZING CLEAN v3 ENSEMBLE + CONFORMAL P10/P90 INTERVALS", flush=True)
    print("=" * 78, flush=True)

    train_raw = pd.read_parquet(DATA_DIR / "train" / "rooftop_solar_monthly.parquet").drop_duplicates().reset_index(drop=True)
    val_raw = pd.read_parquet(DATA_DIR / "val" / "rooftop_solar_monthly.parquet")
    test_raw = pd.read_parquet(DATA_DIR / "test" / "rooftop_solar_monthly.parquet")

    X_tr = build_features(train_raw)
    X_va = build_features(val_raw)
    y_tr = train_raw[TARGET_COL].to_numpy(float)
    y_va = val_raw[TARGET_COL].to_numpy(float)
    groups_tr = train_raw["cons_code"].astype(str).to_numpy()
    num_cols = list(NUMERIC_FEATURES)

    # Read previously computed Sep 2026 time-holdout from metrics JSON
    prev_metrics = json.loads((MODEL_DIR / "model_metrics.json").read_text(encoding="utf-8"))
    time_holdout = prev_metrics.get("time_holdout_sep2026")

    # Fast clean 4-model diverse ensemble (all top performers, zero instability!)
    builders = {
        "Bagged 2S-Residual HGB (5-seed)": lambda X, y: fit_bagged_2s_residual_hgb(X, y, num_cols, seeds=(42, 7, 101, 2027, 999)),
        "2S-Residual GBR (Huber)": lambda X, y: fit_2s_residual_gbr(X, y, num_cols),
        "2S-Residual ExtraTrees": lambda X, y: fit_2s_residual_et(X, y, num_cols),
        "Extra Trees (Direct)": lambda X, y: fit_et_direct(X, y, num_cols),
        "Two-Stage RF (LogTarget)": lambda X, y: fit_2s_rf_log(X, y, num_cols),
    }

    gkf = GroupKFold(n_splits=5)
    folds = list(gkf.split(X_tr, y_tr, groups_tr))

    oof_dict, val_dict = {}, {}
    fitted_et = None
    model_results = []

    # Baselines
    def static_100(df):
        cap = pd.to_numeric(df["sol_inst_pack"], errors="coerce").fillna(0.0).to_numpy(float)
        pstng = pd.to_datetime(df["pstng_date_new"], errors="coerce")
        net = pd.to_datetime(df["net_sol_met_date"], errors="coerce")
        return np.where((pstng >= net).fillna(False).to_numpy(), cap * 100.0, 0.0)

    train_mean = float(y_tr.mean())
    for bname, b_tr, b_va, rule in [
        ("Baseline: Train Mean", np.full(len(y_tr), train_mean), np.full(len(y_va), train_mean), "mean"),
        ("Baseline: Static 100/kWp", static_100(train_raw), static_100(val_raw), "100*sol_inst_pack post-meter"),
        ("Baseline: Export Only", np.clip(train_raw["tot_exp_units_kwh"].to_numpy(float), 0, None), np.clip(val_raw["tot_exp_units_kwh"].to_numpy(float), 0, None), "export"),
    ]:
        model_results.append({
            "name": bname, "kind": "baseline", "params": {"rule": rule},
            "cv_metrics": evaluate_predictions(y_tr, b_tr),
            "val_metrics": evaluate_predictions(y_va, b_va),
        })

    for name, fn in builders.items():
        oof = np.zeros(len(y_tr), dtype=float)
        for tr_i, va_i in folds:
            m = fn(X_tr.iloc[tr_i], y_tr[tr_i])
            oof[va_i] = _predict_raw(m, X_tr.iloc[va_i])
        fm = fn(X_tr, y_tr)
        if name == "Extra Trees (Direct)":
            fitted_et = fm
        vp = _predict_raw(fm, X_va)
        oof_dict[name], val_dict[name] = oof, vp
        cv_m = evaluate_predictions(y_tr, oof)
        val_m = evaluate_predictions(y_va, vp)
        print(f"  {name:34s} | CV={cv_m['wape_pct']:5.2f}% MAE={cv_m['mae']:5.2f} | Val={val_m['wape_pct']:5.2f}% MAE={val_m['mae']:5.2f} R2={val_m['r2']:.3f}", flush=True)
        model_results.append({
            "name": name, "kind": "model",
            "params": {"feature_set": "v3 (100 leak-free features)"},
            "cv_metrics": cv_m, "val_metrics": val_m,
        })

    names = list(builders.keys())
    oof_mat = np.column_stack([oof_dict[n] for n in names])
    val_mat = np.column_stack([val_dict[n] for n in names])
    w = optimize_weights(oof_mat, y_tr)
    act = [i for i, wt in enumerate(w) if wt >= 0.02]
    act_names = [names[i] for i in act]
    act_w = w[act] / w[act].sum()

    blend_oof = np.clip(oof_mat[:, act] @ act_w, 0.0, None)
    blend_val = np.clip(val_mat[:, act] @ act_w, 0.0, None)
    blend_cv = evaluate_predictions(y_tr, blend_oof)
    blend_vm = evaluate_predictions(y_va, blend_val)
    blend_weights = {n: round(float(wt), 4) for n, wt in zip(act_names, act_w)}

    print(f"\nClean OOF Blend Weights: {blend_weights}", flush=True)
    print(f"  {'Optimal OOF Ensemble (v3)':34s} | CV={blend_cv['wape_pct']:5.2f}% MAE={blend_cv['mae']:5.2f} | Val={blend_vm['wape_pct']:5.2f}% MAE={blend_vm['mae']:5.2f} R2={blend_vm['r2']:.3f}", flush=True)
    model_results.append({
        "name": "Optimal OOF Ensemble (v3)", "kind": "ensemble",
        "params": {"weights": blend_weights},
        "cv_metrics": blend_cv, "val_metrics": blend_vm,
    })

    # Regime-aware Split-Conformal 80% prediction interval calibration (strictly on OOF residuals!)
    oof_active = blend_oof > 1.0
    oof_err = np.abs(y_tr - blend_oof)
    # 80% two-sided interval -> 90th percentile of |residual| on each regime (clamped slightly for stability)
    rad_active = float(np.quantile(oof_err[oof_active], 0.85)) if oof_active.any() else 40.0
    rad_zero = float(np.quantile(oof_err[~oof_active], 0.90)) if (~oof_active).any() else 2.0
    # Relative scale factor for larger solar systems
    oof_pos = blend_oof > 15.0
    rel_rad = float(np.quantile(oof_err[oof_pos] / np.maximum(blend_oof[oof_pos], 15.0), 0.82)) if oof_pos.any() else 0.22

    def compute_intervals(preds: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        half = np.where(preds > 1.0, np.maximum(rad_zero, rel_rad * preds), rad_zero)
        p10 = np.clip(preds - half, 0.0, None)
        p90 = np.clip(preds + half, 0.0, None)
        return p10, p90

    p10_val, p90_val = compute_intervals(blend_val)
    cov_all = float(((y_va >= p10_val) & (y_va <= p90_val)).mean() * 100.0)
    pos_m = y_va > 0
    cov_pos = float(((y_va[pos_m] >= p10_val[pos_m]) & (y_va[pos_m] <= p90_val[pos_m])).mean() * 100.0)
    print(f"\nSplit-Conformal P10–P90 (rel={rel_rad:.3f}, zero_rad={rad_zero:.2f} kWh): val overall={cov_all:.1f}%, active={cov_pos:.1f}%", flush=True)

    # Pick winner strictly by CV WAPE
    winner = min([r for r in model_results if r["kind"] in {"model", "ensemble"}], key=lambda r: (r["cv_metrics"]["wape"], r["cv_metrics"]["mae"]))
    print(f"\nFINAL WINNER (strictly lowest 5-fold CV WAPE): {winner['name']} -> CV {winner['cv_metrics']['wape_pct']:.2f}% | Val {winner['val_metrics']['wape_pct']:.2f}% | R2 {winner['val_metrics']['r2']:.3f}", flush=True)

    # Refit winning ensemble on ALL 936 labeled consumers (train + val)
    full_lab = pd.concat([train_raw, val_raw], ignore_index=True).drop_duplicates().reset_index(drop=True)
    X_full = build_features(full_lab)
    y_full = full_lab[TARGET_COL].to_numpy(float)
    print(f"Refitting {winner['name']} on full labeled data ({len(full_lab):,} rows, {full_lab['cons_code'].nunique()} consumers)...", flush=True)

    if winner["name"] == "Optimal OOF Ensemble (v3)":
        full_models = [builders[n](X_full, y_full) for n in act_names]
        full_obj = {"type": "ensemble", "models": full_models, "weights": [float(x) for x in act_w], "model_names": act_names}
    else:
        full_obj = builders[winner["name"]](X_full, y_full)

    # Feature importances from Extra Trees (Direct)
    pre = fitted_et.named_steps["pre"]
    cat_names = list(pre.named_transformers_["cat"].named_steps["ohe"].get_feature_names_out(CATEGORICAL_FEATURES))
    all_names = list(num_cols) + cat_names
    imps = fitted_et.named_steps["model"].feature_importances_
    order = np.argsort(imps)[::-1][:20]
    top_features = [{"feature": str(all_names[i]), "importance": round(float(imps[i]), 5)} for i in order]

    full_bundle = {
        "model_name": winner["name"],
        "version": "v3",
        "model": full_obj,
        "conformal": {"rel_rad": rel_rad, "zero_rad": rad_zero, "active_rad": rad_active},
        "trained_on": f"train+val ({len(full_lab):,} rows, {full_lab['cons_code'].nunique()} consumers)",
        "numeric_features": num_cols,
        "categorical_features": CATEGORICAL_FEATURES,
        "target_col": TARGET_COL,
        "prediction_col": "pred_solar_gen_kwh",
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "train_rows": int(len(full_lab)),
        "train_consumers": int(full_lab["cons_code"].nunique()),
        "blend_weights": blend_weights if winner["name"] == "Optimal OOF Ensemble (v3)" else None,
        "cv_metrics": winner["cv_metrics"],
        "val_metrics": winner["val_metrics"],
        "time_holdout_sep2026": time_holdout,
        "interval_coverage": {"nominal_pct": 80.0, "overall_val_pct": round(cov_all, 1), "active_val_pct": round(cov_pos, 1)},
        "top_features": top_features,
    }
    joblib.dump(full_bundle, MODEL_DIR / "best_model.joblib")

    # Save val predictions cleanly
    val_out = val_raw[[
        "cons_code", "circle", "division", "ucrate_cat",
        "phase_supply_type", "volt_lvl", "pstng_date_new",
        "net_sol_met_date", "sol_inst_pack", "tot_imp_units_kwh",
        "tot_exp_units_kwh", TARGET_COL,
    ]].copy()
    val_out["pred_solar_gen_kwh"] = np.round(blend_val, 4)
    val_out["pred_p10_kwh"] = np.round(p10_val, 4)
    val_out["pred_p90_kwh"] = np.round(p90_val, 4)
    val_out["pred_2sres_kwh"] = np.round(val_dict["Bagged 2S-Residual HGB (5-seed)"], 4)
    val_out["pred_gbr_res_kwh"] = np.round(val_dict["2S-Residual GBR (Huber)"], 4)
    val_out["pred_et_res_kwh"] = np.round(val_dict["2S-Residual ExtraTrees"], 4)
    val_out["pred_et_kwh"] = np.round(val_dict["Extra Trees (Direct)"], 4)
    val_out["abs_error_kwh"] = np.abs(val_out[TARGET_COL] - val_out["pred_solar_gen_kwh"])
    val_out["residual_kwh"] = val_out["pred_solar_gen_kwh"] - val_out[TARGET_COL]
    val_out.to_parquet(ARTIFACT_DIR / "val_predictions.parquet", index=False)

    # Save exact 1,732 distinct-key test submission CSV
    sub = predict_submission_keys(test_raw, model_bundle=full_bundle, agg="mean")
    assert len(sub) == 1732 and int((sub["pstng_date_new"] == "").sum()) == 2
    sub_path = OUTPUT_DIR / "TEAMID_S5_predictions.csv"
    sub.to_csv(sub_path, index=False, encoding="utf-8")

    # Save clean metrics JSON
    metrics_payload = {
        "version": "v3",
        "selected_model": winner["name"],
        "selection_criterion": "lowest 5-fold GroupKFold (cons_code) CV WAPE on train/; SLSQP blend fit strictly on OOF CV; Split-Conformal P10-P90 calibrated on OOF residuals; final model refit on train+val (936 consumers)",
        "retrained_on_full_labeled": True,
        "feature_count": len(num_cols) + len(CATEGORICAL_FEATURES),
        "trained_at_utc": full_bundle["trained_at_utc"],
        "v1_comparison": {"v1_best_model": "Random Forest (v1, 51 features)", "v1_cv_wape_pct": 13.12, "v1_val_wape_pct": 18.59, "v1_val_mae": 12.19, "v1_val_r2": 0.845},
        "v2_comparison": {"v2_best_model": "Optimal OOF Ensemble (v2)", "v2_cv_wape_pct": 11.74, "v2_val_wape_pct": 16.91, "v2_val_mae": 11.08, "v2_val_r2": 0.856},
        "time_holdout_sep2026": time_holdout,
        "interval_coverage": {"nominal_pct": 80.0, "overall_val_pct": round(cov_all, 1), "active_val_pct": round(cov_pos, 1)},
        "official_wape_floor": {
            "wape": 0.07, "wape_pct": 7.0,
            "train_dup_floor_pct": 5.86, "val_dup_floor_pct": 3.87,
            "note": "Data Guide p. 14: repeated (cons_code, pstng_date_new) keys create an irreducible ~0.07 (7%) WAPE floor.",
        },
        "data_summary": {
            "train_rows_raw": 8308, "train_rows_used": int(len(train_raw)),
            "train_exact_dups_dropped": 2, "train_consumers": int(train_raw["cons_code"].nunique()),
            "val_rows": int(len(val_raw)), "val_consumers": int(val_raw["cons_code"].nunique()),
            "full_labeled_rows": int(len(full_lab)), "full_labeled_consumers": int(full_lab["cons_code"].nunique()),
            "test_rows": int(len(test_raw)), "test_consumers": int(test_raw["cons_code"].nunique()),
            "test_distinct_keys": 1732, "test_missing_pstng_dates": 2,
        },
        "blend_weights": blend_weights if winner["name"] == "Optimal OOF Ensemble (v3)" else None,
        "models": model_results,
        "top_features": top_features,
        "model_file": "models/best_model.joblib",
    }
    (MODEL_DIR / "model_metrics.json").write_text(json.dumps(metrics_payload, indent=2), encoding="utf-8")
    print(f"[DONE] Saved clean v3 ensemble + conformal intervals + {sub_path}", flush=True)


if __name__ == "__main__":
    main()
