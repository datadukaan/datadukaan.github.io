# Day 25 · Out of memory: code

Sample data: 4,000,000 "wedding media" rows (`make_data.py`, not committed). Runs on local Spark and reads **real spill metrics** from Spark's stage metrics.

| File | Shows | Result on our machine |
|---|---|---|
| `make_data.py` | Writes media rows | 4M rows, 96 MB |
| `01_more_partitions.py` | Fix 1: sort with 2 vs 64 partitions (1 GB heap) | 83.6 MB spilled vs 0 |
| `02_driver.py` | Fix 2: `collect()` / `toPandas()` vs writing a table | collect and toPandas fail (52 / 137 MiB > 16 MiB cap); write OK |
| `03_overhead.py` | Fix 3: container = executor memory + overhead | the arithmetic for 4 setups |
| `platform_notes.sql` | Settings for partitions, driver, overhead | (notes, not run) |

Requirements: Python 3.10+, Java 17+, `pip install -r ../../requirements.txt`. Run `make_data.py` first.
