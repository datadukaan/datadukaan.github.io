"""Fix 1: broadcast join. The city table is tiny, so send a copy to every task.

No shuffle of the big table: Mumbai rows are matched wherever they already are.
"""
from pyspark.sql.functions import broadcast
from _spark import spark
from _skew import report

s = spark(**{"spark.sql.adaptive.enabled": "false", "spark.sql.autoBroadcastJoinThreshold": "-1",
             "spark.sql.shuffle.partitions": "10", "spark.sql.files.maxPartitionBytes": "2m"})
orders, cities = s.read.parquet("data/orders.parquet"), s.read.parquet("data/cities.parquet")
j = orders.join(broadcast(cities), "city")
print("plan uses:", "BroadcastHashJoin" if "BroadcastHashJoin" in j._jdf.queryExecution().executedPlan().toString() else "?")
report("broadcast join", j)
s.stop()
