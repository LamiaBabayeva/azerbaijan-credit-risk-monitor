import html
import re
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import report  # noqa: E402
import tools  # noqa: E402

TR = {
    "Total NPL ratio (NPL / total loans)": "Ümumi NPL əmsalı (NPL / ümumi kreditlər)",
    "NPL ratio, business loans": "NPL əmsalı, biznes kreditləri",
    "NPL ratio, consumer loans": "NPL əmsalı, istehlak kreditləri",
    "NPL ratio, mortgage loans": "NPL əmsalı, ipoteka kreditləri",
    "Total NPL amount": "Ümumi NPL məbləği",
    "Total loan portfolio": "Ümumi kredit portfeli",
    "Loan loss provisions divided by NPL (coverage)": "Kredit ehtiyatı / NPL (örtmə əmsalı)",
    "Loan portfolio growth, year over year": "Kredit portfelinin illik artımı",
    "NPL amount growth, year over year": "NPL məbləğinin illik artımı",
}


def _dates(df):
    for c in ("month", "month_end", "date"):
        if c in df.columns:
            return pd.Series(pd.to_datetime(df[c]).to_numpy())
    return pd.Series(pd.to_datetime(df.index).to_numpy())


def _months():
    try:
        df = tools._load()
    except Exception:
        p = Path(__file__).resolve().parents[1] / "data" / "monthly_panel.csv"
        df = pd.read_csv(p, index_col=0, parse_dates=True)
    d = _dates(df)
    ok = df["npl_ratio"].notna().to_numpy()
    return sorted({x.strftime("%Y-%m") for x, k in zip(d, ok) if k}, reverse=True)


def _verified(res):
    if isinstance(res, bool):
        return res, []
    if isinstance(res, tuple) and res:
        first = res[0]
        if isinstance(first, bool):
            rest = res[1] if len(res) > 1 and not isinstance(res[1], str) else []
            try:
                return first, list(rest)
            except TypeError:
                return first, []
        res = first
    if isinstance(res, dict) and "ok" in res:
        return bool(res["ok"]), list(res.get("bad", []))
    try:
        bad = list(res)
    except TypeError:
        return bool(res), []
    return len(bad) == 0, bad


def _paragraphs(text):
    parts = [p.strip() for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    if len(parts) == 1:
        parts = [p.strip() for p in text.strip().split("\n") if p.strip()]
    return parts


def _accent(p):
    bad, good = "pisləşib" in p, "yaxşılaşıb" in p
    if bad and good:
        return "#F59E0B"
    if bad:
        return "#F87171"
    if good:
        return "#2DD4BF"
    return "#475569"


def _title(p, i):
    t = p.lower()
    if t.startswith("seqment"):
        return "Seqmentlər"
    if t.startswith("ehtiyat"):
        return "Ehtiyat örtməsi"
    if t.startswith("rentabellik"):
        return "Rentabellik və struktur"
    if t.startswith("problemli"):
        return "NPL məbləği və kredit portfeli"
    return "Ümumi NPL əmsalı" if i == 0 else "Qeyd"


def _card(title, body, color):
    st.markdown(
        '<div style="background:#101827;border:1px solid rgba(255,255,255,0.08);'
        'border-left:4px solid ' + color + ';border-radius:12px;'
        'padding:14px 18px;margin-bottom:12px">'
        '<div style="font-size:0.85rem;font-weight:600;color:#8FA3BF;margin-bottom:6px">'
        + html.escape(title) + '</div>'
        '<div style="font-size:0.98rem;line-height:1.6;color:#E6EDF7">'
        + html.escape(body) + '</div></div>',
        unsafe_allow_html=True,
    )


def _facts_table(facts):
    try:
        if isinstance(facts, pd.DataFrame):
            df = facts.copy()
        elif isinstance(facts, dict):
            df = pd.DataFrame(facts).T.reset_index().rename(columns={"index": "Göstərici"})
        else:
            df = pd.DataFrame(facts)
        fn = df.map if hasattr(df, "map") else df.applymap
        df = fn(lambda v: TR.get(v, v) if isinstance(v, str) else v)
        st.dataframe(df.astype(str), hide_index=True, use_container_width=True)
    except Exception:
        st.write(facts)


def render():
    st.header("Aylıq kredit riski hesabatı")
    st.caption("Mətn şablonla qurulur, rəqəmlər kodla hesablanır və yoxlanılır.")
    try:
        months = _months()
    except Exception as e:
        st.error("Aylar siyahısı oxunmadı: " + str(e))
        return
    month = st.selectbox("Ay", months, index=0)
    facts = report.build_facts(month)
    text = report.template_report(facts)
    if isinstance(text, (list, tuple)):
        text = "\n\n".join(str(x) for x in text)
    ok, bad = _verified(report.verify(text, facts))
    if ok:
        st.success("Rəqəmlər yoxlanıb: hər rəqəm faktlarda var.")
    else:
        st.error("Faktlarda tapılmayan rəqəmlər: " + ", ".join(str(x) for x in bad))
    for i, p in enumerate(_paragraphs(text)):
        _card(_title(p, i), p, _accent(p))
    st.caption("Sol xəttin rəngi: qırmızı = pisləşmə, yaşıl = yaxşılaşma, sarı = qarışıq, boz = sabit/neytral.")
    st.download_button("Hesabatı yüklə (.txt)", text, file_name="hesabat_" + month + ".txt")
    with st.expander("Faktlar cədvəli"):
        _facts_table(facts)
