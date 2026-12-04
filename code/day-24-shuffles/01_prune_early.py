"""Fix 1: throw out the junk first. Filter rows and drop columns BEFORE the shuffle.

'take_everything' joins the wide table as-is (all 7 columns, cancelled orders too) and
cleans up later. 'junk_first' keeps only paid orders and the 4 columns it needs.
We read real shuffle bytes from Spark's own stage metrics.

Note: Spark's optimizer can push simple filters and column pruning down by itself, but
not through things like Python UDFs, cached wide DataFrames or select("*") outputs you
keep, which is how junk usually ends up in real shuffles.
"""
from pyspark.sql import functions as F
from _spark import spark
from _metrics import stage_metrics, mb

s = spark(**{"spark.sql.autoBroadcastJoinThreshold": "-1", "spark.sql.adaptive.enabled": "false",
             "spark.sql.shuffle.partitions": "8"})
sales, cust = s.read.parquet("data/sales.parquet"), s.read.parquet("data/customers.parquet")

def run(name, df):
    s.sparkContext.setJobGroup(name, name)
    df.write.mode("overwrite").parquet(f"data/out_{name}")        # a real job writes everything it keeps
    m = stage_metrics(s, name)
    print(f"{name:<14} shuffled {mb(m['shuffle_write']):>9}   rows out {s.read.parquet(f'data/out_{name}').count():,}")

wide = sales.join(cust, "customer_id")                              # Mummy's way: every row, every column travels
lean = (sales.filter(F.col("status") == "paid")                     # fewer rows
             .select("order_id", "customer_id", "city", "amount")   # fewer columns
             .join(cust, "customer_id"))
run("take_everything", wide)
run("junk_first", lean)
s.stop()
