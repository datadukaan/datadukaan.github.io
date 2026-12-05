---
day: 25
module: "Big batch processing"
topic: "Out of memory"
---
# Day 25 · Out of memory

!!! abstract "In one line"
    A Spark job crashes with **OutOfMemoryError** when one task, the driver, or the container holds more than it has room for. A bigger machine only buys time. Use **more partitions** so each task holds a little, **don't `collect()`** big data onto the driver, and leave **memory overhead** so the container isn't killed.

<span class="dd-fix">more partitions</span> <span class="dd-fix">driver memory</span> <span class="dd-fix">memory overhead</span> <span class="dd-fix">spill</span>

## The story: "Storage full" at the wedding 📱

**Your cousin's wedding.** The bride is walking in, you hit record, and your phone says: **"Storage full."** Four thousand photos, three hundred videos, and two years of good-morning forwards.

Your Spark job does the same thing. One task tries to hold too much data in memory, and crashes: **OutOfMemoryError**, at 3 AM.

A new phone with more storage? Works till the next wedding.

## Where Spark runs out of memory

| Where | Typical message | Usual cause |
|---|---|---|
| **Executor** (a task) | `java.lang.OutOfMemoryError: Java heap space`, lots of spill | Partitions too big, skew (Day 22), huge broadcast (Day 23) |
| **Driver** | `Total size of serialized results … is bigger than spark.driver.maxResultSize`, driver OOM | `collect()`, `toPandas()`, broadcasting big tables |
| **Container** | `Container killed … exceeding memory limits`, exit code 137 | Python / native memory beyond heap + overhead |

```mermaid
flowchart TB
    subgraph C["Container (what YARN / Kubernetes allows)"]
      H["Executor heap<br/>spark.executor.memory<br/>(your data, shuffles, cache)"]
      O["Memory overhead<br/>spark.executor.memoryOverhead<br/>(Python, buffers, native)"]
    end
    D["Driver<br/>(Papa's old phone)"] -. "collect() pulls everything here" .- H
```

## Fix 1: Short clips, not one long video (more partitions)

**You:** record short clips instead of one two-hour video.
**The app:** split the data into **more partitions** so each task holds a little. When a task's data doesn't fit, Spark first **spills** to disk (slower, but alive); much bigger and it runs out of memory. Raise `spark.sql.shuffle.partitions`, lower `spark.sql.files.maxPartitionBytes`, or `repartition()` before a heavy step.

The [code](https://github.com/datadukaan/datadukaan.github.io/tree/main/code/day-25-out-of-memory) sorts 4,000,000 rows with a 1 GB heap and reads **real spill** from Spark's stage metrics.

??? example "Create the data (`make_data.py`)"
    ```python
    --8<-- "day-25-out-of-memory/make_data.py"
    ```

??? example "2 vs 64 partitions (`01_more_partitions.py`)"
    ```python
    --8<-- "day-25-out-of-memory/01_more_partitions.py"
    ```

```text
 2 partitions: ~2,000,000 rows per task · spilled   83.6 MB to disk
64 partitions: ~   62,500 rows per task · spilled    0.0 KB to disk
```

With 2 big partitions, each task had to spill 84 MB to disk; with 64 small ones, nothing spilled. Spill is the warning light before OOM.

## Fix 2: Don't fill Papa's old phone (protect the driver)

**You:** don't forward everything to Papa's old phone.
**The app:** the **driver** is one machine. `collect()` and `toPandas()` pull every row onto it. Write results to a table (or `limit()` / aggregate first) instead.

??? example "collect vs write (`02_driver.py`)"
    ```python
    --8<-- "day-25-out-of-memory/02_driver.py"
    ```

```text
collect()       FAILED: Total size of serialized results of 1 tasks (52.2 MiB) is bigger than spark.driver.maxResultSize (16.0 MiB)
toPandas()      FAILED: Total size of serialized results of 1 tasks (136.8 MiB) is bigger than spark.driver.maxResultSize (16.0 MiB)
write to table  OK
rows written: 4,000,000
```

We capped the driver at 16 MB so the failure is quick and safe. On a real cluster `maxResultSize` defaults to 1 GB, and past it the driver can run out of memory outright.

## Fix 3: Keep some space free (memory overhead)

**You:** a phone needs free space just to run its apps.
**The app:** a container is **executor memory + memory overhead**. Overhead (default 10%, minimum 384 MB) covers Python workers, network buffers and other native memory **outside** the JVM heap. If the process grows past heap + overhead, YARN or Kubernetes kills the container. PySpark jobs with pandas UDFs or heavy Python often need more.

??? example "Container arithmetic (`03_overhead.py`)"
    ```python
    --8<-- "day-25-out-of-memory/03_overhead.py"
    ```

```text
 executor memory   overhead  container  note
             4 GB     0.40 GB     4.40 GB  default 10%
            16 GB     1.60 GB    17.60 GB  default 10%
            16 GB     4.00 GB    20.00 GB  PySpark with pandas UDFs: give Python room
             8 GB     0.80 GB     8.80 GB  same 8 GB, Python needs 2 GB → killed

set with: spark.executor.memoryOverhead=4g  (or spark.executor.memoryOverheadFactor=0.2)
```

This one is arithmetic, not a run: a container kill needs a real cluster manager.

## Where this lives in your tools

```sql
--8<-- "day-25-out-of-memory/platform_notes.sql"
```

## When to use what

| Symptom | First thing to try |
|---|---|
| Executor OOM, heavy spill in the Spark UI | More shuffle partitions / repartition; check for skew (Day 22) |
| Driver OOM or `maxResultSize` error | Remove `collect()`/`toPandas()` on big data; don't broadcast big tables |
| "Container killed … exceeding memory limits", exit 137 | Raise `spark.executor.memoryOverhead` (especially PySpark) |
| Many cores per executor, all OOM together | Fewer `spark.executor.cores` so fewer tasks share one heap |
| Always OOM at the same step as data grows | Fix the data size per task first; add memory last |

## Interview questions

??? question "How do you debug an OutOfMemoryError in Spark?"
    Find where it happened (driver vs executor vs container kill) from the error and Spark UI. For executors, look at the failing stage: spill, task input sizes, and skew. For the driver, look for collect/toPandas/broadcast. For container kills, look at overhead and Python memory.

??? question "What is spill, and is it bad?"
    When a task's sort or aggregation buffer doesn't fit in execution memory, Spark writes part of it to disk and merges later. It keeps the job alive but costs disk I/O; heavy spill is a sign partitions are too big.

??? question "What is spark.executor.memoryOverhead?"
    Extra memory per executor container outside the JVM heap, for Python processes, network buffers, and other native allocations. Default is 10% of executor memory (at least 384 MB). Exceeding heap + overhead gets the container killed.

??? question "Why is collect() dangerous?"
    It brings the entire dataset to the single driver process. On big data that exceeds `spark.driver.maxResultSize` or the driver's memory. Write to storage, aggregate first, or use `limit()`/`take()` instead.

## Run it yourself

```bash
git clone https://github.com/datadukaan/datadukaan.github.io.git
cd datadukaan.github.io && pip install -r requirements.txt
cd code/day-25-out-of-memory
python make_data.py            # 4M media rows
python 01_more_partitions.py   # Fix 1: spill with 2 vs 64 partitions
python 02_driver.py            # Fix 2: collect vs write
python 03_overhead.py          # Fix 3: container arithmetic
```

## Further reading

- [Spark tuning guide: memory management](https://spark.apache.org/docs/latest/tuning.html#memory-management-overview)
- [Spark configuration: memory and overhead settings](https://spark.apache.org/docs/latest/configuration.html#application-properties)
- [Spark SQL performance tuning](https://spark.apache.org/docs/latest/sql-performance-tuning.html)

---

*Watch the short version on [Instagram](https://instagram.com/datadukaan) or [YouTube](https://youtube.com/@datadukaan). Previous: [Day 24](day-24-shuffles.md). Next: [Day 26](day-26-backfills.md).*
