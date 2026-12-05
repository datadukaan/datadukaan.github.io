"""Two years of bills built WITH the bug (₹2 extra per delivery). This is what we must fix."""
from pyspark.sql import functions as F
from _spark import spark
from pipeline import build_month, months

s = spark(**{"spark.sql.sources.partitionOverwriteMode": "dynamic", "spark.ui.enabled": "false"})
for m in months(s): build_month(s, m, overcharge=2)
b = s.read.parquet("data/bills")
print(f"bills built: {b.select('month').distinct().count()} months · house 7 overcharged by ₹{730 * 2:,} over 2 years")
print(f"all bills total: ₹{b.agg(F.sum('bill')).collect()[0][0]:,.0f}")
s.stop()
