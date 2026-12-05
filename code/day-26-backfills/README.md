# Day 26 · Backfills: code

Sample data: two years of milk deliveries (1,000 households × 730 days = 730,000 rows), stored by month (`make_data.py`, not committed). `pipeline.py` builds one month's bills; `00_the_bug.py` builds all 24 months with the ₹2 overcharge we then fix.

| File | Shows | Result on our machine |
|---|---|---|
| `make_data.py` | Raw deliveries, partitioned by month | 730,000 rows, 24 months |
| `00_the_bug.py` | Two years built with the bug | ₹1,460 extra per household |
| `01_one_month_at_a_time.py` | Fix 1: month-by-month backfill with a done-list | March fails; rerun redoes only March |
| `02_overwrite_vs_append.py` | Fix 2: rerun twice with append vs overwrite | append 3× the total; overwrite unchanged |
| `03_isolate_airflow.py` | Fix 3: a separate, capped Airflow backfill DAG | (needs Airflow, not run) |
| `platform_notes.sql` | Delta `REPLACE WHERE`, dynamic partition overwrite | (notes, not run) |

Run in order: `make_data.py`, `00_the_bug.py`, then `01_one_month_at_a_time.py` twice, then `02_overwrite_vs_append.py`.
Requirements: Python 3.10+, Java 17+, `pip install -r ../../requirements.txt`.
