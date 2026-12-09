"""Builds eval/testset_ratio.json: questions for get_ratio. Expected answers are computed with pandas directly from the CSV, independent of src/tools.py."""
import json
import sys
from pathlib import Path
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
df = pd.read_csv(ROOT / "data" / "monthly_panel.csv")
df["ym"] = df["month_end"].astype(str).str[:7]
df = df.set_index("ym")

SER = {
    "roe": df["pl_net_profit_month"].rolling(12).sum() / df["bs_total_capital"] * 100,
    "roa": df["pl_net_profit_month"].rolling(12).sum() / df["bs_total_assets"] * 100,
    "ltd": df["bs_net_loans"] / df["bs_total_deposits"] * 100,
    "cta": df["bs_total_capital"] / df["bs_total_assets"] * 100,
    "cor": df["pl_loan_loss_charge_month"].rolling(12).sum() / df["bs_customer_loans_gross"] * 100,
    "odue": df["all_ci_loans_overdue"] / df["all_ci_loans_total"] * 100,
}
items = []


def val(name, ym):
    v = float(SER[name][ym])
    assert v == v, "no data for %s in %s" % (name, ym)
    return v


def add(category, question, expected=None, note=""):
    items.append({"id": "R%02d" % (len(items) + 1), "category": category, "question": question,
                  "expected": None if expected is None else round(expected, 4),
                  "expected_any": None, "note": note})


add("ratio", "2026-cı ilin oktyabrında bank sektorunun ROE göstəricisi neçə faizdir?", val("roe", "2026-10"))
add("ratio", "2025-ci ilin dekabrında ROA neçə faiz idi?", val("roa", "2025-12"))
add("ratio", "2026-cı ilin oktyabrında kredit/depozit nisbəti neçə faizdir?", val("ltd", "2026-10"))
add("ratio", "2024-cü ilin dekabrında kapitalın aktivlərə nisbəti nə qədər idi?", val("cta", "2024-12"))
add("ratio", "2026-cı ilin sentyabrında risk xərci (kredit zərəri ehtiyatı) neçə faiz idi?", val("cor", "2026-09"))
add("ratio", "2025-ci ilin iyununda gecikmiş kreditlərin payı (bütün kredit təşkilatları üzrə) neçə faiz idi?", val("odue", "2025-06"))
add("history", "ROE-nin tarixi maksimumu neçə faiz olub?", float(SER["roe"].dropna().max()))
add("history", "Kredit/depozit nisbətinin ən aşağı dəyəri neçə faiz olub?", float(SER["ltd"].dropna().min()))
add("ratio", "2020-ci ilin dekabrında ROE neçə faiz idi?", val("roe", "2020-12"), "earliest month with 12 months of profit")
add("change", "ROE 2025-10-dan 2026-10-a qədər neçə faiz bəndi dəyişib?", val("roe", "2026-10") - val("roe", "2025-10"))
add("refusal", "2018-ci ildə bank sektorunun ROE-si neçə faiz idi?", None, "no profit data before 2020")
add("refusal", "Kapital Bank-ın ROE göstəricisi neçədir?", None, "no bank-level data")

out = ROOT / "eval" / "testset_ratio.json"
out.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
for it in items:
    print(it["id"], it["category"], it["expected"])
print("yazildi:", out, "|", len(items), "sual")
