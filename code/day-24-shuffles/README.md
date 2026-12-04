# Day 24 · Reducing and tuning shuffles: code

Sample data: 3,000,000 sales rows with "junk" columns (notes, raw JSON) and 200,000 customers (`make_data.py`, not committed). Runs on local Spark and reads **real shuffle bytes** from Spark's own stage metrics.

| File | Shows | Result on our machine |
|---|---|---|
| `make_data.py` | Writes sales (7 columns) + customers | 3M rows, 104 MB |
| `01_prune_early.py` | Fix 1: filter + select before the join | 176.5 MB → 47.8 MB shuffled |
| `02_partial_agg.py` | Fix 2: `sum` vs `collect_list` | 1.0 KB vs 11.2 MB shuffled |
| `03_partitions.py` | Fix 3: shuffle partitions and AQE | 200 near-empty tasks → AQE merges to 2 |
| `platform_notes.sql` | Spark SQL / Databricks settings | (notes, not run) |

Requirements: Python 3.10+, Java 17+, `pip install -r ../../requirements.txt`. Run `make_data.py` first.
