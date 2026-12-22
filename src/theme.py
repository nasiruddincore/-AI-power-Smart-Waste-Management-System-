from __future__ import annotations

import streamlit as st

MULTI_COLOR_CSS = """
<style>
.stApp {
    background:
        radial-gradient(circle at 12% 16%, rgba(34, 211, 238, 0.18), transparent 36%),
        radial-gradient(circle at 86% 14%, rgba(236, 72, 153, 0.18), transparent 38%),
        radial-gradient(circle at 78% 84%, rgba(16, 185, 129, 0.16), transparent 40%),
        radial-gradient(circle at 22% 84%, rgba(245, 158, 11, 0.14), transparent 38%),
        linear-gradient(145deg, #070b14 0%, #0f172a 55%, #16102b 100%) !important;
    background-attachment: fixed !important;
}

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #090d1a 0%, #19163d 52%, #2b123b 100%) !important;
    border-right: 1px solid rgba(148, 163, 184, 0.2) !important;
}

.hero-banner {
    background: linear-gradient(120deg, #0891b2 0%, #6366f1 48%, #db2777 100%);
    padding: 22px 26px;
    border-radius: 18px;
    margin-bottom: 18px;
    box-shadow: 0 14px 32px rgba(2, 6, 23, 0.45);
    border: 1px solid rgba(255, 255, 255, 0.16);
}

.hero-banner h1 {
    margin: 0 0 6px 0;
    font-size: 1.9rem;
    color: #ffffff !important;
}

.hero-banner p {
    margin: 0;
    color: rgba(255, 255, 255, 0.92) !important;
}

div[data-testid="stMetric"] {
    background: linear-gradient(135deg, rgba(17, 28, 51, 0.94), rgba(15, 23, 42, 0.92)) !important;
    border: 1px solid rgba(129, 140, 248, 0.28) !important;
    border-top: 4px solid #22d3ee !important;
    border-radius: 14px !important;
    padding: 12px 16px !important;
}

.audit-card {
    background: rgba(15, 23, 42, 0.85);
    border: 1px solid rgba(148, 163, 184, 0.25);
    border-left: 5px solid #f59e0b;
    border-radius: 14px;
    padding: 14px 16px;
    margin-bottom: 10px;
}

.audit-card.ok {
    border-left-color: #10b981;
}

.audit-card.crit {
    border-left-color: #f43f5e;
}
</style>
"""


def apply_theme() -> None:
    st.markdown(MULTI_COLOR_CSS, unsafe_allow_html=True)