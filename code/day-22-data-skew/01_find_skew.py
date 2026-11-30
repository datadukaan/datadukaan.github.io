"""Step 0: find it. A shuffle join sends every Mumbai row to one task.

Compare the biggest task to the median, just like the Spark UI's task summary.
AQE and broadcast are switched off here so we see the raw problem.
"""
from _spark import spark
from _skew import report

s = spark(**{"spark.sql.adaptive.enabled": "false", "spark.sql.autoBroadcastJoinThreshold": "-1",
             "spark.sql.shuffle.partitions": "10"})
orders, cities = s.read.parquet("data/orders.parquet"), s.read.parquet("data/cities.parquet")
print("orders per city:")
for r in orders.groupBy("city").count().orderBy("count", ascending=False).collect():
    print(f"  {r['city']:<10} {r['count']:>9,}")
print()
report("shuffle join (skewed)", orders.join(cities, "city"))
s.stop()
