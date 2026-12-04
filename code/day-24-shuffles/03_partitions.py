"""Fix 3: the right number of trucks.

spark.sql.shuffle.partitions (default 200) sets how many tasks read the shuffle.
Too many for small data = hundreds of near-empty tasks; too few for big data = huge tasks
that spill or run out of memory (Day 25). AQE merges the tiny ones at runtime.
"""
from pyspark.sql import functions as F
from _spark import spark
from _metrics import stage_metrics, mb

for parts, aqe in ((200, "false"), (200, "true"), (2, "false")):
    s = spark(**{"spark.sql.shuffle.partitions": str(parts), "spark.sql.adaptive.enabled": aqe,
                 "spark.sql.adaptive.advisoryPartitionSizeInBytes": "16m"})
    sales = s.read.parquet("data/sales.parquet")
    name = f"p{parts}{aqe}"; s.sparkContext.setJobGroup(name, name)
    out = sales.groupBy("customer_id").agg(F.sum("amount").alias("total"))
    sizes = out.groupBy(F.spark_partition_id()).count().collect()
    m = stage_metrics(s, name)
    print(f"shuffle.partitions={parts:<3} AQE {aqe:<5}: {len(sizes):>3} tasks after the shuffle, "
          f"biggest {max(r['count'] for r in sizes):>7,} customers, smallest {min(r['count'] for r in sizes):>7,}")
    s.stop()
