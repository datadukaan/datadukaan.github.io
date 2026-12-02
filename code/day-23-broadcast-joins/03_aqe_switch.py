"""AQE switches to a broadcast mid-job once a filter makes a table small.

Before running, Spark can't tell how much of the 2M-row catalog survives the filter,
so the plan starts as a SortMergeJoin. At runtime AQE sees only 2,000 rows survived
and rewrites the join as a BroadcastHashJoin.
"""
from pyspark.sql import functions as F
from _spark import spark

for aqe in ("false", "true"):
    s = spark(**{"spark.sql.adaptive.enabled": aqe})
    orders, catalog = s.read.parquet("data/orders.parquet"), s.read.parquet("data/catalog.parquet")
    picked = catalog.filter(F.col("item_id") % 1000 == 7)           # 2,000 survivors; Spark can't know that up front
    q = orders.join(picked, "item_id").agg(F.count("*").alias("rows"), F.max(F.length("desc")).alias("w"))
    rows = q.collect()[0]["rows"]
    p = q._jdf.queryExecution().executedPlan().toString()
    kind = "BroadcastHashJoin" if "BroadcastHashJoin" in p else "SortMergeJoin"
    print(f"AQE {aqe:<5}: catalog rows after filter {picked.count():,} -> final join: {kind}  (matched {rows:,} orders)")
    s.stop()
