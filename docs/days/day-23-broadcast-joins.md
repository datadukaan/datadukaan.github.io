---
day: 23
module: "Big batch processing"
topic: "Broadcast joins"
---
# Day 23 · Broadcast joins

!!! abstract "In one line"
    Joining a huge table to a small one with the default **shuffle join** moves the huge table across the network just to look up a few rows. A **broadcast join** copies the small table to every task instead, so the big table never moves. Spark does it **automatically under 10 MB**, **AQE** can switch to it mid-job, and **never broadcast a big table**: every worker has to hold a full copy.

<span class="dd-fix">broadcast hash join</span> <span class="dd-fix">autoBroadcastJoinThreshold</span> <span class="dd-fix">AQE</span>

## The story: fifty boys, one price list 🧾

**Your join moves 500 GB to read a table that fits on one page.** The report is late, the cloud bill goes up and your manager is angry.

Raju has **fifty delivery boys**, each holding a stack of Diwali orders. Before they leave, every order needs a **price** from one small **price list** in the shop office.

By default, Spark makes every boy walk his **entire stack** to the office, sorted by item, so the clerks can match each order with its price and hand everything back. For 500 GB of orders, that walk takes **forty minutes**. That walk is a **shuffle**.

The smarter move: **photocopy the price list**, give every boy his own copy, and let him match prices right where he's standing. Nothing moves except one small page, and forty minutes becomes about four. That's a **broadcast join**.

## Why the default join is slow here

| Join strategy | What moves | Good when |
|---|---|---|
| **Sort-merge join** (default for big tables) | Both tables are shuffled by the join key, then sorted and merged | Both sides are big |
| **Broadcast hash join** | Only the small table, copied once to every executor | One side is small (MBs) |
| Shuffle hash join | Both shuffled, small side hashed per partition | Medium side, no sort wanted |

```mermaid
flowchart LR
    subgraph S["Sort-merge join (default)"]
      O1["500 GB orders"] -->|shuffle| X1["Exchange"]
      P1["1-page price list"] -->|shuffle| X2["Exchange"]
      X1 & X2 --> J1["Join"]
    end
    subgraph B["Broadcast join"]
      P2["1-page price list"] -->|"copy to every task"| J2["Join where<br/>the orders already are"]
      O2["500 GB orders"] --> J2
    end
```

## Fix 1: Photocopy the price list (broadcast join)

**Raju:** give every boy his own copy of the price list.
**The app:** wrap the small side in `broadcast()` (or use the `/*+ BROADCAST(t) */` hint). The driver collects the small table once, ships a copy to every executor, and each task joins the orders it already has. The big table is **never shuffled**.

The [code](https://github.com/datadukaan/datadukaan.github.io/tree/main/code/day-23-broadcast-joins) uses 4,000,000 orders and a 500-row price list. We compare the **plans**, not seconds: on a 2-core laptop with no network, the shuffle costs almost nothing, so timings would hide the point. On a cluster, the shuffle is network traffic for the whole big table.

??? example "Create the data (`make_data.py`)"
    ```python
    --8<-- "day-23-broadcast-joins/make_data.py"
    ```

??? example "Shuffle join vs broadcast join (`01_shuffle_vs_broadcast.py`)"
    ```python
    --8<-- "day-23-broadcast-joins/01_shuffle_vs_broadcast.py"
    ```

```text
shuffle join    SortMergeJoin      tables shuffled: 2   bill ₹12,020,328,859
broadcast join  BroadcastHashJoin  tables shuffled: 0   bill ₹12,020,328,859
```

Same bill, zero shuffles. The 4M orders stay where they were read.

| Good at | Watch out for |
|---|---|
| No shuffle of the big table, no sort | The small side must fit in driver and executor memory |
| Also removes join skew (Day 22) | Each executor holds a full copy: 200 executors = 200 copies |
| Works for inner, left and semi joins with the big table on the streaming side | Can't broadcast the preserved side of an outer join (e.g. the left side of a LEFT JOIN) |

## Fix 2: Let Spark do it (auto threshold)

**Raju:** the clerk photocopies anything under one page without being asked.
**The app:** Spark estimates each side's size. If one is under `spark.sql.autoBroadcastJoinThreshold` (**10 MB** by default), it broadcasts automatically.

??? example "The auto threshold (`02_auto_broadcast.py`)"
    ```python
    --8<-- "day-23-broadcast-joins/02_auto_broadcast.py"
    ```

```text
threshold  10MB: price list estimated at 5,726 bytes -> BroadcastHashJoin
threshold    -1: price list estimated at 5,726 bytes -> SortMergeJoin
```

## Fix 3: Switch mid-job (AQE)

**Raju:** the clerk notices that after filtering, only a few items are left, and photocopies them on the spot.
**The app:** sometimes Spark can't know up front that a table will be small: here, a 2,000,000-row catalog filtered down to 2,000 rows. With **AQE**, Spark runs the filter, sees the real size, and **rewrites the join as a broadcast at runtime**.

??? example "AQE switches the join (`03_aqe_switch.py`)"
    ```python
    --8<-- "day-23-broadcast-joins/03_aqe_switch.py"
    ```

```text
AQE false: catalog rows after filter 2,000 -> final join: SortMergeJoin  (matched 8,134 orders)
AQE true : catalog rows after filter 2,000 -> final join: BroadcastHashJoin  (matched 8,134 orders)
```

## The trap: don't photocopy a phone book

**Raju:** photocopying a phone book for fifty boys wastes paper and nobody can carry it.
**The app:** a broadcast is collected on the driver, then copied into **every executor's memory**. Broadcast a big table and you get driver or executor **out-of-memory** errors and broadcast timeouts (Spark also has a hard 8 GB limit per broadcast).

??? example "Broadcasting a big table (`04_phone_book.py`)"
    ```python
    --8<-- "day-23-broadcast-joins/04_phone_book.py"
    ```

```text
broadcast of the 2M-row catalog: FAILED
  Total size of serialized results of 2 tasks (9.7 MiB) is bigger than spark.driver.maxResultSize (8.0 MiB)
```

We capped the driver at 8 MB so the failure is quick and safe; on a real cluster the same mistake shows up with GBs.

**Rule of thumb:** broadcast tables of a few MB up to a few hundred MB, and only when executors have room. Raise the threshold deliberately, never to "make the join fast" on a table that keeps growing.

## Where this lives in your tools

```sql
--8<-- "day-23-broadcast-joins/platform_notes.sql"
```

## When to use what

| Situation | Approach |
|---|---|
| Big fact table + small dimension (prices, cities, currencies) | Broadcast join (auto or hint) |
| Spark picks sort-merge for a table you know is small | `broadcast()` / `BROADCAST` hint, or fix stale stats |
| Small side only after a filter | AQE (on by default since Spark 3.2) |
| Both sides big | Sort-merge join; tune partitions; salt if skewed (Day 22) |
| "Small" table growing every month | Monitor its size; don't hard-code a hint that will one day broadcast GBs |

## Interview questions

??? question "What is a broadcast join and when does Spark use it?"
    The small side is sent to every executor so each task joins its local partition of the big side without a shuffle. Spark uses it automatically when a side's estimated size is under `spark.sql.autoBroadcastJoinThreshold` (10 MB), when you add a broadcast hint, or when AQE sees at runtime that a side is small.

??? question "Why is a sort-merge join expensive for a big + small join?"
    Both sides are shuffled by the join key and sorted. That moves the entire big table across the network just to meet a few rows of the small one.

??? question "What can go wrong with broadcasting?"
    The table is collected on the driver and held in every executor's memory: too big causes out-of-memory errors or broadcast timeouts. The preserved side of an outer join can't be broadcast, and stale size estimates can make Spark broadcast something larger than expected.

??? question "How do you check which join Spark chose?"
    `EXPLAIN` / `df.explain()`: look for `BroadcastHashJoin` vs `SortMergeJoin` with `Exchange hashpartitioning`, or the SQL tab in the Spark UI.

## Run it yourself

```bash
git clone https://github.com/datadukaan/datadukaan.github.io.git
cd datadukaan.github.io && pip install -r requirements.txt
cd code/day-23-broadcast-joins
python make_data.py                # orders, prices, catalog
python 01_shuffle_vs_broadcast.py  # 2 shuffles vs 0
python 02_auto_broadcast.py        # the 10 MB threshold
python 03_aqe_switch.py            # AQE switches mid-job
python 04_phone_book.py            # the trap
```

## Further reading

- [Spark SQL performance tuning: join strategy hints and AQE](https://spark.apache.org/docs/latest/sql-performance-tuning.html)
- [Spark SQL join hints](https://spark.apache.org/docs/latest/sql-ref-syntax-qry-select-hints.html)
- [Databricks: Adaptive query execution](https://docs.databricks.com/en/optimizations/aqe.html)

---

*Watch the short version on [Instagram](https://instagram.com/datadukaan) or [YouTube](https://youtube.com/@datadukaan). Previous: [Day 22](day-22-data-skew.md). Next: [Day 24](day-24-shuffles.md).*
