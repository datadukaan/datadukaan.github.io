"""The trap: broadcasting a big table.

A broadcast is first collected to the driver, then copied into every executor's memory.
Here we cap the driver at 8 MB of collected results to make the failure fast and safe;
on a real cluster the same mistake shows up as driver or executor out-of-memory errors.
"""
from pyspark.sql.functions import broadcast
from _spark import spark

s = spark(**{"spark.sql.adaptive.enabled": "false", "spark.driver.maxResultSize": "8m"})
orders, catalog = s.read.parquet("data/orders.parquet"), s.read.parquet("data/catalog.parquet")
try:
    orders.join(broadcast(catalog), "item_id").count()
    print("broadcast of the 2M-row catalog: succeeded")
except Exception as e:
    lines = [l for l in str(e).splitlines() if "maxResultSize" in l]
    msg = lines[0] if lines else str(e).splitlines()[0]
    print("broadcast of the 2M-row catalog: FAILED")
    print(" ", msg[msg.find("Total size"):] if "Total size" in msg else msg[:120])
s.stop()
