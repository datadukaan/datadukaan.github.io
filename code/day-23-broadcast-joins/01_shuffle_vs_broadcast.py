"""Shuffle join vs broadcast join on the same data.

Shuffle (sort-merge) join: BOTH tables are shuffled by item_id (every boy walks to the office).
Broadcast join: the 500-row price list is copied to every task; the 4M orders never move.
"""
from pyspark.sql import functions as F
from pyspark.sql.functions import broadcast
from _spark import spark

s = spark(**{"spark.sql.adaptive.enabled": "false", "spark.sql.autoBroadcastJoinThreshold": "-1",
             "spark.sql.shuffle.partitions": "8"})
orders, prices = s.read.parquet("data/orders.parquet"), s.read.parquet("data/prices.parquet")

def plan(df):
    p = df._jdf.queryExecution().executedPlan().toString()
    kind = "BroadcastHashJoin" if "BroadcastHashJoin" in p else "SortMergeJoin" if "SortMergeJoin" in p else "?"
    return kind, p.count("Exchange hashpartitioning")

def bill(df): return df.agg(F.sum(F.col("qty") * F.col("price")).alias("bill"))
jobs = {"shuffle join": bill(orders.join(prices, "item_id")), "broadcast join": bill(orders.join(broadcast(prices), "item_id"))}

# We compare the plans, not seconds: on a 2-core laptop with no network, timings are noise.
for k, q in jobs.items():
    total = q.collect()[0]["bill"]; kind, ex = plan(q)
    print(f"{k:<15} {kind:<18} tables shuffled: {ex}   bill ₹{total:,}")
s.stop()
