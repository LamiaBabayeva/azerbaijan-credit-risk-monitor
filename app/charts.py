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
