"""AI Solar Guidance Assistant v2 — grounded Q&A with smart prompts."""

from __future__ import annotations

import streamlit as st

from src.ai_assistant import answer_question, has_llm_key
from src.data_loader import load_model_metrics

QUICK_PROMPTS = [
    "Explain my estimated monthly savings and payback period.",
    "What PM Surya Ghar subsidy am I eligible for?",
    "Explain Odisha's OERC 4-slab domestic tariff.",
    "How much CO₂ will my solar system avoid?",
    "Estimate my monthly EMI for a solar loan.",
    "How accurate is the v2 ML model vs the 7% floor?",
]


def render() -> None:
    st.markdown(
        '<div class="page-header"><h2>AI Solar Guidance Assistant'
        '<span class="inline-badge-ml">GROUNDED · READ-ONLY</span></h2>'
        '<p>Explains live Household Advisor calculations, real ML metrics, PM Surya Ghar CFA, '
        'OERC FY 2025–26 slabs, and CEA v22.0 CO₂ savings—zero fabricated numbers.</p></div>',
        unsafe_allow_html=True,
    )

    try:
        metrics = load_model_metrics()
    except FileNotFoundError:
        metrics = None

    advisor_result = st.session_state.get("advisor_result")

    c1, c2 = st.columns([1.15, 1.85])
    with c1:
        if has_llm_key():
            st.success("Mode: **LLM API Connected** (via `OPENAI_API_KEY`, strictly grounded)")
        else:
            st.info("Mode: **Safe Grounded Mode** (offline · deterministic verified rules)")
    with c2:
        if advisor_result and advisor_result.get("ok"):
            inp = advisor_result["inputs"]
            st.success(
                f"Active Advisor Context: **{inp['monthly_consumption_kwh']:.0f} kWh/mo** · "
                f"**{inp['capacity_kw']:.1f} kW** · **{inp['tariff_label']}**"
            )
        else:
            st.warning("Open **Household Solar Advisor** first to load personalized savings, EMI, and CO₂ numbers.")

    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = [{
            "role": "assistant",
            "content": (
                "Hello! I'm your **read-only solar guidance assistant**. I answer strictly from "
                "your session calculations, real experiment metrics, and verified Indian/Odisha rules. "
                "Pick any quick question below or type your own."
            ),
            "mode": "Ready · Grounded",
        }]

    st.markdown("##### Quick Questions")
    q_cols = st.columns(3)
    clicked_prompt = None
    for idx, prompt in enumerate(QUICK_PROMPTS):
        with q_cols[idx % 3]:
            if st.button(prompt, key=f"qp_{idx}", width="stretch"):
                clicked_prompt = prompt

    st.markdown("---")
    for msg in st.session_state["chat_history"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant" and msg.get("mode"):
                st.caption(msg["mode"])

    user_input = st.chat_input("Ask about savings, OERC slabs, subsidy, sizing, EMI, CO₂, or ML accuracy...")
    active_q = clicked_prompt or user_input

    if active_q:
        st.session_state["chat_history"].append({"role": "user", "content": active_q})
        reply, mode_label = answer_question(active_q, advisor_result=advisor_result, model_metrics=metrics)
        st.session_state["chat_history"].append({"role": "assistant", "content": reply, "mode": mode_label})
        st.rerun()

    if len(st.session_state["chat_history"]) > 1:
        if st.button("Clear conversation"):
            st.session_state.pop("chat_history", None)
            st.rerun()
