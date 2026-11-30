"""Fix 3: AQE skew join. Spark 3+ spots the giant partition at runtime and splits it.

A partition is 'skewed' if it is > skewedPartitionFactor (5) x the median AND bigger
than skewedPartitionThresholdInBytes (256 MB by default). Our data is small, so we
lower the thresholds to see it happen.
"""
from pyspark.sql import functions as F
from _spark import spark

for on in (False, True):
    s = spark(**{"spark.sql.autoBroadcastJoinThreshold": "-1", "spark.sql.shuffle.partitions": "10",
                 "spark.sql.adaptive.enabled": str(on).lower(),
                 "spark.sql.adaptive.skewJoin.enabled": "true",
                 "spark.sql.adaptive.coalescePartitions.enabled": "false",
                 "spark.sql.adaptive.skewJoin.skewedPartitionThresholdInBytes": "256k",
                 "spark.sql.adaptive.advisoryPartitionSizeInBytes": "64k"})
    sc = s.sparkContext; sc.setJobGroup("join", "skewed join")
    orders, cities = s.read.parquet("data/orders.parquet"), s.read.parquet("data/cities.parquet")
    q = orders.join(cities, "city").agg(F.sum("amount").alias("total"))
    total = q.collect()[0]["total"]
    st = sc.statusTracker()
    tasks = max(st.getStageInfo(sid).numTasks for jid in st.getJobIdsForGroup("join")
                for sid in st.getJobInfo(jid).stageIds if st.getStageInfo(sid))
    skew = "SortMergeJoin(skew=true)" in q._jdf.queryExecution().executedPlan().toString()
    print(f"AQE {'on ' if on else 'off'}: join tasks {tasks:>2} · skew split: {skew} · total ₹{total:,}")
    s.stop()
