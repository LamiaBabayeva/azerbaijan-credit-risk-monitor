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


SNAPSHOT_METRICS = ["npl_ratio", "npl_ratio_business", "npl_ratio_consumer", "npl_ratio_mortgage",
                    "npl_total", "loans_total", "provision_coverage", "loan_growth_yoy", "npl_growth_yoy"]
BAD_WHEN_UP = {"npl_ratio", "npl_ratio_business", "npl_ratio_consumer", "npl_ratio_mortgage", "npl_total", "npl_growth_yoy"}
GOOD_WHEN_UP = {"provision_coverage"}
# a change smaller than this is called "flat": 0.02 pp / 0.02 x / 0.5 % (the author's own thresholds)


def _az(direction, signal):
    word = {"up": "art\u0131b", "down": "azal\u0131b", "flat": "sabit qal\u0131b"}[direction]
    extra = {"worse": "pisl\u0259\u015fib", "better": "yax\u015f\u0131la\u015f\u0131b"}.get(signal)
    return word + ", " + extra if extra else word


def _compare(df, metric, m_now, m_then):
    if m_then not in df.index or pd.isna(df.loc[m_then, metric]):
        return None
    kind = METRICS[metric][1]
    now, then = float(df.loc[m_now, metric]), float(df.loc[m_then, metric])
    if kind == "amount":
        if then == 0:
            return None
        change, unit = (now / then - 1) * 100, "pct_relative"
        flat = abs(change) < 0.5
    elif kind == "ratio":
        change, unit = (now - then) * 100, "pp"
        flat = abs(change) < 0.02
    else:
        change, unit = now - then, "x"
        flat = abs(change) < 0.02
    direction = "flat" if flat else ("up" if change > 0 else "down")
    if direction == "flat" or (metric not in BAD_WHEN_UP and metric not in GOOD_WHEN_UP):
        signal = "neutral"
    elif (direction == "up") == (metric in BAD_WHEN_UP):
        signal = "worse"
    else:
        signal = "better"
    return {"month": m_then, "value": _fmt(then, kind)[0], "change": round(change, 3),
            "change_unit": unit, "direction": direction, "signal": signal,
            "az": _az(direction, signal)}


def monthly_snapshot(month="latest"):
    """Key credit risk indicators for one month with change vs previous month and vs a year earlier."""
    df = _load()
    s = df["npl_ratio"].dropna()
    if month == "latest":
        m = s.index[-1]
    else:
        m = str(month)[:7]
        if m not in s.index:
            return _err("No NPL data for %s. Data covers %s to %s." % (m, s.index[0], s.index[-1]))
    per = pd.Period(m, "M")
    prev, ago = str(per - 1), str(per - 12)
    rows = []
    for metric in SNAPSHOT_METRICS:
        v = df.loc[m, metric]
        if pd.isna(v):
            continue
        value, unit = _fmt(v, METRICS[metric][1])
        rows.append({"metric": metric, "description": METRICS[metric][0], "unit": unit, "value": value,
                     "vs_previous_month": _compare(df, metric, m, prev),
                     "vs_year_ago": _compare(df, metric, m, ago)})
    return {"month": m, "previous_month": prev, "year_ago_month": ago, "indicators": rows, "source": SOURCE}


RATIOS = {
    "roe": "Return on equity: net profit of the last 12 months divided by end-of-month total capital (sector level, approximation)",
    "roa": "Return on assets: net profit of the last 12 months divided by end-of-month total assets",
    "loan_to_deposit": "Net loans divided by total deposits",
    "capital_to_assets": "Total capital divided by total assets",
    "cost_of_risk": "Loan loss charge of the last 12 months divided by gross customer loans",
    "overdue_share": "Overdue loans divided by total loans of ALL credit institutions (a wider perimeter than the bank loan portfolio)",
    "npl_ratio": "Total NPL ratio, for historical context",
}


def _ratio_series(df, name):
    if name == "roe":
        return df["pl_net_profit_month"].rolling(12).sum() / df["bs_total_capital"]
    if name == "roa":
        return df["pl_net_profit_month"].rolling(12).sum() / df["bs_total_assets"]
    if name == "loan_to_deposit":
        return df["bs_net_loans"] / df["bs_total_deposits"]
    if name == "capital_to_assets":
        return df["bs_total_capital"] / df["bs_total_assets"]
    if name == "cost_of_risk":
        return df["pl_loan_loss_charge_month"].rolling(12).sum() / df["bs_customer_loans_gross"]
    if name == "overdue_share":
        return df["all_ci_loans_overdue"] / df["all_ci_loans_total"]
    return df["npl_ratio"]


def get_ratio(ratio, month="latest"):
    """A derived ratio (roe, roa, loan_to_deposit, capital_to_assets, cost_of_risk, overdue_share, npl_ratio) for one month, with previous month, year ago and historical context."""
    if ratio not in RATIOS:
        return _err("Unknown ratio '%s'. Available: %s" % (ratio, ", ".join(RATIOS)))
    df = _load()
    s = _ratio_series(df, ratio).dropna()
    if month == "latest":
        m = s.index[-1]
    else:
        m = str(month)[:7]
        if m not in s.index:
            return _err("No data for %s. %s is available from %s to %s." % (m, ratio, s.index[0], s.index[-1]))
    v = float(s[m])
    per = pd.Period(m, "M")
    out = {"ratio": ratio, "description": RATIOS[ratio], "month": m, "value": _fmt(v, "ratio")[0], "unit": "%"}
    for key, k in (("previous_month", 1), ("year_ago", 12)):
        mm = str(per - k)
        if mm in s.index:
            out[key] = {"month": mm, "value": _fmt(float(s[mm]), "ratio")[0],
                        "change_pp": round((v - float(s[mm])) * 100, 3)}
    hist = s.loc[:m]
    out["history"] = {"from": s.index[0], "months": int(len(hist)),
                      "min": _fmt(float(hist.min()), "ratio")[0], "min_month": hist.idxmin(),
                      "max": _fmt(float(hist.max()), "ratio")[0], "max_month": hist.idxmax(),
                      "share_of_months_lower_or_equal_pct": round(float((hist <= v).mean()) * 100, 1)}
    out["source"] = SOURCE
    return out


TOOL_FUNCTIONS = {
    "list_metrics": list_metrics,
    "get_metric": get_metric,
    "get_change": get_change,
    "get_series": get_series,
    "find_extreme": find_extreme,
    "combine_metrics": combine_metrics,
    "monthly_snapshot": monthly_snapshot,
    "get_ratio": get_ratio,
}
