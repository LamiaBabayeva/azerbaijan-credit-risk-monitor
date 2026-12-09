import streamlit as st

CSS = """
<style>
:root { --card:#131C2E; --line:#22304D; --accent:#2DD4BF; --muted:#8FA3C4; }
.block-container { padding-top: 2.2rem; max-width: 1280px; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"] { display: none; }
h1 { font-weight: 800; letter-spacing: -0.5px;
     background: linear-gradient(90deg, #E6EDF7 30%, #2DD4BF 100%);
     -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
[data-testid="stMetric"] { background: var(--card); border: 1px solid var(--line);
     border-radius: 14px; padding: 14px 18px; }
[data-testid="stMetricLabel"] { color: var(--muted); }
[data-testid="stMetricValue"] { color: #E6EDF7; font-weight: 700; }
button[data-baseweb="tab"] { font-weight: 600; }
[data-testid="stAlert"] { border-radius: 12px; border: 1px solid var(--line); }
[data-testid="stSidebar"] { background: #0E1626; border-right: 1px solid var(--line); }
[data-testid="stSidebar"] [data-testid="stAlert"] { background: #1A2338; border: 1px solid #2B3A5C; }
[data-testid="stExpander"] { background: var(--card); border: 1px solid var(--line); border-radius: 12px; }
</style>
"""


def apply():
    st.markdown(CSS, unsafe_allow_html=True)
