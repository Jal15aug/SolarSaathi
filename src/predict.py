"""Reusable inference helpers for rooftop solar generation prediction."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from src.features import build_features

DEFAULT_MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "best_model.joblib"


def load_model_bundle(model_path: str | Path = DEFAULT_MODEL_PATH) -> dict[str, Any]:
    """Load the saved model bundle (pipeline + metadata)."""
    path = Path(model_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Saved model not found at {path}. Run scripts/train_model.py first."
        )
    return joblib.load(path)


def _predict_raw(model_obj: Any, X: pd.DataFrame) -> np.ndarray:
    """Predict from standard, two-stage, residual, log-target, or ensemble bundles."""
    if isinstance(model_obj, dict):
        mtype = model_obj.get("type")
        if mtype == "two_stage":
            p_pos = model_obj["classifier"].predict_proba(X)[:, 1]
            y_pos = np.clip(model_obj["regressor"].predict(X), 0.0, None)
            return np.clip(p_pos * y_pos, 0.0, None)
        if mtype == "two_stage_log":
            p_pos = model_obj["classifier"].predict_proba(X)[:, 1]
            y_pos = np.clip(np.expm1(model_obj["regressor"].predict(X)), 0.0, None)
            return np.clip(p_pos * y_pos, 0.0, None)
        if mtype == "two_stage_residual":
            p_pos = model_obj["classifier"].predict_proba(X)[:, 1]
            exp_vals = np.clip(X["tot_exp_units_kwh"].to_numpy(dtype=float), 0.0, None)
            self_cons = np.clip(model_obj["regressor"].predict(X), -50.0, None)
            gen_pos = np.clip(exp_vals + self_cons, 0.0, None)
            return np.clip(p_pos * gen_pos, 0.0, None)
        if mtype == "direct_residual":
            exp_vals = np.clip(X["tot_exp_units_kwh"].to_numpy(dtype=float), 0.0, None)
            pred_res = model_obj["regressor"].predict(X)
            return np.clip(exp_vals + pred_res, 0.0, None)
        if mtype == "ensemble":
            total = np.zeros(len(X), dtype=float)
            for sub_model, w in zip(model_obj["models"], model_obj["weights"]):
                total += float(w) * _predict_raw(sub_model, X)
            return np.clip(total, 0.0, None)
    return np.clip(np.asarray(model_obj.predict(X), dtype=float), 0.0, None)


def predict_generation(
    df: pd.DataFrame,
    model_bundle: dict[str, Any] | None = None,
    model_path: str | Path = DEFAULT_MODEL_PATH,
) -> pd.DataFrame:
    """Predict billing-period solar generation (kWh) for new records.

    Returns a copy of key columns (`cons_code`, `pstng_date_new` — preserving
    empty/NaT dates untouched) plus `pred_solar_gen_kwh` clipped >= 0.
    """
    if model_bundle is None:
        model_bundle = load_model_bundle(model_path)

    X = build_features(df)
    preds = _predict_raw(model_bundle["model"], X)
    preds = np.clip(np.round(preds, 4), 0.0, None)

    result = pd.DataFrame(index=df.index)
    if "cons_code" in df.columns:
        result["cons_code"] = df["cons_code"]
    if "pstng_date_new" in df.columns:
        # Preserve NaT exactly as provided
        result["pstng_date_new"] = df["pstng_date_new"]
    result["pred_solar_gen_kwh"] = preds
    return result


def predict_submission_keys(
    df: pd.DataFrame,
    model_bundle: dict[str, Any] | None = None,
    model_path: str | Path = DEFAULT_MODEL_PATH,
    agg: str = "mean",
) -> pd.DataFrame:
    """Predict and aggregate to ONE row per distinct (cons_code, pstng_date_new) key.

    Matches Data Guide p. 12 & p. 14 submission rules:
    - Exact columns: cons_code, pstng_date_new, pred_solar_gen_kwh
    - Exactly one row per distinct key (1,732 keys on official test set)
    - Keeps empty pstng_date_new (NaT) rows untouched as empty strings in CSV
    - Formats non-empty dates as YYYY-MM-DD (local IST, no timezone)
    """
    row_preds = predict_generation(df, model_bundle=model_bundle, model_path=model_path)
    if agg not in {"mean", "median", "max"}:
        raise ValueError(f"Unsupported aggregation: {agg}")

    grouped = (
        row_preds.groupby(["cons_code", "pstng_date_new"], dropna=False, as_index=False, sort=False)[
            "pred_solar_gen_kwh"
        ]
        .agg(agg)
    )
    grouped["pred_solar_gen_kwh"] = np.clip(np.round(grouped["pred_solar_gen_kwh"], 4), 0.0, None)

    # Ensure clean YYYY-MM-DD formatting while keeping NaT empty
    dt = pd.to_datetime(grouped["pstng_date_new"], errors="coerce")
    grouped["pstng_date_new"] = dt.dt.strftime("%Y-%m-%d").where(dt.notna(), "")
    return grouped[["cons_code", "pstng_date_new", "pred_solar_gen_kwh"]]

