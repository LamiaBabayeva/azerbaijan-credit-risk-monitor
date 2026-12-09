import pandas as pd
import streamlit as st

RENAME = {
    "üfüq": "Üfüq (ay)",
    "üfüq (ay)": "Üfüq (ay)",
    "model": "Model",
    "ssenari": "Ssenari",
    "naive proqnoz": "Naive proqnoz",
    "aşağı (10%)": "Aşağı (10%)",
    "yuxarı (90%)": "Yuxarı (90%)",
    "MAE": "MAE (faiz bəndi)",
    "RMSE": "RMSE (faiz bəndi)",
}


def _new_name(c):
    c = str(c)
    if c in RENAME:
        return RENAME[c]
    if c.lower().startswith("zərbə %"):
        return "Kapitala zərbə, %" + c[len("zərbə %"):]
    return c


def _decimals(c):
    if c.startswith(("MAE", "RMSE")):
        return 3
    if c.startswith("Kapitala zərbə"):
        return 1
    return 2


def show(df, **kw):
    kw.setdefault("hide_index", True)
    if not isinstance(df, pd.DataFrame):
        return st.dataframe(df, **kw)
    d = df.copy()
    d.columns = [_new_name(c) for c in d.columns]
    fmt = {}
    for c in d.columns:
        if pd.api.types.is_float_dtype(d[c]):
            fmt[c] = "{:." + str(_decimals(c)) + "f}"
    return st.dataframe(d.style.format(fmt), **kw)
