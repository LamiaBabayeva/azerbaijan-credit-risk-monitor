# Azerbaijan Credit Risk Monitor

Credit risk analytics for the Azerbaijani banking sector, built only on public data from the
Central Bank of Azerbaijan (CBAR) Statistical Bulletin: data pipeline, exploratory analysis,
an early warning index, forecasting benchmarks, a sector-level stress test and a Streamlit dashboard.

> **Status:** the data science part is complete. An Azerbaijani-language LLM analytics assistant
> (tool calling, RAG, evaluation set) is planned as the next stage and is **not** part of this repo yet.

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

## Project structure

```
azerbaijan-credit-risk-monitor/
├── app/app.py                      Streamlit dashboard
├── data/                           processed CSV files (inputs and outputs of the notebooks)
├── data/raw/                       CBAR bulletin (not tracked, see "Data")
├── notebooks/
│   ├── 01_data_collection.ipynb    builds panel_v2.csv from the bulletin
│   ├── 02_eda.ipynb                exploratory data analysis
│   ├── 03_early_warning_index.ipynb
│   ├── 04_forecasting.ipynb        naive, drift, ARIMA, Ridge (walk-forward)
│   └── 05_stress_test.ipynb        scenario grid and sensitivity
├── src/build_dataset.py            builds monthly_panel.csv from the bulletin
└── requirements.txt
```

## How to run

```bash
pip install -r requirements.txt

# dashboard (run from the project root)
streamlit run app/app.py

# optional: rebuild monthly_panel.csv from the bulletin
python src/build_dataset.py "data/raw/Statistik bulleten oktyabr.xlsx"
```

Run the notebooks in order (01 to 05). They read and write files in `data/`.

## Data

All numbers come from the CBAR Statistical Bulletin (October 2026 edition): NPL by segment (table 5.7),
loan portfolio (5.5), balance sheet (5.2), profit and loss (5.3) and overdue loans (2.7).
The NPL series starts in December 2021 (59 monthly observations); other tables start in December 2019
or earlier. The raw bulletin is not included in this repository. Download it from the CBAR website and
place it in `data/raw/`. The processed CSV files are included, so the notebooks and the dashboard
run without it.

## Limitations

- Short history: 59 months of NPL data, so models and statistics have little power.
- Sector-level aggregates only. No bank-level or customer-level data.
- No causal claims. Correlations are computed on first differences and are exploratory
  (multiple comparisons, look-ahead bias is avoided in the forecasting section).
- The stress test is a simple scenario tool, not a regulatory stress test.
- This is a portfolio project, not a decision-making tool.

## Next steps

- Azerbaijani-language LLM analytics assistant: tool calling over the computed indicators,
  RAG over CBAR documents, and a 30-50 question evaluation set.
- Automatic monthly report generated from each new bulletin.
- Bank-level data, if a public source is available.