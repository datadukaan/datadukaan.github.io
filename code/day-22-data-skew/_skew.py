"""Helpers: report rows per task (the Spark UI's 'max vs median').

We compare rows per task, not seconds: on a 2-core laptop timings are mostly JVM
warm-up noise, while the biggest task's size is what decides runtime on a cluster.
"""
import statistics
from pyspark.sql import functions as F

def task_rows(df):
    """Rows handled by each task of the final stage, biggest first."""
    rows = df.groupBy(F.spark_partition_id().alias("task")).count().collect()
    return sorted((r["count"] for r in rows), reverse=True)

def report(name, df, n_tasks=None):
    total = df.agg(F.sum("amount")).collect()[0][0]
    sizes = task_rows(df)
    print(f"{name:<22} {len(sizes):>2} tasks  biggest {sizes[0]:>9,} rows  median {int(statistics.median(sizes)):>9,}"
          f"  ({sizes[0] / max(1, statistics.median(sizes)):.0f}x)  total ₹{total:,}")
    return sizes
