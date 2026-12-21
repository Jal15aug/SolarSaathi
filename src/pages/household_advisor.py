"""Household Solar Advisor v2 — OERC 4-slab, 1-5 kW compare, 25-yr value, EMI & CO2."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.solar_advisor import (
    AdvisorInputs,
    build_advisor_report_html,
    build_scenario_comparison,
    calculate_solar_estimate,
)
from src.ui_theme import AMBER, EMERALD, NAVY, RED, TEAL, style_plotly

ODISHA_CIRCLES = [
    "Bhubaneswar (Circle I)",
    "Bhubaneswar (Circle II)",
    "Cuttack",
    "Paradeep",
    "Dhenkanal",
    "Other Odisha Location",
]


def render() -> None:
    st.markdown(
        '<div class="page-header"><h2>Household Solar Advisor'
        '<span class="inline-badge-est">ILLUSTRATIVE ESTIMATE · VERIFIED RULES</span></h2>'
        '<p>Compare system sizes, progressive OERC 4-slab bills, PM Surya Ghar subsidies, '
        '25-year value, loan EMI, and CEA CO₂ savings. Separate from our meter-based ML predictor.</p></div>',
        unsafe_allow_html=True,
    )

    col_in, col_out = st.columns([1.0, 2.05], gap="large")

    with col_in:
        st.markdown("### Household Inputs")
        monthly_kwh = st.number_input(
            "Monthly Electricity Usage (kWh)",
            min_value=0.0,
            max_value=5000.0,
            value=300.0,
            step=25.0,
        )
        category = st.selectbox("Consumer Category", ["Residential", "Commercial / Other"])
        if category == "Residential":
            tariff_choice = st.radio(
                "Tariff Calculation",
                ["OERC 4-Slab Domestic (₹2.90–₹6.10)", "Custom Flat Rate"],
            )
            use_oerc = tariff_choice.startswith("OERC")
        else:
            use_oerc = False

        if use_oerc:
            tariff = 0.0
            st.caption("0–50 @ ₹2.90 · 51–200 @ ₹4.70 · 201–400 @ ₹5.70 · 401+ @ ₹6.10/kWh")
        else:
            tariff = st.number_input("Electricity Tariff (₹ / kWh)", min_value=0.0, max_value=20.0, value=6.0, step=0.25)

        location = st.selectbox("Location / Circle", ODISHA_CIRCLES)
        capacity_kw = st.slider("Proposed Solar Capacity (kW)", min_value=0.5, max_value=10.0, value=3.0, step=0.5)

        with st.expander("Editable Engineering & Cost Assumptions"):
            specific_yield = st.number_input("Specific Yield (kWh / kWp / month)", min_value=60.0, max_value=180.0, value=120.0, step=5.0)
            cost_per_kw = st.number_input("Installed Cost (₹ / kW)", min_value=25_000.0, max_value=120_000.0, value=60_000.0, step=2_500.0)
            export_rate = st.number_input("Excess Export Rate (₹ / kWh, 0 = default)", min_value=0.0, max_value=15.0, value=0.0, step=0.25)
            degradation = st.slider("Panel Degradation (%/year)", min_value=0.0, max_value=1.5, value=0.5, step=0.1)
            escalation = st.slider("Tariff Escalation (%/year)", min_value=0.0, max_value=8.0, value=0.0, step=0.5)

        with st.expander("Optional Solar Loan / EMI Terms"):
            loan_rate = st.number_input("Annual Interest Rate (%)", min_value=0.0, max_value=18.0, value=7.0, step=0.25)
            loan_years = st.slider("Loan Tenure (Years)", min_value=1, max_value=10, value=5)

    inputs = AdvisorInputs(
        monthly_consumption_kwh=monthly_kwh,
        tariff_inr_per_kwh=tariff,
        location_circle=location,
        capacity_kw=capacity_kw,
        consumer_category=category,
        specific_yield_kwh_per_kw_month=specific_yield,
        system_cost_inr_per_kw=cost_per_kw,
        export_tariff_inr_per_kwh=export_rate,
        tariff_mode="oerc_slabs" if use_oerc else "flat",
        degradation_pct_per_year=degradation,
        tariff_escalation_pct_per_year=escalation,
        loan_interest_pct=loan_rate,
        loan_tenure_years=loan_years,
    )
    res = calculate_solar_estimate(inputs)
    st.session_state["advisor_result"] = res

    with col_out:
        if not res["ok"]:
            st.warning("Enter positive values for: " + ", ".join(res["missing_inputs"]))
            return

        out = res["outputs"]
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Est. Generation", f"{out['est_monthly_gen_kwh']:.0f} kWh/mo", f"{out['est_yearly_gen_kwh']:,.0f} kWh/yr")
        k2.metric("Est. Savings", f"₹{out['est_monthly_savings_inr']:,.0f}/mo", f"Bill ₹{out['bill_before_inr']:,.0f} → ₹{out['bill_after_inr']:,.0f}")
        k3.metric("PM Surya Ghar CFA", f"₹{out['central_subsidy_inr']:,.0f}", f"Net ₹{out['net_system_cost_inr']:,.0f}")
        pb_label = f"{out['payback_years']} yrs" if out["payback_years"] is not None else "N/A"
        k4.metric("Simple Payback", pb_label, f"{out['annual_co2_tonnes']:.2f} t CO₂/yr saved")

        st.markdown(
            f'<div class="stat-strip">'
            f'<strong>Rule-of-thumb size:</strong> ~{out["recommended_capacity_kw"]:.1f} kW &nbsp;|&nbsp; '
            f'<strong>25-yr net savings:</strong> ₹{out["lifetime_net_profit_25y_inr"]:,.0f} &nbsp;|&nbsp; '
            f'<strong>25-yr CO₂ avoided:</strong> {out["lifetime_co2_tonnes"]:.1f} t '
            f'(~{out["equiv_trees_per_year"]:.0f} trees/yr equiv.) &nbsp;|&nbsp; '
            f'<strong>{res["inputs"]["tariff_label"]}</strong>'
            f'</div>',
            unsafe_allow_html=True,
        )

        t_gen, t_slab, t_cmp, t_life, t_emi, t_rep = st.tabs([
            "Seasonal Profile",
            "OERC Slabs",
            "Compare 1–5 kW",
            "25-Yr Value",
            "Loan / EMI",
            "Subsidy & Report",
        ])

        with t_gen:
            mp_df = pd.DataFrame(res["monthly_profile"])
            fig_mp = go.Figure()
            fig_mp.add_bar(x=mp_df["month"], y=mp_df["est_generation_kwh"], name="Est. Generation (kWh)", marker_color=AMBER)
            fig_mp.add_scatter(
                x=mp_df["month"], y=mp_df["consumption_kwh"], mode="lines+markers",
                name="Monthly Usage (kWh)", line=dict(color=NAVY, width=2.5, dash="dash"),
            )
            style_plotly(fig_mp, height=340, title="Illustrative Monthly Generation vs Household Usage")
            fig_mp.update_yaxes(title="kWh")
            st.plotly_chart(fig_mp, width="stretch")

        with t_slab:
            if res["slab_comparison"]:
                sd = pd.DataFrame(res["slab_comparison"])
                fig_sl = go.Figure()
                fig_sl.add_bar(x=sd["slab"], y=sd["before_inr"], name="Before Solar (₹)", marker_color=NAVY)
                fig_sl.add_bar(x=sd["slab"], y=sd["after_inr"], name="After Solar (₹)", marker_color=TEAL)
                fig_sl.update_layout(barmode="group")
                style_plotly(fig_sl, height=310, title="Monthly Energy Charge by OERC Slab (Before vs After Solar)")
                fig_sl.update_yaxes(title="₹ / month")
                st.plotly_chart(fig_sl, width="stretch")
                st.dataframe(
                    sd.rename(columns={
                        "slab": "Slab", "rate_inr": "₹/kWh",
                        "before_units": "Units Before", "after_units": "Units After",
                        "before_inr": "Charge Before (₹)", "after_inr": "Charge After (₹)",
                    }),
                    width="stretch", hide_index=True,
                )
            else:
                st.info("Switch to **Residential + OERC 4-Slab Domestic** tariff mode to view progressive slab breakdowns.")

        with t_cmp:
            scen_df = pd.DataFrame(build_scenario_comparison(inputs))
            st.dataframe(scen_df, width="stretch", hide_index=True)
            fig_sc = go.Figure()
            fig_sc.add_bar(
                x=[f"{k:.1f} kW" for k in scen_df["Capacity (kW)"]],
                y=scen_df["Net Cost (₹)"],
                name="Net Cost After CFA (₹)",
                marker_color=NAVY,
            )
            fig_sc.add_scatter(
                x=[f"{k:.1f} kW" for k in scen_df["Capacity (kW)"]],
                y=scen_df["Central CFA (₹)"],
                name="Central Subsidy CFA (₹)",
                mode="lines+markers+text",
                text=[f"₹{v/1000:.0f}k" for v in scen_df["Central CFA (₹)"]],
                textposition="top center",
                line=dict(color=TEAL, width=3),
            )
            style_plotly(fig_sc, height=300, title="Why 3 kW Is the PM Surya Ghar Subsidy Sweet Spot (₹78k Cap)")
            fig_sc.update_yaxes(title="₹ (INR)")
            st.plotly_chart(fig_sc, width="stretch")

        with t_life:
            cf_df = pd.DataFrame(res["cashflow_25y"])
            fig_cf = go.Figure()
            fig_cf.add_scatter(
                x=cf_df["year"], y=cf_df["cumulative_savings_inr"],
                mode="lines", fill="tozeroy", fillcolor="rgba(13, 148, 136, 0.12)",
                name="Cumulative Savings (₹)", line=dict(color=TEAL, width=3),
            )
            fig_cf.add_scatter(
                x=cf_df["year"], y=cf_df["net_cost_inr"],
                mode="lines", name="Net Cost After CFA (₹)", line=dict(color=RED, width=2.2, dash="dash"),
            )
            style_plotly(fig_cf, height=330, title="25-Year Cumulative Savings vs Net System Cost (Illustrative)")
            fig_cf.update_xaxes(title="Years After Installation")
            fig_cf.update_yaxes(title="₹ (INR)")
            st.plotly_chart(fig_cf, width="stretch")
            st.caption(
                f"Active lifecycle assumptions: **{degradation:.1f}%/yr** panel degradation, "
                f"**{escalation:.1f}%/yr** tariff escalation. Adjust sliders in the left panel."
            )

        with t_emi:
            e1, e2, e3 = st.columns(3)
            e1.metric("Loan Principal", f"₹{out['net_system_cost_inr']:,.0f}", f"{loan_rate:.1f}% p.a. · {loan_years} yrs")
            e2.metric("Est. Monthly EMI", f"₹{out['monthly_emi_inr']:,.0f}/mo", "Illustrative reducing balance")
            net_cf = out["net_monthly_during_loan_inr"]
            e3.metric(
                "Savings − EMI",
                f"₹{net_cf:+,.0f}/mo",
                "During loan tenure" if net_cf >= 0 else "Small top-up during tenure",
            )
            fig_emi = px.bar(
                pd.DataFrame({
                    "Item": ["Est. Monthly Savings", "Est. Monthly EMI"],
                    "Amount (₹)": [out["est_monthly_savings_inr"], out["monthly_emi_inr"]],
                }),
                x="Item", y="Amount (₹)", color="Item",
                color_discrete_map={"Est. Monthly Savings": EMERALD, "Est. Monthly EMI": AMBER},
            )
            style_plotly(fig_emi, height=260, title="Monthly Bill Savings vs Illustrative Loan EMI")
            fig_emi.update_layout(showlegend=False)
            st.plotly_chart(fig_emi, width="stretch")
            st.warning("Loan rates & collateral-free eligibility vary by bank. Verify directly on the PM Surya Ghar / JanSamarth portal.")

        with t_rep:
            sub = res["subsidy_info"]
            st.markdown(f"**{sub['scheme']}** *(Verified Central Financial Assistance)*")
            st.dataframe(
                pd.DataFrame(sub["slabs"]).rename(columns={"capacity": "Residential Capacity", "cfa_inr": "Central CFA (₹)"}),
                width="stretch", hide_index=True,
            )
            st.info(
                "**6-Step Official Application Guide (Read-Only):**\n"
                "1. Register on the PM Surya Ghar portal with state, DISCOM & consumer number.\n"
                "2. Submit rooftop solar feasibility request.\n"
                "3. Install ALMM/DCR-compliant system via an empanelled vendor.\n"
                "4. Upload plant details & apply for net metering.\n"
                "5. DISCOM inspection & commissioning certificate.\n"
                "6. Enter bank details for direct CFA subsidy transfer (DBT)."
            )
            st.warning(sub["state_topup_note"])
            report_html = build_advisor_report_html(res)
            st.download_button(
                "📄 Download Printable Solar Feasibility Report (HTML)",
                data=report_html.encode("utf-8"),
                file_name=f"solar_feasibility_{capacity_kw:.1f}kw.html",
                mime="text/html",
                type="primary",
            )
            with st.expander("View All Active Assumptions & Official Sources"):
                for a in res["assumptions"]:
                    st.markdown(f"- {a}")
