"""Shared presentation components for the AIRWISE Streamlit dashboard."""

import streamlit as st


def apply_dashboard_style():
    st.markdown("""
    <style>
    :root { --forest: #174c39; --sage: #547764; --ink: #202d27; --muted: #53665c; }
    .stApp { background: #f6f7f2; color: var(--ink); }
    [data-testid="stHeader"] { background: #f6f7f2; }
    [data-testid="stSidebar"] { background: #e8eee5; border-right: 1px solid #d4ded1; }
    [data-testid="stSidebar"] h2 { font-size: 1.2rem; color: var(--forest); }
    [data-testid="stMainBlockContainer"] { max-width: 1450px; padding-top: 2.1rem; }
    h1, h2, h3 { color: var(--forest); letter-spacing: -0.035em; }
    [data-testid="stMetric"] {
        background: #ffffff; border: 1px solid #d7e1d6;
        border-radius: 16px; padding: 1rem 1.15rem;
    }
    [data-testid="stMetricLabel"] { color: var(--muted); }
    [data-testid="stMetricValue"] { color: var(--forest); }
    [data-testid="stTabs"] [role="tablist"] { gap: 1.25rem; border-bottom: 1px solid #d5dfd4; }
    [data-testid="stTabs"] [role="tab"] { color: var(--muted); padding: .7rem .2rem; }
    [data-testid="stTabs"] [role="tab"][aria-selected="true"] { color: var(--forest); }
    [data-testid="stTabs"] [data-baseweb="tab-highlight"] { background: var(--forest); }
    [data-testid="stExpander"] { background: white; border: 1px solid #d7e1d6; border-radius: 12px; }
    [data-testid="stButton"] button, [data-testid="stDownloadButton"] button {
        border-radius: 10px; border-color: #a9bcaa; color: var(--forest);
    }
    .airwise-hero {
        background: linear-gradient(115deg, #173f30 0%, #28583e 72%, #3d6849 100%);
        color: #f5f7ed; border-radius: 22px; padding: 1.7rem 2rem;
        margin-bottom: .4rem; border: 1px solid #31583e;
    }
    .airwise-kicker { font-size: .72rem; font-weight: 650; letter-spacing: .18em; color: #d1e3c9; }
    .airwise-hero h1 { color: #fff; font-size: clamp(2rem, 4vw, 3.3rem);
        margin: .35rem 0 .1rem; line-height: 1.15; }
    .airwise-hero p { color: #e0eadd; margin: .45rem 0 0; font-size: 1.02rem; max-width: 760px; }
    .airwise-section { color: #547764; font-size: .72rem; letter-spacing: .13em;
        font-weight: 650; text-transform: uppercase; margin: .4rem 0; }
    @media (max-width: 650px) {
        .airwise-hero { padding: 1.2rem; border-radius: 14px; }
        [data-testid="stTabs"] [role="tablist"] { gap: .6rem; overflow-x: auto; }
    }
    </style>
    """, unsafe_allow_html=True)


def render_hero():
    st.markdown("""
    <div class="airwise-hero">
      <div class="airwise-kicker">AIRWISE &nbsp; / &nbsp; NEPAL · SCHOOL INTELLIGENCE</div>
      <h1>Air quality, in context.</h1>
      <p>Making Air Quality Intelligence Useful for Schools.</p>
      <p>Explore city air-quality information, compare regional trends and prepare informed staff discussions.</p>
    </div>
    """, unsafe_allow_html=True)
