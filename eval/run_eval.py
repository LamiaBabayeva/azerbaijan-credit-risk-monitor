"""Runs a question set (default eval/testset.json) through the agent and scores the answers.
Pass = the expected number is in the answer AND in a tool result (so it was not made up).
Decimals in the answer that no tool returned are reported as 'ungrounded'."""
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


def tol_for(x):
    return 0.0051 if abs(x) < 100 else 0.51


def matches(n, target):
    return abs(n - abs(target)) <= tol_for(target)


def targets_of(item):
    if item.get("expected_any"):
        return item["expected_any"]
    if item.get("expected") is not None:
        return [item["expected"]]
    return []


def tool_numbers(tool_calls):
    out = []
    for c in tool_calls:
        out += numbers(json.dumps(c["result"], ensure_ascii=False))
    return out


def ungrounded(answer, tool_nums):
    bad = []
    for n in numbers(answer):
        if n != int(n) and not any(abs(n - t) <= tol_for(n) for t in tool_nums):
            bad.append(n)
    return bad


def score(item, answer, tool_calls):
    tn = tool_numbers(tool_calls)
    ung = ungrounded(answer, tn)
    targets = targets_of(item)
    if not targets:
        return None, "", ung
    in_answer = any(matches(n, t) for n in numbers(answer) for t in targets)
    in_tools = any(matches(n, t) for n in tn for t in targets)
    if in_answer and in_tools:
        return True, "", ung
    return False, ("value_not_in_answer" if not in_answer else "value_not_from_tools"), ung


def parse_args():
    set_name, limit = "testset.json", None
    for a in sys.argv[1:]:
        if a.endswith(".json"):
            set_name = a
        elif a.isdigit():
            limit = int(a)
    return set_name, limit


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    set_name, limit = parse_args()
    testset = json.loads((ROOT / "eval" / set_name).read_text(encoding="utf-8"))
    if limit:
        testset = testset[:limit]
    results = []
    for item in testset:
        r = agent.ask(item["question"])
        calls = r["tool_calls"]
        passed, flag, ung = score(item, r["answer"], calls)
        if "error" in r:
            passed, flag = (False if targets_of(item) else None), "technical_error"
        results.append({
            "id": item["id"], "category": item["category"], "question": item["question"],
            "expected": item.get("expected"), "expected_any": item.get("expected_any"),
            "note": item.get("note", ""), "answer": r["answer"], "passed": passed, "flag": flag,
            "ungrounded": ung, "error": r.get("error", ""),
            "tools": [{"tool": c["tool"], "args": c["args"],
                       "result": json.dumps(c["result"], ensure_ascii=False)[:300]} for c in calls],
        })
        status = "-" if passed is None else ("OK" if passed else "FAIL")
        extra = ("ungrounded=%s" % ung) if ung else ""
        print("%s %-12s %-5s %-22s %s" % (item["id"], item["category"], status, flag, extra))
        time.sleep(3)

    print("\n=== SUMMARY (%s, %s) ===" % (llm.DEFAULT_MODEL, set_name))
    cats = []
    for x in results:
        if x["category"] not in cats:
            cats.append(x["category"])
    total_ok = total = 0
    for cat in cats:
        rows = [x for x in results if x["category"] == cat and x["passed"] is not None]
        if rows:
            ok = sum(1 for x in rows if x["passed"])
            print("%-12s %d/%d" % (cat, ok, len(rows)))
            total_ok += ok
            total += len(rows)
    if total:
        print("AUTO-SCORED TOTAL: %d/%d" % (total_ok, total))
    print("answers with ungrounded numbers:", sum(1 for x in results if x["ungrounded"]))
    print("technical errors:", sum(1 for x in results if x["flag"] == "technical_error"))

    for x in [x for x in results if x["passed"] is False]:
        print("\nFAILED", x["id"], x["question"])
        print("   reason:", x["flag"], "| expected:", x["expected"] if x["expected"] is not None else x["expected_any"])
        print("   tools:", [t["tool"] for t in x["tools"]])
        print("   answer:", x["answer"][:400])
    for x in [x for x in results if x["passed"] is None]:
        print("\nREAD BY HAND", x["id"], x["question"])
        if x["note"]:
            print("    ideal:", x["note"])
        print("    tools:", [t["tool"] for t in x["tools"]], "| ungrounded:", x["ungrounded"])
        print("    answer:", x["answer"][:400])

    stem = Path(set_name).stem
    ts = datetime.now().strftime("%Y%m%d_%H%M")
    out = ROOT / "eval" / ("results_%s_%s_%s.json" % (stem, llm.DEFAULT_MODEL, ts))
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\nsaxlandi:", out.name)


if __name__ == "__main__":
    main()
