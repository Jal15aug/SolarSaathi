"""Landing Dashboard Overview — executive jury-ready home page."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from src.data_loader import (
    load_combined_dataset,
    load_model_metrics,
    load_test_summary,
)
from src.ui_theme import AMBER, NAVY, TEAL, style_plotly


def _go(page: str) -> None:
    st.session_state["nav_page"] = page


def render() -> None:
    try:
        metrics = load_model_metrics()
    except FileNotFoundError as exc:
        st.error(str(exc))
        return

    ds = metrics["data_summary"]
    sel = metrics["selected_model"]
    best = next(m for m in metrics["models"] if m["name"] == sel)
    cv_m = best["cv_metrics"]
    val_m = best["val_metrics"]
    total_consumers = ds["train_consumers"] + ds["val_consumers"] + ds["test_consumers"]
    total_rows = ds["train_rows_raw"] + ds["val_rows"] + ds["test_rows"]
    static_m = next((m for m in metrics["models"] if "Static 100" in m["name"]), None)
    static_delta = (
        f"↓ {static_m['val_metrics']['wape_pct'] - val_m['wape_pct']:.1f} pts vs static 100/kWp"
        if static_m
        else f"MAE {val_m['mae']:.2f} kWh"
    )
    ver = metrics.get("version", "v1").upper()

    st.markdown(
        f"""
        <div class="hero-card">
            <div class="hero-badge">☀️ ODISHA ENERGY INNOVATION HACKATHON 2027 · PROBLEM STATEMENT 5</div>
            <h1>Rooftop Solar Adoption Acceleration Platform</h1>
            <p class="hero-sub">
                From raw utility billing data to trustworthy generation forecasting, verified OERC 4-slab
                household economics, anonymised DISCOM anomaly intelligence, and grounded AI guidance.
            </p>
            <div class="hero-chips">
                <span class="hero-chip">ML {ver} · {metrics.get('feature_count', 51)} Leakage-Free Features</span>
                <span class="hero-chip">Verified OERC FY 2025–26 Slabs</span>
                <span class="hero-chip">PM Surya Ghar CFA (₹78k cap)</span>
                <span class="hero-chip">CEA v22.0 CO₂ Factor</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Solar Consumers", f"{total_consumers:,}", f"{total_rows:,} billing records")
    k2.metric("CV WAPE (5-Fold Group)", f"{cv_m['wape_pct']:.2f}%", f"MAE {cv_m['mae']:.2f} kWh · {ver}")
    k3.metric("Holdout Val WAPE", f"{val_m['wape_pct']:.2f}%", static_delta)
    k4.metric("Holdout Val R²", f"{val_m['r2']:.3f}", f"Floor ~7.0% (Data Guide p. 14)")

    # Pipeline strip
    st.markdown(
        """
        <div class="pipe-strip">
            <div class="pipe-step"><div class="pnum">Step 01</div><div class="ptitle">Parquet Audit</div><div class="pdesc">11,869 bills · zero overlap</div></div>
            <div class="pipe-step"><div class="pnum">Step 02</div><div class="ptitle">Leak-Free Features</div><div class="pdesc">Energy, MRU, lags, pre-solar</div></div>
            <div class="pipe-step"><div class="pnum">Step 03</div><div class="ptitle">Ensemble ML</div><div class="pdesc">5-fold GroupKFold OOF blend</div></div>
            <div class="pipe-step"><div class="pnum">Step 04</div><div class="ptitle">OERC + CFA Rules</div><div class="pdesc">4-slab bill &amp; 25-yr value</div></div>
            <div class="pipe-step"><div class="pnum">Step 05</div><div class="ptitle">Grounded AI</div><div class="pdesc">Human-in-the-loop advisor</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Interactive mini rollout chart + quick nav modules
    st.markdown("### Explore Platform Modules")
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(
            '<div class="module-card mc-amber"><span class="module-tag tag-estimate">ADVISOR · VERIFIED RULES</span>'
            '<h3>Household Advisor</h3><p>OERC 4-slab bill savings, 1–5 kW sweet spot, 25-yr value, '
            'EMI estimate, CO₂ offset &amp; printable report.</p></div>',
            unsafe_allow_html=True,
        )
        st.button("Open Advisor →", key="cta_adv", width="stretch", on_click=_go, args=("☀️  Household Solar Advisor",))
    with m2:
        st.markdown(
            '<div class="module-card mc-teal"><span class="module-tag tag-ml">ANONYMISED DISCOM</span>'
            '<h3>DISCOM Analytics</h3><p>Circle × month heatmap, mid-2026 rollout surge, '
            'meter anomaly inspection queue &amp; val tracking.</p></div>',
            unsafe_allow_html=True,
        )
        st.button("Open DISCOM →", key="cta_dis", width="stretch", on_click=_go, args=("📊  DISCOM Analytics",))
    with m3:
        st.markdown(
            '<div class="module-card mc-indigo"><span class="module-tag tag-ai">GROUNDED GUIDANCE</span>'
            '<h3>AI Solar Assistant</h3><p>Offline-safe Q&amp;A citing live advisor values, '
            'OERC slabs, CFA caps &amp; real ML metrics.</p></div>',
            unsafe_allow_html=True,
        )
        st.button("Open Assistant →", key="cta_ai", width="stretch", on_click=_go, args=("🤖  AI Solar Assistant",))
    with m4:
        st.markdown(
            '<div class="module-card mc-navy"><span class="module-tag tag-navy">ML LEADERBOARD</span>'
            '<h3>Model Performance</h3><p>Baselines vs RF/ET/GBR/HGB/Ensemble, residual plots, '
            '~7% floor &amp; live single/batch CSV scorer.</p></div>',
            unsafe_allow_html=True,
        )
        st.button("Open Models →", key="cta_ml", width="stretch", on_click=_go, args=("📈  Model Performance",))

    st.markdown("")
    left, right = st.columns([1.45, 1.0])
    with left:
        df = load_combined_dataset()
        if df is not None:
            dated = df[df["pstng_date_new"].notna()]
            mo = (
                dated.groupby("pstng_month", as_index=False)
                .agg(
                    gen_mwh=("tot_sol_gen_units_kwh", lambda s: s.sum() / 1000.0),
                    active_bills=("tot_sol_gen_units_kwh", lambda s: int((s > 0).sum())),
                )
                .sort_values("pstng_month")
            )
            fig = go.Figure()
            fig.add_scatter(
                x=mo["pstng_month"],
                y=mo["gen_mwh"],
                mode="lines+markers",
                fill="tozeroy",
                fillcolor="rgba(217, 119, 6, 0.14)",
                line=dict(color=AMBER, width=2.8),
                marker=dict(size=7, color=NAVY),
                name="Total Solar Generation (MWh)",
            )
            style_plotly(fig, height=270, title="Observed Solar Generation Rollout (train + val, MWh/month)")
            fig.update_yaxes(title="MWh")
            st.plotly_chart(fig, width="stretch")

    with right:
        ts = load_test_summary()
        v1 = metrics.get("v1_comparison")
        st.markdown("#### Stage 2 Readiness Snapshot")
        if ts:
            st.success(
                f"**Submission Export Ready (`TEAMID_S5_predictions.csv`)**\n"
                f"- Distinct keys exported: **{ds.get('test_distinct_keys', 1732):,}** (from {ts['rows']:,} raw rows)\n"
                f"- Empty `pstng_date_new` kept empty: **{ts['empty_dates']}**\n"
                f"- Refit on full labeled data: **{'Yes (936 consumers)' if metrics.get('retrained_on_full_labeled') else 'Train only'}**\n"
                f"- Predicted range: **{ts['min_pred']:.2f} – {ts['max_pred']:.2f} kWh**"
            )
        if v1:
            st.info(
                f"**v1 → v2 Upgrade Verified**\n"
                f"- CV WAPE: **{v1['v1_cv_wape_pct']:.2f}% → {cv_m['wape_pct']:.2f}%**\n"
                f"- Val WAPE: **{v1['v1_val_wape_pct']:.2f}% → {val_m['wape_pct']:.2f}%**\n"
                f"- Val R²: **{v1['v1_val_r2']:.3f} → {val_m['r2']:.3f}**"
            )
        else:
            st.info(
                "**Strict ML vs Estimate Separation**:\n"
                "Metered generation predictions (`pred_solar_gen_kwh`) are strictly separate from "
                "prospective household advisor estimates."
            )
