"""DISCOM Analytics Dashboard v2 — anonymised insights, heatmap & anomaly queue."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.data_loader import load_combined_dataset, load_model_metrics, load_val_predictions
from src.ui_theme import AMBER, NAVY, RED, TEAL, style_plotly


def render() -> None:
    st.markdown(
        '<div class="page-header"><h2>DISCOM Analytics Dashboard'
        '<span class="inline-badge-ml">ANONYMISED UTILITY DATA</span></h2>'
        '<p>Operational insights across <code>train/</code> + <code>val/</code> (936 existing solar consumers). '
        'All consumer IDs masked as <code>Consumer-XXXX</code>; no locations fabricated.</p></div>',
        unsafe_allow_html=True,
    )

    df = load_combined_dataset()
    if df is None:
        st.error("Dataset files not found in `statement_5/`.")
        return

    circles = sorted(df["circle"].unique())
    f1, f2, f3 = st.columns([2.2, 1.2, 1.2])
    with f1:
        sel_circles = st.multiselect("Filter by Circle", circles, default=circles)
    with f2:
        split_filter = st.selectbox("Data Split", ["train + val", "train", "val"])
    with f3:
        active_only = st.checkbox("Active Solar Bills Only (`gen > 0`)", value=False)

    filtered = df[df["circle"].isin(sel_circles)].copy()
    if split_filter != "train + val":
        filtered = filtered[filtered["split"] == split_filter]
    if active_only:
        filtered = filtered[filtered["tot_sol_gen_units_kwh"] > 0]

    if filtered.empty:
        st.warning("No records match current filters.")
        return

    n_consumers = int(filtered["anon_id"].nunique())
    n_records = int(len(filtered))
    total_gen = float(filtered["tot_sol_gen_units_kwh"].sum())
    total_exp = float(filtered["tot_exp_units_kwh"].sum())
    active_rows = int((filtered["tot_sol_gen_units_kwh"] > 0).sum())
    export_ratio = (total_exp / total_gen * 100.0) if total_gen > 0 else 0.0

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Solar Consumers", f"{n_consumers:,}", f"{n_records:,} billing rows")
    k2.metric("Total Generation", f"{total_gen/1000:,.1f} MWh", f"{active_rows:,} active bills")
    k3.metric("Total Grid Export", f"{total_exp/1000:,.1f} MWh", f"{export_ratio:.1f}% exported to grid")
    self_use = max(0.0, total_gen - total_exp)
    k4.metric("Est. Self-Consumed", f"{self_use/1000:,.1f} MWh", f"{100-export_ratio:.1f}% used onsite")

    st.caption(
        "Scope note: Dataset includes **only existing rooftop-solar consumers** (mostly `DOM_OTH`, 1Ph). "
        "It contains no non-adopters—so rankings below prioritize **meter anomalies**, not fake non-adopter leads."
    )

    tab_trend, tab_heat, tab_anom, tab_geo, tab_val = st.tabs([
        "Monthly Trends",
        "Circle × Month Heatmap",
        "Meter Anomaly Queue",
        "Circle & Division Tables",
        "Validation Tracking",
    ])

    dated = filtered[filtered["pstng_date_new"].notna()].copy()

    with tab_trend:
        monthly = (
            dated.groupby("pstng_month", as_index=False)
            .agg(
                gen_kwh=("tot_sol_gen_units_kwh", "sum"),
                exp_kwh=("tot_exp_units_kwh", "sum"),
                imp_kwh=("tot_imp_units_kwh", "sum"),
                active_bills=("tot_sol_gen_units_kwh", lambda s: int((s > 0).sum())),
                total_bills=("tot_sol_gen_units_kwh", "count"),
            )
            .sort_values("pstng_month")
        )
        c1, c2 = st.columns(2)
        with c1:
            fig_m = go.Figure()
            fig_m.add_bar(x=monthly["pstng_month"], y=monthly["gen_kwh"] / 1000, name="Generation (MWh)", marker_color=AMBER)
            fig_m.add_bar(x=monthly["pstng_month"], y=monthly["exp_kwh"] / 1000, name="Grid Export (MWh)", marker_color=TEAL)
            fig_m.update_layout(barmode="group")
            style_plotly(fig_m, height=350, title="Monthly Generation vs Grid Export (MWh)")
            fig_m.update_yaxes(title="MWh")
            st.plotly_chart(fig_m, width="stretch")
        with c2:
            fig_r = go.Figure()
            fig_r.add_scatter(x=monthly["pstng_month"], y=monthly["active_bills"], mode="lines+markers", name="Active Solar Bills", line=dict(color=AMBER, width=3))
            fig_r.add_scatter(x=monthly["pstng_month"], y=monthly["total_bills"], mode="lines+markers", name="Total Bills", line=dict(color=NAVY, width=2, dash="dot"))
            style_plotly(fig_r, height=350, title="Mid-2026 Solar Rollout Surge (Bills/Month)")
            fig_r.update_yaxes(title="Bills")
            st.plotly_chart(fig_r, width="stretch")

        # Honest seasonal confounding chart for grid import
        fig_imp = go.Figure()
        fig_imp.add_scatter(
            x=monthly["pstng_month"], y=monthly["imp_kwh"] / monthly["total_bills"],
            mode="lines+markers", name="Avg Grid Import per Bill (kWh)", line=dict(color=NAVY, width=2.5),
        )
        style_plotly(fig_imp, height=270, title="Average Monthly Grid Import per Bill (Seasonal Load Context)")
        fig_imp.update_yaxes(title="kWh / bill")
        st.plotly_chart(fig_imp, width="stretch")
        st.caption(
            "Analytical honesty: Raw post-solar import (Jun–Sep summer/monsoon) appears higher than pre-solar import "
            "(Oct–May winter/spring) because **Odisha summer cooling loads** confound a naive before/after average."
        )

    with tab_heat:
        if dated.empty:
            st.info("No dated rows available.")
        else:
            piv = dated.pivot_table(
                index="circle", columns="pstng_month",
                values="tot_sol_gen_units_kwh", aggfunc="sum", fill_value=0.0,
            ) / 1000.0
            fig_hm = px.imshow(
                piv,
                labels=dict(x="Billing Month", y="Circle", color="Gen (MWh)"),
                color_continuous_scale="YlOrBr",
                aspect="auto",
                text_auto=".1f",
            )
            style_plotly(fig_hm, height=370, title="Solar Generation Heatmap — Circle × Month (MWh)")
            fig_hm.update_layout(margin=dict(t=55, b=40, l=20, r=20))
            st.plotly_chart(fig_hm, width="stretch")

    with tab_anom:
        st.markdown("#### Meter Anomaly & Field-Inspection Priority Queue *(Anonymised)*")
        st.caption(
            "Flags existing solar bills with suspicious meter patterns—helping DISCOM engineers verify "
            "generation-meter reporting lag, wiring, or net-meter sync issues **before** outreach."
        )
        a_type = st.radio(
            "Anomaly Type",
            [
                "Export > 0 kWh with Generation = 0 kWh",
                "High Generation (> 200 kWh) with Export < 1 kWh",
                "Largest ML Validation Residuals (|actual − pred|)",
            ],
            horizontal=True,
        )
        if a_type.startswith("Export"):
            sub = filtered[(filtered["tot_exp_units_kwh"] > 0) & (filtered["tot_sol_gen_units_kwh"] == 0)].copy()
            sub = sub.sort_values("tot_exp_units_kwh", ascending=False)
            disp = sub[["anon_id", "circle", "division", "pstng_month", "tot_imp_units_kwh", "tot_exp_units_kwh", "tot_sol_gen_units_kwh", "sol_inst_pack"]]
            st.metric("Flagged Bills", f"{len(disp):,}", f"{disp['anon_id'].nunique()} unique accounts")
            st.dataframe(disp.head(40), width="stretch", hide_index=True)
        elif a_type.startswith("High"):
            sub = filtered[(filtered["tot_sol_gen_units_kwh"] > 200) & (filtered["tot_exp_units_kwh"] < 1)].copy()
            sub = sub.sort_values("tot_sol_gen_units_kwh", ascending=False)
            disp = sub[["anon_id", "circle", "division", "pstng_month", "tot_imp_units_kwh", "tot_exp_units_kwh", "tot_sol_gen_units_kwh", "sol_inst_pack"]]
            st.metric("Flagged Bills", f"{len(disp):,}", f"{disp['anon_id'].nunique()} unique accounts")
            st.dataframe(disp.head(40), width="stretch", hide_index=True)
        else:
            vp = load_val_predictions()
            if vp is None:
                st.info("Validation predictions not found.")
            else:
                vp_f = vp[vp["circle"].isin(sel_circles)].copy()
                code_map = {c: f"ValConsumer-{i+1:03d}" for i, c in enumerate(vp_f["cons_code"].astype(str).unique())}
                vp_f["anon_id"] = vp_f["cons_code"].astype(str).map(code_map)
                top_r = vp_f.sort_values("abs_error_kwh", ascending=False)[
                    ["anon_id", "circle", "division", "pstng_month", "tot_imp_units_kwh", "tot_exp_units_kwh",
                     "tot_sol_gen_units_kwh", "pred_solar_gen_kwh", "abs_error_kwh"]
                ].head(30)
                st.dataframe(top_r, width="stretch", hide_index=True)

    with tab_geo:
        cir = (
            filtered.groupby("circle", as_index=False)
            .agg(
                consumers=("anon_id", "nunique"),
                bills=("anon_id", "count"),
                active_bills=("tot_sol_gen_units_kwh", lambda s: int((s > 0).sum())),
                total_gen_kwh=("tot_sol_gen_units_kwh", "sum"),
                total_exp_kwh=("tot_exp_units_kwh", "sum"),
            )
            .sort_values("total_gen_kwh", ascending=False)
        )
        cir["total_gen_kwh"] = cir["total_gen_kwh"].round(1)
        cir["total_exp_kwh"] = cir["total_exp_kwh"].round(1)
        c_l, c_r = st.columns([1.15, 1.35])
        with c_l:
            fig_c = px.bar(
                cir, x="total_gen_kwh", y="circle", orientation="h",
                color="consumers", color_continuous_scale="YlOrBr",
            )
            style_plotly(fig_c, height=310, title="Generation by Circle (kWh)")
            fig_c.update_yaxes(title="")
            st.plotly_chart(fig_c, width="stretch")
        with c_r:
            st.dataframe(cir, width="stretch", hide_index=True)
            st.download_button(
                "Download Anonymised Circle Summary (CSV)",
                data=cir.to_csv(index=False).encode("utf-8"),
                file_name="discom_circle_summary_anonymised.csv",
                mime="text/csv",
            )

        div_df = (
            filtered.groupby(["circle", "division"], as_index=False)
            .agg(
                consumers=("anon_id", "nunique"),
                active_bills=("tot_sol_gen_units_kwh", lambda s: int((s > 0).sum())),
                total_gen_kwh=("tot_sol_gen_units_kwh", lambda s: round(float(s.sum()), 1)),
                total_exp_kwh=("tot_exp_units_kwh", lambda s: round(float(s.sum()), 1)),
            )
            .sort_values("total_gen_kwh", ascending=False)
        )
        st.markdown("#### Top Divisions *(Anonymised)*")
        st.dataframe(div_df.head(15), width="stretch", hide_index=True)

        p1, p2 = st.columns(2)
        with p1:
            cat = filtered.groupby("ucrate_cat", as_index=False).agg(consumers=("anon_id", "nunique"))
            fc = px.pie(cat, values="consumers", names="ucrate_cat", hole=0.5, color_discrete_sequence=[NAVY, AMBER, TEAL, RED])
            style_plotly(fc, height=290, title="Tariff Category Mix")
            st.plotly_chart(fc, width="stretch")
        with p2:
            ph = filtered.groupby("phase_supply_type", as_index=False).agg(consumers=("anon_id", "nunique"))
            fp = px.pie(ph, values="consumers", names="phase_supply_type", hole=0.5, color_discrete_sequence=[TEAL, AMBER, NAVY])
            style_plotly(fp, height=290, title="Supply Phase Mix")
            st.plotly_chart(fp, width="stretch")

    with tab_val:
        vp = load_val_predictions()
        metrics = load_model_metrics()
        if vp is not None:
            vp_f = vp[(vp["circle"].isin(sel_circles)) & (vp["pstng_date_new"].notna())]
            if not vp_f.empty:
                vm = (
                    vp_f.groupby("pstng_month", as_index=False)
                    .agg(
                        actual_mwh=("tot_sol_gen_units_kwh", lambda s: s.sum() / 1000.0),
                        pred_mwh=("pred_solar_gen_kwh", lambda s: s.sum() / 1000.0),
                    )
                    .sort_values("pstng_month")
                )
                fig_vp = go.Figure()
                fig_vp.add_scatter(x=vm["pstng_month"], y=vm["actual_mwh"], mode="lines+markers", name="Actual (MWh)", line=dict(color=NAVY, width=3))
                fig_vp.add_scatter(x=vm["pstng_month"], y=vm["pred_mwh"], mode="lines+markers", name=f"Predicted ({metrics['selected_model']})", line=dict(color=AMBER, width=2.8, dash="dash"))
                style_plotly(fig_vp, height=350, title="Monthly Aggregate Validation: Actual vs Predicted (MWh)")
                fig_vp.update_yaxes(title="MWh")
                st.plotly_chart(fig_vp, width="stretch")
                vm["diff_pct"] = ((vm["pred_mwh"] - vm["actual_mwh"]) / vm["actual_mwh"].replace(0, float("nan")) * 100.0).round(2)
                st.dataframe(vm.round(3), width="stretch", hide_index=True)
