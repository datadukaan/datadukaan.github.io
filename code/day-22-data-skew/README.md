# Day 22 · Data skew: code

Sample data: 3,000,000 Diwali orders, 60% from Mumbai, plus a 10-row city table (`make_data.py`, not committed). Runs on local Spark. We compare **rows per task** (the Spark UI's max vs median), because on a 2-core laptop timings are mostly JVM warm-up noise.

| File | Shows | Result on our machine |
|---|---|---|
| `make_data.py` | Writes skewed orders + tiny city table | 3,000,000 orders, 60% Mumbai |
| `01_find_skew.py` | Shuffle join with AQE/broadcast off | biggest task 1,799,418 rows vs median 266,878 (7×) |
| `02_broadcast.py` | Fix 1: broadcast the city table | BroadcastHashJoin, tasks even (1×) |
| `03_salting.py` | Fix 2: salt Mumbai into 10 keys | biggest task 480,740 vs median 333,398 (1×) |
| `04_aqe.py` | Fix 3: AQE skew join | `SortMergeJoin(skew=true)`, 10 → 11 join tasks |
| `platform_notes.sql` | Spark SQL / Databricks versions | (notes, not run) |

Requirements: Python 3.10+, Java 17+, `pip install -r ../../requirements.txt`. Run `make_data.py` first.
