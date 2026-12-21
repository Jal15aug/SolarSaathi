"""Leakage-free feature engineering v2 for rooftop solar monthly generation.

Strictly uses ONLY columns present in test/rooftop_solar_monthly.parquet.
Never reads target columns (tot_sol_gen_units_kwh, tot_sol_gen_units_kvh,
gross_cons_units). All consumer-level history, lags, and duplicate-key
context are computed strictly inside the provided DataFrame so zero
information crosses between train/val/test splits.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

FORBIDDEN_COLS = (
    "tot_sol_gen_units_kwh",
    "tot_sol_gen_units_kvh",
    "gross_cons_units",
)

NUMERIC_FEATURES = [
    # 1. Current bill energy readings & physics interactions
    "tot_imp_units_kwh",
    "tot_imp_units_kvh",
    "tot_exp_units_kwh",
    "tot_exp_units_kvh",
    "exp_gt_0",
    "imp_gt_0",
    "exp_tiny_pos",
    "log_exp_kwh",
    "log_imp_kwh",
    "sqrt_exp_kwh",
    "sqrt_imp_kwh",
    "exp_to_imp_ratio",
    "exp_share_of_energy",
    "energy_sum_imp_exp",
    "log_energy_sum",
    "geom_mean_imp_exp",
    "min_imp_exp",
    "net_imp_minus_exp",
    "has_imp_kvh",
    "has_exp_kvh",
    # 2. Connection, load & capacity proxies
    "volt_lvl",
    "new_kva_kw_load_md",
    "bill_load",
    "sanc_load",
    "load_ratio_bill_sanc",
    "load_diff_sanc_bill",
    "sol_inst_pack_clean",
    "sol_inst_pack_is_zero",
    "exp_per_bill_load",
    "exp_per_sanc_load",
    "imp_per_bill_load",
    "imp_per_sanc_load",
    "exp_per_sol_pack",
    "imp_per_sol_pack",
    # 3. Calendar, meter lifecycle & billing interval
    "pstng_date_missing",
    "pstng_month",
    "pstng_day",
    "pstng_dayofyear",
    "pstng_month_sin",
    "pstng_month_cos",
    "days_since_net_meter",
    "days_since_gen_meter",
    "net_minus_gen_meter_days",
    "pstng_on_or_after_net_meter",
    "pstng_on_or_after_gen_meter",
    "gen_meter_missing",
    "net_meter_missing",
    "days_since_prev_bill",
    "days_to_next_bill",
    "bill_interval_ratio_30d",
    # 4. Route / portion & duplicate-key context
    "mru_has_sol",
    "portion_has_sol",
    "is_solar_active_signal",
    "n_rows_same_cons_date",
    "is_dup_cons_date",
    "other_row_has_exp_same_date",
    "is_max_exp_same_date",
    # 5. Same-consumer non-target history (pre-solar & post-solar)
    "cons_total_bills",
    "cons_sol_bill_count",
    "cons_exp_nonzero_count",
    "cons_sol_share",
    "cons_sol_seq_num",
    "cons_presolar_count",
    "cons_presolar_imp_median",
    "cons_presolar_imp_mean",
    "cons_presolar_imp_max",
    "cons_presolar_imp_std",
    "cons_post_imp_median",
    "cons_post_imp_mean",
    "cons_post_exp_median",
    "cons_post_exp_mean",
    "cons_post_exp_std",
    "cons_imp_max",
    "cons_imp_mean",
    "cons_exp_max",
    "cons_exp_mean",
    "cons_imp_rank_pct",
    "cons_exp_rank_pct",
    "imp_drop_from_presolar",
    "net_cons_proxy_diff",
    "imp_ratio_to_presolar",
    "imp_vs_cons_post_med",
    "exp_vs_cons_post_med",
    "imp_vs_cons_max",
    "exp_vs_cons_max",
    "cons_post_imp_to_pre_ratio",
    # 6. Same-consumer temporal lags/leads (strictly non-target imp & exp)
    "prev_imp_kwh",
    "next_imp_kwh",
    "prev_exp_kwh",
    "next_exp_kwh",
    "imp_diff_prev",
    "exp_diff_prev",
    "rolling3_exp_mean",
    "rolling3_imp_mean",
]

CATEGORICAL_FEATURES = [
    "circle",
    "division",
    "ucrate_cat",
    "phase_supply_type",
    "mru_type",
    "portion_type",
]

ALL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def _classify_mru(series: pd.Series) -> pd.Series:
    s = series.fillna("").astype(str).str.upper()
    out = np.where(
        s == "",
        "NULL",
        np.where(
            s.str.contains("LTSOL"),
            "LTSOL",
            np.where(
                s.str.contains("0SPP"),
                "0SPP",
                np.where(
                    s.str.contains("NSBM"),
                    "NSBM",
                    np.where(s.str.contains("SOL"), "OTHER_SOL", "REGULAR"),
                ),
            ),
        ),
    )
    return pd.Series(out, index=series.index)


def _classify_portion(series: pd.Series) -> pd.Series:
    s = series.fillna("").astype(str).str.upper()
    out = np.where(
        s == "",
        "NULL",
        np.where(
            s.str.contains("1SOL"),
            "1SOL",
            np.where(
                s.str.contains("2SOL"),
                "2SOL",
                np.where(
                    s.str.contains("0SPP"),
                    "0SPP",
                    np.where(
                        s.str.contains("NSBM"),
                        "NSBM",
                        np.where(s.str.contains("SOL"), "OTHER_SOL", "REGULAR"),
                    ),
                ),
            ),
        ),
    )
    return pd.Series(out, index=series.index)


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Build v2 leakage-free feature matrix preserving original index & order."""
    out = pd.DataFrame(index=df.index)

    # 1. Energy readings (safe .get() fallback for minimal batch CSV uploads)
    imp = pd.to_numeric(df.get("tot_imp_units_kwh", pd.Series(0.0, index=df.index)), errors="coerce").fillna(0.0).clip(lower=0.0)
    imp_kvh = pd.to_numeric(df.get("tot_imp_units_kvh", pd.Series(0.0, index=df.index)), errors="coerce").fillna(0.0).clip(lower=0.0)
    exp = pd.to_numeric(df.get("tot_exp_units_kwh", pd.Series(0.0, index=df.index)), errors="coerce").fillna(0.0).clip(lower=0.0)
    exp_kvh = pd.to_numeric(df.get("tot_exp_units_kvh", pd.Series(0.0, index=df.index)), errors="coerce").fillna(0.0).clip(lower=0.0)

    out["tot_imp_units_kwh"] = imp
    out["tot_imp_units_kvh"] = imp_kvh
    out["tot_exp_units_kwh"] = exp
    out["tot_exp_units_kvh"] = exp_kvh
    out["exp_gt_0"] = (exp > 0).astype(float)
    out["imp_gt_0"] = (imp > 0).astype(float)
    out["exp_tiny_pos"] = ((exp > 0) & (exp < 1.0)).astype(float)
    out["log_exp_kwh"] = np.log1p(exp)
    out["log_imp_kwh"] = np.log1p(imp)
    out["sqrt_exp_kwh"] = np.sqrt(exp)
    out["sqrt_imp_kwh"] = np.sqrt(imp)
    out["exp_to_imp_ratio"] = np.where(imp > 0, np.clip(exp / imp, 0.0, 50.0), 0.0)
    esum = imp + exp
    out["energy_sum_imp_exp"] = esum
    out["log_energy_sum"] = np.log1p(esum)
    out["exp_share_of_energy"] = np.where(esum > 0, exp / esum, 0.0)
    out["geom_mean_imp_exp"] = np.sqrt(imp * exp)
    out["min_imp_exp"] = np.minimum(imp, exp)
    out["net_imp_minus_exp"] = imp - exp
    out["has_imp_kvh"] = (imp_kvh > 0).astype(float)
    out["has_exp_kvh"] = (exp_kvh > 0).astype(float)

    # 2. Connection & load (missing optional columns become NaN -> pipeline imputer)
    volt = pd.to_numeric(df.get("volt_lvl", pd.Series(np.nan, index=df.index)), errors="coerce")
    new_md = pd.to_numeric(df.get("new_kva_kw_load_md", pd.Series(np.nan, index=df.index)), errors="coerce")
    bill_load = pd.to_numeric(df.get("bill_load", pd.Series(np.nan, index=df.index)), errors="coerce")
    sanc_load = pd.to_numeric(df.get("sanc_load", pd.Series(np.nan, index=df.index)), errors="coerce")
    sol_pack = pd.to_numeric(df.get("sol_inst_pack", pd.Series(0.0, index=df.index)), errors="coerce").fillna(0.0)

    out["volt_lvl"] = volt
    out["new_kva_kw_load_md"] = new_md
    out["bill_load"] = bill_load
    out["sanc_load"] = sanc_load
    out["load_ratio_bill_sanc"] = np.where(sanc_load > 0, bill_load / sanc_load, np.nan)
    out["load_diff_sanc_bill"] = sanc_load - bill_load
    out["sol_inst_pack_is_zero"] = (sol_pack <= 0).astype(float)
    out["sol_inst_pack_clean"] = np.where(sol_pack > 0, sol_pack, np.nan)
    out["exp_per_bill_load"] = np.where(bill_load > 0, exp / bill_load, np.nan)
    out["exp_per_sanc_load"] = np.where(sanc_load > 0, exp / sanc_load, np.nan)
    out["imp_per_bill_load"] = np.where(bill_load > 0, imp / bill_load, np.nan)
    out["imp_per_sanc_load"] = np.where(sanc_load > 0, imp / sanc_load, np.nan)
    out["exp_per_sol_pack"] = np.where(sol_pack > 0, exp / sol_pack, np.nan)
    out["imp_per_sol_pack"] = np.where(sol_pack > 0, imp / sol_pack, np.nan)

    # 3. Dates & meter lifecycle
    pstng_dt = pd.to_datetime(df.get("pstng_date_new", pd.Series(pd.NaT, index=df.index)), errors="coerce")
    net_dt = pd.to_datetime(df.get("net_sol_met_date", pd.Series(pd.NaT, index=df.index)), errors="coerce")
    gen_dt = pd.to_datetime(df.get("gen_sol_met_date", pd.Series(pd.NaT, index=df.index)), errors="coerce")

    out["pstng_date_missing"] = pstng_dt.isna().astype(float)
    out["net_meter_missing"] = net_dt.isna().astype(float)
    out["gen_meter_missing"] = gen_dt.isna().astype(float)

    month = pstng_dt.dt.month
    out["pstng_month"] = month.astype(float)
    out["pstng_day"] = pstng_dt.dt.day.astype(float)
    out["pstng_dayofyear"] = pstng_dt.dt.dayofyear.astype(float)
    out["pstng_month_sin"] = np.sin(2 * np.pi * month / 12.0)
    out["pstng_month_cos"] = np.cos(2 * np.pi * month / 12.0)

    days_net = (pstng_dt - net_dt).dt.days.astype(float)
    days_gen = (pstng_dt - gen_dt).dt.days.astype(float)
    out["days_since_net_meter"] = days_net
    out["days_since_gen_meter"] = days_gen
    out["net_minus_gen_meter_days"] = (net_dt - gen_dt).dt.days.astype(float)
    out["pstng_on_or_after_net_meter"] = (days_net >= 0).astype(float)
    out["pstng_on_or_after_gen_meter"] = (days_gen >= 0).astype(float)

    # 4. Route / portion codes
    mru_raw = df["mru"] if "mru" in df.columns else pd.Series("", index=df.index)
    por_raw = df["portion"] if "portion" in df.columns else pd.Series("", index=df.index)
    mru_sol = mru_raw.fillna("").astype(str).str.contains("SOL", case=False).astype(float)
    por_sol = por_raw.fillna("").astype(str).str.contains("SOL", case=False).astype(float)
    out["mru_has_sol"] = mru_sol
    out["portion_has_sol"] = por_sol
    out["is_solar_active_signal"] = ((exp > 0) | (mru_sol > 0) | (por_sol > 0)).astype(float)

    # 5 & 6. Consumer history, duplicate keys, billing intervals & lags (strictly non-target)
    if "cons_code" in df.columns and len(df) > 1:
        cons = df["cons_code"].astype(str)
        helper = pd.DataFrame({
            "orig_idx": df.index,
            "cons": cons,
            "pstng": pstng_dt,
            "imp": imp,
            "exp": exp,
            "is_presolar": (days_net < 0) & (exp <= 0) & (mru_sol <= 0),
            "is_sol_bill": (exp > 0) | (mru_sol > 0) | (por_sol > 0),
        }, index=df.index)

        # Duplicate (cons_code, pstng_date_new) context
        key_grp = helper.groupby(["cons", "pstng"], dropna=False)
        out["n_rows_same_cons_date"] = key_grp["imp"].transform("count").astype(float)
        out["is_dup_cons_date"] = (out["n_rows_same_cons_date"] > 1).astype(float)
        key_exp_sum = key_grp["exp"].transform("sum")
        out["other_row_has_exp_same_date"] = ((key_exp_sum - exp) > 0).astype(float)
        key_exp_max = key_grp["exp"].transform("max")
        out["is_max_exp_same_date"] = (exp >= key_exp_max).astype(float)

        # Pre-solar stats
        pre_stats = (
            helper.loc[helper["is_presolar"]]
            .groupby("cons")["imp"]
            .agg(
                cons_presolar_count="count",
                cons_presolar_imp_median="median",
                cons_presolar_imp_mean="mean",
                cons_presolar_imp_max="max",
                cons_presolar_imp_std="std",
            )
        )
        # Post-solar stats (identified strictly by non-target signals)
        post_stats = (
            helper.loc[helper["is_sol_bill"]]
            .groupby("cons")
            .agg(
                cons_post_imp_median=("imp", "median"),
                cons_post_imp_mean=("imp", "mean"),
                cons_post_exp_median=("exp", "median"),
                cons_post_exp_mean=("exp", "mean"),
                cons_post_exp_std=("exp", "std"),
            )
        )
        all_stats = helper.groupby("cons").agg(
            cons_total_bills=("imp", "count"),
            cons_sol_bill_count=("is_sol_bill", "sum"),
            cons_exp_nonzero_count=("exp", lambda s: int((s > 0).sum())),
            cons_imp_max=("imp", "max"),
            cons_imp_mean=("imp", "mean"),
            cons_exp_max=("exp", "max"),
            cons_exp_mean=("exp", "mean"),
        )

        out["cons_total_bills"] = cons.map(all_stats["cons_total_bills"]).astype(float)
        out["cons_sol_bill_count"] = cons.map(all_stats["cons_sol_bill_count"]).astype(float)
        out["cons_exp_nonzero_count"] = cons.map(all_stats["cons_exp_nonzero_count"]).astype(float)
        out["cons_sol_share"] = np.where(
            out["cons_total_bills"] > 0,
            out["cons_sol_bill_count"] / out["cons_total_bills"],
            0.0,
        )
        out["cons_presolar_count"] = cons.map(pre_stats["cons_presolar_count"]).fillna(0.0).astype(float)
        out["cons_presolar_imp_median"] = cons.map(pre_stats["cons_presolar_imp_median"]).astype(float)
        out["cons_presolar_imp_mean"] = cons.map(pre_stats["cons_presolar_imp_mean"]).astype(float)
        out["cons_presolar_imp_max"] = cons.map(pre_stats["cons_presolar_imp_max"]).astype(float)
        out["cons_presolar_imp_std"] = cons.map(pre_stats["cons_presolar_imp_std"]).fillna(0.0).astype(float)

        out["cons_post_imp_median"] = cons.map(post_stats["cons_post_imp_median"]).astype(float)
        out["cons_post_imp_mean"] = cons.map(post_stats["cons_post_imp_mean"]).astype(float)
        out["cons_post_exp_median"] = cons.map(post_stats["cons_post_exp_median"]).astype(float)
        out["cons_post_exp_mean"] = cons.map(post_stats["cons_post_exp_mean"]).astype(float)
        out["cons_post_exp_std"] = cons.map(post_stats["cons_post_exp_std"]).fillna(0.0).astype(float)

        out["cons_imp_max"] = cons.map(all_stats["cons_imp_max"]).astype(float)
        out["cons_imp_mean"] = cons.map(all_stats["cons_imp_mean"]).astype(float)
        out["cons_exp_max"] = cons.map(all_stats["cons_exp_max"]).astype(float)
        out["cons_exp_mean"] = cons.map(all_stats["cons_exp_mean"]).astype(float)

        out["cons_imp_rank_pct"] = helper.groupby("cons")["imp"].rank(pct=True).astype(float)
        out["cons_exp_rank_pct"] = helper.groupby("cons")["exp"].rank(pct=True).astype(float)

        # Sorted lag/lead features per consumer
        hs = helper.sort_values(["cons", "pstng", "is_sol_bill"], na_position="first").copy()
        grp_s = hs.groupby("cons", sort=False)
        hs["days_prev"] = grp_s["pstng"].diff().dt.days.astype(float)
        hs["days_next"] = (-grp_s["pstng"].diff(-1).dt.days).astype(float)
        hs["prev_imp"] = grp_s["imp"].shift(1)
        hs["next_imp"] = grp_s["imp"].shift(-1)
        hs["prev_exp"] = grp_s["exp"].shift(1)
        hs["next_exp"] = grp_s["exp"].shift(-1)
        hs["sol_seq"] = grp_s["is_sol_bill"].cumsum() * hs["is_sol_bill"]
        hs["roll3_exp"] = grp_s["exp"].transform(lambda s: s.rolling(3, min_periods=1, center=True).mean())
        hs["roll3_imp"] = grp_s["imp"].transform(lambda s: s.rolling(3, min_periods=1, center=True).mean())
        hs = hs.set_index("orig_idx").reindex(df.index)

        out["days_since_prev_bill"] = hs["days_prev"].astype(float)
        out["days_to_next_bill"] = hs["days_next"].astype(float)
        out["bill_interval_ratio_30d"] = np.clip(hs["days_prev"].astype(float) / 30.0, 0.0, 5.0)
        out["cons_sol_seq_num"] = hs["sol_seq"].astype(float)
        out["prev_imp_kwh"] = hs["prev_imp"].astype(float)
        out["next_imp_kwh"] = hs["next_imp"].astype(float)
        out["prev_exp_kwh"] = hs["prev_exp"].astype(float)
        out["next_exp_kwh"] = hs["next_exp"].astype(float)
        out["imp_diff_prev"] = imp - out["prev_imp_kwh"]
        out["exp_diff_prev"] = exp - out["prev_exp_kwh"]
        out["rolling3_exp_mean"] = hs["roll3_exp"].astype(float)
        out["rolling3_imp_mean"] = hs["roll3_imp"].astype(float)
    else:
        # Single-row safe fallback (imputer fills NaNs)
        out["n_rows_same_cons_date"] = 1.0
        out["is_dup_cons_date"] = 0.0
        out["other_row_has_exp_same_date"] = 0.0
        out["is_max_exp_same_date"] = 1.0
        out["cons_total_bills"] = 1.0
        out["cons_sol_bill_count"] = out["is_solar_active_signal"]
        out["cons_exp_nonzero_count"] = out["exp_gt_0"]
        out["cons_sol_share"] = out["is_solar_active_signal"]
        out["cons_sol_seq_num"] = out["is_solar_active_signal"]
        out["cons_presolar_count"] = 0.0
        for col in [
            "cons_presolar_imp_median", "cons_presolar_imp_mean",
            "cons_presolar_imp_max", "cons_presolar_imp_std",
            "cons_post_imp_median", "cons_post_imp_mean",
            "cons_post_exp_median", "cons_post_exp_mean", "cons_post_exp_std",
            "cons_imp_max", "cons_imp_mean", "cons_exp_max", "cons_exp_mean",
            "cons_imp_rank_pct", "cons_exp_rank_pct",
            "days_since_prev_bill", "days_to_next_bill", "bill_interval_ratio_30d",
            "prev_imp_kwh", "next_imp_kwh", "prev_exp_kwh", "next_exp_kwh",
            "imp_diff_prev", "exp_diff_prev", "rolling3_exp_mean", "rolling3_imp_mean",
        ]:
            out[col] = np.nan

    # Relative consumer ratios
    pre_med = out["cons_presolar_imp_median"]
    post_imp_med = out["cons_post_imp_median"]
    post_exp_med = out["cons_post_exp_median"]

    out["imp_drop_from_presolar"] = pre_med - imp
    out["net_cons_proxy_diff"] = pre_med - (imp - exp)
    out["imp_ratio_to_presolar"] = np.where(pre_med > 0, imp / pre_med, np.nan)
    out["imp_vs_cons_post_med"] = np.where(post_imp_med > 0, imp / post_imp_med, np.nan)
    out["exp_vs_cons_post_med"] = np.where(post_exp_med > 0, exp / post_exp_med, np.nan)
    out["imp_vs_cons_max"] = np.where(out["cons_imp_max"] > 0, imp / out["cons_imp_max"], np.nan)
    out["exp_vs_cons_max"] = np.where(out["cons_exp_max"] > 0, exp / out["cons_exp_max"], np.nan)
    out["cons_post_imp_to_pre_ratio"] = np.where(pre_med > 0, post_imp_med / pre_med, np.nan)

    # Categorical features
    for c in ["circle", "division", "ucrate_cat", "phase_supply_type"]:
        if c in df.columns:
            out[c] = df[c].fillna("MISSING").astype(str).str.strip()
        else:
            out[c] = "MISSING"
    out["mru_type"] = _classify_mru(mru_raw)
    out["portion_type"] = _classify_portion(por_raw)

    # Replace infinities cleanly
    num_cols = out.select_dtypes(include=[np.number]).columns
    out[num_cols] = out[num_cols].replace([np.inf, -np.inf], np.nan)

    # Strict anti-leakage assertion
    leaked = set(out.columns) & set(FORBIDDEN_COLS)
    if leaked:
        raise ValueError(f"Forbidden target columns leaked into features: {leaked}")

    return out[ALL_FEATURES]
