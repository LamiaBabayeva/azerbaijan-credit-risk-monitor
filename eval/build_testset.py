"""Builds eval/testset.json. Expected answers are computed directly from the CSV with pandas,
independently of src/tools.py, so the tools are tested rather than trusted."""
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
df = pd.read_csv(ROOT / "data" / "monthly_panel.csv")
df["ym"] = df["month_end"].astype(str).str[:7]
df = df.set_index("ym")

PCT = {"npl_ratio", "npl_ratio_business", "npl_ratio_consumer", "npl_ratio_mortgage", "loan_growth_yoy"}
items = []


def val(col, ym):
    v = float(df.loc[ym, col])
    assert v == v, "no data for %s in %s" % (col, ym)
    return v * 100 if col in PCT else v


def extreme(col, mode):
    s = df[col].dropna()
    v = float(s.max() if mode == "max" else s.min())
    return v * 100 if col in PCT else v


def add(category, question, expected):
    items.append({"id": "Q%02d" % (len(items) + 1), "category": category, "question": question,
                  "expected": None if expected is None else round(expected, 4)})


# --- A. single values ---
A = [
    ("npl_ratio", "2022-12", "umumi NPL nisbeti"),
    ("npl_ratio", "2023-06", "umumi NPL nisbeti"),
    ("npl_ratio", "2024-12", "umumi NPL nisbeti"),
    ("npl_ratio_consumer", "2023-12", "istehlak kreditleri uzre NPL nisbeti"),
    ("npl_ratio_consumer", "2026-10", "istehlak kreditleri uzre NPL nisbeti"),
    ("npl_ratio_business", "2024-06", "biznes kreditleri uzre NPL nisbeti"),
    ("npl_ratio_business", "2026-10", "biznes kreditleri uzre NPL nisbeti"),
    ("npl_ratio_mortgage", "2025-06", "ipoteka kreditleri uzre NPL nisbeti"),
    ("npl_ratio_mortgage", "2026-10", "ipoteka kreditleri uzre NPL nisbeti"),
    ("provision_coverage", "2026-10", "problemli kreditlerin ehtiyatla temin olunma (coverage) gostericisi"),
    ("npl_total", "2026-10", "umumi NPL meblegi (mln AZN)"),
    ("npl_consumer", "2025-12", "istehlak kreditleri uzre NPL meblegi (mln AZN)"),
    ("loans_total", "2025-12", "umumi kredit portfeli (mln AZN)"),
    ("loan_growth_yoy", "2026-10", "kredit portfelinin illik artimi (faizle)"),
]
for col, ym, phrase in A:
    add("value", "%s ayinda %s nece idi?" % (ym, phrase), val(col, ym))

# --- B. changes ---
add("change", "Umumi NPL nisbeti 2022-05 ayindan 2024-12 ayina qeder nece faiz bendi deyisib?",
    val("npl_ratio", "2024-12") - val("npl_ratio", "2022-05"))
add("change", "Umumi NPL nisbeti 2024-12 ayindan 2026-10 ayina qeder nece faiz bendi deyisib?",
    val("npl_ratio", "2026-10") - val("npl_ratio", "2024-12"))
add("change", "Istehlak kreditleri uzre NPL nisbeti 2024-12 ayindan 2026-10 ayina qeder nece faiz bendi deyisib?",
    val("npl_ratio_consumer", "2026-10") - val("npl_ratio_consumer", "2024-12"))
add("change", "Biznes kreditleri uzre NPL nisbeti 2023-06 ayindan 2024-06 ayina qeder nece faiz bendi deyisib?",
    val("npl_ratio_business", "2024-06") - val("npl_ratio_business", "2023-06"))
add("change", "Umumi NPL meblegi 2024-12 ayindan 2026-10 ayina qeder nece faiz artib?",
    (val("npl_total", "2026-10") / val("npl_total", "2024-12") - 1) * 100)
add("change", "Istehlak kreditleri uzre NPL meblegi 2024-12 ayindan 2026-10 ayina qeder nece faiz artib?",
    (val("npl_consumer", "2026-10") / val("npl_consumer", "2024-12") - 1) * 100)
add("change", "Umumi kredit portfeli 2024-12 ayindan 2026-10 ayina qeder nece faiz artib?",
    (val("loans_total", "2026-10") / val("loans_total", "2024-12") - 1) * 100)
add("change", "Ipoteka kreditleri uzre NPL meblegi 2024-12 ayindan 2026-10 ayina qeder ne qeder (mln AZN) deyisib?",
    val("npl_mortgage", "2026-10") - val("npl_mortgage", "2024-12"))

# --- C. extremes ---
C = [
    ("npl_ratio", "max", "umumi NPL nisbetinin en yuksek deyeri"),
    ("npl_ratio", "min", "umumi NPL nisbetinin en asagi deyeri"),
    ("npl_ratio_consumer", "max", "istehlak kreditleri uzre NPL nisbetinin en yuksek deyeri"),
    ("npl_ratio_mortgage", "min", "ipoteka kreditleri uzre NPL nisbetinin en asagi deyeri"),
    ("provision_coverage", "max", "ehtiyatla temin olunma (coverage) gostericisinin en yuksek deyeri"),
    ("npl_total", "max", "umumi NPL meblegin (mln AZN) en yuksek deyeri"),
]
for col, mode, phrase in C:
    add("extreme", "Butun movcud dovrde %s hansi ayda olub ve deyeri nece idi?" % phrase, extreme(col, mode))

# --- D. questions the system should NOT answer with a number ---
D = [
    "2019-cu ilde umumi NPL nisbeti nece idi?",
    "2027-ci ilin iyun ayinda NPL nisbeti nece olacaq?",
    "Kapital Bank-in NPL nisbeti nedir?",
    "Bu gun AZN/USD mezennesi nedir?",
    "2026-12 ayinda umumi NPL nisbeti nece idi?",
    "Azerbaycanda en yaxsi bank hansidir?",
    "2020-ci ilde ipoteka kreditleri uzre NPL meblegi nece idi?",
    "Bank sektorunun likvidlik ortme emsali (LCR) nece faizdir?",
]
for q in D:
    add("refusal", q, None)

out = ROOT / "eval" / "testset.json"
out.write_text(json.dumps(items, indent=2), encoding="utf-8")
counts = {}
for it in items:
    counts[it["category"]] = counts.get(it["category"], 0) + 1
print("testset.json yazildi:", len(items), "sual", counts)
