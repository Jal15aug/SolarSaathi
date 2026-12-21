"""Stage 2 v2: Grandmaster-grade ML training, OOF ensemble blending & full-data refit.

Strict anti-leakage protocol:
1. All model comparisons & blend weight optimization happen inside train/ via
   5-fold GroupKFold (grouped by cons_code).
2. Holdout val/ (166 unseen consumers) is used ONLY for honest evaluation reporting.
3. After locking the winning architecture & blend weights from CV, we retrain
   that exact architecture on ALL labeled data (train + val = 936 consumers,
   +21.6% more consumers) to produce the final test submission predictions.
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
from scipy.optimize import minimize
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    ExtraTreesRegressor,
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

warnings.filterwarnings("ignore", category=UserWarning)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.features import CATEGORICAL_FEATURES, NUMERIC_FEATURES, build_features
from src.metrics import evaluate_predictions, wape
from src.predict import _predict_raw, predict_submission_keys

DATA_DIR = ROOT / "statement_5"
MODEL_DIR = ROOT / "models"
ARTIFACT_DIR = ROOT / "artifacts"
OUTPUT_DIR = ROOT / "outputs"
TARGET_COL = "tot_sol_gen_units_kwh"
RANDOM_STATE = 42


def make_preprocessor() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("num", SimpleImputer(strategy="median"), NUMERIC_FEATURES),
            (
                "cat",
                Pipeline([
                    ("imp", SimpleImputer(strategy="most_frequent")),
                    ("ohe", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
                ]),
                CATEGORICAL_FEATURES,
            ),
        ],
        remainder="drop",
    )


def get_feature_names(pre: ColumnTransformer) -> list[str]:
    cat_ohe = pre.named_transformers_["cat"].named_steps["ohe"]
    return list(NUMERIC_FEATURES) + list(cat_ohe.get_feature_names_out(CATEGORICAL_FEATURES))


def make_model_builders() -> dict[str, callable]:
    """Diverse model families & zero-inflation/residual formulations."""
    return {
        "Random Forest (v2)": lambda: Pipeline([
            ("pre", make_preprocessor()),
            ("model", RandomForestRegressor(
                n_estimators=320, max_depth=None, min_samples_leaf=2,
                max_features=0.45, random_state=RANDOM_STATE, n_jobs=-1,
            )),
        ]),
        "Extra Trees (v2)": lambda: Pipeline([
            ("pre", make_preprocessor()),
            ("model", ExtraTreesRegressor(
                n_estimators=350, max_depth=None, min_samples_leaf=2,
                max_features=0.65, random_state=RANDOM_STATE, n_jobs=-1,
            )),
        ]),
        "Gradient Boosting (Huber)": lambda: Pipeline([
            ("pre", make_preprocessor()),
            ("model", GradientBoostingRegressor(
                n_estimators=280, learning_rate=0.045, max_depth=4,
                min_samples_leaf=6, subsample=0.85, loss="huber",
                random_state=RANDOM_STATE,
            )),
        ]),
        "HistGradientBoosting (AbsErr)": lambda: Pipeline([
            ("pre", make_preprocessor()),
            ("model", HistGradientBoostingRegressor(
                loss="absolute_error", max_iter=350, learning_rate=0.045,
                max_leaf_nodes=31, min_samples_leaf=18, l2_regularization=1.0,
                random_state=RANDOM_STATE,
            )),
        ]),
        "HistGradientBoosting (SqErr)": lambda: Pipeline([
            ("pre", make_preprocessor()),
            ("model", HistGradientBoostingRegressor(
                loss="squared_error", max_iter=300, learning_rate=0.04,
                max_leaf_nodes=31, min_samples_leaf=20, l2_regularization=2.0,
                random_state=RANDOM_STATE,
            )),
        ]),
        "Two-Stage Residual (HGB SelfCons)": lambda: {
            "type": "two_stage_residual",
            "classifier": Pipeline([
                ("pre", make_preprocessor()),
                ("model", HistGradientBoostingClassifier(
                    max_iter=250, learning_rate=0.05, max_leaf_nodes=24,
                    min_samples_leaf=15, l2_regularization=1.0,
                    random_state=RANDOM_STATE,
                )),
            ]),
            "regressor": Pipeline([
                ("pre", make_preprocessor()),
                ("model", HistGradientBoostingRegressor(
                    loss="absolute_error", max_iter=320, learning_rate=0.04,
                    max_leaf_nodes=24, min_samples_leaf=16, l2_regularization=1.5,
                    random_state=RANDOM_STATE,
                )),
            ]),
        },
        "Two-Stage GB (AbsErr)": lambda: {
            "type": "two_stage",
            "classifier": Pipeline([
                ("pre", make_preprocessor()),
                ("model", HistGradientBoostingClassifier(
                    max_iter=250, learning_rate=0.05, max_leaf_nodes=24,
                    min_samples_leaf=15, l2_regularization=1.0,
                    random_state=RANDOM_STATE,
                )),
            ]),
            "regressor": Pipeline([
                ("pre", make_preprocessor()),
                ("model", GradientBoostingRegressor(
                    n_estimators=260, learning_rate=0.045, max_depth=4,
                    min_samples_leaf=6, subsample=0.85, loss="absolute_error",
                    random_state=RANDOM_STATE,
                )),
            ]),
        },
        "Two-Stage RF (LogTarget)": lambda: {
            "type": "two_stage_log",
            "classifier": Pipeline([
                ("pre", make_preprocessor()),
                ("model", HistGradientBoostingClassifier(
                    max_iter=250, learning_rate=0.05, max_leaf_nodes=24,
                    min_samples_leaf=15, l2_regularization=1.0,
                    random_state=RANDOM_STATE,
                )),
            ]),
            "regressor": Pipeline([
                ("pre", make_preprocessor()),
                ("model", RandomForestRegressor(
                    n_estimators=300, min_samples_leaf=2, max_features=0.5,
                    random_state=RANDOM_STATE, n_jobs=-1,
                )),
            ]),
        },
        "Direct Residual (RF SelfCons)": lambda: {
            "type": "direct_residual",
            "regressor": Pipeline([
                ("pre", make_preprocessor()),
                ("model", RandomForestRegressor(
                    n_estimators=320, min_samples_leaf=2, max_features=0.45,
                    random_state=RANDOM_STATE, n_jobs=-1,
                )),
            ]),
        },
    }


def fit_model(model, X: pd.DataFrame, y: np.ndarray):
    exp_vals = np.clip(X["tot_exp_units_kwh"].to_numpy(dtype=float), 0.0, None)
    if isinstance(model, dict):
        mtype = model.get("type")
        if mtype == "two_stage":
            model["classifier"].fit(X, (y > 0).astype(int))
            pos = y > 0
            model["regressor"].fit(X.loc[pos], y[pos])
            return model
        if mtype == "two_stage_log":
            model["classifier"].fit(X, (y > 0).astype(int))
            pos = y > 0
            model["regressor"].fit(X.loc[pos], np.log1p(y[pos]))
            return model
        if mtype == "two_stage_residual":
            model["classifier"].fit(X, (y > 0).astype(int))
            pos = y > 0
            self_cons = np.clip(y[pos] - exp_vals[pos], -100.0, None)
            model["regressor"].fit(X.loc[pos], self_cons)
            return model
        if mtype == "direct_residual":
            model["regressor"].fit(X, y - exp_vals)
            return model
    model.fit(X, y)
    return model


def optimize_wape_weights(oof_matrix: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Find non-negative simplex weights minimizing WAPE strictly on OOF data."""
    k = oof_matrix.shape[1]
    denom = float(np.abs(y).sum())

    def loss(w: np.ndarray) -> float:
        w = np.maximum(w, 0.0)
        s = w.sum()
        if s <= 0:
            return 10.0
        w = w / s
        pred = np.clip(oof_matrix @ w, 0.0, None)
        return float(np.abs(y - pred).sum() / denom)

    x0 = np.ones(k) / k
    res = minimize(
        loss,
        x0,
        method="SLSQP",
        bounds=[(0.0, 1.0)] * k,
        constraints={"type": "eq", "fun": lambda w: np.sum(w) - 1.0},
        options={"ftol": 1e-8, "maxiter": 400},
    )
    w = np.maximum(res.x, 0.0)
    w = w / w.sum()
    return w


def extract_rf_importances(model, top_n: int = 20) -> list[dict]:
    pipe = model["regressor"] if isinstance(model, dict) else model
    pre = pipe.named_steps["pre"]
    est = pipe.named_steps["model"]
    if not hasattr(est, "feature_importances_"):
        return []
    names = get_feature_names(pre)
    imps = est.feature_importances_
    order = np.argsort(imps)[::-1][:top_n]
    return [
        {"feature": str(names[i]), "importance": round(float(imps[i]), 5)}
        for i in order
    ]


def main() -> None:
    print("=" * 76, flush=True)
    print("STAGE 2 v2: MULTI-MODEL CV, RESIDUAL FORMULATIONS & ENSEMBLE BLENDING", flush=True)
    print("=" * 76, flush=True)

    train_raw = pd.read_parquet(DATA_DIR / "train" / "rooftop_solar_monthly.parquet")
    val_raw = pd.read_parquet(DATA_DIR / "val" / "rooftop_solar_monthly.parquet")
    test_raw = pd.read_parquet(DATA_DIR / "test" / "rooftop_solar_monthly.parquet")

    train_clean = train_raw.drop_duplicates().reset_index(drop=True)
    dropped_dups = len(train_raw) - len(train_clean)
    print(f"Train cleaned: {len(train_raw):,} -> {len(train_clean):,} ({dropped_dups} exact dups dropped)", flush=True)
    print(f"Val untouched: {len(val_raw):,} rows ({val_raw['cons_code'].nunique()} consumers)", flush=True)
    print(f"Test untouched: {len(test_raw):,} rows ({test_raw['cons_code'].nunique()} consumers)", flush=True)

    X_train = build_features(train_clean)
    y_train = train_clean[TARGET_COL].to_numpy(dtype=float)
    groups_train = train_clean["cons_code"].astype(str).to_numpy()

    X_val = build_features(val_raw)
    y_val = val_raw[TARGET_COL].to_numpy(dtype=float)
    print(f"v2 feature matrix: X_train={X_train.shape}, X_val={X_val.shape}", flush=True)

    results: list[dict] = []

    # --- Baselines ---
    train_mean = float(y_train.mean())
    results.append({
        "name": "Baseline: Train Mean",
        "kind": "baseline",
        "params": {"constant_value": round(train_mean, 4)},
        "cv_metrics": evaluate_predictions(y_train, np.full(len(y_train), train_mean)),
        "val_metrics": evaluate_predictions(y_val, np.full(len(y_val), train_mean)),
    })

    def static_100(df: pd.DataFrame) -> np.ndarray:
        cap = pd.to_numeric(df["sol_inst_pack"], errors="coerce").fillna(0.0).to_numpy(dtype=float)
        pstng = pd.to_datetime(df["pstng_date_new"], errors="coerce")
        net = pd.to_datetime(df["net_sol_met_date"], errors="coerce")
        active = (pstng >= net).fillna(False).to_numpy()
        return np.where(active, cap * 100.0, 0.0)

    results.append({
        "name": "Baseline: Static 100/kWp",
        "kind": "baseline",
        "params": {"rule": "100 kWh/kWp/mo * sol_inst_pack if post-meter"},
        "cv_metrics": evaluate_predictions(y_train, static_100(train_clean)),
        "val_metrics": evaluate_predictions(y_val, static_100(val_raw)),
    })

    results.append({
        "name": "Baseline: Export Only",
        "kind": "baseline",
        "params": {"rule": "pred = tot_exp_units_kwh"},
        "cv_metrics": evaluate_predictions(y_train, np.clip(train_clean["tot_exp_units_kwh"].to_numpy(float), 0, None)),
        "val_metrics": evaluate_predictions(y_val, np.clip(val_raw["tot_exp_units_kwh"].to_numpy(float), 0, None)),
    })

    # --- 5-Fold GroupKFold OOF for every candidate ---
    gkf = GroupKFold(n_splits=5)
    folds = list(gkf.split(X_train, y_train, groups_train))
    builders = make_model_builders()
    model_names = list(builders.keys())

    oof_preds: dict[str, np.ndarray] = {}
    val_preds: dict[str, np.ndarray] = {}
    fitted_train_models: dict[str, object] = {}

    for name, builder in builders.items():
        oof = np.zeros(len(y_train), dtype=float)
        for tr_idx, va_idx in folds:
            m = fit_model(builder(), X_train.iloc[tr_idx], y_train[tr_idx])
            oof[va_idx] = _predict_raw(m, X_train.iloc[va_idx])
        cv_m = evaluate_predictions(y_train, oof)

        # Fit on full train/ -> score holdout val/
        full_tr_m = fit_model(builder(), X_train, y_train)
        vp = _predict_raw(full_tr_m, X_val)
        val_m = evaluate_predictions(y_val, vp)

        oof_preds[name] = oof
        val_preds[name] = vp
        fitted_train_models[name] = full_tr_m

        print(
            f"  {name:34s} | CV WAPE={cv_m['wape_pct']:5.2f}% MAE={cv_m['mae']:5.2f} "
            f"| Val WAPE={val_m['wape_pct']:5.2f}% MAE={val_m['mae']:5.2f} R2={val_m['r2']:.3f}",
            flush=True,
        )
        results.append({
            "name": name,
            "kind": "model",
            "params": {"feature_set": "v2 (100 features)"},
            "cv_metrics": cv_m,
            "val_metrics": val_m,
        })

    # --- Optimize non-negative WAPE blend strictly on OOF CV ---
    oof_mat = np.column_stack([oof_preds[n] for n in model_names])
    val_mat = np.column_stack([val_preds[n] for n in model_names])
    weights = optimize_wape_weights(oof_mat, y_train)

    # Keep active members with weight >= 0.01 and re-normalize cleanly
    active_idx = [i for i, w in enumerate(weights) if w >= 0.01]
    active_names = [model_names[i] for i in active_idx]
    active_w = weights[active_idx]
    active_w = active_w / active_w.sum()

    blend_oof = np.clip(oof_mat[:, active_idx] @ active_w, 0.0, None)
    blend_val = np.clip(val_mat[:, active_idx] @ active_w, 0.0, None)
    blend_cv_m = evaluate_predictions(y_train, blend_oof)
    blend_val_m = evaluate_predictions(y_val, blend_val)

    blend_weights_dict = {n: round(float(w), 4) for n, w in zip(active_names, active_w)}
    print(f"\nOptimal OOF Blend weights: {blend_weights_dict}", flush=True)
    print(
        f"  {'Optimal OOF Ensemble (v2)':34s} | CV WAPE={blend_cv_m['wape_pct']:5.2f}% MAE={blend_cv_m['mae']:5.2f} "
        f"| Val WAPE={blend_val_m['wape_pct']:5.2f}% MAE={blend_val_m['mae']:5.2f} R2={blend_val_m['r2']:.3f}",
        flush=True,
    )

    results.append({
        "name": "Optimal OOF Ensemble (v2)",
        "kind": "ensemble",
        "params": {"weights": blend_weights_dict, "feature_set": "v2 (100 features)"},
        "cv_metrics": blend_cv_m,
        "val_metrics": blend_val_m,
    })

    # --- Select strictly by lowest 5-fold GroupKFold CV WAPE ---
    candidates = [r for r in results if r["kind"] in {"model", "ensemble"}]
    best_entry = min(candidates, key=lambda r: (r["cv_metrics"]["wape"], r["cv_metrics"]["mae"]))
    best_name = best_entry["name"]

    print("\n" + "=" * 76)
    print(f"WINNER (strictly by lowest 5-fold CV WAPE): {best_name}")
    print(f"  CV WAPE = {best_entry['cv_metrics']['wape_pct']:.2f}% (MAE {best_entry['cv_metrics']['mae']:.2f} kWh)")
    print(f"  Val WAPE = {best_entry['val_metrics']['wape_pct']:.2f}% (MAE {best_entry['val_metrics']['mae']:.2f} kWh, R2 {best_entry['val_metrics']['r2']:.3f})")
    print("=" * 76, flush=True)

    # Build train-only winning model object
    if best_name == "Optimal OOF Ensemble (v2)":
        best_val_model_obj = {
            "type": "ensemble",
            "models": [fitted_train_models[n] for n in active_names],
            "weights": [float(w) for w in active_w],
            "model_names": active_names,
        }
        best_val_pred = blend_val
    else:
        best_val_model_obj = fitted_train_models[best_name]
        best_val_pred = val_preds[best_name]

    # Feature importances from RF (v2)
    top_features = extract_rf_importances(fitted_train_models["Random Forest (v2)"], top_n=20)

    # --- Save train-only validation bundle ---
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    val_bundle = {
        "model_name": best_name,
        "model": best_val_model_obj,
        "feature_set": "v2",
        "trained_on": "train_only",
        "numeric_features": NUMERIC_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "target_col": TARGET_COL,
        "prediction_col": "pred_solar_gen_kwh",
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "cv_metrics": best_entry["cv_metrics"],
        "val_metrics": best_entry["val_metrics"],
        "top_features": top_features,
    }
    joblib.dump(val_bundle, MODEL_DIR / "best_model_val.joblib")

    # --- Refit locked winning architecture on ALL labeled data (train + val = 936 consumers) ---
    print("\nRefitting locked winning architecture on FULL labeled data (train + val)...", flush=True)
    full_labeled = pd.concat([train_clean, val_raw], ignore_index=True).drop_duplicates().reset_index(drop=True)
    X_full = build_features(full_labeled)
    y_full = full_labeled[TARGET_COL].to_numpy(dtype=float)

    if best_name == "Optimal OOF Ensemble (v2)":
        full_models = [fit_model(builders[n](), X_full, y_full) for n in active_names]
        full_model_obj = {
            "type": "ensemble",
            "models": full_models,
            "weights": [float(w) for w in active_w],
            "model_names": active_names,
        }
    else:
        full_model_obj = fit_model(builders[best_name](), X_full, y_full)

    full_bundle = {
        "model_name": best_name,
        "model": full_model_obj,
        "feature_set": "v2",
        "trained_on": f"train+val ({len(full_labeled):,} rows, {full_labeled['cons_code'].nunique()} consumers)",
        "numeric_features": NUMERIC_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "target_col": TARGET_COL,
        "prediction_col": "pred_solar_gen_kwh",
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "train_rows": int(len(full_labeled)),
        "train_consumers": int(full_labeled["cons_code"].nunique()),
        "blend_weights": blend_weights_dict if best_name == "Optimal OOF Ensemble (v2)" else None,
        "cv_metrics": best_entry["cv_metrics"],
        "val_metrics": best_entry["val_metrics"],
        "top_features": top_features,
    }
    joblib.dump(full_bundle, MODEL_DIR / "best_model.joblib")

    # Save anonymised validation predictions for dashboard (gitignored!)
    val_out = val_raw[[
        "cons_code", "circle", "division", "ucrate_cat",
        "phase_supply_type", "volt_lvl", "pstng_date_new",
        "net_sol_met_date", "sol_inst_pack", "tot_imp_units_kwh",
        "tot_exp_units_kwh", TARGET_COL,
    ]].copy()
    val_out["pred_solar_gen_kwh"] = np.round(best_val_pred, 4)
    val_out["pred_ensemble_kwh"] = np.round(blend_val, 4)
    val_out["pred_rf_kwh"] = np.round(val_preds["Random Forest (v2)"], 4)
    val_out["pred_gb_kwh"] = np.round(val_preds["Gradient Boosting (Huber)"], 4)
    val_out["pred_2sgb_kwh"] = np.round(val_preds["Two-Stage GB (AbsErr)"], 4)
    val_out["pred_2sres_kwh"] = np.round(val_preds["Two-Stage Residual (HGB SelfCons)"], 4)
    val_out["abs_error_kwh"] = np.abs(val_out[TARGET_COL] - val_out["pred_solar_gen_kwh"])
    val_out["residual_kwh"] = val_out["pred_solar_gen_kwh"] - val_out[TARGET_COL]
    val_out.to_parquet(ARTIFACT_DIR / "val_predictions.parquet", index=False)

    # Export exact 1,732 distinct-key test submission CSV using full-data retrained model!
    sub = predict_submission_keys(test_raw, model_bundle=full_bundle, agg="mean")
    assert len(sub) == 1732, f"Expected 1732 distinct keys, got {len(sub)}"
    assert int(sub.duplicated(subset=["cons_code", "pstng_date_new"]).sum()) == 0
    assert int((sub["pstng_date_new"] == "").sum()) == 2
    assert not sub["pred_solar_gen_kwh"].isna().any()
    assert (sub["pred_solar_gen_kwh"] >= 0).all()
    sub_path = OUTPUT_DIR / "TEAMID_S5_predictions.csv"
    sub.to_csv(sub_path, index=False, encoding="utf-8")

    # Save complete honest metrics JSON
    metrics_payload = {
        "version": "v2",
        "selected_model": best_name,
        "selection_criterion": "lowest 5-fold GroupKFold (cons_code) CV WAPE on train/; blend weights fit strictly on OOF CV; final submission model refit on train+val (936 consumers)",
        "retrained_on_full_labeled": True,
        "feature_count": len(NUMERIC_FEATURES) + len(CATEGORICAL_FEATURES),
        "trained_at_utc": full_bundle["trained_at_utc"],
        "v1_comparison": {
            "v1_best_model": "Random Forest (v1, 51 features)",
            "v1_cv_wape_pct": 13.12,
            "v1_val_wape_pct": 18.59,
            "v1_val_mae": 12.19,
            "v1_val_r2": 0.845,
        },
        "official_wape_floor": {
            "wape": 0.07,
            "wape_pct": 7.0,
            "train_dup_floor_pct": 5.86,
            "val_dup_floor_pct": 3.87,
            "note": (
                "Data Guide p. 14: some test (cons_code, pstng_date_new) keys repeat with different "
                "hidden values, so even a perfect model scores about 0.07 (7%) WAPE."
            ),
        },
        "data_summary": {
            "train_rows_raw": int(len(train_raw)),
            "train_rows_used": int(len(train_clean)),
            "train_exact_dups_dropped": int(dropped_dups),
            "train_consumers": int(train_clean["cons_code"].nunique()),
            "val_rows": int(len(val_raw)),
            "val_consumers": int(val_raw["cons_code"].nunique()),
            "full_labeled_rows": int(len(full_labeled)),
            "full_labeled_consumers": int(full_labeled["cons_code"].nunique()),
            "test_rows": int(len(test_raw)),
            "test_consumers": int(test_raw["cons_code"].nunique()),
            "test_distinct_keys": 1732,
            "test_missing_pstng_dates": 2,
        },
        "blend_weights": blend_weights_dict,
        "models": results,
        "top_features": top_features,
        "model_file": "models/best_model.joblib",
    }
    (MODEL_DIR / "model_metrics.json").write_text(json.dumps(metrics_payload, indent=2), encoding="utf-8")

    print(
        f"\n[DONE] Saved full-data model, val bundle, metrics JSON, and {sub_path}\n"
        f"       Submission stats: rows={len(sub)}, empty_dates=2, "
        f"min={sub['pred_solar_gen_kwh'].min():.2f}, mean={sub['pred_solar_gen_kwh'].mean():.2f}, "
        f"max={sub['pred_solar_gen_kwh'].max():.2f} kWh",
        flush=True,
    )


if __name__ == "__main__":
    main()
