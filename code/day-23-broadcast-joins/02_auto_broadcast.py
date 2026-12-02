"""Spark broadcasts automatically when it estimates a side is under
spark.sql.autoBroadcastJoinThreshold (10 MB by default)."""
from _spark import spark

for threshold in ("10MB", "-1"):
    s = spark(**{"spark.sql.adaptive.enabled": "false", "spark.sql.autoBroadcastJoinThreshold": threshold})
    orders, prices = s.read.parquet("data/orders.parquet"), s.read.parquet("data/prices.parquet")
    est = prices._jdf.queryExecution().optimizedPlan().stats().sizeInBytes()
    p = orders.join(prices, "item_id")._jdf.queryExecution().executedPlan().toString()
    kind = "BroadcastHashJoin" if "BroadcastHashJoin" in p else "SortMergeJoin"
    print(f"threshold {threshold:>5}: price list estimated at {int(est):,} bytes -> {kind}")
    s.stop()
