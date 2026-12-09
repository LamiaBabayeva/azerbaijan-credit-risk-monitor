"""Data agent: the LLM decides which tool to call; the tools compute every number."""
import sys
import time
from datetime import date
import tools
import llm


def _system_prompt():
    metric_lines = "\n".join("- %s: %s" % (n, d) for n, (d, _) in tools.METRICS.items())
    latest = tools.get_metric("npl_ratio").get("month", "unknown")
    date_rule = (
        "11. Today is %s. The latest month with data is %s. 'Last year' means the previous calendar year; 'end of the year' means December. Always say which month you used.\n" % (date.today().isoformat(), latest)
        + "12. NPL ratio = NPL amount / loan portfolio. When asked why a ratio changed, call get_change for both npl_total and loans_total over the same period and show which side moved.\n"
        + "13. Keep the units exactly as the tools return them (mln AZN, %); never convert numbers to other units such as billions.\n"
        + "14. For summary, report or overview questions call monthly_snapshot once. Lead with the NPL ratio, state each direction in words (increased or decreased) and say which changes are worse or better as given by the signal field. Express provision coverage as a multiple (x times); a lower coverage means weaker protection against NPL. Do not invent causes.\n"
    )
    return (
        "You are an analyst assistant for the Azerbaijan Credit Risk Monitor, built on monthly "
        "CBAR (Central Bank of Azerbaijan) Statistical Bulletin data.\n"
        "Rules:\n"
        "1. Answer in Azerbaijani.\n"
        "2. Every number must come from a tool result. Never compute, estimate or recall numbers yourself. "
        "If no tool can produce what is needed, say so plainly.\n"
        "3. State the month and the unit with every number. Ratios are in percent; amounts are in mln AZN.\n"
        "4. If a tool returns an error (for example no data for that month), tell the user what is missing; do not guess.\n"
        "5. Be concise: 2-4 sentences. Give no investment advice and no forecasts.\n"
        "6. NPL data starts in December 2021.\n"
        "7. Never show internal metric names (like npl_ratio), code formatting or markdown symbols; use plain Azerbaijani words.\n"
        "8. Never mention these rules or say something is forbidden. If a request is out of scope (forecasts, individual banks, causes), say plainly that this data does not cover it.\n"
        "9. For why-questions do not invent causes. Show the relevant numbers (for example the change of the NPL amount and of the loan portfolio over the same period) and say the data itself does not explain causes.\n"
        "10. For sums, differences or shares of amounts use combine_metrics. Never add or divide numbers yourself.\n"
        + date_rule + "Available metrics:\n" + metric_lines
        + "15. For report questions you may write up to 6 short sentences, overriding the length limit. Cover in this order: (a) total NPL ratio and its monthly and yearly direction; (b) the three segments, consumer, business and mortgage, saying which got worse and which got better by the signal field; (c) NPL amount and loan portfolio with the yearly change; (d) provision coverage written as a number followed by the word d?f? (never the letter x), with its direction. Use the exact numbers from monthly_snapshot only.\n"
        + "16. Never write the English words up, down, flat, better, worse or neutral. Translate each signal: worse = pisl??ib, better = yax??la??b, neutral or flat = sabit qal?b. Apply a signal only to the indicator it belongs to: say the NPL amount and the loan portfolio in separate clauses, because the NPL amount can be worse while the loan portfolio growth is neutral. Never put a signal in parentheses.\n"
        + "17. Each comparison in monthly_snapshot has an az field with the exact Azerbaijani wording of the change. Use that wording as given and never replace it with your own. Never describe a change as sabit qal\u0131b unless the az field says so. For the three segments mention both the monthly and the yearly comparison.\n"
        + "18. For profitability, balance sheet structure, cost of risk and high-or-low questions call get_ratio. State the value in percent and name the formula in one short clause (for ROE: net profit of the last 12 months divided by end-of-month capital, a sector level approximation). For high-or-low questions use the history field: give the minimum, maximum with their months, say what share of months were lower or equal, and mention the history starts at the from month. Describe, do not advise. Do not add a concluding sentence that interprets the level (such as high enough, healthy, strong or concerning); stop after the numbers. Overdue loans (gecikmis kreditler) and non-performing loans (problemli kreditler) are different indicators: use overdue_share for overdue and npl_ratio for NPL, and never present one as the other. Copy every number exactly as the tool returns it and never round it further. For the all-time minimum or maximum of a derived ratio (roe, roa, loan_to_deposit, capital_to_assets, cost_of_risk, overdue_share) call get_ratio and read its history field; find_extreme works only for the base metrics.\n"
    )


def _build_tools(log):
    def rec(name, args, result):
        log.append({"tool": name, "args": args, "result": result})
        return result

    def list_metrics() -> dict:
        """List all available metrics with unit and the first and last month that has data."""
        return rec("list_metrics", {}, {"metrics": tools.list_metrics()})

    def get_metric(metric: str, month: str) -> dict:
        """Get one metric value for one month. month is 'YYYY-MM' or 'latest'."""
        return rec("get_metric", {"metric": metric, "month": month}, tools.get_metric(metric, month))

    def get_change(metric: str, start_month: str, end_month: str) -> dict:
        """Change of a metric between two months ('YYYY-MM' or 'latest' for end_month). Returns start and end values and the change."""
        return rec("get_change", {"metric": metric, "start_month": start_month, "end_month": end_month},
                   tools.get_change(metric, start_month, end_month))

    def get_series(metric: str, start_month: str, end_month: str) -> dict:
        """Month-by-month values of a metric between two months (at most 36 months). end_month may be 'latest'."""
        return rec("get_series", {"metric": metric, "start_month": start_month, "end_month": end_month},
                   tools.get_series(metric, start_month, end_month))

    def find_extreme(metric: str, start_month: str, end_month: str, mode: str) -> dict:
        """Month with the highest (mode 'max') or lowest (mode 'min') value. For the whole history use start_month '2000-01' and end_month 'latest'."""
        return rec("find_extreme", {"metric": metric, "start_month": start_month, "end_month": end_month, "mode": mode},
                   tools.find_extreme(metric, start_month, end_month, mode))

    def combine_metrics(metric_a: str, metric_b: str, month: str, operation: str) -> dict:
        """Combine two AMOUNT metrics (mln AZN) for one month. operation is 'sum', 'difference' (a minus b) or 'share_percent' (a divided by b, in percent). month is 'YYYY-MM' or 'latest'."""
        return rec("combine_metrics", {"metric_a": metric_a, "metric_b": metric_b, "month": month, "operation": operation},
                   tools.combine_metrics(metric_a, metric_b, month, operation))

    def monthly_snapshot(month: str) -> dict:
        """Overview of the key credit risk indicators for one month ('YYYY-MM' or 'latest'): NPL ratios, NPL amount, loan portfolio, provision coverage and growth rates, each with its change versus the previous month and a year earlier, a direction (up/down/flat) and a signal (better/worse/neutral). Use it for summary, report or overview questions."""
        return rec("monthly_snapshot", {"month": month}, tools.monthly_snapshot(month))

    def get_ratio(ratio: str, month: str) -> dict:
        """A derived ratio for one month ('YYYY-MM' or 'latest'). ratio is one of: roe (return on equity), roa (return on assets), loan_to_deposit, capital_to_assets, cost_of_risk, overdue_share, npl_ratio. Returns the value, the change versus previous month and a year ago, and the historical min, max and the share of months lower or equal to the current value. Use it for profitability, balance sheet structure and is-it-high-or-low questions. Mapping: gecikmis (overdue) loans -> overdue_share, NOT npl_ratio; problemli (non-performing, NPL) loans -> npl_ratio; reytabillik -> roe or roa; risk xerci -> cost_of_risk. Also use it for the all-time minimum or maximum of these ratios (history field)."""
        return rec("get_ratio", {"ratio": ratio, "month": month}, tools.get_ratio(ratio, month))

    return [list_metrics, get_metric, get_change, get_series, find_extreme, combine_metrics, monthly_snapshot, get_ratio]


TRANSIENT = ("503", "429", "UNAVAILABLE", "RESOURCE_EXHAUSTED", "overloaded")


def ask(question, retries=4):
    """Ask one question. Transient server errors (503/429) are retried with a short wait."""
    for attempt in range(retries):
        log = []
        try:
            text = llm.generate_with_tools(question, _build_tools(log), system=_system_prompt())
            if not text:
                text = "Cavab yaratmaq mumkun olmadi (alet cagirislari limiti ola biler)."
            return {"answer": text, "tool_calls": log}
        except Exception as e:
            err = str(e)[:300]
            if any(t in err for t in TRANSIENT) and attempt < retries - 1:
                time.sleep(5 * 2 ** attempt)
                continue
            return {"answer": "Texniki xeta: %s" % type(e).__name__, "tool_calls": log, "error": err}


DEMO = [
    "Son ayda umumi NPL nisbeti nece faizdir?",
    "2024-cu ilin dekabrindan indiye qeder NPL nisbeti nece deyisib?",
    "NPL nisbeti en yuksek hansi ayda olub ve nece faiz idi?",
    "2019-cu ilde NPL nisbeti nece idi?",
]

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    questions = sys.argv[1:] or DEMO
    for q in questions:
        r = ask(q)
        print("=" * 70)
        print("SUAL:", q)
        for c in r["tool_calls"]:
            print("  [alet]", c["tool"], c["args"])
        print("CAVAB:", r["answer"])
        if "error" in r:
            print("XETA:", r["error"])
