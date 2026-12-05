"""The daily-bill pipeline. RATE_BUG reproduces the doodhwala's ₹2 overcharge."""
from pyspark.sql import functions as F

PRICE_PER_LITRE = 56

def build_month(s, month, overcharge=0, mode="overwrite"):
    """Recompute one month's bills and write ONLY that month's partition."""
    raw = s.read.parquet("data/raw_deliveries").filter(F.col("month") == month)
    bills = (raw.withColumn("amount", F.col("litres") * PRICE_PER_LITRE + F.when(F.col("litres") > 0, overcharge).otherwise(0))
                .groupBy("month", "house_id").agg(F.sum("amount").alias("bill")))
    bills.write.mode(mode).partitionBy("month").parquet("data/bills")

def months(s):
    return sorted(r["month"] for r in s.read.parquet("data/raw_deliveries").select("month").distinct().collect())
