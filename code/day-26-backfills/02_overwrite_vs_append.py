"""Fix 2: erase, then write. Overwrite the month's partition; never append.

Build January once, then RE-run it twice each way (what happens when a backfill is retried).
"""
from pyspark.sql import functions as F
from _spark import spark
from pipeline import build_month

M = "2025-01"
s = spark(**{"spark.sql.sources.partitionOverwriteMode": "dynamic", "spark.ui.enabled": "false"})
total = lambda: s.read.parquet("data/bills").filter(F.col("month") == M).agg(F.sum("bill")).collect()[0][0]
others = lambda: s.read.parquet("data/bills").filter(F.col("month") != M).count()
before = others()
for mode in ("append", "overwrite"):
    build_month(s, M, mode="overwrite")                  # start clean
    build_month(s, M, mode=mode); build_month(s, M, mode=mode)
    print(f"{mode:<9} after 2 reruns -> January total ₹{total():,.0f}")
print(f"other months untouched: {others() == before} (dynamic partition overwrite only replaces January)")
s.stop()
