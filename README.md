# Zippto Night Owl

A reproducible SQLite analysis and Streamlit dashboard for the India AI Open Zippto case. The analysis covers delivered orders across 16 weeks and focuses on the eight-week launch period from 28 September through 22 November 2026.

## Results

- [Answer table with SQL links](answer_table.md)
- [CFO memo and report with SQL appendix](report.pdf)
- [Streamlit dashboard](app.py)
- [Offline interactive dashboard](dashboard.html)
- [Bonus analyses](bonus_analysis.md)
- [Independent reconciliation](reconciliation.json)
- [Regression tests](tests/)
- [AI assistance and verification](ai_judgment.md)
- [Walkthrough notes](walkthrough.md)
- [18-minute mock walkthrough](mock_walkthrough.md)
- [Evaluation evidence](rubric_evidence.md)
- [Submission checklist](submission_checklist.md)

## Reproduce

Use Python 3.9 or newer. Obtain the original competition ZIP separately. The source data is not redistributed here.

```bash
python3 build.py /path/to/1797833337810-zippto_night_owl_v1.1.zip
python3 -m pip install -r requirements.txt
streamlit run app.py
```

The build creates `analysis.sqlite`, runs the 12 queries and writes the dashboard and audit aggregates. The supplementary user-level bootstrap takes about 10–20 seconds on a typical laptop. If the database already exists, choose a new path with `--db /path/to/new.sqlite` or remove the old generated database first. The dashboard uses precomputed daily aggregates and does not require the database.

To regenerate the PDF and answer table, install `requirements-report.txt` and run `python3 report.py`. To export the standalone HTML dashboard, run `python3 export_dashboard.py`.

## Structure

| File | Purpose |
|---|---|
| `build.py` | Loads the ZIP, converts timestamps to IST, builds the model and runs SQL |
| `sql/model.sql` | Deduplication, refund linkage, order and cost model |
| `sql/questions.sql` | All 12 answer queries |
| `sql/answers/` | Individual queries for the answer table |
| `sql/dashboard.sql` | Daily aggregates used by both dashboards |
| `app.py` | Streamlit dashboard with city, period and date filters |
| `report.py` | Generates the report and answer table |
| `verify.py` | Checks the generated database against the reported answers |
| `analytics.py` | User-level intervals, bootstrap, audit and economics exports |
| `sql/experiment_*.sql` | Experiment counts, city slices and contribution analysis |
| `sql/quality_audit.sql` | Cleaning and integrity checks |
| `sql/service_mix.sql` | Delivery promise comparison |
| `sql/city_economics.sql` | City cost bridge |
| `sql/refund_sensitivity.sql` | Illustrative refund treatment scenarios |
| `reconcile.py` | Independent CSV and Decimal calculation |

Run `python3 verify.py analysis.sqlite` after building.

Run the synthetic boundary tests and the independent CSV calculation with the commands below.

```bash
PYTHONPATH=. python3 -m unittest discover -s tests -v
python3 reconcile.py /path/to/1797833337810-zippto_night_owl_v1.1.zip --output reconciliation.json
```

The independent calculation uses Decimal arithmetic and reads the ZIP directly. It compares all 12 answers with the SQL outputs. The automated tests also cover IST boundaries, duplicate refunds, empty store-nights and assigned users with zero orders. GitHub Actions runs the synthetic and snapshot checks on each push.

## Definitions

Night is 00:00 to before 04:00 IST. Launch starts at 00:00 IST on 28 September 2026. Naive timestamps are treated as IST and explicit UTC timestamps are converted to IST. Duplicate order IDs are resolved in favor of app rows. Store IDs supply canonical city names. Test orders and non-delivered orders are excluded from order metrics.

Refund IDs end in `-R`. The original order determines the refund's city, date and period. Net GMV subtracts refunded GMV. AOV uses original GMV. Refund rate divides refunded GMV by original GMV.

The supplied cost sheet defines revenue as 22% of (GMV minus discount) plus delivery fees. Contribution subtracts hourly rider costs and packaging. Night contribution also subtracts INR 2,300 per enabled store per calendar night, including nights with no orders. The observation window contains 56 dates and 16 enabled stores. No additional refund adjustment is applied to the cost-sheet revenue formula. This assumption is disclosed in the report.

The experiment uses all assigned users in each arm, including users with zero night orders. Lift is the ratio of the two unrounded orders-per-user rates minus one.

## Hosting

The Streamlit entry point is `app.py`. Include `daily.json` and `requirements.txt` in the public repository. Follow the [Streamlit deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) after connecting GitHub. A hosted deployment must be checked in a signed-out browser before its URL is submitted. The offline HTML is useful for review and does not provide a public dashboard URL.

## Submission summary

Built a dashboard comparing Zippto's day and night delivery economics across four cities.
SQLite queries clean mixed time zones, deduplicate orders, link refunds and calculate contribution and experiment lift.
Next, I would test night pricing and staffing changes against incremental contribution per assigned user.

## Reproducibility and ownership

Review the SQL and walkthrough notes before submitting. Run the build and verify the results yourself. Keep a truthful record of your work and any AI assistance. Use your actual repository history and deployment links in the submission.
