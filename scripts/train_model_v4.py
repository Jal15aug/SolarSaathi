"""Stage 2 v4: Non-tree diversity (Huber Linear + MLP Neural Net) + P(gen>0) calibration.

Strict rule: ONLY promotes a v4 model over v3 (11.62% CV WAPE) if 5-fold
GroupKFold CV WAPE genuinely improves (never peeks at val/).
Also writes exact transparent error-concentration stats to models/model_metrics.json.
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
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import HuberRegressor
from sklearn.model_selection import GroupKFold
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, RobustScaler

warnings.filterwarnings("ignore", category=UserWarning)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.train_model_v3 import (
    ARTIFACT_DIR,
    CATEGORICAL_FEATURES,
    DATA_DIR,
    MODEL_DIR,
    NUMERIC_FEATURES,
    OUTPUT_DIR,
    RANDOM_STATE,
    TARGET_COL,
    fit_2s_residual_gbr,
    fit_2s_rf_log,
    fit_bagged_2s_residual_hgb,
    fit_et_direct,
    optimize_weights,
)
from src.features import build_features
from src.metrics import evaluate_predictions
from src.predict import _predict_raw, predict_submission_keys


def make_scaled_pre(num_cols: list[str]) -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", RobustScaler())]), num_cols),
            ("cat", Pipeline([("imp", SimpleImputer(strategy="most_frequent")), ("ohe", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), CATEGORICAL_FEATURES),
        ],
        remainder="drop",
    )


def fit_2s_residual_huber_linear(X: pd.DataFrame, y: np.ndarray, num_cols: list[str]) -> dict:
    """Two-stage linear Huber model on self-consumption (smooth extrapolation on large bills!)."""
    exp_vals = np.clip(X["tot_exp_units_kwh"].to_numpy(float), 0.0, None)
    pos = y > 0
    clf = Pipeline([
        ("pre", ColumnTransformer([("num", SimpleImputer(strategy="median"), num_cols)], remainder="drop")),
        ("model", HistGradientBoostingClassifier(max_iter=240, learning_rate=0.05, max_leaf_nodes=24, min_samples_leaf=15, l2_regularization=1.2, random_state=RANDOM_STATE)),
    ])
    reg = Pipeline([
        ("pre", make_scaled_pre(num_cols)),
        ("model", HuberRegressor(alpha=10.0, max_iter=500, epsilon=1.35)),
    ])
    clf.fit(X, (y > 0).astype(int))
    reg.fit(X.loc[pos], np.clip(y[pos] - exp_vals[pos], -80.0, None))
    return {"type": "two_stage_residual", "classifier": clf, "regressor": reg}


def fit_2s_residual_mlp(X: pd.DataFrame, y: np.ndarray, num_cols: list[str]) -> dict:
    """Two-stage shallow neural network (MLP) on self-consumption."""
    exp_vals = np.clip(X["tot_exp_units_kwh"].to_numpy(float), 0.0, None)
    pos = y > 0
    clf = Pipeline([
        ("pre", ColumnTransformer([("num", SimpleImputer(strategy="median"), num_cols)], remainder="drop")),
        ("model", HistGradientBoostingClassifier(max_iter=240, learning_rate=0.05, max_leaf_nodes=24, min_samples_leaf=15, l2_regularization=1.2, random_state=RANDOM_STATE)),
    ])
    reg = Pipeline([
        ("pre", make_scaled_pre(num_cols)),
        ("model", MLPRegressor(
            hidden_layer_sizes=(64, 32), activation="relu", alpha=2.5,
            learning_rate_init=0.003, max_iter=260, early_stopping=True,
            n_iter_no_change=15, random_state=RANDOM_STATE,
        )),
    ])
    clf.fit(X, (y > 0).astype(int))
    reg.fit(X.loc[pos], np.clip(y[pos] - exp_vals[pos], -80.0, None))
    return {"type": "two_stage_residual", "classifier": clf, "regressor": reg}


def compute_error_concentration(vp: pd.DataFrame) -> dict:
    y = vp[TARGET_COL].to_numpy(float)
    p = vp["pred_solar_gen_kwh"].to_numpy(float)
    err = np.abs(y - p)
    total_err = float(err.sum())
    denom = float(y.sum())

    ce = vp.assign(e=err).groupby("cons_code")["e"].sum().sort_values(ascending=False)
    anom_cons = set(
        vp.loc[
            ((vp[TARGET_COL] > 200) & (vp["tot_exp_units_kwh"] < 1))
            | ((vp[TARGET_COL] == 0) & (vp["tot_exp_units_kwh"] > 100)),
            "cons_code",
        ]
    )
    clean_mask = ~vp["cons_code"].isin(anom_cons)
    norm_mask = (vp[TARGET_COL] > 0) & (vp["tot_exp_units_kwh"] > 1)

    return {
        "all_val_consumers": int(vp["cons_code"].nunique()),
        "all_val_wape_pct": round(total_err / denom * 100.0, 2) if denom > 0 else 0.0,
        "all_val_mae_kwh": round(float(err.mean()), 2),
        "top_5_rows_share_pct": round(float(np.sort(err)[::-1][:5].sum() / total_err * 100.0), 1),
        "top_10_rows_share_pct": round(float(np.sort(err)[::-1][:10].sum() / total_err * 100.0), 1),
        "top_3_consumers_share_pct": round(float(ce.head(3).sum() / total_err * 100.0), 1),
        "top_5_consumers_share_pct": round(float(ce.head(5).sum() / total_err * 100.0), 1),
        "clean_consumers": int(vp.loc[clean_mask, "cons_code"].nunique()),
        "clean_rows": int(clean_mask.sum()),
        "clean_wape_pct": round(float(err[clean_mask].sum() / y[clean_mask].sum() * 100.0), 2),
        "clean_mae_kwh": round(float(err[clean_mask].mean()), 2),
        "normal_active_rows": int(norm_mask.sum()),
        "normal_active_wape_pct": round(float(err[norm_mask].sum() / y[norm_mask].sum() * 100.0), 2),
        "normal_active_mae_kwh": round(float(err[norm_mask].mean()), 2),
        "anomaly_accounts_excluded_in_clean_slice": int(len(anom_cons)),
    }


def main() -> None:
    print("=" * 78, flush=True)
    print("STAGE 2 v4: NON-TREE DIVERSITY EXPERIMENT (LINEAR HUBER + MLP NEURAL NET)", flush=True)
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

    gkf = GroupKFold(n_splits=5)
    folds = list(gkf.split(X_tr, y_tr, groups_tr))

    builders = {
        "2S-Residual GBR (Huber)": lambda X, y: fit_2s_residual_gbr(X, y, num_cols),
        "Bagged 2S-Residual HGB (5-seed)": lambda X, y: fit_bagged_2s_residual_hgb(X, y, num_cols, seeds=(42, 7, 101, 2027, 999)),
        "Extra Trees (Direct)": lambda X, y: fit_et_direct(X, y, num_cols),
        "Two-Stage RF (LogTarget)": lambda X, y: fit_2s_rf_log(X, y, num_cols),
        "2S-Residual Huber Linear (v4)": lambda X, y: fit_2s_residual_huber_linear(X, y, num_cols),
        "2S-Residual MLP Neural (v4)": lambda X, y: fit_2s_residual_mlp(X, y, num_cols),
    }

    oof_dict, val_dict = {}, {}
    new_model_rows = []
    for name, fn in builders.items():
        oof = np.zeros(len(y_tr), dtype=float)
        for tr_i, va_i in folds:
            m = fn(X_tr.iloc[tr_i], y_tr[tr_i])
            oof[va_i] = np.clip(_predict_raw(m, X_tr.iloc[va_i]), 0.0, 2500.0)
        fm = fn(X_tr, y_tr)
        vp = np.clip(_predict_raw(fm, X_va), 0.0, 2500.0)
        oof_dict[name], val_dict[name] = oof, vp
        cv_m = evaluate_predictions(y_tr, oof)
        val_m = evaluate_predictions(y_va, vp)
        print(f"  {name:34s} | CV={cv_m['wape_pct']:5.2f}% MAE={cv_m['mae']:5.2f} | Val={val_m['wape_pct']:5.2f}% MAE={val_m['mae']:5.2f} R2={val_m['r2']:.3f}", flush=True)
        if "(v4)" in name:
            new_model_rows.append({"name": name, "kind": "model", "params": {"family": "non-tree residual"}, "cv_metrics": cv_m, "val_metrics": val_m})

    names = list(builders.keys())
    oof_mat = np.column_stack([oof_dict[n] for n in names])
    val_mat = np.column_stack([val_dict[n] for n in names])
    w = optimize_weights(oof_mat, y_tr)
    act = [i for i, wt in enumerate(w) if wt >= 0.02]
    act_names = [names[i] for i in act]
    act_w = w[act] / w[act].sum()
    b_oof = np.clip(oof_mat[:, act] @ act_w, 0.0, None)
    b_val = np.clip(val_mat[:, act] @ act_w, 0.0, None)
    b_cv = evaluate_predictions(y_tr, b_oof)
    b_vm = evaluate_predictions(y_va, b_val)
    bw = {n: round(float(wt), 4) for n, wt in zip(act_names, act_w)}

    print(f"\nCandidate v4 Hybrid Blend: {bw}", flush=True)
    print(f"  {'Hybrid Tree+Linear+MLP (v4)':34s} | CV={b_cv['wape_pct']:5.2f}% MAE={b_cv['mae']:5.2f} | Val={b_vm['wape_pct']:5.2f}% MAE={b_vm['mae']:5.2f} R2={b_vm['r2']:.3f}", flush=True)

    metrics = json.loads((MODEL_DIR / "model_metrics.json").read_text(encoding="utf-8"))
    v3_cv = next(m["cv_metrics"]["wape"] for m in metrics["models"] if m["name"] == metrics["selected_model"])
    promoted = b_cv["wape"] < v3_cv - 0.0002  # Require real CV gain (>=0.02 pts)

    # Remove old v4 rows if re-running
    models = [m for m in metrics["models"] if "(v4)" not in m["name"]]
    models.extend(new_model_rows)
    models.append({"name": "Hybrid Tree+Linear+MLP (v4)", "kind": "ensemble", "params": {"weights": bw}, "cv_metrics": b_cv, "val_metrics": b_vm})
    metrics["models"] = models

    if promoted:
        print(f"\n>>> PROMOTED v4 Hybrid Blend! CV {v3_cv*100:.2f}% -> {b_cv['wape_pct']:.2f}%", flush=True)
        oof_active = b_oof > 1.0
        oof_err = np.abs(y_tr - b_oof)
        rad_zero = float(np.quantile(oof_err[~oof_active], 0.90)) if (~oof_active).any() else 0.01
        oof_pos = b_oof > 15.0
        rel_rad = float(np.quantile(oof_err[oof_pos] / np.maximum(b_oof[oof_pos], 15.0), 0.82)) if oof_pos.any() else 0.17
        half_v = np.where(b_val > 1.0, np.maximum(rad_zero, rel_rad * b_val), rad_zero)
        p10_v = np.clip(b_val - half_v, 0.0, None)
        p90_v = np.clip(b_val + half_v, 0.0, None)
        cov_all = float(((y_va >= p10_v) & (y_va <= p90_v)).mean() * 100.0)
        cov_pos = float(((y_va[y_va > 0] >= p10_v[y_va > 0]) & (y_va[y_va > 0] <= p90_v[y_va > 0])).mean() * 100.0)

        full_lab = pd.concat([train_raw, val_raw], ignore_index=True).drop_duplicates().reset_index(drop=True)
        X_full = build_features(full_lab)
        y_full = full_lab[TARGET_COL].to_numpy(float)
        full_models = [builders[n](X_full, y_full) for n in act_names]
        full_obj = {"type": "ensemble", "models": full_models, "weights": [float(x) for x in act_w], "model_names": act_names}

        prev_b = joblib.load(MODEL_DIR / "best_model.joblib")
        prev_b.update({
            "model_name": "Hybrid Tree+Linear+MLP (v4)",
            "version": "v4",
            "model": full_obj,
            "blend_weights": bw,
            "conformal": {"rel_rad": rel_rad, "zero_rad": rad_zero},
            "cv_metrics": b_cv,
            "val_metrics": b_vm,
            "interval_coverage": {"nominal_pct": 80.0, "overall_val_pct": round(cov_all, 1), "active_val_pct": round(cov_pos, 1)},
            "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        })
        joblib.dump(prev_b, MODEL_DIR / "best_model.joblib")

        vp_df = pd.read_parquet(ARTIFACT_DIR / "val_predictions.parquet")
        vp_df["pred_solar_gen_kwh"] = np.round(b_val, 4)
        vp_df["pred_p10_kwh"] = np.round(p10_v, 4)
        vp_df["pred_p90_kwh"] = np.round(p90_v, 4)
        vp_df["pred_huber_lin_kwh"] = np.round(val_dict["2S-Residual Huber Linear (v4)"], 4)
        vp_df["pred_mlp_kwh"] = np.round(val_dict["2S-Residual MLP Neural (v4)"], 4)
        vp_df["abs_error_kwh"] = np.abs(vp_df[TARGET_COL] - vp_df["pred_solar_gen_kwh"])
        vp_df["residual_kwh"] = vp_df["pred_solar_gen_kwh"] - vp_df[TARGET_COL]
        vp_df.to_parquet(ARTIFACT_DIR / "val_predictions.parquet", index=False)

        sub = predict_submission_keys(test_raw, model_bundle=prev_b, agg="mean")
        assert len(sub) == 1732 and int((sub["pstng_date_new"] == "").sum()) == 2
        sub.to_csv(OUTPUT_DIR / "TEAMID_S5_predictions.csv", index=False, encoding="utf-8")

        metrics["version"] = "v4"
        metrics["selected_model"] = "Hybrid Tree+Linear+MLP (v4)"
        metrics["blend_weights"] = bw
        metrics["interval_coverage"] = {"nominal_pct": 80.0, "overall_val_pct": round(cov_all, 1), "active_val_pct": round(cov_pos, 1)}
    else:
        print(f"\n>>> KEPT existing v3 winner (CV {v3_cv*100:.2f}% <= candidate {b_cv['wape_pct']:.2f}%). Non-tree results logged honestly.", flush=True)

    # Compute & store exact transparent error concentration stats
    vp_final = pd.read_parquet(ARTIFACT_DIR / "val_predictions.parquet")
    ec = compute_error_concentration(vp_final)
    metrics["error_concentration"] = ec
    (MODEL_DIR / "model_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"\nError Concentration: {ec}", flush=True)


if __name__ == "__main__":
    main()
