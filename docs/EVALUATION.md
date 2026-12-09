# Evaluation log

How the assistant is measured, what failed, and what changed. Numbers come from `eval/results_*.json`.
Model: gemini-3.5-flash-lite (free tier), temperature 0.

## Method

- Question sets: `eval/testset.json` (36 questions: 14 value, 8 change, 6 extreme, 8 refusal) and
  `eval/testset_hard.json` (18 questions: Azerbaijani letters, paraphrases, multi-step, traps).
- Expected answers are computed directly from `data/monthly_panel.csv` with pandas, independently of `src/tools.py`.
- A numeric answer passes only if the expected number is in the answer AND in a tool result.
  Decimals in an answer that no tool returned are flagged as "ungrounded".
- Refusal and open-ended questions are read by hand.

## Results

| Date | Change | Base set | Hard set | Notes |
|---|---|---|---|---|
| 2026-12-08 | first demo, 4 questions | - | - | 3 correct, 1 lost to a server 503 |
| 2026-12-08 | base set, first run | 28/28 auto, 8/8 refusals by hand | - | |
| 2026-12-09 | hard set, first run | - | 13/14 | agent listed two numbers but did not add them |
| 2026-12-09 | + combine_metrics tool, prompt rules | - | 12/14 | addition fixed; "last year" question flipped; 1 transient API error |
| 2026-12-09 | + today's date in prompt, retry backoff | - | 14/14 | |
| 2026-12-09 | regression run | 28/28, refusals 8/8 | - | 1 answer flagged: unit conversion to billions |

## What was found and changed

1. A server 503 broke 1 of the first 4 answers. Added retries with backoff.
2. The agent refused to add two numbers (by design the LLM never computes). Added a `combine_metrics` tool so the arithmetic still happens in code.
3. Relative dates ("last year") were unstable: the same question passed once and failed once. The agent did not know today's date. Added the date and the latest data month to the system prompt.
4. Answers exposed internal metric names and rule text. Added prompt rules for plain wording.
5. The grounding check flagged an answer that converted mln AZN to billions. Added a rule to keep units as returned by the tools.

## Limitations

- The questions are written by the author, and fixes were tuned on the hard set, so 14/14 is a development-set score, not an estimate of how it generalises. A held-out set is planned.
- The sets are small (28 and 14 auto-scored questions) and results vary between runs.
- A pass means the number is correct, not that the wording is good. Direction (increase vs decrease) is not checked automatically.
- Refusals are judged by hand. One free-tier model only; no comparison with other models yet.
