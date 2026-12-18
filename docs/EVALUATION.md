# Evaluation log

How the assistant is measured, what failed, and what changed. Numbers come from `eval/results_*.json`.
Model: gemini-3.5-flash-lite (free tier), temperature 0. Last full re-run: 2026-12-10.

## Method

- Three question sets in `eval/`:
  - `testset.json`: 36 questions (14 value, 8 change, 6 extreme, 8 refusal).
  - `testset_hard.json`: 18 questions (Azerbaijani letters, paraphrases, English, multi-step, arithmetic, relative time, false premise).
  - `testset_ratio.json`: 12 questions (7 ratio, 2 history, 1 change, 2 refusal).
- Expected answers are computed directly from `data/monthly_panel.csv` with pandas, independently of `src/tools.py`.
- A numeric answer passes only if the expected number is in the answer AND in a tool result.
  Decimals in an answer that no tool returned are flagged as "ungrounded".
- Refusal and open-ended questions are read by hand (8 + 4 + 2 = 14 questions).

## Results

Auto-scored questions only: 28 in the base set, 14 in the hard set, 10 in the ratio set.

| Date | Set | Change | Result | Ungrounded | Notes |
|---|---|---|---|---|---|
| 2026-12-08 | demo | first demo, 4 questions | 3/4 | - | 1 lost to a server 503 |
| 2026-12-08 23:56 | base | first run | 28/28 | 0 | 8/8 refusals correct by hand |
| 2026-12-09 01:02 | hard | first run | 13/14 | 0 | agent listed two numbers but did not add them |
| 2026-12-09 14:22 | hard | + `combine_metrics` tool, prompt rules | 12/14 | 0 | addition fixed; the "last year" question flipped |
| 2026-12-09 14:45 | hard | + today's date in prompt, retry backoff | 14/14 | 0 | |
| 2026-12-09 14:51 | base | regression run | 28/28 | 2 | one answer converted mln AZN to billions |
| 2026-12-09 15:29 | base | re-run after the unit rule | 28/28 | 0 | |
| 2026-12-09 15:32 | hard | re-run | 14/14 | 0 | |
| 2026-12-09 16:11 | ratio | first run, `get_ratio` added | 9/10 | 0 | |
| 2026-12-09 16:14 | ratio | second run | 8/10 | 0 | |
| 2026-12-09 16:20-16:23 | ratio | after fixes, 3 consecutive runs | 10/10 each | 0 | stable |
| 2026-12-09 16:30 | base | regression run | 28/28 | 0 | |
| 2026-12-10 22:24 | base | re-run, Q36 replaced | 28/28 | 0 | 0 technical errors |
| 2026-12-10 22:32 | hard | re-run | 14/14 | 0 | 0 technical errors |
| 2026-12-10 22:34 | ratio | re-run | 10/10 | 0 | 0 technical errors |
## What was found and changed

1. A server 503 broke 1 of the first 4 answers. Added retries with backoff.
2. The agent refused to add two numbers (by design the LLM never computes). Added a `combine_metrics` tool so the arithmetic still happens in code.
3. Relative dates ("last year") were unstable: the same question passed once and failed once, because the agent did not know today's date. Added the date and the latest data month to the prompt.
4. Answers exposed internal metric names and rule text. Added prompt rules for plain wording.
5. The grounding check flagged an answer that converted mln AZN to billions. Added a rule to keep units as returned by the tools.
6. Ratios (ROE, ROA, loan/deposit, capital/assets, cost of risk, overdue share) were not available as tools. Added `get_ratio` with history context and a separate 12-question ratio set. Two early runs scored 9/10 and 8/10; after fixes, three consecutive runs scored 10/10.
7. Three further errors were found and fixed in code or in the prompt, then re-checked: the overdue-loan share was confused with the NPL ratio; a value of 2.035 was rounded twice (to 2.04); a question about a historical minimum and maximum was answered with the wrong tool.
8. The wording of direction (increase, decrease, flat) was left to the LLM. It is now computed in code in `monthly_snapshot`, with fixed Azerbaijani wording.
9. One refusal question (Q36) asked for ROE, which became a supported metric. It was replaced with LCR, which is not in the tools, so the question still tests a refusal.

## Limitations

- The questions are written by the author, and fixes were tuned on these sets, so 28/28, 14/14 and 10/10 are development-set scores, not an estimate of how the assistant generalises. A held-out question set is the next step.
- The sets are small (28, 14 and 10 auto-scored questions) and results vary between runs: the ratio set scored 9/10, 8/10 and then 10/10 over one afternoon.
- A pass means the number is correct, not that the wording is good. Direction (increase vs decrease) is not checked automatically.
- The grounding check finds numbers the tools did not return. It does not prove that a claim built from correct numbers is right.
- Refusals are judged by hand (14 questions).
- One free-tier model only; no comparison with other models yet.
- The free-tier quota is per project, so heavy runs can hit the daily limit. The runner does not stop early on a 429 yet.

## How to reproduce

From the project root, with `GEMINI_API_KEY` in `.env`:
`python eval/run_eval.py testset.json`, then `testset_hard.json` and `testset_ratio.json`.
The file name is relative to `eval/`. Results are saved as `eval/results_<set>_<model>_<timestamp>.json`.