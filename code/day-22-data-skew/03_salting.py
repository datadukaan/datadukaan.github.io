"""Fix 2: salting. Split the hot key into 10: Mumbai_0 ... Mumbai_9.

Big side: add a random salt 0-9. Small side: copy each city row 10 times,
once per salt, so every piece still finds its match.
"""
from pyspark.sql import functions as F
from _spark import spark
from _skew import report

SALT = 10
s = spark(**{"spark.sql.adaptive.enabled": "false", "spark.sql.autoBroadcastJoinThreshold": "-1",
             "spark.sql.shuffle.partitions": "10"})
orders, cities = s.read.parquet("data/orders.parquet"), s.read.parquet("data/cities.parquet")

salted_orders = orders.withColumn("salt", (F.rand(seed=22) * SALT).cast("int"))
salted_cities = cities.crossJoin(s.range(SALT).withColumnRenamed("id", "salt"))   # 10 rows -> 100 rows
j = salted_orders.join(salted_cities, ["city", "salt"]).drop("salt")

report("shuffle join (skewed)", orders.join(cities, "city"))
report("salted join", j)
s.stop()
