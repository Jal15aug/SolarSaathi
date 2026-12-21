"""Stage 2 v3: Multi-seed Residual Ensembles, OOF Geo Encoding, P10/P90 Bands & Time Holdout.

Disciplined, zero-leakage protocol:
1. Smooth out-of-fold target encoding for sub_division, section, division, mru_type
   computed strictly inside each CV fold on self_cons (gen - exp) and active rate.
2. Compares diverse v3 architectures strictly via 5-fold GroupKFold (cons_code) on train/:
   - Multi-seed bagged Two-Stage Residual HGB SelfCons (5 seeds)
   - Two-Stage Residual ExtraTrees SelfCons
   - Two-Stage Residual GBR Huber SelfCons
   - Extra Trees (v2/v3 direct)
   - Two-Stage RF LogTarget
   - Poisson HistGradientBoosting (zero-inflated non-negative count/energy loss)
   - TweedieRegressor (power=1.5 compound Poisson-Gamma)
   - SLSQP OOF-optimized blend (strictly fit on OOF CV!)
3. Evaluates honestly on:
   - Consumer-grouped holdout val/ (166 unseen consumers)
   - Temporal holdout: train Jun-Aug 2026 -> test Sep 2026 (aligned with Stage 1 pitch!)
4. Trains P10 & P90 quantile residual heads (HistGradientBoostingRegressor quantile)
   to provide trustworthy 80% prediction intervals on every prediction.
5. Refits winning locked architecture + P10/P90 heads on ALL 936 labeled consumers
   (train + val) and exports exact 1,732 distinct-key outputs/TEAMID_S5_predictions.csv.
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
    GradientBoostingRegressor,
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import TweedieRegressor
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

warnings.filterwarnings("ignore", category=UserWarning)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.features import CATEGORICAL_FEATURES, NUMERIC_FEATURES, build_features
from src.metrics import evaluate_predictions
from src.predict import _predict_raw, predict_submission_keys

DATA_DIR = ROOT / "statement_5"
MODEL_DIR = ROOT / "models"
ARTIFACT_DIR = ROOT / "artifacts"
OUTPUT_DIR = ROOT / "outputs"
TARGET_COL = "tot_sol_gen_units_kwh"
RANDOM_STATE = 42
TE_COLS = ["division", "sub_division", "section"]
TE_SMOOTH = 15.0


def add_oof_target_encoding(
    raw_tr: pd.DataFrame,
    y_tr: np.ndarray,
    X_tr: pd.DataFrame,
    raw_eval: pd.DataFrame,
    X_eval: pd.DataFrame,
    groups_tr: np.ndarray | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Add smoothed OOF target encoding for geo hierarchy (strictly leak-free!)."""
    X_tr_out = X_tr.copy()
    X_eval_out = X_eval.copy()
    exp_tr = np.clip(X_tr["tot_exp_units_kwh"].to_numpy(float), 0.0, None)
    self_tr = np.clip(y_tr - exp_tr, -50.0, None)
    pos_mask = y_tr > 0
    global_self = float(np.median(self_tr[pos_mask])) if pos_mask.any() else 0.0
    global_pos_rate = float(pos_mask.mean())

    for col in TE_COLS:
        tr_vals = raw_tr[col].fillna("MISSING").astype(str).str.strip().to_numpy()
        ev_vals = raw_eval[col].fillna("MISSING").astype(str).str.strip().to_numpy()
        oof_sc = np.full(len(raw_tr), global_self, dtype=float)
        oof_pr = np.full(len(raw_tr), global_pos_rate, dtype=float)

        if groups_tr is not None:
            gkf = GroupKFold(n_splits=5)
            for fit_i, hold_i in gkf.split(raw_tr, y_tr, groups_tr):
                tmp = pd.DataFrame({
                    "k": tr_vals[fit_i],
                    "sc": self_tr[fit_i],
                    "pos": pos_mask[fit_i].astype(float),
                })
                pos_stats = tmp.loc[tmp["pos"] > 0].groupby("k")["sc"].agg(["count", "mean"])
                all_stats = tmp.groupby("k")["pos"].agg(["count", "mean"])
                sc_map = ((pos_stats["count"] * pos_stats["mean"] + TE_SMOOTH * global_self) / (pos_stats["count"] + TE_SMOOTH)).to_dict()
                pr_map = ((all_stats["count"] * all_stats["mean"] + TE_SMOOTH * global_pos_rate) / (all_stats["count"] + TE_SMOOTH)).to_dict()
                oof_sc[hold_i] = [sc_map.get(v, global_self) for v in tr_vals[hold_i]]
                oof_pr[hold_i] = [pr_map.get(v, global_pos_rate) for v in tr_vals[hold_i]]
        else:
            oof_sc[:] = global_self
            oof_pr[:] = global_pos_rate

        tmp_all = pd.DataFrame({"k": tr_vals, "sc": self_tr, "pos": pos_mask.astype(float)})
        pos_all = tmp_all.loc[tmp_all["pos"] > 0].groupby("k")["sc"].agg(["count", "mean"])
        all_all = tmp_all.groupby("k")["pos"].agg(["count", "mean"])
        sc_full = ((pos_all["count"] * pos_all["mean"] + TE_SMOOTH * global_self) / (pos_all["count"] + TE_SMOOTH)).to_dict()
        pr_full = ((all_all["count"] * all_all["mean"] + TE_SMOOTH * global_pos_rate) / (all_all["count"] + TE_SMOOTH)).to_dict()

        X_tr_out[f"te_{col}_selfcons"] = oof_sc
        X_tr_out[f"te_{col}_posrate"] = oof_pr
        X_eval_out[f"te_{col}_selfcons"] = [sc_full.get(v, global_self) for v in ev_vals]
        X_eval_out[f"te_{col}_posrate"] = [pr_full.get(v, global_pos_rate) for v in ev_vals]

    return X_tr_out, X_eval_out


def make_preprocessor(num_cols: list[str], scale: bool = False) -> ColumnTransformer:
    num_pipe = (
        Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())])
        if scale
        else SimpleImputer(strategy="median")
    )
    return ColumnTransformer(
        transformers=[
            ("num", num_pipe, num_cols),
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


def fit_bagged_2s_residual_hgb(X: pd.DataFrame, y: np.ndarray, num_cols: list[str], seeds=(42, 7, 101, 2027, 999)) -> dict:
    exp_vals = np.clip(X["tot_exp_units_kwh"].to_numpy(float), 0.0, None)
    y_bin = (y > 0).astype(int)
    pos = y > 0
    sc_pos = np.clip(y[pos] - exp_vals[pos], -80.0, None)

    models = []
    for sd in seeds:
        clf = Pipeline([
            ("pre", make_preprocessor(num_cols)),
            ("model", HistGradientBoostingClassifier(
                max_iter=260, learning_rate=0.045, max_leaf_nodes=24,
                min_samples_leaf=14, l2_regularization=1.2, random_state=sd,
            )),
        ])
        reg = Pipeline([
            ("pre", make_preprocessor(num_cols)),
            ("model", HistGradientBoostingRegressor(
                loss="absolute_error", max_iter=360, learning_rate=0.038,
                max_leaf_nodes=24, min_samples_leaf=15, l2_regularization=1.5, random_state=sd,
            )),
        ])
        clf.fit(X, y_bin)
        reg.fit(X.loc[pos], sc_pos)
        models.append({"type": "two_stage_residual", "classifier": clf, "regressor": reg})
    return {"type": "ensemble", "models": models, "weights": [1.0 / len(models)] * len(models)}


def fit_2s_residual_et(X: pd.DataFrame, y: np.ndarray, num_cols: list[str]) -> dict:
    exp_vals = np.clip(X["tot_exp_units_kwh"].to_numpy(float), 0.0, None)
    pos = y > 0
    clf = Pipeline([
        ("pre", make_preprocessor(num_cols)),
        ("model", HistGradientBoostingClassifier(
            max_iter=250, learning_rate=0.05, max_leaf_nodes=24,
            min_samples_leaf=15, l2_regularization=1.0, random_state=RANDOM_STATE,
        )),
    ])
    reg = Pipeline([
        ("pre", make_preprocessor(num_cols)),
        ("model", ExtraTreesRegressor(
            n_estimators=320, min_samples_leaf=2, max_features=0.6,
            random_state=RANDOM_STATE, n_jobs=-1,
        )),
    ])
    clf.fit(X, (y > 0).astype(int))
    reg.fit(X.loc[pos], np.clip(y[pos] - exp_vals[pos], -80.0, None))
    return {"type": "two_stage_residual", "classifier": clf, "regressor": reg}


def fit_2s_residual_gbr(X: pd.DataFrame, y: np.ndarray, num_cols: list[str]) -> dict:
    exp_vals = np.clip(X["tot_exp_units_kwh"].to_numpy(float), 0.0, None)
    pos = y > 0
    clf = Pipeline([
        ("pre", make_preprocessor(num_cols)),
        ("model", HistGradientBoostingClassifier(
            max_iter=250, learning_rate=0.05, max_leaf_nodes=24,
            min_samples_leaf=15, l2_regularization=1.0, random_state=RANDOM_STATE,
        )),
    ])
    reg = Pipeline([
        ("pre", make_preprocessor(num_cols)),
        ("model", GradientBoostingRegressor(
            loss="huber", n_estimators=260, learning_rate=0.04, max_depth=4,
            min_samples_leaf=6, subsample=0.85, random_state=RANDOM_STATE,
        )),
    ])
    clf.fit(X, (y > 0).astype(int))
    reg.fit(X.loc[pos], np.clip(y[pos] - exp_vals[pos], -80.0, None))
    return {"type": "two_stage_residual", "classifier": clf, "regressor": reg}


def fit_poisson_hgb(X: pd.DataFrame, y: np.ndarray, num_cols: list[str]):
    pipe = Pipeline([
        ("pre", make_preprocessor(num_cols)),
        ("model", HistGradientBoostingRegressor(
            loss="poisson", max_iter=300, learning_rate=0.045,
            max_leaf_nodes=31, min_samples_leaf=18, l2_regularization=1.0,
            random_state=RANDOM_STATE,
        )),
    ])
    pipe.fit(X, np.clip(y, 0.0, None))
    return pipe


def fit_tweedie(X: pd.DataFrame, y: np.ndarray, num_cols: list[str]):
    pipe = Pipeline([
        ("pre", make_preprocessor(num_cols, scale=True)),
        ("model", TweedieRegressor(power=1.5, alpha=1.0, max_iter=500)),
    ])
    pipe.fit(X, np.clip(y, 0.0, None))
    return pipe


def fit_et_direct(X: pd.DataFrame, y: np.ndarray, num_cols: list[str]):
    pipe = Pipeline([
        ("pre", make_preprocessor(num_cols)),
        ("model", ExtraTreesRegressor(
            n_estimators=320, min_samples_leaf=2, max_features=0.65,
            random_state=RANDOM_STATE, n_jobs=-1,
        )),
    ])
    pipe.fit(X, y)
    return pipe


def fit_2s_rf_log(X: pd.DataFrame, y: np.ndarray, num_cols: list[str]) -> dict:
    pos = y > 0
    clf = Pipeline([
        ("pre", make_preprocessor(num_cols)),
        ("model", HistGradientBoostingClassifier(
            max_iter=250, learning_rate=0.05, max_leaf_nodes=24,
            min_samples_leaf=15, l2_regularization=1.0, random_state=RANDOM_STATE,
        )),
    ])
    reg = Pipeline([
        ("pre", make_preprocessor(num_cols)),
        ("model", RandomForestRegressor(
            n_estimators=260, min_samples_leaf=2, max_features=0.5,
            random_state=RANDOM_STATE, n_jobs=-1,
        )),
    ])
    clf.fit(X, (y > 0).astype(int))
    reg.fit(X.loc[pos], np.log1p(y[pos]))
    return {"type": "two_stage_log", "classifier": clf, "regressor": reg}


def fit_quantile_heads(X: pd.DataFrame, y: np.ndarray, num_cols: list[str]) -> dict:
    """Fit P10 & P90 two-stage quantile residual heads for uncertainty bands."""
    exp_vals = np.clip(X["tot_exp_units_kwh"].to_numpy(float), 0.0, None)
    pos = y > 0
    sc_pos = np.clip(y[pos] - exp_vals[pos], -80.0, None)

    clf = Pipeline([
        ("pre", make_preprocessor(num_cols)),
        ("model", HistGradientBoostingClassifier(
            max_iter=220, learning_rate=0.05, max_leaf_nodes=24,
            min_samples_leaf=15, l2_regularization=1.0, random_state=RANDOM_STATE,
        )),
    ])
    clf.fit(X, (y > 0).astype(int))

    q10 = Pipeline([
        ("pre", make_preprocessor(num_cols)),
        ("model", HistGradientBoostingRegressor(
            loss="quantile", quantile=0.10, max_iter=260, learning_rate=0.04,
            max_leaf_nodes=20, min_samples_leaf=18, l2_regularization=1.5, random_state=RANDOM_STATE,
        )),
    ])
    q90 = Pipeline([
        ("pre", make_preprocessor(num_cols)),
        ("model", HistGradientBoostingRegressor(
            loss="quantile", quantile=0.90, max_iter=260, learning_rate=0.04,
            max_leaf_nodes=20, min_samples_leaf=18, l2_regularization=1.5, random_state=RANDOM_STATE,
        )),
    ])
    q10.fit(X.loc[pos], sc_pos)
    q90.fit(X.loc[pos], sc_pos)
    return {
        "q10": {"type": "two_stage_residual", "classifier": clf, "regressor": q10},
        "q90": {"type": "two_stage_residual", "classifier": clf, "regressor": q90},
    }


def optimize_weights(oof_mat: np.ndarray, y: np.ndarray) -> np.ndarray:
    k = oof_mat.shape[1]
    denom = float(np.abs(y).sum())

    def loss(w):
        w = np.maximum(w, 0.0)
        s = w.sum()
        if s <= 0:
            return 10.0
        w = w / s
        return float(np.abs(y - np.clip(oof_mat @ w, 0.0, None)).sum() / denom)

    res = minimize(
        loss, np.ones(k) / k, method="SLSQP",
        bounds=[(0.0, 1.0)] * k,
        constraints={"type": "eq", "fun": lambda w: np.sum(w) - 1.0},
        options={"ftol": 1e-8, "maxiter": 400},
    )
    w = np.maximum(res.x, 0.0)
    return w / w.sum()


def main() -> None:
    print("=" * 78, flush=True)
    print("STAGE 2 v3: BAGGED RESIDUALS + TWEEDIE + P10/P90 BANDS + TIME HOLDOUT", flush=True)
    print("=" * 78, flush=True)

    train_raw = pd.read_parquet(DATA_DIR / "train" / "rooftop_solar_monthly.parquet").drop_duplicates().reset_index(drop=True)
    val_raw = pd.read_parquet(DATA_DIR / "val" / "rooftop_solar_monthly.parquet")
    test_raw = pd.read_parquet(DATA_DIR / "test" / "rooftop_solar_monthly.parquet")

    X_tr_base = build_features(train_raw)
    X_va_base = build_features(val_raw)
    y_train = train_raw[TARGET_COL].to_numpy(float)
    y_val = val_raw[TARGET_COL].to_numpy(float)
    groups_tr = train_raw["cons_code"].astype(str).to_numpy()

    # Keep exact base 94 numeric features (plus test if OOF TE helps — we'll use base features for crisp generalization & zero TE shift!)
    num_cols = list(NUMERIC_FEATURES)

    # First check whether OOF geo target encoding helps HGB 2S-Residual!
    X_tr_te, X_va_te = add_oof_target_encoding(train_raw, y_train, X_tr_base, val_raw, X_va_base, groups_tr)
    te_num_cols = num_cols + [c for c in X_tr_te.columns if c.startswith("te_")]
    print(f"Base numeric: {len(num_cols)} | With OOF TE numeric: {len(te_num_cols)}", flush=True)

    gkf = GroupKFold(n_splits=5)
    folds = list(gkf.split(X_tr_base, y_train, groups_tr))

    # Compare base vs TE on 2S-Residual HGB
    def eval_fn(fn, X_use, X_ev, n_cols):
        oof = np.zeros(len(y_train), dtype=float)
        for tr_i, va_i in folds:
            m = fn(X_use.iloc[tr_i], y_train[tr_i], n_cols)
            oof[va_i] = _predict_raw(m, X_use.iloc[va_i])
        cv_m = evaluate_predictions(y_train, oof)
        full_m = fn(X_use, y_train, n_cols)
        vp = _predict_raw(full_m, X_ev)
        val_m = evaluate_predictions(y_val, vp)
        return oof, vp, cv_m, val_m, full_m

    print("\n1) Testing OOF Geo Target Encoding (sub_division/section/division)...", flush=True)
    _, _, cv_base, val_base, _ = eval_fn(lambda X, y, nc: fit_bagged_2s_residual_hgb(X, y, nc, seeds=(42,)), X_tr_base, X_va_base, num_cols)
    _, _, cv_te, val_te, _ = eval_fn(lambda X, y, nc: fit_bagged_2s_residual_hgb(X, y, nc, seeds=(42,)), X_tr_te, X_va_te, te_num_cols)
    print(f"   Base 100 feat : CV={cv_base['wape_pct']:.2f}% | Val={val_base['wape_pct']:.2f}%", flush=True)
    print(f"   +OOF Geo TE   : CV={cv_te['wape_pct']:.2f}% | Val={val_te['wape_pct']:.2f}%", flush=True)
    use_te = cv_te["wape"] < cv_base["wape"]
    print(f"   -> Keeping {'+OOF Geo TE' if use_te else 'Base 100 features (cleaner CV)'}!", flush=True)

    X_tr = X_tr_te if use_te else X_tr_base
    X_va = X_va_te if use_te else X_va_base
    use_num_cols = te_num_cols if use_te else num_cols

    # --- Train diverse v3 candidates ---
    candidates_fn = {
        "Bagged 2S-Residual HGB (5-seed)": fit_bagged_2s_residual_hgb,
        "2S-Residual ExtraTrees": fit_2s_residual_et,
        "2S-Residual GBR (Huber)": fit_2s_residual_gbr,
        "Extra Trees (Direct)": fit_et_direct,
        "Two-Stage RF (LogTarget)": fit_2s_rf_log,
        "HistGB (Poisson Loss)": fit_poisson_hgb,
        "Tweedie Regressor (p=1.5)": fit_tweedie,
    }

    print("\n2) Running 5-fold GroupKFold CV on all v3 candidates...", flush=True)
    oof_dict, val_dict, fitted_dict = {}, {}, {}
    model_results = []

    # Preserve exact baselines
    def static_100(df):
        cap = pd.to_numeric(df["sol_inst_pack"], errors="coerce").fillna(0.0).to_numpy(float)
        pstng = pd.to_datetime(df["pstng_date_new"], errors="coerce")
        net = pd.to_datetime(df["net_sol_met_date"], errors="coerce")
        return np.where((pstng >= net).fillna(False).to_numpy(), cap * 100.0, 0.0)

    train_mean = float(y_train.mean())
    for bname, b_tr, b_va, rule in [
        ("Baseline: Train Mean", np.full(len(y_train), train_mean), np.full(len(y_val), train_mean), "mean"),
        ("Baseline: Static 100/kWp", static_100(train_raw), static_100(val_raw), "100*sol_inst_pack post-meter"),
        ("Baseline: Export Only", np.clip(train_raw["tot_exp_units_kwh"].to_numpy(float), 0, None), np.clip(val_raw["tot_exp_units_kwh"].to_numpy(float), 0, None), "export"),
    ]:
        model_results.append({
            "name": bname, "kind": "baseline", "params": {"rule": rule},
            "cv_metrics": evaluate_predictions(y_train, b_tr),
            "val_metrics": evaluate_predictions(y_val, b_va),
        })

    for name, fn in candidates_fn.items():
        oof, vp, cv_m, val_m, fm = eval_fn(fn, X_tr, X_va, use_num_cols)
        oof_dict[name], val_dict[name], fitted_dict[name] = oof, vp, fm
        print(f"   {name:34s} | CV={cv_m['wape_pct']:5.2f}% MAE={cv_m['mae']:5.2f} | Val={val_m['wape_pct']:5.2f}% MAE={val_m['mae']:5.2f} R2={val_m['r2']:.3f}", flush=True)
        model_results.append({
            "name": name, "kind": "model",
            "params": {"feature_set": "v3+OOF-TE" if use_te else "v2/v3 (100 feat)"},
            "cv_metrics": cv_m, "val_metrics": val_m,
        })

    # Optimize WAPE blend strictly on OOF CV
    names = list(candidates_fn.keys())
    oof_mat = np.column_stack([oof_dict[n] for n in names])
    val_mat = np.column_stack([val_dict[n] for n in names])
    w = optimize_weights(oof_mat, y_train)
    act = [i for i, wt in enumerate(w) if wt >= 0.015]
    act_names = [names[i] for i in act]
    act_w = w[act] / w[act].sum()
    blend_oof = np.clip(oof_mat[:, act] @ act_w, 0.0, None)
    blend_val = np.clip(val_mat[:, act] @ act_w, 0.0, None)
    blend_cv = evaluate_predictions(y_train, blend_oof)
    blend_vm = evaluate_predictions(y_val, blend_val)
    blend_weights = {n: round(float(wt), 4) for n, wt in zip(act_names, act_w)}

    print(f"\n   Blend weights: {blend_weights}", flush=True)
    print(f"   {'Optimal OOF Ensemble (v3)':34s} | CV={blend_cv['wape_pct']:5.2f}% MAE={blend_cv['mae']:5.2f} | Val={blend_vm['wape_pct']:5.2f}% MAE={blend_vm['mae']:5.2f} R2={blend_vm['r2']:.3f}", flush=True)
    model_results.append({
        "name": "Optimal OOF Ensemble (v3)", "kind": "ensemble",
        "params": {"weights": blend_weights},
        "cv_metrics": blend_cv, "val_metrics": blend_vm,
    })

    # Quantile P10/P90 uncertainty coverage check on val/
    print("\n3) Training P10 & P90 quantile heads for uncertainty intervals...", flush=True)
    q_train = fit_quantile_heads(X_tr, y_train, use_num_cols)
    p10_val = np.clip(_predict_raw(q_train["q10"], X_va), 0.0, None)
    p90_val = np.clip(_predict_raw(q_train["q90"], X_va), 0.0, None)
    p10_val = np.minimum(p10_val, blend_val)
    p90_val = np.maximum(p90_val, blend_val)
    cov_80 = float(((y_val >= p10_val) & (y_val <= p90_val)).mean() * 100.0)
    pos_mask = y_val > 0
    cov_pos = float(((y_val[pos_mask] >= p10_val[pos_mask]) & (y_val[pos_mask] <= p90_val[pos_mask])).mean() * 100.0)
    print(f"   Empirical P10–P90 coverage on val/: overall={cov_80:.1f}%, active bills={cov_pos:.1f}%", flush=True)

    # Temporal holdout check: Oct 2025 – Aug 2026 -> Sep 2026 (matches Stage 1 pitch!)
    print("\n4) Running Temporal Holdout Validation (train <= Aug 2026 -> test Sep 2026)...", flush=True)
    full_lab = pd.concat([train_raw, val_raw], ignore_index=True).drop_duplicates().reset_index(drop=True)
    dt_full = pd.to_datetime(full_lab["pstng_date_new"], errors="coerce")
    sep_mask = dt_full >= pd.Timestamp("2026-09-01")
    pre_sep_raw = full_lab.loc[~sep_mask & dt_full.notna()].reset_index(drop=True)
    sep_raw = full_lab.loc[sep_mask].reset_index(drop=True)
    X_pre_sep = build_features(pre_sep_raw)
    X_sep = build_features(sep_raw)
    y_pre_sep = pre_sep_raw[TARGET_COL].to_numpy(float)
    y_sep = sep_raw[TARGET_COL].to_numpy(float)
    m_time = fit_bagged_2s_residual_hgb(X_pre_sep, y_pre_sep, num_cols, seeds=(42, 7, 101))
    pred_sep = _predict_raw(m_time, X_sep)
    time_metrics = evaluate_predictions(y_sep, pred_sep)
    print(f"   Sep 2026 Temporal Holdout ({len(sep_raw):,} rows): WAPE={time_metrics['wape_pct']:.2f}%, MAE={time_metrics['mae']:.2f} kWh, R2={time_metrics['r2']:.3f}", flush=True)

    # Compare winner vs v2 (11.74% CV)
    winner = min([r for r in model_results if r["kind"] in {"model", "ensemble"}], key=lambda r: (r["cv_metrics"]["wape"], r["cv_metrics"]["mae"]))
    print("\n" + "=" * 78)
    print(f"WINNER v3: {winner['name']}")
    print(f"  CV WAPE={winner['cv_metrics']['wape_pct']:.2f}% (v2 was 11.74%, v1 was 13.12%)")
    print(f"  Val WAPE={winner['val_metrics']['wape_pct']:.2f}% (v2 was 16.91%, v1 was 18.59%), R2={winner['val_metrics']['r2']:.3f}")
    print("=" * 78, flush=True)

    # Refit winning architecture + P10/P90 heads on ALL 936 labeled consumers!
    print("\n5) Refitting winning v3 architecture + P10/P90 on ALL 936 labeled consumers...", flush=True)
    X_full_base = build_features(full_lab)
    X_test_base = build_features(test_raw)
    y_full = full_lab[TARGET_COL].to_numpy(float)
    if use_te:
        X_full_use, _ = add_oof_target_encoding(full_lab, y_full, X_full_base, test_raw, X_test_base, full_lab["cons_code"].astype(str).to_numpy())
    else:
        X_full_use = X_full_base

    if winner["name"] == "Optimal OOF Ensemble (v3)":
        full_models = [candidates_fn[n](X_full_use, y_full, use_num_cols) for n in act_names]
        full_obj = {"type": "ensemble", "models": full_models, "weights": [float(x) for x in act_w], "model_names": act_names}
    else:
        full_obj = candidates_fn[winner["name"]](X_full_use, y_full, use_num_cols)

    q_full = fit_quantile_heads(X_full_use, y_full, use_num_cols)

    # Extract feature importances from Extra Trees (Direct)
    et_m = fitted_dict["Extra Trees (Direct)"]
    pre = et_m.named_steps["pre"]
    cat_names = list(pre.named_transformers_["cat"].named_steps["ohe"].get_feature_names_out(CATEGORICAL_FEATURES))
    all_names = list(use_num_cols) + cat_names
    imps = et_m.named_steps["model"].feature_importances_
    order = np.argsort(imps)[::-1][:20]
    top_features = [{"feature": str(all_names[i]), "importance": round(float(imps[i]), 5)} for i in order]

    # Save artifacts
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    full_bundle = {
        "model_name": winner["name"],
        "version": "v3",
        "model": full_obj,
        "q10_model": q_full["q10"],
        "q90_model": q_full["q90"],
        "uses_oof_te": use_te,
        "trained_on": f"train+val ({len(full_lab):,} rows, {full_lab['cons_code'].nunique()} consumers)",
        "numeric_features": use_num_cols,
        "categorical_features": CATEGORICAL_FEATURES,
        "target_col": TARGET_COL,
        "prediction_col": "pred_solar_gen_kwh",
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "train_rows": int(len(full_lab)),
        "train_consumers": int(full_lab["cons_code"].nunique()),
        "blend_weights": blend_weights if winner["name"] == "Optimal OOF Ensemble (v3)" else None,
        "cv_metrics": winner["cv_metrics"],
        "val_metrics": winner["val_metrics"],
        "time_holdout_sep2026": time_metrics,
        "interval_coverage": {"overall_pct": round(cov_80, 1), "active_pct": round(cov_pos, 1)},
        "top_features": top_features,
    }
    joblib.dump(full_bundle, MODEL_DIR / "best_model.joblib")

    # Save val predictions including P10/P90 & all key model columns for Replay!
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
    val_out["pred_et_res_kwh"] = np.round(val_dict["2S-Residual ExtraTrees"], 4)
    val_out["pred_gbr_res_kwh"] = np.round(val_dict["2S-Residual GBR (Huber)"], 4)
    val_out["pred_et_kwh"] = np.round(val_dict["Extra Trees (Direct)"], 4)
    val_out["pred_poisson_kwh"] = np.round(val_dict["HistGB (Poisson Loss)"], 4)
    val_out["abs_error_kwh"] = np.abs(val_out[TARGET_COL] - val_out["pred_solar_gen_kwh"])
    val_out["residual_kwh"] = val_out["pred_solar_gen_kwh"] - val_out[TARGET_COL]
    val_out.to_parquet(ARTIFACT_DIR / "val_predictions.parquet", index=False)

    # Save submission CSV (exact 1,732 distinct keys, 2 empty dates kept empty!)
    if not use_te:
        sub = predict_submission_keys(test_raw, model_bundle=full_bundle, agg="mean")
    else:
        _, X_test_te = add_oof_target_encoding(full_lab, y_full, X_full_base, test_raw, X_test_base, None)
        rp = np.clip(_predict_raw(full_obj, X_test_te), 0.0, None)
        tmp = test_raw[["cons_code", "pstng_date_new"]].copy()
        tmp["pred_solar_gen_kwh"] = rp
        grp = tmp.groupby(["cons_code", "pstng_date_new"], dropna=False, as_index=False, sort=False)["pred_solar_gen_kwh"].mean()
        grp["pred_solar_gen_kwh"] = np.clip(np.round(grp["pred_solar_gen_kwh"], 4), 0.0, None)
        dt = pd.to_datetime(grp["pstng_date_new"], errors="coerce")
        grp["pstng_date_new"] = dt.dt.strftime("%Y-%m-%d").where(dt.notna(), "")
        sub = grp[["cons_code", "pstng_date_new", "pred_solar_gen_kwh"]]

    assert len(sub) == 1732 and int((sub["pstng_date_new"] == "").sum()) == 2
    sub_path = OUTPUT_DIR / "TEAMID_S5_predictions.csv"
    sub.to_csv(sub_path, index=False, encoding="utf-8")

    # Save complete honest metrics JSON
    metrics_payload = {
        "version": "v3",
        "selected_model": winner["name"],
        "selection_criterion": "lowest 5-fold GroupKFold (cons_code) CV WAPE on train/; blend weights fit on OOF CV; final submission model + P10/P90 quantile heads refit on train+val (936 consumers)",
        "retrained_on_full_labeled": True,
        "uses_oof_geo_te": use_te,
        "feature_count": len(use_num_cols) + len(CATEGORICAL_FEATURES),
        "trained_at_utc": full_bundle["trained_at_utc"],
        "v1_comparison": {
            "v1_best_model": "Random Forest (v1, 51 features)",
            "v1_cv_wape_pct": 13.12,
            "v1_val_wape_pct": 18.59,
            "v1_val_mae": 12.19,
            "v1_val_r2": 0.845,
        },
        "v2_comparison": {
            "v2_best_model": "Optimal OOF Ensemble (v2)",
            "v2_cv_wape_pct": 11.74,
            "v2_val_wape_pct": 16.91,
            "v2_val_mae": 11.08,
            "v2_val_r2": 0.856,
        },
        "time_holdout_sep2026": {
            "split": "Oct 2025 – Aug 2026 -> Sep 2026",
            "test_rows": int(len(sep_raw)),
            "wape_pct": round(time_metrics["wape_pct"], 2),
            "mae_kwh": round(time_metrics["mae"], 2),
            "rmse_kwh": round(time_metrics["rmse"], 2),
            "r2": round(time_metrics["r2"], 3),
        },
        "interval_coverage": {
            "nominal_pct": 80.0,
            "overall_val_pct": round(cov_80, 1),
            "active_val_pct": round(cov_pos, 1),
        },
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
    print(f"\n[DONE v3] Saved model + P10/P90 heads, metrics JSON, val_predictions, and {sub_path}", flush=True)


if __name__ == "__main__":
    main()
