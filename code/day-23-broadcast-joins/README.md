# Day 23 · Broadcast joins: code

Sample data: 4,000,000 Diwali orders, a 500-row price list, and a 2,000,000-row catalog (`make_data.py`, not committed). Runs on local Spark. We compare **plans** (shuffle vs broadcast), not seconds: on a 2-core laptop with no network, timings are noise.

| File | Shows | Result on our machine |
|---|---|---|
| `make_data.py` | Writes orders, prices, catalog | 4M orders (23 MB), 500 prices (6 KB) |
| `01_shuffle_vs_broadcast.py` | Same join, two strategies | SortMergeJoin shuffles 2 tables; BroadcastHashJoin shuffles 0; same bill |
| `02_auto_broadcast.py` | The 10 MB auto threshold | 5,726-byte price list → broadcast; threshold -1 → sort-merge |
| `03_aqe_switch.py` | AQE switches mid-job after a filter | AQE off: SortMergeJoin · AQE on: BroadcastHashJoin |
| `04_phone_book.py` | Broadcasting a big table | fails: 9.7 MiB > driver limit (8 MiB, capped for the demo) |
| `platform_notes.sql` | Hints, thresholds, EXPLAIN | (notes, not run) |

Requirements: Python 3.10+, Java 17+, `pip install -r ../../requirements.txt`. Run `make_data.py` first.
