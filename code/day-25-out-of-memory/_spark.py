"""Local Spark session helper (UI on, so we can read real shuffle metrics)."""
import os
os.environ.setdefault("PYSPARK_PYTHON", "python3")
from pyspark.sql import SparkSession
def spark(cores="*", **conf):
    b = (SparkSession.builder.master(f"local[{cores}]").appName("datadukaan")
         .config("spark.ui.showConsoleProgress", "false").config("spark.ui.port", "4077"))
    for k, v in conf.items(): b = b.config(k, v)
    s = b.getOrCreate(); s.sparkContext.setLogLevel("ERROR"); return s
