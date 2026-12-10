# Azerbaijan Credit Risk Monitor

[![Python](https://img.shields.io/badge/python-3.12-3776AB?style=flat-square&logo=python&logoColor=white&labelColor=0b1220)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/dashboard-Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white&labelColor=0b1220)](https://streamlit.io/)
[![Gemini](https://img.shields.io/badge/LLM-Gemini%20API-8957e5?style=flat-square&labelColor=0b1220)](https://ai.google.dev/)
[![License](https://img.shields.io/badge/license-MIT-2ea043?style=flat-square&labelColor=0b1220)](LICENSE)

Credit risk analytics for the Azerbaijani banking sector, built only on public data from the
Central Bank of Azerbaijan (CBAR) Statistical Bulletin: data pipeline, exploratory analysis,
an early warning index, forecasting benchmarks, a sector-level stress test, a Streamlit
dashboard, and an Azerbaijani-language LLM analytics assistant with number verification.

> **Status:** complete portfolio project. The data science part (notebooks 01-05), the dashboard,
> the AI assistant and the automatic monthly report are implemented and evaluated.
> See [docs/EVALUATION.md](docs/EVALUATION.md) for how the assistant was tested and what the
> scores do and do not mean.

**Public data, forecasts tested against a naive baseline, and an AI assistant that has to show where every number came from.**

| NPL ratio (Oct 2026) | Forecast vs naive baseline | Evaluation sets (dev) | Ungrounded numbers |
|:-:|:-:|:-:|:-:|
| **2.74%** | **no model beat it** | **28/28 - 14/14 - 10/10** | **0** |

<p align="center"><img src="docs/img/overview.png" alt="Overview tab" width="100%"></p>

| Early warning index | Verified monthly report | Ask AI (Azerbaijani) |
|:-:|:-:|:-:|
| <img src="docs/img/ewi.png" alt="EWI tab"> | <img src="docs/img/report.png" alt="Report tab"> | <img src="docs/img/ask-ai.png" alt="Ask AI tab"> |

| NPL and portfolio | Forecast vs naive baseline | Stress test |
|:-:|:-:|:-:|
| <img src="docs/img/portfolio.png" alt="NPL and portfolio tab"> | <img src="docs/img/forecast.png" alt="Forecast tab"> | <img src="docs/img/stress.png" alt="Stress test tab"> |## Dashboard

Run `streamlit run app/app.py`. Seven tabs:

| Tab | What it shows |
|---|---|
| Overview | KPI cards with month-over-month change, NPL trend |
| NPL and portfolio | NPL by segment, loan portfolio, provisions |
| EWI | Early warning index and its two sub-indices |
| Forecast | Walk-forward comparison of naive and Ridge models, 10-90% interval around the naive forecast (drift and ARIMA are in notebook 04) |
| Stress test | NPL shock and LGD scenarios, capital shortfall sensitivity |
| Report | Monthly credit risk report, every number verified against computed facts |
| Ask AI | Questions in Azerbaijani answered through tool calling |

## Key findings

- **The NPL ratio fell in 2022-2024 mostly because of the denominator.** The loan portfolio grew faster
  than NPL, so the ratio dropped even though the NPL amount did not fall in the same way.
- **The NPL amount has risen about 50% since end-2024, driven by consumer credit.**
  Latest data point (October 2026): NPL ratio 2.74% (consumer 3.65%, mortgage 0.79%),
  provisions cover NPL 2.16 times.
- **The business-segment NPL drop in Q4 2023 is not explained by write-offs.**
  Provisions did not fall and the implied write-off is small. Restructuring, reclassification or sales
  are possible, but cannot be confirmed with aggregate bank data.
- **No tested forecasting model beat the naive benchmark.** In walk-forward validation (1 and 3 month
  horizons) drift, ARIMA and Ridge did not improve on "next month equals this month".
  With only 59 months of NPL data, this is an honest result and is reported as such.
- **The early warning index is transparent, not predictive.** It combines z-scores in two sub-indices
  (credit quality, growth). Its level depends on the baseline period, its trend is robust.
- **The stress test is assumption-driven.** The capital shortfall is very sensitive to the share of
  provisions that can be used and to loss given default (LGD).
## AI analytics assistant

The assistant answers questions about the indicators in Azerbaijani. The model does **not** do the
arithmetic: it calls pandas tools (`src/tools.py`) through Gemini function calling (google-genai SDK),
and the tools return the numbers.

- **Tool calling:** the LLM is the operator, the pandas tools are the calculator.
- **Grounding check:** every number in an answer must appear in the tool results. Numbers that do not are
  counted as "ungrounded" and flagged.
- **Refusals:** if an indicator is not in the tools (for example LCR), the assistant says so instead of guessing.
- **Monthly report:** facts are computed in code, the text comes from a template, and `verify` checks that
  every number in the text exists in the facts before it is shown.

Example questions (asked in Azerbaijani): the latest consumer NPL ratio, how provision coverage changed
versus last month, the historical minimum and maximum of an indicator, a question with a false premise.

## How it works

```mermaid
flowchart LR
  A["CBAR Statistical Bulletin (xlsx)"] --> B["build_dataset.py: monthly panel"]
  B --> C["Notebooks 01-05: EDA, EWI, forecast, stress test"]
  B --> D["tools.py: pandas tools"]
  Q["Question in Azerbaijani"] --> E["agent.py: Gemini tool calling"]
  E -- "calls" --> D
  D -- "numbers" --> E
  E --> F{"Every number in the tool results?"}
  F -- "yes" --> G["Answer"]
  F -- "no" --> H["Flagged as ungrounded"]
  D --> R["report.py: facts, template, verify"]
  R --> T["Monthly report"]
```

1. **Data** (`src/build_dataset.py`): reads the CBAR bulletin and builds one monthly panel.
2. **Tools** (`src/tools.py`): pandas functions for levels, changes, ratios, history and monthly snapshots. All numbers come from here.
3. **Agent** (`src/agent.py`, `src/llm.py`): the LLM decides which tool to call and writes the answer in Azerbaijani. A grounding check compares every number in the answer with the tool results.
4. **Report** (`src/report.py`): facts are computed in code, the text comes from a template, and `verify` checks every number before it is shown.
5. **Dashboard** (`app/`): Streamlit app with a dark fintech theme and shared Altair chart palette.
## Evaluation

Three question sets in `eval/`, run with `python eval/run_eval.py testset.json`
(file name is relative to `eval/`). Expected answers are computed independently with pandas, not with `tools.py`.

| Set | Questions | Auto-scored | Result | Remaining |
|---|---|---|---|---|
| `testset.json` (base) | 36 | 28 | 28/28 | 8 refusal cases read by hand |
| `testset_hard.json` (paraphrase, English, multi-step, false premise) | 18 | 14 | 14/14 | 4 read by hand |
| `testset_ratio.json` (ratios, history) | 12 | 10 | 10/10 | 2 refusal cases read by hand |

Run of 2026-12-10: 0 ungrounded numbers, 0 technical errors.

**How to read these scores.** The sets are written by the author and are small, and fixes were tuned on them,
so these are development-set scores, not a guarantee for unseen questions. LLM answers can differ between runs.
A held-out question set is the next step for a real estimate. Details in [docs/EVALUATION.md](docs/EVALUATION.md).
## How the project evolved

Each stage started from a measurement, not a guess. Dates are from the commit history, so the whole build ran over 8-10 December 2026.

| When | Stage | What was measured and what changed |
|---|---|---|
| Dec 8 | Data science pipeline | Panel from the CBAR bulletin, EDA, early warning index, forecasting against a naive baseline, stress test, first dashboard |
| Dec 8 | Tool-calling agent | The LLM calls pandas tools and never computes numbers itself |
| Dec 9 | Base evaluation | 36 questions: **28/28** numeric answers correct, 8/8 refusals reviewed by hand |
| Dec 9 | Hard evaluation | 18 questions with a grounding-aware runner: **13/14** auto-scored, an arithmetic gap found; added `combine_metrics`, a date-aware prompt and unit rules, then **14/14** |
| Dec 9 | Ratio tool | `get_ratio` (ROE, ROA, loan/deposit, capital/assets, cost of risk, overdue share) with history context; ratio set measured before and after fixes over 3 stable runs |
| Dec 9 | Monthly report | `monthly_snapshot` with code-computed direction and signal, template text, number verification, Report tab |
| Dec 9-10 | Dashboard polish | Dark theme, KPI deltas, consistent "flat" threshold, formatted tables, EWI explanation, Ask AI as the last tab |
| Dec 10 | Re-evaluation | Stale ROE refusal question replaced with LCR; all three sets re-run: **0 ungrounded numbers, 0 technical errors** |

Full numbers and caveats: [docs/EVALUATION.md](docs/EVALUATION.md).
## Project structure

```
azerbaijan-credit-risk-monitor/
|-- app/            Streamlit dashboard (app.py, charts, tabs, theme)
|-- data/           processed CSV files (inputs and outputs of the notebooks)
|   `-- raw/        CBAR bulletin (not tracked, see "Data")
|-- notebooks/
|   |-- 01_data_collection.ipynb   builds panel_v2.csv from the bulletin
|   |-- 02_eda.ipynb               exploratory data analysis
|   |-- 03_early_warning_index.ipynb
|   |-- 04_forecasting.ipynb       naive, drift, ARIMA, Ridge (walk-forward)
|   `-- 05_stress_test.ipynb       scenario grid and sensitivity
|-- src/
|   |-- build_dataset.py   builds monthly_panel.csv from the bulletin
|   |-- tools.py           pandas tools used by the assistant
|   |-- agent.py, llm.py   tool-calling loop and Gemini client
|   `-- report.py          monthly report: facts, template, verify
|-- eval/           question sets, runner, saved results
|-- docs/           EVALUATION.md, screenshots
|-- LICENSE
`-- requirements.txt
```
## How to run

```bash
pip install -r requirements.txt

# dashboard (run from the project root)
streamlit run app/app.py
```

The dashboard works without any API key. The Ask AI tab needs a Gemini key in a `.env` file
in the project root (the file is git-ignored):

```
GEMINI_API_KEY=your_key_here
LLM_MODEL=gemini-3.5-flash-lite
```
Free-tier quotas are small, so heavy evaluation runs can hit the daily limit.

```bash
# optional: rebuild monthly_panel.csv from the bulletin
python src/build_dataset.py "data/raw/Statistik bulleten oktyabr.xlsx"

# print the monthly report / run an evaluation set
python src/report.py
python eval/run_eval.py testset.json
```

Run the notebooks in order (01 to 05). They read and write files in `data/`.

## Data

All numbers come from the CBAR Statistical Bulletin (October 2026 edition): NPL by segment (table 5.7),
loan portfolio (5.5), balance sheet (5.2), profit and loss (5.3) and overdue loans (2.7).
The NPL series starts in December 2021 (59 monthly observations); other tables start in December 2019
or earlier. The bulletin reports year-to-date figures, so `build_dataset.py` converts them to monthly values
(January keeps its value, later months are the difference from the previous month) and drops 2019, whose
December value is a full-year figure. The raw bulletin is not included in this repository. Download it from
the CBAR website and place it in `data/raw/`. The processed CSV files are included, so the notebooks and the
dashboard run without it.

## Limitations

- Short history: 59 months of NPL data, so models and statistics have little power.
- Sector-level aggregates only. No bank-level or customer-level data.
- No causal claims. Correlations are computed on first differences and are exploratory
  (multiple comparisons, look-ahead bias is avoided in the forecasting section).
- The early warning index is normalized with the mean and standard deviation of the whole window, so it is a
  descriptive indicator, not a real-time signal. A rolling version would be needed for that.
- ROE and ROA are rolling 12-month profit over end-of-period capital and assets (an approximation).
  The overdue-loan share covers all credit institutions, not only banks.
- The stress test is a simple scenario tool, not a regulatory stress test.
- The assistant answers only about indicators available in its tools. Its evaluation sets are small and
  author-written (see Evaluation).
- This is a portfolio project, not a decision-making tool.

## Next steps

- A held-out question set for the assistant.
- Retrieval over CBAR documents (not implemented yet).
- An LLM-written report narrative, with `verify` and a fallback to the template.
- Bank-level data, if a public source is available.
