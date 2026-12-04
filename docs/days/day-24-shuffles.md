---
day: 24
module: "Big batch processing"
topic: "Reducing and tuning shuffles"
---
# Day 24 · Reducing and tuning shuffles

!!! abstract "In one line"
    Every `groupBy` and `join` packs rows and ships them to other machines: a **shuffle**, usually the slowest part of a Spark job. A bigger cluster doesn't help if you're shipping junk. **Filter and select first**, let **partial aggregation** shrink data before it moves, and use the **right number of shuffle partitions** (AQE merges the tiny ones).

<span class="dd-fix">filter + select early</span> <span class="dd-fix">partial aggregation</span> <span class="dd-fix">shuffle partitions</span> <span class="dd-fix">AQE</span>

## The story: Mummy says "take everything" 📦

**Shifting house in Mumbai.** The packers arrive, and Mummy says: "Take everything." Old newspapers, broken chairs, forty empty boxes. The shifting takes **three days**.

Your Spark job does the same thing. Every **group by**, every **join**, packs up rows and ships them to another machine. That's a **shuffle**, and it's usually the slowest part of the job.

A bigger truck? Useless. You're still shifting junk.

## Why shuffles are slow

A shuffle has three costs, and all three grow with the **bytes** you move:

| Step | What happens |
|---|---|
| Write | Each task sorts/partitions its rows by key and writes shuffle files to local disk |
| Network | Every reducer fetches its piece from every mapper across the network |
| Read | Reducers read, deserialize and (often) sort what they fetched |

```mermaid
flowchart LR
    subgraph M["Map side (each machine)"]
      A["rows"] --> F["filter + select<br/>(Fix 1)"] --> P["partial sum<br/>(Fix 2)"]
    end
    P -->|"Exchange = shuffle"| R1["task 1"]
    P --> R2["task 2"]
    P --> R3["… N tasks<br/>(Fix 3: right N)"]
```

## Fix 1: Throw out the junk first

**Raju:** throw out the newspapers and broken chairs before the packers come.
**The app:** filter rows and drop columns **before** the join or group-by. Spark's optimizer pushes simple filters and column pruning down for you, but not through Python UDFs, cached wide DataFrames, or `select("*")` results you keep, which is how junk usually ends up in real shuffles.

The [code](https://github.com/datadukaan/datadukaan.github.io/tree/main/code/day-24-shuffles) uses 3,000,000 sales rows with "junk" columns (delivery notes, raw app JSON), and reads **real shuffle bytes** from Spark's own stage metrics.

??? example "Create the data (`make_data.py`)"
    ```python
    --8<-- "day-24-shuffles/make_data.py"
    ```

??? example "Read shuffle metrics (`_metrics.py`)"
    ```python
    --8<-- "day-24-shuffles/_metrics.py"
    ```

??? example "Junk first (`01_prune_early.py`)"
    ```python
    --8<-- "day-24-shuffles/01_prune_early.py"
    ```

```text
take_everything shuffled  176.5 MB   rows out 3,000,000
junk_first     shuffled   47.8 MB   rows out 2,250,528
```

**3.7× less data** crossed the shuffle, just by dropping cancelled orders and three unused columns first.

## Fix 2: Spoons in one box (partial aggregation)

**Raju:** don't carry every spoon separately; pack them in one box.
**The app:** for `sum`, `count`, `min`, `max` and `avg`, Spark adds up on each machine **first** (`partial_sum` in the plan) and ships one small number per key. Functions that keep every value (`collect_list`, `collect_set`, `array_agg`, RDD `groupByKey`) can't shrink, so every value still travels.

??? example "sum vs collect_list (`02_partial_agg.py`)"
    ```python
    --8<-- "day-24-shuffles/02_partial_agg.py"
    ```

```text
sum per city           records sent across the shuffle   16   bytes    1.0 KB
collect_list per city  records sent across the shuffle   16   bytes   11.2 MB
```

Same 16 records (2 tasks × 8 cities), but each `collect_list` record carries every amount: **11,000× more bytes**.

## Fix 3: The right number of trucks (shuffle partitions)

**Raju:** two hundred trucks for one cupboard is waste; one truck for the whole building breaks down.
**The app:** `spark.sql.shuffle.partitions` (default **200**) sets how many tasks read the shuffle. Too many for small data means hundreds of near-empty tasks, each with scheduling overhead. Too few for big data means giant tasks that spill or run out of memory (Day 25). **AQE** merges tiny partitions at runtime ("sends the empty trucks home").

??? example "Partitions and AQE (`03_partitions.py`)"
    ```python
    --8<-- "day-24-shuffles/03_partitions.py"
    ```

```text
shuffle.partitions=200 AQE false: 200 tasks after the shuffle, biggest   1,076 customers, smallest     907
shuffle.partitions=200 AQE true :   2 tasks after the shuffle, biggest 100,026 customers, smallest  99,974
shuffle.partitions=2   AQE false:   2 tasks after the shuffle, biggest 100,152 customers, smallest  99,848
```

On our small data, AQE merged 200 near-empty tasks into 2 by itself. AQE only **merges**; for a 1 TB shuffle, 200 partitions would be ~5 GB each, so raise the number yourself (aim for roughly 100–200 MB per task).

| Knob | Default | When to change |
|---|---|---|
| `spark.sql.shuffle.partitions` | 200 | Big shuffles: raise it. Tiny data: lower it or rely on AQE |
| `spark.sql.adaptive.coalescePartitions.enabled` | true (with AQE) | Leave on |
| `spark.sql.adaptive.advisoryPartitionSizeInBytes` | 64 MB | Target size AQE merges toward |

## Where this lives in your tools

```sql
--8<-- "day-24-shuffles/platform_notes.sql"
```

## When to use what

| Situation | Approach |
|---|---|
| Wide tables joined as-is | Select only the columns you need, filter first |
| Aggregating per key | Use sum/count/avg; avoid `collect_list` unless you need every value |
| Joining a small table | Broadcast it and skip the shuffle entirely (Day 23) |
| Hundreds of tiny tasks | AQE coalescing, or lower `shuffle.partitions` |
| A few huge tasks, spill, OOM | Raise `shuffle.partitions` or `repartition` (Day 25); check for skew (Day 22) |

## Interview questions

??? question "What causes a shuffle?"
    Wide transformations that need rows with the same key together: groupBy/aggregations, joins (except broadcast), distinct, repartition, window functions with partitionBy, and sorts.

??? question "How do you reduce shuffle cost?"
    Move fewer bytes: filter and prune columns early, pre-aggregate (Spark does partial aggregation for most built-in aggregates), broadcast small tables, avoid unnecessary repartition, and size shuffle partitions sensibly.

??? question "What does spark.sql.shuffle.partitions control, and what's a good value?"
    The number of tasks after a shuffle (default 200). Aim for roughly 100–200 MB per task; with AQE on, Spark merges small partitions automatically, but you still raise the number for very large shuffles.

??? question "Why is groupByKey worse than reduceByKey?"
    reduceByKey combines values on each map task before the shuffle; groupByKey ships every value across the network and only then groups them.

## Run it yourself

```bash
git clone https://github.com/datadukaan/datadukaan.github.io.git
cd datadukaan.github.io && pip install -r requirements.txt
cd code/day-24-shuffles
python make_data.py         # 3M sales rows with junk columns
python 01_prune_early.py    # Fix 1
python 02_partial_agg.py    # Fix 2
python 03_partitions.py     # Fix 3
```

## Further reading

- [Spark SQL performance tuning: shuffle partitions and AQE](https://spark.apache.org/docs/latest/sql-performance-tuning.html)
- [Spark RDD guide: shuffle operations](https://spark.apache.org/docs/latest/rdd-programming-guide.html#shuffle-operations)
- [Databricks: Adaptive query execution](https://docs.databricks.com/en/optimizations/aqe.html)

---

*Watch the short version on [Instagram](https://instagram.com/datadukaan) or [YouTube](https://youtube.com/@datadukaan). Previous: [Day 23](day-23-broadcast-joins.md). Next: [Day 25](day-25-out-of-memory.md).*
