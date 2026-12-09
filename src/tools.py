"""Data tools. The LLM never computes numbers itself: it calls these functions.
Every function returns a plain dict with value, unit, month and source, or {"error": ...}."""
from pathlib import Path
import pandas as pd

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "monthly_panel.csv"
SOURCE = "CBAR Statistical Bulletin (data/monthly_panel.csv)"

# name -> (description, kind). kind: ratio (stored as fraction, shown in %), amount (mln AZN), multiple (x)
METRICS = {
    "npl_ratio": ("Total NPL ratio (NPL / total loans)", "ratio"),
    "npl_ratio_business": ("NPL ratio, business loans", "ratio"),
    "npl_ratio_consumer": ("NPL ratio, consumer loans", "ratio"),
    "npl_ratio_mortgage": ("NPL ratio, mortgage loans", "ratio"),
    "npl_total": ("Total NPL amount", "amount"),
    "npl_business": ("NPL amount, business loans", "amount"),
    "npl_consumer": ("NPL amount, consumer loans", "amount"),
    "npl_mortgage": ("NPL amount, mortgage loans", "amount"),
    "loans_total": ("Total loan portfolio", "amount"),
    "loans_business": ("Business loan portfolio", "amount"),
    "loans_consumer": ("Consumer loan portfolio", "amount"),
    "loans_mortgage": ("Mortgage loan portfolio", "amount"),
    "provision_coverage": ("Loan loss provisions divided by NPL (coverage)", "multiple"),
    "loan_growth_yoy": ("Loan portfolio growth, year over year", "ratio"),
    "loan_growth_mom": ("Loan portfolio growth, month over month", "ratio"),
    "npl_growth_yoy": ("NPL amount growth, year over year", "ratio"),
    "bs_total_assets": ("Banking sector total assets", "amount"),
    "bs_total_deposits": ("Banking sector total deposits", "amount"),
    "bs_total_capital": ("Banking sector total capital", "amount"),
    "pl_net_profit_month": ("Banking sector net profit in the month", "amount"),
}

_df = None


def _load():
    global _df
    if _df is None:
        df = pd.read_csv(DATA_PATH, parse_dates=["month_end"])
        df["ym"] = df["month_end"].dt.to_period("M").astype(str)
        _df = df.set_index("ym")
    return _df


def _err(msg):
    return {"error": msg}


def _check_metric(metric):
    if metric not in METRICS:
        return _err("Unknown metric '%s'. Call list_metrics() to see valid names." % metric)
    return None


def _fmt(value, kind):
    if kind == "ratio":
        return round(float(value) * 100, 3), "%"
    if kind == "multiple":
        return round(float(value), 3), "x"
    return round(float(value), 2), "mln AZN"


def list_metrics():
    df = _load()
    out = []
    for name, (desc, kind) in METRICS.items():
        s = df[name].dropna()
        unit = _fmt(1, kind)[1]
        out.append({
            "metric": name, "description": desc, "unit": unit,
            "first_month": s.index[0] if len(s) else None,
            "last_month": s.index[-1] if len(s) else None,
        })
    return out


def get_metric(metric, month="latest"):
    e = _check_metric(metric)
    if e:
        return e
    df = _load()
    s = df[metric].dropna()
    if month == "latest":
        if s.empty:
            return _err("No data for %s." % metric)
        m = s.index[-1]
    else:
        m = str(month)[:7]
    if m not in df.index:
        return _err("No row for month '%s'. Data covers %s to %s." % (month, df.index[0], df.index[-1]))
    v = df.loc[m, metric]
    if pd.isna(v):
        first = s.index[0] if len(s) else "n/a"
        return _err("No data for %s in %s. First available month: %s." % (metric, m, first))
    val, unit = _fmt(v, METRICS[metric][1])
    return {"metric": metric, "description": METRICS[metric][0], "month": m,
            "value": val, "unit": unit, "source": SOURCE}


def get_change(metric, start_month, end_month="latest"):
    a = get_metric(metric, start_month)
    if "error" in a:
        return a
    b = get_metric(metric, end_month)
    if "error" in b:
        return b
    diff = b["value"] - a["value"]
    res = {"metric": metric, "unit": a["unit"],
           "start": {"month": a["month"], "value": a["value"]},
           "end": {"month": b["month"], "value": b["value"]},
           "source": SOURCE}
    if a["unit"] == "%":
        res["change_percentage_points"] = round(diff, 3)
    else:
        res["change_abs"] = round(diff, 3)
    if a["value"] != 0:
        res["change_relative_pct"] = round(diff / a["value"] * 100, 2)
    return res


def get_series(metric, start_month, end_month="latest", max_points=36):
    e = _check_metric(metric)
    if e:
        return e
    df = _load()
    s = df[metric].dropna()
    s = s[s.index >= str(start_month)[:7]]
    if end_month != "latest":
        s = s[s.index <= str(end_month)[:7]]
    if s.empty:
        return _err("No data in this range for %s." % metric)
    if len(s) > max_points:
        return _err("Range has %d months; ask for at most %d, or use get_change / find_extreme." % (len(s), max_points))
    kind = METRICS[metric][1]
    points = [{"month": m, "value": _fmt(v, kind)[0]} for m, v in s.items()]
    return {"metric": metric, "unit": _fmt(1, kind)[1], "points": points, "source": SOURCE}


def find_extreme(metric, start_month=None, end_month="latest", mode="max"):
    e = _check_metric(metric)
    if e:
        return e
    df = _load()
    s = df[metric].dropna()
    if start_month:
        s = s[s.index >= str(start_month)[:7]]
    if end_month != "latest":
        s = s[s.index <= str(end_month)[:7]]
    if s.empty:
        return _err("No data in this range for %s." % metric)
    idx = s.idxmax() if mode == "max" else s.idxmin()
    val, unit = _fmt(s[idx], METRICS[metric][1])
    return {"metric": metric, "mode": mode, "month": idx, "value": val, "unit": unit,
            "range": "%s to %s" % (s.index[0], s.index[-1]), "source": SOURCE}


def combine_metrics(metric_a, metric_b, month, operation):
    """Sum, difference (a - b) or share in percent (a / b * 100) of two amount metrics for one month."""
    for m in (metric_a, metric_b):
        e = _check_metric(m)
        if e:
            return e
    if operation not in ("sum", "difference", "share_percent"):
        return _err("operation must be 'sum', 'difference' (a - b) or 'share_percent' (a / b * 100).")
    if METRICS[metric_a][1] != "amount" or METRICS[metric_b][1] != "amount":
        return _err("combine_metrics works only for two amount metrics (mln AZN).")
    both = _load()[[metric_a, metric_b]].dropna()
    if month == "latest":
        if both.empty:
            return _err("No month with data for both metrics.")
        m = both.index[-1]
    else:
        m = str(month)[:7]
        if m not in both.index:
            return _err("No data for both metrics in %s." % m)
    a, b = float(both.loc[m, metric_a]), float(both.loc[m, metric_b])
    if operation == "sum":
        value, unit = a + b, "mln AZN"
    elif operation == "difference":
        value, unit = a - b, "mln AZN"
    else:
        if b == 0:
            return _err("Cannot divide by zero.")
        value, unit = a / b * 100, "%"
    return {"operation": operation, "metric_a": metric_a, "value_a": round(a, 2),
            "metric_b": metric_b, "value_b": round(b, 2), "month": m,
            "value": round(value, 3 if unit == "%" else 2), "unit": unit, "source": SOURCE}


TOOL_FUNCTIONS = {
    "list_metrics": list_metrics,
    "get_metric": get_metric,
    "get_change": get_change,
    "get_series": get_series,
    "find_extreme": find_extreme,
    "combine_metrics": combine_metrics,
}
