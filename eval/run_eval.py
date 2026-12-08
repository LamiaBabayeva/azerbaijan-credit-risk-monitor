"""Runs every question in eval/testset.json through the agent and scores the answers.
Numeric questions pass if the expected number appears in the answer (2-decimal rounding, sign ignored)
AND the agent called at least one tool. Refusal questions are flagged if the answer contains a
percent figure, then reviewed by hand."""
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import agent  # noqa: E402
import llm  # noqa: E402

NUM = re.compile(r"\d+(?:[ \u00a0]\d{3})*(?:[.,]\d+)?")
PCT_FIGURE = re.compile(r"\d+[.,]\d+\s*%")


def numbers(text):
    out = []
    for tok in NUM.findall(text):
        t = tok.replace(" ", "").replace("\u00a0", "")
        if "," in t and "." in t:
            t = t.replace(",", "")
        else:
            t = t.replace(",", ".")
        try:
            out.append(float(t))
        except ValueError:
            pass
    return out


def score(item, answer, n_tools):
    if item["expected"] is None:
        return None, ("possible_fabrication" if PCT_FIGURE.search(answer) else "")
    exp = abs(item["expected"])
    tol = 0.0051 if exp < 100 else 0.51
    found = any(abs(n - exp) <= tol for n in numbers(answer))
    flag = "no_tool_call" if n_tools == 0 else ""
    return (found and n_tools > 0), flag


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    testset = json.loads((ROOT / "eval" / "testset.json").read_text(encoding="utf-8"))
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else len(testset)
    results = []
    for item in testset[:limit]:
        r = agent.ask(item["question"])
        n_tools = len(r["tool_calls"])
        passed, flag = score(item, r["answer"], n_tools)
        if "error" in r:
            passed, flag = (False if item["expected"] is not None else None), "technical_error"
        results.append({
            "id": item["id"], "category": item["category"], "question": item["question"],
            "expected": item["expected"], "answer": r["answer"], "passed": passed, "flag": flag,
            "tools": [{"tool": c["tool"], "args": c["args"]} for c in r["tool_calls"]],
        })
        status = "-" if passed is None else ("OK" if passed else "FAIL")
        print("%s %-8s %-5s %s" % (item["id"], item["category"], status, flag))
        time.sleep(3)

    print("\n=== SUMMARY (%s) ===" % llm.DEFAULT_MODEL)
    total_ok = total = 0
    for cat in ["value", "change", "extreme"]:
        rows = [x for x in results if x["category"] == cat]
        ok = sum(1 for x in rows if x["passed"])
        if rows:
            print("%-8s %d/%d" % (cat, ok, len(rows)))
        total_ok += ok
        total += len(rows)
    if total:
        print("NUMERIC TOTAL: %d/%d" % (total_ok, total))
    print("technical errors:", sum(1 for x in results if x["flag"] == "technical_error"))

    fails = [x for x in results if x["passed"] is False]
    if fails:
        print("\n--- FAILED ---")
        for x in fails:
            print(x["id"], x["question"])
            print("   expected:", x["expected"], "| answer:", x["answer"][:300])
    refusals = [x for x in results if x["category"] == "refusal"]
    if refusals:
        print("\n--- REFUSAL ANSWERS (review by hand) ---")
        for x in refusals:
            print(x["id"], x["question"])
            print("   ", x["flag"], "|", x["answer"][:300])

    out = ROOT / "eval" / ("results_%s_%s.json" % (llm.DEFAULT_MODEL, datetime.now().strftime("%Y%m%d_%H%M")))
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\nsaxlandi:", out.name)


if __name__ == "__main__":
    main()
