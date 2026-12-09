import sys
from pathlib import Path

import pandas as pd
import streamlit as st

_SRC = Path(__file__).resolve().parent.parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))
import report
import tools


@st.cache_data
def _months():
    s = tools._load()["npl_ratio"].dropna()
    return list(s.index)[::-1]


@st.cache_data
def _facts(month):
    return report.build_facts(month)


def render():
    st.subheader("Aylıq kredit riski hesabatı")
    st.caption("Mətn şablonla qurulur, rəqəmlər kodla hesablanır və yoxlanılır.")
    month = st.selectbox("Ay", _months(), index=0)
    facts = _facts(month)
    if "error" in facts:
        st.error(facts["error"])
        return
    text = report.template_report(facts)
    bad = report.verify(text, facts)
    ok_msg = "Rəqəmlər yoxlanıb: hər rəqəm faktlarda var."
    if bad:
        st.warning("Yoxlamadan keçməyən rəqəmlər: " + ", ".join(bad))
    else:
        st.success(ok_msg)
    for para in text.split("\n\n"):
        st.write(para)
    fname = "kredit_riski_hesabati_%s.txt" % month
    st.download_button("Hesabatı yüklə (.txt)", text, file_name=fname)
    with st.expander("Faktlar cədvəli"):
        rows = []
        for ind in facts["snapshot"]["indicators"]:
            a = ind.get("vs_previous_month")
            b = ind.get("vs_year_ago")
            rows.append({
                "Göstərici": ind["description"],
                "Dəyər": "%s %s" % (ind["value"], ind["unit"]),
                "Ayla": a["az"] if a else "",
                "İllə": b["az"] if b else "",
            })
        st.dataframe(pd.DataFrame(rows), hide_index=True)
