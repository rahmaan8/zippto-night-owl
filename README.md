# Zippto Night Owl

**Night delivery lost ₹6.32 lakh over eight weeks.** The average night order generated ₹48.71 after rider and packaging costs. Its share of the store bill was ₹70.23, leaving **−₹21.52 per delivery**. Daytime deliveries contributed ₹97.17 each.

[Open the live Streamlit dashboard](https://zippto-night-owl-rs-26.epicjet512.chatgpt.site/) · [Low-bandwidth view](https://zippto-night-owl-rs-26.epicjet512.chatgpt.site/lite) · [Read the PDF report](https://zippto-night-owl-rs-26.epicjet512.chatgpt.site/Zippto-Night-Owl.pdf) · [One-page CFO memo](report/CFO-Memo.pdf) · [12 answers and SQL](results/answers.md)

**Decision.** Restore the ₹25 fee. Run a four-week paid pilot in Bengaluru and test fewer open stores in Mumbai. Pause Hyderabad and Gurugram where closing the shift eliminates the cost. Protect delivery times and track all-hours contribution per customer before expanding.

## What the eight weeks showed

| Since 28 September 2026 | Night | Day |
|---|---:|---:|
| Delivered orders | 29,343 | 144,383 |
| Gross GMV | ₹13,940,154.26 | ₹83,063,651.18 |
| Net GMV | ₹13,561,155.98 | ₹81,559,868.43 |
| Average order value | ₹475.08 | ₹575.30 |
| On time | 80.31% | 66.58% |
| Refunded share of GMV | 2.72% | 1.81% |
| Contribution per order | −₹21.52 | +₹97.17 |

All four cities lost money at night. The per-order losses were ₹1.77 in Bengaluru, ₹9.41 in Mumbai, ₹50.65 in Gurugram and ₹52.14 in Hyderabad. At the observed mix the network needs 47.22 orders per open store-night to break even. It averaged 32.75.

**Growth.** Among 8,968 night buyers, 7,687 ordered at least twice. Random assignment gives stronger evidence on the waiver. The 21,098 users assigned free delivery made 0.746706 night orders each, versus 0.650129 for the 20,902 controls. The 14.85% lift (95% CI 10.09% to 19.83%) came with ₹12.48 less night contribution before fixed store costs per assigned user. Conversion rose 0.35 percentage points (95% CI −0.43 to +1.14). The lift fell from 31.90% in weeks 1–2 to 3.67% in weeks 7–8. There is no observation period after the waiver ends.

## Submission guide

| Requirement | Evidence |
|---|---|
| M1 · Data quality | [Before and after](results/quality.csv), [aliases](results/aliases.csv), [duplicate breakdown](results/duplicates.csv), [diagnostics](results/diagnostics.csv), [checks](results/checks.csv) |
| M2 · Unit economics | [Model and store calendar](sql/01_model.sql), [city and hour SQL](sql/03_economics.sql), [cost build-up](results/economics.csv), [calendar audit](results/store_calendar.csv) |
| M3 · All 12 answers | [Answer table with queries](results/answers.md), [CSV](results/answers.csv), [runnable SQL](sql/02_answers.sql), report pp. 8–9 |
| M4 · Experiment | [User-level SQL](sql/04_users.sql), [methods](src/experiment.py), [sample split](results/randomisation.csv), [balance](results/balance.csv), [effects](results/experiment.csv), [adjustment](results/adjusted.csv), [weekly lift](results/weekly.csv) |
| M5 · Dashboard | [Live Streamlit app](https://zippto-night-owl-rs-26.epicjet512.chatgpt.site/), [Python](streamlit_app.py), [aggregation SQL](sql/05_dashboard.sql) |
| M6 · Decision | [CFO memo](report/CFO-Memo.pdf), [complete report](report/Zippto-Night-Owl.pdf) |
| M7 · AI judgement | [Checks and an AI mistake](WALKTHROUGH.md#where-ai-helped-and-where-it-was-wrong), report p. 10 |
| Bonus · Daytime, forecast, data chat | [Daytime cohorts](results/daytime.csv), [forecast](results/forecast.csv), [backtest](results/backtest.csv), Ask the data tab in the app |

## Dashboard

The public app runs Streamlit in the browser through stlite. Its first visit loads Python and Streamlit from a CDN. The [quick view](https://zippto-night-owl-rs-26.epicjet512.chatgpt.site/lite) uses the same aggregate data without loading Python.

- Choose a city, hour band, launch week and experiment group. Select a city to reveal the store filter. W1 begins on 28 September, W8 on 16 November. All dates use IST.
- Six metrics and the contribution breakdown reflect the selection. The chart keeps all weeks for context and highlights a selected week. The peer table retains all stores in a chosen city.
- Repeat is the number of distinct customers with at least two deliveries divided by customers with at least one in that exact slice. It is recomputed for each filter combination.
- The experiment and forecast tabs show the full study population. Ask the data is a deterministic lookup over aggregates. Try “Which city had the lowest night margin?”, “Night AOV in Mumbai week 3”, or “What was the experiment lift?” It uses the current filters unless a supported term overrides them.

## Reproduce the results

Tested with Python 3.12, DuckDB 2.0.1 and Streamlit 1.68.0. The dashboard runs from checked-in aggregates. No account credentials or API keys are needed.

~~~sh
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
~~~

For the full analysis, run the following from the repository root. The download option retrieves the [supplied v1.1 archive](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip) and checks its SHA-256 before extracting the nine named inputs to `raw/`. Alternatively use `python run.py --zip /path/to/your.zip` for a local copy or `python run.py` after unzipping into `raw/`.

~~~sh
python -m pip install -r requirements-analysis.txt -r requirements.txt
python run.py --download
python tests/verify.py
python tests/test_app.py
~~~

The pipeline creates a local DuckDB database, refreshes the answer tables, economics, statistical outputs and dashboard aggregates, and stops on failed checks. The report and memo are fixed snapshots of v1.1. Raw files, individual customer results and the database are excluded from the public repository.

For SQL alone, start DuckDB in the repository root and run `.read sql/01_model.sql` followed by `.read sql/02_answers.sql`. The dashboard SQL is a template called three times by [the exporter](src/exports.py).

**Verification.** [The independent check](tests/verify.py) uses pandas, an explicit city dictionary, timezone conversion and a different duplicate selection. It reproduces all 12 answers and all 2,349 aggregate cells. The [Streamlit smoke test](tests/test_app.py) checks the default KPIs, changes all four filters, drills to a store and submits a question.

[Walkthrough notes and model assumptions](WALKTHROUGH.md) · Rahmaan S · India AI Open, Round 2
