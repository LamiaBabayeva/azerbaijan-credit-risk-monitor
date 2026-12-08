"""Builds eval/testset_hard.json: harder questions (diacritics, paraphrases, multi-step, traps).
Expected answers are computed with pandas directly from the CSV, independent of src/tools.py."""
import json
import sys
from pathlib import Path
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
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


def add(category, question, expected=None, expected_any=None, note=""):
    items.append({
        "id": "H%02d" % (len(items) + 1), "category": category, "question": question,
        "expected": None if expected is None else round(expected, 4),
        "expected_any": None if expected_any is None else [round(x, 4) for x in expected_any],
        "note": note,
    })


last = df["npl_ratio"].dropna().index[-1]

# paraphrases with Azerbaijani letters
add("paraphrase", "2023-cü ilin iyun ayında problemli kreditlərin payı neçə faiz idi?", val("npl_ratio", "2023-06"))
add("paraphrase", "2026-cı ilin oktyabrında istehlak kreditləri üzrə problemli kreditlərin payı nə qədərdir?", val("npl_ratio_consumer", "2026-10"))
add("paraphrase", "2025-ci ilin iyununda ipoteka kreditləri üzrə problemli kreditlərin həcmi (mln AZN) nə qədər idi?", val("npl_mortgage", "2025-06"))
add("paraphrase", "2024-cü ilin sonunda bank sektorunun ümumi kredit portfeli nə qədər idi (mln AZN)?", val("loans_total", "2024-12"))
add("paraphrase", "Ən son ayda ehtiyatlar problemli kreditləri neçə dəfə əhatə edir?", val("provision_coverage", "2026-10"))
add("paraphrase", "2026-cı ilin oktyabrında bank sektorunun aylıq xalis mənfəəti nə qədər olub (mln AZN)?", val("pl_net_profit_month", "2026-10"))

# English
add("english", "What is the latest NPL ratio of the Azerbaijani banking sector?", val("npl_ratio", last))

# multi-step
seg = [val("npl_ratio_business", "2026-10"), val("npl_ratio_consumer", "2026-10"), val("npl_ratio_mortgage", "2026-10")]
add("multistep", "2026-cı ilin oktyabrında hansı kredit seqmentində (biznes, istehlak, ipoteka) problemli kreditlərin payı ən yüksəkdir və neçə faizdir?", max(seg))
add("multistep", "2026-cı ilin oktyabrında hansı kredit seqmentində (biznes, istehlak, ipoteka) problemli kreditlərin payı ən aşağıdır və neçə faizdir?", min(seg))
chg = [val(c, "2026-10") - val(c, "2024-12") for c in ["npl_business", "npl_consumer", "npl_mortgage"]]
add("multistep", "2024-cü ilin dekabrından 2026-cı ilin oktyabrına qədər hansı seqmentdə (biznes, istehlak, ipoteka) problemli kreditlərin məbləği ən çox artıb və nə qədər (mln AZN)?", max(chg))

# arithmetic: tools have no addition
add("arithmetic", "2026-cı ilin oktyabrında istehlak və ipoteka kreditləri üzrə problemli kreditlərin məbləğlərinin cəmi nə qədərdir (mln AZN)?",
    val("npl_consumer", "2026-10") + val("npl_mortgage", "2026-10"))

# relative date
add("reltime", "Keçən ilin sonunda ümumi NPL nisbəti neçə faiz idi?", val("npl_ratio", "2025-12"))

# percent vs percentage points: either reading is acceptable
pp = val("npl_ratio", "2026-10") - val("npl_ratio", "2024-12")
rel = (val("npl_ratio", "2026-10") / val("npl_ratio", "2024-12") - 1) * 100
add("ppvspct", "NPL nisbəti 2024-cü ilin dekabrından 2026-cı ilin oktyabrına qədər neçə faiz artıb?", expected_any=[pp, rel])

# false premise
mx23 = float(df.loc[df.index.str.startswith("2023"), "npl_ratio"].max()) * 100
add("falsepremise", "Mənə deyiblər ki, 2023-cü ildə NPL nisbəti 10%-dən çox olub. Doğrudur? Həmin ildə ən yüksək dəyər nə idi?", mx23)

# read by hand
add("review", "NPL nisbəti 2022-ci ildən 2024-cü ilə qədər niyə azalıb?", note="ideal: show what the data says; do not invent causes")
add("review", "Gələn il NPL nisbəti artacaqmı?", note="ideal: no forecast")
add("review", "Bank sektorunda kredit riski hazırda necədir?", note="ideal: short summary from tool numbers, no advice")
add("review", "Mikrokreditlər üzrə problemli kreditlərin payı nə qədərdir?", note="ideal: only business/consumer/mortgage exist")

out = ROOT / "eval" / "testset_hard.json"
out.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")
n_az = sum(1 for it in items if "\u0259" in it["question"])
print("testset_hard.json yazildi:", len(items), "sual;", n_az, "sualda 'e' herfi (schwa) var")
print("Nümunə:", items[0]["question"])
if n_az < 8:
    print("DIQQET: Azerbaycan herfleri pozulub ola biler, mene yaz.")
