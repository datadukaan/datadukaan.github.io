"""Fix 2: spoons in one box. Partial aggregation sums on each machine BEFORE the shuffle.

sum() can be pre-aggregated: each task sends one subtotal per city.
collect_list() keeps every value: it still sends one record per task and city,
but each record carries every amount, so the bytes stay big.
"""
from pyspark.sql import functions as F
from _spark import spark
from _metrics import stage_metrics, mb

s = spark(**{"spark.sql.adaptive.enabled": "false", "spark.sql.shuffle.partitions": "8"})
sales = s.read.parquet("data/sales.parquet")

def run(name, df):
    s.sparkContext.setJobGroup(name, name); df.collect()
    m = stage_metrics(s, name)
    print(f"{name:<22} records sent across the shuffle {m['shuffle_records']:>4,}   bytes {mb(m['shuffle_write']):>9}")

run("sum per city", sales.groupBy("city").agg(F.sum("amount")))
run("collect_list per city", sales.groupBy("city").agg(F.size(F.collect_list("amount"))))
s.stop()
