---
day: 26
module: "Big batch processing"
topic: "Backfills"
---
# Day 26 · Backfills

!!! abstract "In one line"
    When a bug makes months of data wrong, you **backfill**: rerun history with the fixed logic. Don't do it as one giant job. Go **one partition (month) at a time**, **overwrite** each partition instead of appending so reruns are safe, and run it **on its own cluster** so today's pipeline never waits.

<span class="dd-fix">partition-by-partition</span> <span class="dd-fix">overwrite, don't append</span> <span class="dd-fix">replaceWhere</span> <span class="dd-fix">isolated cluster</span>

## The story: Mummy vs the doodhwala 🥛

**Two years.** The doodhwala charged **₹2 extra** every single day. That's **₹1,460**! Mummy found out, and now she wants every bill checked again.

Your data team gets the same call. A bug in the pipeline, and two years of numbers are wrong. Now you have to **rerun history**. That's a **backfill**.

Rerun all two years in one giant job tonight? It runs for fourteen hours, crashes at ninety percent, and you start from zero.

## Why backfills go wrong

| Approach | What happens |
|---|---|
| One giant job over all history | Hours of work lost on any failure; huge shuffles and memory pressure (Days 24–25) |
| Append the corrected rows | Old wrong rows stay, new ones are added: totals double |
| Run it on the daily cluster | Today's pipeline queues behind it; dashboards go stale |
| No record of what's done | After a failure nobody knows which months are fixed |

```mermaid
flowchart LR
    B["Bug fixed"] --> L{"For each month"}
    L -->|"rebuild"| W["Overwrite that month's partition"]
    W --> D["Mark month done"]
    D --> L
    L -->|"failed"| R["Retry only that month"]
    T["Today's pipeline"] -.->|"own cluster, keeps running"| DB["Dashboard"]
```

The [code](https://github.com/datadukaan/datadukaan.github.io/tree/main/code/day-26-backfills) builds two years of milk bills (1,000 households × 730 days), first **with** the ₹2 bug, then backfills them.

??? example "Create the data (`make_data.py`)"
    ```python
    --8<-- "day-26-backfills/make_data.py"
    ```

??? example "The pipeline: one month at a time (`pipeline.py`)"
    ```python
    --8<-- "day-26-backfills/pipeline.py"
    ```

??? example "Two years built with the bug (`00_the_bug.py`)"
    ```python
    --8<-- "day-26-backfills/00_the_bug.py"
    ```

```text
bills built: 24 months · house 7 overcharged by ₹1,460 over 2 years
all bills total: ₹50,510,344
```

## Fix 1: One month at a time (partition by partition)

**Mummy:** checks the bills, January, then February.
**The app:** reprocess **one partition at a time** and record each finished month. If March fails, you only redo March: the other 23 months stay done.

??? example "Month-by-month backfill (`01_one_month_at_a_time.py`)"
    ```python
    --8<-- "day-26-backfills/01_one_month_at_a_time.py"
    ```

First run (March fails), then the same script again:

```text
to do: 24 months
  2025-03: FAILED (executor lost), the other months are unaffected
done so far: 23 of 24

to do: 1 months
done so far: 24 of 24
all bills total after the fix: ₹49,050,344
```

₹50,510,344 − ₹49,050,344 = **₹1,460,000**: exactly ₹2 × 730,000 deliveries removed.

## Fix 2: Erase, then write (overwrite the partition)

**Mummy:** rubs out the old total before writing the new one, or she counts it twice.
**The app:** **overwrite** the month's partition; never **append**. With `partitionOverwriteMode=dynamic` (or Delta's `replaceWhere`), only that month is replaced and every other month is untouched. Run it twice, same answer.

??? example "Append vs overwrite on a rerun (`02_overwrite_vs_append.py`)"
    ```python
    --8<-- "day-26-backfills/02_overwrite_vs_append.py"
    ```

```text
append    after 2 reruns -> January total ₹6,252,792
overwrite after 2 reruns -> January total ₹2,084,264
other months untouched: True (dynamic partition overwrite only replaces January)
```

With append, two retries tripled January. Reruns that are safe like this are called **idempotent**, and they get their own day next (Day 27).

!!! warning "Static overwrite wipes the whole table"
    Without `partitionOverwriteMode=dynamic` (or `replaceWhere`), `mode("overwrite")` on a partitioned Parquet table replaces **every** partition with just the month you wrote.

## Fix 3: Don't stop today's milk (isolate the backfill)

**Mummy:** still buys today's milk while checking old bills.
**The app:** run the backfill as a **separate job on its own cluster or queue**, with a cap on how many months run at once, so the daily pipeline is never stuck behind it.

??? example "A capped Airflow backfill DAG (`03_isolate_airflow.py`, not run)"
    ```python
    --8<-- "day-26-backfills/03_isolate_airflow.py"
    ```

Other things that keep a backfill quiet: process **newest months first** (the ones people look at), compare old vs new totals per month before swapping, and keep the previous table version so you can roll back.

## Where this lives in your tools

```sql
--8<-- "day-26-backfills/platform_notes.sql"
```

## When to use what

| Situation | Approach |
|---|---|
| Logic bug affecting months of data | Month-by-month backfill with overwrite |
| Delta / Databricks tables | `replaceWhere` / `INSERT … REPLACE WHERE` per month |
| Parquet / Hive tables | `partitionOverwriteMode=dynamic` + `INSERT OVERWRITE` |
| Orchestrated pipeline | Airflow backfill / catchup with `max_active_runs` and pools |
| Need to undo a bad backfill | Delta time travel / `RESTORE`, or write to a new table and swap |

## Interview questions

??? question "How would you backfill two years of data after fixing a bug?"
    Make the job parameterised by partition (e.g. month), make each run overwrite only its partition, run partitions in a controlled loop or orchestrator backfill with limited parallelism on separate compute, track completion, validate totals per partition, and keep the old version for rollback.

??? question "Why overwrite instead of append during a backfill?"
    Backfills get retried. Appending adds a second copy on every retry, so totals double; overwriting a partition gives the same result no matter how many times it runs (idempotent).

??? question "What's the difference between static and dynamic partition overwrite?"
    Static overwrite replaces the whole table (or the partitions named in the statement). Dynamic overwrite replaces only the partitions that appear in the data being written, leaving the rest untouched.

??? question "How do you stop a backfill from hurting daily jobs?"
    Run it on separate compute or a lower-priority queue, cap concurrency (Airflow `max_active_runs`, pools), schedule heavy parts off-peak, and avoid locking or rewriting partitions the daily job is writing.

## Run it yourself

```bash
git clone https://github.com/datadukaan/datadukaan.github.io.git
cd datadukaan.github.io && pip install -r requirements.txt
cd code/day-26-backfills
python make_data.py                # 2 years of deliveries
python 00_the_bug.py               # build bills WITH the ₹2 bug
python 01_one_month_at_a_time.py   # Fix 1 (March fails)
python 01_one_month_at_a_time.py   # rerun: only March
python 02_overwrite_vs_append.py   # Fix 2
```

## Further reading

- [Delta Lake: selectively overwrite data with replaceWhere](https://docs.delta.io/latest/delta-batch.html#overwrite)
- [Spark SQL: INSERT OVERWRITE and dynamic partitions](https://spark.apache.org/docs/latest/sql-ref-syntax-dml-insert-table.html)
- [Apache Airflow: catchup and backfill](https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dag-run.html#catchup)

---

*Watch the short version on [Instagram](https://instagram.com/datadukaan) or [YouTube](https://youtube.com/@datadukaan). Previous: [Day 25](day-25-out-of-memory.md). Next: Day 27.*
