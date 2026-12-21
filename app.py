"""Odisha Rooftop Solar Adoption Acceleration Platform — main Streamlit app."""

from __future__ import annotations

import streamlit as st

from src.data_loader import load_model_metrics
from src.pages import (
    ai_assistant_page,
    discom_analytics,
    household_advisor,
    landing,
    model_performance,
)
from src.ui_theme import GLOBAL_CSS

st.set_page_config(
    page_title="Odisha Rooftop Solar Platform · The Blackouts",
    page_icon="☀️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(GLOBAL_CSS, unsafe_allow_html=True)

PAGES = {
    "🏠  Dashboard Overview": landing.render,
    "☀️  Household Solar Advisor": household_advisor.render,
    "📊  DISCOM Analytics": discom_analytics.render,
    "🤖  AI Solar Assistant": ai_assistant_page.render,
    "📈  Model Performance": model_performance.render,
}
PAGE_KEYS = list(PAGES.keys())

if "nav_page" not in st.session_state or st.session_state["nav_page"] not in PAGES:
    st.session_state["nav_page"] = PAGE_KEYS[0]

# Fetch compact status pill for sidebar
try:
    _m = load_model_metrics()
    _ver = _m.get("version", "v1").upper()
    _sel = _m.get("selected_model", "ML")
    _best = next((x for x in _m.get("models", []) if x["name"] == _sel), None)
    _pill_text = f"MODEL {_ver} · CV {_best['cv_metrics']['wape_pct']:.1f}% WAPE" if _best else f"MODEL {_ver} READY"
except Exception:
    _pill_text = "MODEL STATUS UNKNOWN"

with st.sidebar:
    st.markdown(
        f"""
        <div class="sb-brand">
            <div class="sb-logo">
                <span class="sb-sun">☀️</span>
                <span>Odisha Solar AI</span>
            </div>
            <div style="font-size:0.78rem;color:#94A3B8;margin-top:0.25rem;">
                Problem 5 · Team The Blackouts
            </div>
            <div class="sb-pill"><span class="sb-dot"></span>{_pill_text}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    selection = st.radio(
        "Navigate",
        PAGE_KEYS,
        key="nav_page",
        label_visibility="collapsed",
    )

    st.markdown("---")
    st.markdown(
        """
        <div class="sb-policy">
            <strong style="color:#F8FAFC;">Transparency &amp; Privacy</strong><br/>
            • Utility data kept strictly local<br/>
            • Consumer IDs anonymised in UI<br/>
            • ML outputs ≠ Advisor estimates<br/>
            • Zero API keys stored in code
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption("Adani University · PanIIT Hackathon 2027")

PAGES[selection]()

st.markdown(
    """
    <div class="app-footer">
        <span><strong>The Blackouts</strong> · Adani University · Odisha Energy Innovation Hackathon 2027 (Problem 5)</span>
        <span>All ML metrics from real experiments · Verified OERC FY 2025–26, PM Surya Ghar CFA &amp; CEA v22.0</span>
    </div>
    """,
    unsafe_allow_html=True,
)
