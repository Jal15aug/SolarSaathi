"""Model Performance v2 — full leaderboard, residual diagnostics & live scoring."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.data_loader import load_model_metrics, load_val_predictions
from src.predict import load_model_bundle, predict_generation, predict_submission_keys
from src.ui_theme import AMBER, INDIGO, NAVY, RED, TEAL, style_plotly


def render() -> None:
    st.markdown(
        '<div class="page-header"><h2>Model Performance &amp; Live ML Prediction'
        '<span class="inline-badge-ml">REAL EXPERIMENTS</span></h2>'
        '<p>5-fold consumer-grouped CV (<code>train/</code>), holdout validation (<code>val/</code>), '
        'OOF-optimized ensemble blending, and full-data refit for test scoring.</p></div>',
        unsafe_allow_html=True,
    )

    try:
        metrics = load_model_metrics()
    except FileNotFoundError as exc:
        st.error(str(exc))
        return

    sel = metrics["selected_model"]
    best = next(m for m in metrics["models"] if m["name"] == sel)
    cv_m = best["cv_metrics"]
    val_m = best["val_metrics"]
    v1 = metrics.get("v1_comparison")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Winning Architecture", sel.replace(" (v2)", ""), f"{metrics.get('feature_count', 51)} features")
    cv_delta = f"↓ {v1['v1_cv_wape_pct'] - cv_m['wape_pct']:.2f} pts vs v1" if v1 else f"MAE {cv_m['mae']:.2f} kWh"
    val_delta = f"↓ {v1['v1_val_wape_pct'] - val_m['wape_pct']:.2f} pts vs v1" if v1 else f"MAE {val_m['mae']:.2f} kWh"
    c2.metric("CV WAPE (5-Fold)", f"{cv_m['wape_pct']:.2f}%", cv_delta)
    c3.metric("Holdout Val WAPE", f"{val_m['wape_pct']:.2f}%", val_delta)
    c4.metric("Val R² / MAE", f"{val_m['r2']:.3f}", f"MAE {val_m['mae']:.2f} kWh")

    if metrics.get("retrained_on_full_labeled"):
        ds = metrics["data_summary"]
        st.info(
            f"**Best-practice two-step training:** Metrics below come strictly from **train-only → holdout `val/`**. "
            f"After locking the winning architecture & blend weights from CV, the final test submission model "
            f"(`models/best_model.joblib`) was refit on **all {ds.get('full_labeled_consumers', 936):,} labeled consumers** "
            f"(`train + val`, {ds.get('full_labeled_rows', 10106):,} rows)."
        )

    t_lead, t_diag, t_feat, t_live = st.tabs([
        "Model Leaderboard",
        "Error Diagnostics",
        "Features & Blend Weights",
        "Live ML Scorer",
    ])

    with t_lead:
        rows = []
        for m in metrics["models"]:
            rows.append({
                "Model": m["name"] + (" ⭐" if m["name"] == sel else ""),
                "Type": m["kind"].title(),
                "CV WAPE (%)": round(m["cv_metrics"]["wape_pct"], 2),
                "CV MAE (kWh)": round(m["cv_metrics"]["mae"], 2),
                "Val WAPE (%)": round(m["val_metrics"]["wape_pct"], 2),
                "Val MAE (kWh)": round(m["val_metrics"]["mae"], 2),
                "Val RMSE (kWh)": round(m["val_metrics"]["rmse"], 2),
                "Val R²": round(m["val_metrics"]["r2"], 3),
            })
        comp_df = pd.DataFrame(rows)
        st.dataframe(comp_df, width="stretch", hide_index=True)

        # Bar chart of ML models + baselines
        plot_df = comp_df.melt(
            id_vars=["Model"],
            value_vars=["CV WAPE (%)", "Val WAPE (%)"],
            var_name="Split",
            value_name="WAPE (%)",
        )
        fig = px.bar(
            plot_df, x="Model", y="WAPE (%)", color="Split", barmode="group",
            color_discrete_map={"CV WAPE (%)": NAVY, "Val WAPE (%)": AMBER},
        )
        floor = metrics.get("official_wape_floor")
        if floor:
            fig.add_hline(
                y=floor["wape_pct"], line_dash="dot", line_color=RED,
                annotation_text=f"Official floor ~{floor['wape_pct']:.0f}%",
                annotation_position="top right",
            )
        style_plotly(fig, height=400, title="All Baselines & ML Models — WAPE (%) (Lower Is Better)")
        fig.update_xaxes(title="", tickangle=-22)
        st.plotly_chart(fig, width="stretch")
        if floor:
            st.caption(floor["note"])

    with t_diag:
        vp = load_val_predictions()
        if vp is None:
            st.info("Validation predictions not available.")
        else:
            avail_cols = {
                f"Winner ({sel})": "pred_solar_gen_kwh",
            }
            for label, col in [
                ("Optimal OOF Ensemble", "pred_ensemble_kwh"),
                ("Random Forest", "pred_rf_kwh"),
                ("Gradient Boosting (Huber)", "pred_gb_kwh"),
                ("Two-Stage GB", "pred_2sgb_kwh"),
                ("Two-Stage Residual (HGB)", "pred_2sres_kwh"),
            ]:
                if col in vp.columns:
                    avail_cols[label] = col

            chosen = st.radio("Inspect predictions from:", list(avail_cols.keys()), horizontal=True)
            pcol = avail_cols[chosen]
            err = (vp["tot_sol_gen_units_kwh"] - vp[pcol]).abs()
            res_signed = vp[pcol] - vp["tot_sol_gen_units_kwh"]

            d1, d2 = st.columns(2)
            with d1:
                max_val = float(max(vp["tot_sol_gen_units_kwh"].max(), vp[pcol].max())) * 1.04
                vp_p = vp.copy()
                vp_p["Group"] = vp_p["tot_exp_units_kwh"].apply(lambda x: "Export > 0 kWh" if x > 0 else "Export = 0 kWh")
                fig_sc = px.scatter(
                    vp_p, x="tot_sol_gen_units_kwh", y=pcol, color="Group",
                    color_discrete_map={"Export > 0 kWh": AMBER, "Export = 0 kWh": "#64748B"},
                    opacity=0.62,
                    labels={"tot_sol_gen_units_kwh": "Actual (kWh)", pcol: "Predicted (kWh)"},
                )
                fig_sc.add_trace(go.Scatter(x=[0, max_val], y=[0, max_val], mode="lines", line=dict(color=NAVY, dash="dash", width=1.6), name="Ideal (y = x)"))
                style_plotly(fig_sc, height=380, title=f"Actual vs Predicted — {chosen}")
                st.plotly_chart(fig_sc, width="stretch")

            with d2:
                fig_h = px.histogram(
                    x=res_signed.clip(-350, 350), nbins=60,
                    color_discrete_sequence=[TEAL],
                    labels={"x": "Residual: Predicted − Actual (kWh, clipped ±350)"},
                )
                fig_h.add_vline(x=0, line_dash="dash", line_color=RED)
                style_plotly(fig_h, height=380, title="Residual Error Distribution (Validation Set)")
                fig_h.update_yaxes(title="Rows")
                st.plotly_chart(fig_h, width="stretch")

            st.markdown("#### Honest Error Breakdown by Meter Regime (`val/`, 1,800 rows)")
            groups = [
                ("gen = 0 & exp = 0", (vp["tot_sol_gen_units_kwh"] == 0) & (vp["tot_exp_units_kwh"] == 0)),
                ("gen > 0 & exp > 0", (vp["tot_sol_gen_units_kwh"] > 0) & (vp["tot_exp_units_kwh"] > 0)),
                ("gen = 0 & exp > 0 (anomalies)", (vp["tot_sol_gen_units_kwh"] == 0) & (vp["tot_exp_units_kwh"] > 0)),
                ("gen > 0 & exp = 0 (zero-export solar)", (vp["tot_sol_gen_units_kwh"] > 0) & (vp["tot_exp_units_kwh"] == 0)),
            ]
            b_rows = []
            for label, mask in groups:
                sub = vp.loc[mask]
                se = (sub["tot_sol_gen_units_kwh"] - sub[pcol]).abs()
                b_rows.append({
                    "Regime": label,
                    "Rows": int(len(sub)),
                    "MAE (kWh)": round(float(se.mean()), 2) if len(sub) else 0.0,
                    "Total Abs Error (kWh)": round(float(se.sum()), 1) if len(sub) else 0.0,
                })
            st.dataframe(pd.DataFrame(b_rows), width="stretch", hide_index=True)

    with t_feat:
        fc1, fc2 = st.columns([1.35, 1.0])
        with fc1:
            top_feats = metrics.get("top_features", [])[:15]
            if top_feats:
                fi_df = pd.DataFrame(top_feats).sort_values("importance", ascending=True)
                fig_fi = px.bar(fi_df, x="importance", y="feature", orientation="h", color_discrete_sequence=[TEAL])
                style_plotly(fig_fi, height=430, title="Top 15 Feature Importances (Random Forest)")
                fig_fi.update_yaxes(title="")
                st.plotly_chart(fig_fi, width="stretch")
        with fc2:
            bw = metrics.get("blend_weights")
            if bw:
                bw_df = pd.DataFrame([{"Model": k, "Weight": v} for k, v in bw.items()])
                fig_bw = px.pie(bw_df, values="Weight", names="Model", hole=0.52, color_discrete_sequence=[AMBER, TEAL, NAVY, INDIGO, RED])
                style_plotly(fig_bw, height=340, title="OOF-Optimized Ensemble Weights")
                st.plotly_chart(fig_bw, width="stretch")
                st.caption("Weights fit strictly via SLSQP minimizing WAPE on 5-fold GroupKFold OOF predictions inside `train/`.")
            else:
                st.info("Single winning model selected (no blend weights).")

    with t_live:
        st.markdown("#### Single Billing Record Prediction")
        st.caption("Runs `models/best_model.joblib` via `src/predict.py`. Single-row inputs impute missing consumer history to training medians.")
        with st.form("single_ml_pred_form"):
            f1, f2, f3 = st.columns(3)
            with f1:
                imp_kwh = st.number_input("Grid Import (kWh)", min_value=0.0, value=250.0, step=10.0)
                exp_kwh = st.number_input("Grid Export (kWh)", min_value=0.0, value=140.0, step=10.0)
                sol_pack = st.number_input("SOL_INST_PACK (0 = unrecorded)", min_value=0.0, value=3.0, step=0.5)
            with f2:
                bill_load = st.number_input("Billed Load (kW)", min_value=0.1, value=2.0, step=0.5)
                sanc_load = st.number_input("Sanctioned Load (kW)", min_value=0.1, value=3.0, step=0.5)
                circle = st.selectbox("Circle", [
                    "Electrical Circle - I ,Bhubaneswar",
                    "Electrical Circle,Cuttack",
                    "Electrical Circle,Paradeep",
                    "Electrical Circle - II ,Bhubaneswar",
                    "Electrical Circle,Dhenkanal",
                ])
            with f3:
                pstng_date = st.date_input("Bill Posting Date")
                net_date = st.date_input("Net Meter Install Date")
                mru_kind = st.selectbox("MRU Route Type", ["LTSOL (Solar)", "0SPP", "NSBM", "REGULAR"])
            submitted = st.form_submit_button("Predict Generation (ML Model)", type="primary")

        if submitted:
            mru_map = {"LTSOL (Solar)": "DEMOLTSOL", "0SPP": "DEMO0SPP", "NSBM": "DEMONSBM", "REGULAR": "DEMO0001"}
            por_map = {"LTSOL (Solar)": "DEMO1SOL", "0SPP": "DEMO0SPP", "NSBM": "DEMONSBM", "REGULAR": "DEMO0001"}
            row_df = pd.DataFrame([{
                "cons_code": "DEMO_INPUT", "circle": circle, "division": "DEMO_DIV",
                "volt_lvl": 0.23, "sub_division": "DEMO_SUBDIV", "section": "DEMO_SEC",
                "ucrate_cat": "DOM_OTH", "new_kva_kw_load_md": bill_load,
                "net_sol_met_date": pd.Timestamp(net_date), "gen_sol_met_date": pd.Timestamp(net_date),
                "phase_supply_type": "1Ph", "bill_load": bill_load, "sanc_load": sanc_load,
                "sol_inst_pack": sol_pack, "mru": mru_map[mru_kind], "portion": por_map[mru_kind],
                "pstng_date_new": pd.Timestamp(pstng_date),
                "tot_imp_units_kwh": imp_kwh, "tot_imp_units_kvh": 0.0,
                "tot_exp_units_kwh": exp_kwh, "tot_exp_units_kvh": 0.0,
            }])
            try:
                bundle = load_model_bundle()
                pred_val = float(predict_generation(row_df, model_bundle=bundle)["pred_solar_gen_kwh"].iloc[0])
                st.success(f"**`pred_solar_gen_kwh` = {pred_val:.2f} kWh** *(Model: {bundle['model_name']})*")
            except Exception as exc:
                st.error(f"Prediction failed: {exc}")

        st.markdown("---")
        st.markdown("#### Batch Score New CSV (Exact Submission Format)")
        dedup = st.checkbox("Deduplicate to one row per `(cons_code, pstng_date_new)` key", value=True)
        uploaded = st.file_uploader("Upload CSV matching the Statement 5 test schema", type=["csv"])
        if uploaded is not None:
            try:
                raw = pd.read_csv(uploaded)
                req = {"cons_code", "pstng_date_new", "tot_imp_units_kwh", "tot_exp_units_kwh"}
                miss = sorted(req - set(raw.columns))
                if miss:
                    st.error(f"Missing required columns: {miss}")
                else:
                    out = predict_submission_keys(raw) if dedup else predict_generation(raw)
                    st.dataframe(out.head(20), width="stretch", hide_index=True)
                    st.download_button(
                        "Download Predictions CSV",
                        data=out.to_csv(index=False).encode("utf-8"),
                        file_name="TEAMID_S5_predictions.csv",
                        mime="text/csv",
                    )
            except Exception as exc:
                st.error(f"Could not score CSV: {exc}")
