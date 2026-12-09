"""Monthly report: facts from tools, template text and number verification. The template needs no LLM."""
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tools

RATIO_NAMES = ["roe", "roa", "loan_to_deposit", "capital_to_assets", "cost_of_risk"]
LABELS = {"roe": "ROE", "roa": "ROA", "loan_to_deposit": "kredit/depozit nisbəti",
          "capital_to_assets": "kapital/aktiv", "cost_of_risk": "risk xərci"}
SEG = [("npl_ratio_business", "Biznes"), ("npl_ratio_consumer", "İstehlak"), ("npl_ratio_mortgage", "İpoteka")]


def build_facts(month="latest"):
    snap = tools.monthly_snapshot(month)
    if "error" in snap:
        return snap
    ratios = {}
    for name in RATIO_NAMES:
        r = tools.get_ratio(name, snap["month"])
        if "error" not in r:
            ratios[name] = r
    return {"snapshot": snap, "ratios": ratios}


def _ind(snap, metric):
    return next((x for x in snap["indicators"] if x["metric"] == metric), None)


def _amount(c):
    n = abs(c["change"])
    if c["change_unit"] == "pct_relative":
        return "%s%%" % n
    return "%s %s" % (n, "faiz bəndi" if c["change_unit"] == "pp" else "dəfə")


def _both(ind):
    parts = []
    a, b = ind.get("vs_previous_month"), ind.get("vs_year_ago")
    if a:
        parts.append("əvvəlki aya nisbətən %s (%s)" % (a["az"], _amount(a)))
    if b:
        parts.append("ötən ilin eyni dövrünə nisbətən %s (%s)" % (b["az"], _amount(b)))
    return ", ".join(parts)


def template_report(facts):
    snap, rat = facts["snapshot"], facts["ratios"]
    npl = _ind(snap, "npl_ratio")
    lines = ["%s ayı üzrə ümumi problemli kreditlərin (NPL) nisbəti %s%% təşkil edib: %s." % (snap["month"], npl["value"], _both(npl))]
    seg = []
    for key, name in SEG:
        i = _ind(snap, key)
        if i:
            seg.append("%s kreditləri üzrə %s%%: %s" % (name, i["value"], _both(i)))
    lines.append("Seqmentlər üzrə: " + "; ".join(seg) + ".")
    amt, loans = _ind(snap, "npl_total"), _ind(snap, "loans_total")
    lines.append("Problemli kreditlərin məbləği %s mln AZN: %s; ümumi kredit portfeli %s mln AZN: %s." % (amt["value"], _both(amt), loans["value"], _both(loans)))
    cov = _ind(snap, "provision_coverage")
    lines.append("Ehtiyatların problemli kreditləri örtmə əmsalı %s dəfə: %s." % (cov["value"], _both(cov)))
    if rat:
        lines.append("Rentabellik və struktur: " + ", ".join("%s %s%%" % (LABELS[n], rat[n]["value"]) for n in RATIO_NAMES if n in rat) + ".")
    return "\n\n".join(lines)


NUM = re.compile(r"\d+(?:[.,]\d+)?")
DATE = re.compile(r"\b\d{4}-\d{2}\b")


def allowed_numbers(facts):
    vals = set()

    def add(x):
        try:
            vals.add(abs(float(x)))
        except (TypeError, ValueError):
            pass

    for ind in facts["snapshot"]["indicators"]:
        add(ind["value"])
        for k in ("vs_previous_month", "vs_year_ago"):
            c = ind.get(k)
            if c:
                add(c["value"])
                add(c["change"])
    for r in facts["ratios"].values():
        add(r["value"])
        for k in ("previous_month", "year_ago"):
            if r.get(k):
                add(r[k]["value"])
                add(r[k]["change_pp"])
        add(r["history"]["min"])
        add(r["history"]["max"])
    return vals


def verify(text, facts):
    """Return the numbers in the text that do not appear in the facts (empty list = all grounded)."""
    allowed = allowed_numbers(facts)
    cleaned = re.sub(r"\b20\d{2}\b", " ", DATE.sub(" ", text))
    bad = []
    for tok in NUM.findall(cleaned):
        t = tok.replace(",", ".")
        w = float(t)
        decimals = len(t.split(".")[1]) if "." in t else 0
        tol = 0.5 * 10 ** (-decimals) + 1e-9 if decimals else 1e-9
        if not any(abs(a - w) <= tol for a in allowed):
            bad.append(tok)
    return bad


if __name__ == "__main__":
    month = sys.argv[1] if len(sys.argv) > 1 else "latest"
    facts = build_facts(month)
    if "error" in facts:
        print(facts["error"])
        sys.exit(1)
    text = template_report(facts)
    print(text)
    print()
    print("Yoxlama (sablon):", verify(text, facts) or "OK - butun reqemler faktlarda var")
    fake = text + " ROE 25.5% olub, NPL ise 7.77% idi."
    print("Yoxlama (saxta reqemli metn):", verify(fake, facts))
