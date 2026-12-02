---
day: 22
module: "Big batch processing"
topic: "Data skew"
---
# Day 22 · Data skew

!!! abstract "In one line"
    When one key (Mumbai) has most of the rows, a shuffle sends all of them to **one task**: 199 tasks finish in minutes, one runs for hours. Adding machines doesn't help. **Broadcast** the small table, **salt** the hot key into pieces, or let **AQE** split the giant partition for you.

<span class="dd-fix">broadcast join</span> <span class="dd-fix">salting</span> <span class="dd-fix">AQE skew join</span>

## The story: everyone's at paneer 🍢

**Shaadi buffet.** Ten counters. Nine are empty; one has a queue out the door. Everyone wants paneer.

Your data does the same thing. **60%** of Raju's Diwali orders are from **Mumbai**. Join them to the city table, and Spark sends every Mumbai row to the same task. **199 workers finish in 2 minutes. One worker takes 3 hours.** That's **data skew**.

Adding machines is useless: it's still **one** paneer counter.

## Why it happens in real systems

A shuffle (Day 21) sends every row with the same key to the same task, chosen by `hash(key) % partitions`. One task per key range means one task carries all of a hot key.

| Hot key | Where it comes from |
|---|---|
| One big city, store or seller | Real-world popularity (Mumbai, the flagship store, the top seller) |
| `NULL` / `"unknown"` / `-1` | Missing values all collapse into one key |
| Default or test IDs | Guest checkouts, a test customer used by every load test |
| Time keys | One day (Diwali, Black Friday) dwarfs the rest |

```mermaid
flowchart LR
    O["3M orders<br/>60% Mumbai"] -->|"shuffle by city"| T1["Task 1<br/>Mumbai: 1.8M rows<br/>3 hours"]
    O --> T2["Task 2<br/>267k rows"]
    O --> T3["Task …<br/>~133k rows"]
    T2 & T3 --> D["Done in<br/>2 minutes"]
    T1 --> L["Report late"]
```

## Find it first

In the Spark UI, open the slow stage and look at **Summary Metrics**: if the **Max** duration or shuffle read is many times the **Median**, it's skew. Then find the hot keys with a quick `GROUP BY key ORDER BY count DESC`.

The [code](https://github.com/datadukaan/datadukaan.github.io/tree/main/code/day-22-data-skew) uses 3,000,000 orders (60% Mumbai) and a 10-row city table. We compare **rows per task**, not seconds: on a 2-core laptop timings are mostly JVM warm-up noise, while on a cluster the biggest task decides when the stage ends.

??? example "Create the data (`make_data.py`)"
    ```python
    --8<-- "day-22-data-skew/make_data.py"
    ```

??? example "Rows per task helper (`_skew.py`)"
    ```python
    --8<-- "day-22-data-skew/_skew.py"
    ```

??? example "Find the skew (`01_find_skew.py`)"
    ```python
    --8<-- "day-22-data-skew/01_find_skew.py"
    ```

```text
orders per city:
  Mumbai     1,799,418
  Lucknow      133,941
  Delhi        133,740
  …
  Jaipur       132,833

shuffle join (skewed)   7 tasks  biggest 1,799,418 rows  median   266,878  (7x)  total ₹7,576,834,868
```

One task holds **1.8 million** rows while the median holds 267k. (Only 7 of the 10 shuffle partitions got data: with just 10 keys, some cities hash into the same partition.)

## Fix 1: Put paneer on every counter (broadcast join)

**Raju:** put paneer on **every** counter, and the queue spreads out by itself.
**The app:** the city table is tiny. Send a copy to every task, and each task joins the orders it already has. The big table is never shuffled, so the hot key never piles up. That's a **broadcast join**.

??? example "Broadcast the small side (`02_broadcast.py`)"
    ```python
    --8<-- "day-22-data-skew/02_broadcast.py"
    ```

```text
plan uses: BroadcastHashJoin
broadcast join          3 tasks  biggest 1,048,576 rows  median 1,048,576  (1x)  total ₹7,576,834,868
```

Tasks are now cut by **file size**, not by city, so they're even. Same total.

| Good at | Watch out for |
|---|---|
| Simplest fix, no shuffle of the big table | Only works when one side is small (default auto-threshold 10 MB) |
| Spark does it automatically below the threshold | Broadcasting something big runs the driver and executors out of memory |

Broadcast joins get their own day next (Day 23).

## Fix 2: Open more paneer counters (salting)

**Raju:** open ten paneer counters and send guests to them by token number.
**The app:** add a random **salt** from 0 to 9 to each order, so "Mumbai" becomes ten keys: Mumbai_0 … Mumbai_9. Copy each city row ten times, once per salt, so every piece still finds its match. Join on `(city, salt)`.

??? example "Salt the hot key (`03_salting.py`)"
    ```python
    --8<-- "day-22-data-skew/03_salting.py"
    ```

```text
shuffle join (skewed)   7 tasks  biggest 1,799,418 rows  median   266,878  (7x)  total ₹7,576,834,868
salted join            10 tasks  biggest   480,740 rows  median   333,398  (1x)  total ₹7,576,834,868
```

The biggest task drops from 1.8M to 481k rows, and the total is unchanged.

| Good at | Watch out for |
|---|---|
| Works when both sides are big | The small side grows ×N (here 10 rows → 100) |
| You control how many pieces | More code; salt only the hot keys if the other side is large |
| Also works for skewed aggregations (salt, aggregate, then aggregate again) | Pick N from the skew ratio (7× here → 8–10 pieces) |

## Fix 3: Hire a smart caterer (AQE)

**Raju:** a caterer who spots the long queue and opens counters by himself.
**The app:** **Adaptive Query Execution** (Spark 3.0+, on by default since 3.2) looks at real shuffle sizes at runtime. A partition bigger than **5× the median** and **256 MB** is split into smaller tasks, and the matching rows on the other side are copied to each piece.

??? example "AQE skew join (`04_aqe.py`)"
    ```python
    --8<-- "day-22-data-skew/04_aqe.py"
    ```

```text
AQE off: join tasks 10 · skew split: False · total ₹7,576,834,868
AQE on : join tasks 11 · skew split: True · total ₹7,576,834,868
```

The plan now says `SortMergeJoin(skew=true)`. AQE split Mumbai into 2 pieces here, because a skewed partition can only be split along the map tasks that wrote it, and our tiny file had 2. On a cluster with thousands of map tasks, it splits much finer.

| Good at | Watch out for |
|---|---|
| Zero code changes | Handles skewed **joins**; skewed aggregations and windows still need salting |
| Reacts to real data at runtime | Default thresholds (5×, 256 MB) can miss moderate skew; tune them |

## Where this lives in your tools

```sql
--8<-- "day-22-data-skew/platform_notes.sql"
```

## When to use what

| Situation | Approach |
|---|---|
| One side of the join is small | Broadcast join |
| Both sides big, Spark 3+ | Check AQE is on; tune the thresholds if the skew is missed |
| AQE can't help (aggregation, window, very hot key) | Salting |
| Hot key is `NULL` / unknown | Filter it out or handle it separately, then union |
| Adding executors | Doesn't fix skew: the hot task still runs on one core |

## Interview questions

??? question "How do you spot data skew?"
    In the Spark UI, a stage where most tasks finish quickly but a few run much longer, with max shuffle read far above the median. Confirm with a count by join or group key.

??? question "Why doesn't adding executors fix skew?"
    All rows for a key go to one task, and a task runs on one core. More executors only help the tasks that are already fast.

??? question "How does salting work in a join?"
    Add a random salt (0..N-1) to the skewed side's key, replicate the other side N times with each salt value, and join on (key, salt). The hot key's rows spread over N tasks, and each still meets its matching row.

??? question "What does AQE do about skew?"
    At runtime, after the shuffle map stage, it reads partition sizes. Partitions above the factor and byte thresholds are split into several tasks, and the other side's matching partition is replicated to each.

## Run it yourself

```bash
git clone https://github.com/datadukaan/datadukaan.github.io.git
cd datadukaan.github.io && pip install -r requirements.txt
cd code/day-22-data-skew
python make_data.py       # 3M orders, 60% Mumbai
python 01_find_skew.py    # biggest task vs median
python 02_broadcast.py    # Fix 1
python 03_salting.py      # Fix 2
python 04_aqe.py          # Fix 3
```

## Further reading

- [Spark SQL performance tuning: AQE and skew join](https://spark.apache.org/docs/latest/sql-performance-tuning.html#optimizing-skew-join)
- [Spark SQL join hints (BROADCAST)](https://spark.apache.org/docs/latest/sql-ref-syntax-qry-select-hints.html)
- [Databricks: Adaptive query execution](https://docs.databricks.com/en/optimizations/aqe.html)

---

*Watch the short version on [Instagram](https://instagram.com/datadukaan) or [YouTube](https://youtube.com/@datadukaan). Previous: [Day 21](day-21-distributed-processing.md). Next: [Day 23](day-23-broadcast-joins.md).*
