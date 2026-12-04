"""Fix 1: short clips, not one long video. More partitions = less data per task.

We sort 4M rows (a shuffle) with a small driver heap (local mode runs tasks in the driver JVM).
With 2 partitions each task holds ~2M rows and has to spill to disk; with 64 each holds ~60k.
Spill is Spark's safety valve before out-of-memory: slower, but alive.
"""
from pyspark.sql import functions as F
from _spark import spark
from _metrics import stage_metrics, mb

for parts in (2, 64):
    s = spark(**{"spark.driver.memory": "1g", "spark.sql.shuffle.partitions": str(parts),
                 "spark.sql.adaptive.enabled": "false"})
    media = s.read.parquet("data/media.parquet")
    name = f"p{parts}"; s.sparkContext.setJobGroup(name, name)
    media.orderBy("caption").write.mode("overwrite").parquet(f"data/sorted_{parts}")
    m = stage_metrics(s, name)
    print(f"{parts:>2} partitions: ~{4_000_000 // parts:>9,} rows per task · spilled {mb(m['spill_disk']):>9} to disk")
    s.stop()
