import altair as alt
import pandas as pd
import streamlit as st

COLORS = {
    "Ümumi": "#E6EDF7", "Biznes": "#3B82F6", "İstehlak": "#F59E0B", "İpoteka": "#A78BFA",
    "NPL məbləği": "#F87171", "Kredit portfeli": "#2DD4BF",
    "Kredit keyfiyyəti": "#F472B6", "Böyümə / maliyyələşmə": "#22D3EE", "Ümumi EWI": "#E6EDF7",
}
FALLBACK = ["#22D3EE", "#3B82F6", "#A78BFA", "#F472B6", "#F59E0B", "#34D399"]


def _long(df):
    d = df.copy()
    d.index.name = "ay"
    return d.reset_index().melt("ay", var_name="seriya", value_name="deyer")


def _color(names):
    names = list(names)
    rng = [COLORS.get(n, FALLBACK[i % len(FALLBACK)]) for i, n in enumerate(names)]
    return alt.Color("seriya:N", scale=alt.Scale(domain=names, range=rng),
                     legend=alt.Legend(title=None, orient="bottom"))


def line(df, height=340):
    tip = [alt.Tooltip("ay:T", format="%Y-%m", title="Ay"), alt.Tooltip("seriya:N", title="Seriya"),
           alt.Tooltip("deyer:Q", format=".2f", title="Dəyər")]
    chart = alt.Chart(_long(df)).mark_line(strokeWidth=2.2).encode(
        x=alt.X("ay:T", title=None, axis=alt.Axis(format="%Y", tickCount="year", labelAngle=0)),
        y=alt.Y("deyer:Q", title=None),
        color=_color(df.columns), tooltip=tip).properties(height=height)
    st.altair_chart(chart, use_container_width=True)


def bars(df, height=340):
    tip = [alt.Tooltip("ay:O", title="Ay"), alt.Tooltip("seriya:N", title="Seriya"),
           alt.Tooltip("deyer:Q", format=".2f", title="Dəyər")]
    chart = alt.Chart(_long(df)).mark_bar().encode(
        x=alt.X("ay:O", title=None, axis=alt.Axis(labelAngle=-45)),
        y=alt.Y("deyer:Q", title=None),
        color=_color(df.columns), tooltip=tip).properties(height=height)
    st.altair_chart(chart, use_container_width=True)


def fan(hist, fc, last_months=36, height=340):
    hist = hist.dropna().iloc[-last_months:]
    idx = pd.to_datetime(hist.index)
    last_ay, last_v = idx[-1], float(hist.iloc[-1])
    hd = pd.DataFrame({"ay": idx, "deyer": hist.values})
    rows = [{"ay": last_ay, "mid": last_v, "low": last_v, "high": last_v}]
    for _, r in fc.iterrows():
        rows.append({"ay": last_ay + pd.DateOffset(months=int(r.iloc[0])),
                     "mid": float(r.iloc[1]), "low": float(r.iloc[2]), "high": float(r.iloc[3])})
    fd = pd.DataFrame(rows)
    sc = alt.Scale(zero=False)
    x = alt.X("ay:T", title=None, axis=alt.Axis(format="%Y", tickCount="year", labelAngle=0))
    hist_line = alt.Chart(hd).mark_line(color="#E6EDF7", strokeWidth=2.2).encode(
        x=x, y=alt.Y("deyer:Q", title=None, scale=sc))
    band = alt.Chart(fd).mark_area(opacity=0.25, color="#2DD4BF").encode(
        x="ay:T", y=alt.Y("low:Q", title=None, scale=sc), y2="high:Q")
    mid = alt.Chart(fd).mark_line(color="#2DD4BF", strokeDash=[6, 4], strokeWidth=2).encode(
        x="ay:T", y=alt.Y("mid:Q", title=None, scale=sc))
    st.altair_chart((band + hist_line + mid).properties(height=height), use_container_width=True)
