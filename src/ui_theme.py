"""Unified Design System & Plotly styling for the Odisha Solar Platform."""

from __future__ import annotations

import plotly.graph_objects as go

# Cohesive Solar CleanTech Palette
NAVY = "#0F172A"
NAVY_MID = "#1E293B"
SLATE = "#475569"
AMBER = "#D97706"
AMBER_LIGHT = "#F59E0B"
ORANGE = "#EA580C"
TEAL = "#0D9488"
INDIGO = "#4F46E5"
RED = "#DC2626"
EMERALD = "#059669"
BORDER = "#E2E8F0"

GLOBAL_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600&display=swap');

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif;
}
code, pre, .mono {
    font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
}

/* Main container spacing */
.block-container {
    padding-top: 1.25rem;
    padding-bottom: 3rem;
    max-width: 1380px;
}

/* Subtle dot-grid background on app canvas */
.stApp {
    background:
        radial-gradient(circle at 12% 8%, rgba(245, 158, 11, 0.06), transparent 34%),
        radial-gradient(circle at 88% 12%, rgba(13, 148, 136, 0.06), transparent 36%),
        #F8FAFC;
}

/* Branded sidebar */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0F172A 0%, #172554 100%);
    border-right: 1px solid rgba(255, 255, 255, 0.08);
}
section[data-testid="stSidebar"] * {
    color: #E2E8F0;
}
section[data-testid="stSidebar"] h2, section[data-testid="stSidebar"] h3 {
    color: #FFFFFF !important;
}
section[data-testid="stSidebar"] hr {
    border-color: rgba(255, 255, 255, 0.14);
}
section[data-testid="stSidebar"] div[role="radiogroup"] label {
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.07);
    border-radius: 10px;
    padding: 0.55rem 0.78rem;
    margin-bottom: 0.35rem;
    transition: all 0.18s ease;
}
section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
    background: rgba(245, 158, 11, 0.16);
    border-color: rgba(245, 158, 11, 0.45);
}
section[data-testid="stSidebar"] div[role="radiogroup"] label[data-checked="true"],
section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
    background: linear-gradient(90deg, rgba(217, 119, 6, 0.35), rgba(13, 148, 136, 0.22));
    border-color: #F59E0B;
}
section[data-testid="stSidebar"] div[role="radiogroup"] p {
    font-weight: 600 !important;
    font-size: 0.91rem !important;
}

/* Sidebar status card */
.sb-brand {
    padding: 0.3rem 0 0.75rem 0;
    border-bottom: 1px solid rgba(255, 255, 255, 0.12);
    margin-bottom: 0.85rem;
}
.sb-logo {
    display: inline-flex;
    align-items: center;
    gap: 0.55rem;
    font-size: 1.15rem;
    font-weight: 800;
    color: #FFFFFF;
    letter-spacing: -0.01em;
}
.sb-sun {
    width: 30px; height: 30px;
    border-radius: 9px;
    background: linear-gradient(135deg, #F59E0B, #EA580C);
    display: inline-flex; align-items: center; justify-content: center;
    font-size: 1rem;
    box-shadow: 0 4px 12px rgba(245, 158, 11, 0.4);
}
.sb-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.38rem;
    background: rgba(16, 185, 129, 0.16);
    border: 1px solid rgba(52, 211, 153, 0.35);
    color: #A7F3D0 !important;
    font-size: 0.71rem;
    font-weight: 700;
    padding: 0.22rem 0.55rem;
    border-radius: 999px;
    margin-top: 0.5rem;
}
.sb-dot {
    width: 7px; height: 7px;
    border-radius: 50%;
    background: #34D399;
    display: inline-block;
}
.sb-policy {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 10px;
    padding: 0.75rem 0.85rem;
    font-size: 0.78rem;
    line-height: 1.5;
    color: #CBD5E1;
}

/* Executive Hero Card */
.hero-card {
    background:
        radial-gradient(circle at 86% 24%, rgba(251, 191, 36, 0.24), transparent 38%),
        radial-gradient(circle at 75% 88%, rgba(20, 184, 166, 0.20), transparent 40%),
        linear-gradient(128deg, #0B1120 0%, #162447 56%, #7C2D12 100%);
    color: #FFFFFF;
    padding: 2.2rem 2.4rem;
    border-radius: 18px;
    margin-bottom: 1.35rem;
    border: 1px solid rgba(255, 255, 255, 0.08);
    box-shadow: 0 18px 40px rgba(15, 23, 42, 0.18);
    position: relative;
    overflow: hidden;
}
.hero-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    background: rgba(245, 158, 11, 0.18);
    color: #FDE68A;
    border: 1px solid rgba(253, 230, 138, 0.42);
    font-size: 0.71rem;
    font-weight: 700;
    letter-spacing: 0.09em;
    padding: 0.3rem 0.75rem;
    border-radius: 999px;
    margin-bottom: 0.9rem;
}
.hero-card h1 {
    color: #FFFFFF !important;
    font-size: 2.25rem;
    font-weight: 800;
    letter-spacing: -0.025em;
    margin: 0 0 0.55rem 0;
    line-height: 1.16;
    max-width: 820px;
}
.hero-sub {
    color: #E2E8F0;
    font-size: 1.01rem;
    margin: 0 0 1.2rem 0;
    max-width: 760px;
    line-height: 1.55;
}
.hero-chips {
    display: flex;
    flex-wrap: wrap;
    gap: 0.55rem;
}
.hero-chip {
    background: rgba(255, 255, 255, 0.10);
    border: 1px solid rgba(255, 255, 255, 0.18);
    color: #F8FAFC;
    font-size: 0.78rem;
    font-weight: 600;
    padding: 0.28rem 0.68rem;
    border-radius: 8px;
}

/* KPI cards (st.metric) */
div[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-top: 3px solid #D97706;
    border-radius: 14px;
    padding: 1rem 1.1rem;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.045);
    transition: transform 0.16s ease, box-shadow 0.16s ease;
}
div[data-testid="stMetric"]:hover {
    transform: translateY(-2px);
    box-shadow: 0 10px 24px rgba(15, 23, 42, 0.08);
}
div[data-testid="stMetricLabel"] p {
    font-size: 0.76rem !important;
    font-weight: 700 !important;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: #64748B !important;
}
div[data-testid="stMetricValue"] {
    font-size: 1.7rem !important;
    font-weight: 800 !important;
    color: #0F172A !important;
    letter-spacing: -0.02em;
}

/* Feature / module cards */
.module-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    padding: 1.25rem 1.3rem;
    height: 100%;
    min-height: 162px;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
    transition: transform 0.16s ease, box-shadow 0.16s ease, border-color 0.16s ease;
}
.module-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 10px 24px rgba(15, 23, 42, 0.08);
    border-color: #CBD5E1;
}
.mc-amber { border-top: 4px solid #D97706; }
.mc-teal  { border-top: 4px solid #0D9488; }
.mc-indigo { border-top: 4px solid #4F46E5; }
.mc-navy  { border-top: 4px solid #0F172A; }
.module-card h3 {
    margin: 0.55rem 0 0.4rem 0;
    font-size: 1.09rem;
    font-weight: 700;
    color: #0F172A;
}
.module-card p {
    font-size: 0.875rem;
    color: #475569;
    margin: 0;
    line-height: 1.5;
}
.module-tag {
    display: inline-block;
    font-size: 0.66rem;
    font-weight: 800;
    letter-spacing: 0.06em;
    padding: 0.2rem 0.55rem;
    border-radius: 6px;
}
.tag-estimate { background: #FEF3C7; color: #92400E; }
.tag-ml       { background: #CCFBF1; color: #115E59; }
.tag-ai       { background: #E0E7FF; color: #3730A3; }
.tag-navy     { background: #E2E8F0; color: #1E293B; }

/* Page headers */
.page-header {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-left: 5px solid #D97706;
    border-radius: 14px;
    padding: 1.15rem 1.4rem;
    margin-bottom: 1.15rem;
    box-shadow: 0 3px 12px rgba(15, 23, 42, 0.035);
}
.page-header h2 {
    margin: 0 0 0.2rem 0;
    font-size: 1.55rem;
    font-weight: 800;
    color: #0F172A;
    letter-spacing: -0.02em;
}
.page-header p {
    margin: 0;
    color: #475569;
    font-size: 0.92rem;
}
.inline-badge-est {
    display: inline-block;
    background: #FEF3C7;
    color: #92400E;
    border: 1px solid #FDE68A;
    font-size: 0.69rem;
    font-weight: 800;
    padding: 0.16rem 0.55rem;
    border-radius: 999px;
    vertical-align: middle;
    margin-left: 0.45rem;
    letter-spacing: 0.04em;
}
.inline-badge-ml {
    display: inline-block;
    background: #CCFBF1;
    color: #115E59;
    border: 1px solid #99F6E4;
    font-size: 0.69rem;
    font-weight: 800;
    padding: 0.16rem 0.55rem;
    border-radius: 999px;
    vertical-align: middle;
    margin-left: 0.45rem;
    letter-spacing: 0.04em;
}

/* Pipeline step strip */
.pipe-strip {
    display: flex;
    align-items: stretch;
    gap: 0.5rem;
    margin: 0.7rem 0 1.2rem 0;
    flex-wrap: wrap;
}
.pipe-step {
    flex: 1;
    min-width: 140px;
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 0.75rem 0.85rem;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.03);
}
.pipe-step .pnum {
    font-size: 0.66rem;
    font-weight: 800;
    color: #D97706;
    letter-spacing: 0.07em;
    text-transform: uppercase;
}
.pipe-step .ptitle {
    font-size: 0.88rem;
    font-weight: 700;
    color: #0F172A;
    margin: 0.12rem 0;
}
.pipe-step .pdesc {
    font-size: 0.76rem;
    color: #64748B;
}

/* Polished tabs */
button[data-baseweb="tab"] {
    font-weight: 600 !important;
    font-size: 0.9rem !important;
    padding: 0.5rem 1rem !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: #B45309 !important;
}

/* Soft info/card wrapper */
.stat-strip {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 0.85rem 1.1rem;
    margin: 0.5rem 0 1rem 0;
    font-size: 0.88rem;
    color: #334155;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.025);
}

/* Footer */
.app-footer {
    margin-top: 2.5rem;
    padding-top: 1rem;
    border-top: 1px solid #E2E8F0;
    font-size: 0.79rem;
    color: #64748B;
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 0.5rem;
}
</style>
"""


def style_plotly(fig: go.Figure, height: int = 360, title: str | None = None) -> go.Figure:
    """Apply consistent, crisp, publication-grade styling to every Plotly figure."""
    layout_kwargs: dict = dict(
        height=height,
        font=dict(family="Plus Jakarta Sans, Segoe UI, sans-serif", size=12, color=NAVY),
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        margin=dict(t=52 if title else 28, b=36, l=42, r=20),
        xaxis=dict(showgrid=False, linecolor="#CBD5E1", zeroline=False),
        yaxis=dict(gridcolor="#F1F5F9", linecolor="#E2E8F0", zeroline=False),
        hoverlabel=dict(bgcolor=NAVY, font_color="#FFFFFF", font_size=12, bordercolor=NAVY),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            bgcolor="rgba(255,255,255,0)",
            font=dict(size=11.5),
        ),
    )
    if title is not None:
        layout_kwargs["title"] = dict(
            text=title,
            font=dict(size=14.5, color=NAVY),
            x=0.01,
            xanchor="left",
        )
    fig.update_layout(**layout_kwargs)
    return fig
