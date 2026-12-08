"""
Build a clean monthly dataset from the CBAR Statistical Bulletin (Excel).

Usage (run from the project root):
    python src/build_dataset.py "data/raw/Statistik bulleten oktyabr.xlsx"

Output:
    data/monthly_panel.csv   (one row per month-end)
    data/quality_report.txt  (cross-checks between tables)
"""
import sys
import re
import datetime as dt
from pathlib import Path

import openpyxl
import pandas as pd

SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/raw/Statistik bulleten oktyabr.xlsx")
OUT = Path("data")
OUT.mkdir(parents=True, exist_ok=True)

wb = openpyxl.load_workbook(SRC, data_only=True)


def to_date(v):
    """Header cell -> month-end date. Handles real dates and strings like '30.04.2020  **'."""
    if isinstance(v, dt.datetime):
        return pd.Timestamp(v.date())
    if isinstance(v, str):
        m = re.search(r"(\d{2})\.(\d{2})\.(\d{4})", v)
        if m:
            d, mo, y = map(int, m.groups())
            return pd.Timestamp(dt.date(y, mo, d))
    return None


def num(v):
    return float(v) if isinstance(v, (int, float)) else None


def read_wide(sheet, header_row, rows, step=1):
    """Read a 'dates across columns' table. rows = {output_name: row_number}.
    step=2 is for tables where every date owns two columns (Total, Foreign currency)."""
    ws = wb[sheet]
    hdr = [c.value for c in ws[header_row]]
    cols = [(i, to_date(v)) for i, v in enumerate(hdr) if to_date(v) is not None]
    data = {}
    for name, r in rows.items():
        row = [c.value for c in ws[r]]
        data[name] = {d: num(row[i]) for i, d in cols}
    return pd.DataFrame(data).sort_index()


# ---- 5.7 NPL (prudential: >90 days overdue), by segment, from Dec 2021 -------------
npl = read_wide("5.7", 6, {
    "npl_total": 7, "npl_business": 9, "npl_consumer": 10, "npl_mortgage": 11,
    "npl_ratio_reported": 12, "npl_ratio_business_reported": 14,
    "npl_ratio_consumer_reported": 15, "npl_ratio_mortgage_reported": 16,
})

# ---- 5.5 Loan portfolio by segment, from Dec 2019 ----------------------------------
port = read_wide("5.5", 6, {
    "loans_total": 7, "loans_business": 9, "loans_consumer": 10, "loans_mortgage": 11,
})

# ---- 5.2 Balance sheet (Total column of each date pair), from Dec 2019 -------------
bs = read_wide("5.2", 6, {
    "bs_customer_loans_gross": 15, "bs_loan_loss_provisions": 16, "bs_net_loans": 17,
    "bs_total_assets": 21,
})
bs_l = read_wide("5.2", 24, {"bs_total_deposits": 26, "bs_total_liabilities": 41})
bs_c = read_wide("5.2", 43, {"bs_total_capital": 47})
bs = bs.join(bs_l).join(bs_c)

# ---- 5.3 P&L: values are cumulative year-to-date -> convert to monthly flows -------
pl = read_wide("5.3", 6, {
    "pl_net_interest_income_ytd": 18, "pl_operating_profit_ytd": 28,
    "pl_loan_loss_charge_ytd": 29, "pl_net_profit_ytd": 33,
})


def decumulate(s):
    """Jan = YTD value; other months = YTD - previous month's YTD. Dec-2019 is a full-year
    figure and has no monthly meaning on its own, so it is dropped."""
    s = s.copy()
    out = {}
    for d, v in s.items():
        if d.year == 2019:
            continue
        prev = s.get(d - pd.offsets.MonthEnd(1))
        out[d] = v if d.month == 1 else (v - prev if prev is not None and pd.notna(prev) else None)
    return pd.Series(out)


for col in list(pl.columns):
    pl[col.replace("_ytd", "_month")] = decumulate(pl[col])
pl = pl[[c for c in pl.columns if c.endswith("_month")]]

# ---- 2.7 Overdue loans (monetary-survey definition: all credit institutions) -------
ws = wb["2.7"]
overdue = {}
year = None
for r in ws.iter_rows(min_row=14, max_row=ws.max_row, max_col=3, values_only=True):
    a, tot, od = r
    if a is None:
        continue
    s = str(a).strip()
    if re.fullmatch(r"20\d\d", s):
        year = int(s)
        continue
    if re.fullmatch(r"\d{2}", s) and year and tot is not None:
        d = pd.Timestamp(year=year, month=int(s), day=1) + pd.offsets.MonthEnd(0)
        overdue[d] = {"all_ci_loans_total": num(tot), "all_ci_loans_overdue": num(od)}
overdue = pd.DataFrame(overdue).T.sort_index()

panel = (npl.join(port, how="outer").join(bs, how="outer")
         .join(pl, how="outer").join(overdue, how="outer"))
panel.index.name = "month_end"
panel = panel.sort_index()

# ---- recomputed ratios (so we never rely only on the reported ones) ----------------
panel["npl_ratio"] = panel["npl_total"] / panel["loans_total"]
panel["npl_ratio_business"] = panel["npl_business"] / panel["loans_business"]
panel["npl_ratio_consumer"] = panel["npl_consumer"] / panel["loans_consumer"]
panel["npl_ratio_mortgage"] = panel["npl_mortgage"] / panel["loans_mortgage"]
panel["provision_coverage"] = panel["bs_loan_loss_provisions"] / panel["npl_total"]
panel["loan_growth_mom"] = panel["loans_total"].pct_change()
panel["loan_growth_yoy"] = panel["loans_total"].pct_change(12)
panel["npl_growth_yoy"] = panel["npl_total"].pct_change(12)

panel.round(6).to_csv(OUT / "monthly_panel.csv")

# ---- Quality report -----------------------------------------------------------------
lines = []
p = panel.dropna(subset=["npl_total"])
lines.append(f"Months in panel: {len(panel)} ({panel.index.min().date()} .. {panel.index.max().date()})")
lines.append(f"Months with NPL: {len(p)} ({p.index.min().date()} .. {p.index.max().date()})")

seg = p["npl_business"] + p["npl_consumer"] + p["npl_mortgage"]
lines.append(f"[1] NPL segments sum vs total: max abs diff = {(seg - p['npl_total']).abs().max():.4f} mln")

pseg = panel["loans_business"] + panel["loans_consumer"] + panel["loans_mortgage"]
lines.append(f"[2] Loan segments sum vs total (5.5): max abs diff = {(pseg - panel['loans_total']).abs().max():.4f} mln")

d = (panel["loans_total"] - panel["bs_customer_loans_gross"]).abs()
lines.append(f"[3] Loans 5.5 vs balance-sheet 5.2: max abs diff = {d.max():.4f} mln")

for k in ["", "_business", "_consumer", "_mortgage"]:
    diff = (p[f"npl_ratio{k}"] - p[f"npl_ratio{k}_reported"]).abs().max()
    lines.append(f"[4] NPL ratio{k or ' total'} recomputed vs reported: max abs diff = {diff:.5f}")

ms = panel.index.to_series().diff().dt.days.dropna()
lines.append(f"[5] Gaps in monthly index (days between obs): min={ms.min():.0f}, max={ms.max():.0f}")

nulls = p[["npl_total", "loans_total", "bs_loan_loss_provisions", "pl_loan_loss_charge_month"]].isna().sum()
lines.append("[6] Missing values in the NPL window:\n" + nulls.to_string())

lines.append("[7] Latest month (key figures):\n" + p.iloc[-1][[
    "npl_total", "loans_total", "npl_ratio", "npl_ratio_business",
    "npl_ratio_consumer", "npl_ratio_mortgage", "provision_coverage"]].round(4).to_string())

(OUT / "quality_report.txt").write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))