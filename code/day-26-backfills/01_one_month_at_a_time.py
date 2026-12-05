"""Fix 1: backfill one partition (month) at a time, and remember which ones are done.

March fails on the first try (we simulate it). Rerunning the script redoes ONLY March,
because finished months are recorded in data/backfill_done.txt.
"""
import os
from _spark import spark
from pipeline import build_month, months

DONE = "data/backfill_done.txt"
done = set(open(DONE).read().split()) if os.path.exists(DONE) else set()
s = spark(**{"spark.sql.sources.partitionOverwriteMode": "dynamic", "spark.ui.enabled": "false"})
todo = [m for m in months(s) if m not in done]
print(f"to do: {len(todo)} months")
for m in todo:
    try:
        if m == "2025-03" and not os.path.exists("data/.march_retried"):
            open("data/.march_retried", "w").close()
            raise RuntimeError("executor lost")          # the 3 AM failure
        build_month(s, m, overcharge=0)                  # the fixed logic
        with open(DONE, "a") as f: f.write(m + "\n")
    except Exception as e:
        print(f"  {m}: FAILED ({e}), the other months are unaffected")
n = len(open(DONE).read().split()); print(f"done so far: {n} of {len(months(s))}")
if n == len(months(s)):
    from pyspark.sql import functions as F
    print(f"all bills total after the fix: ₹{s.read.parquet('data/bills').agg(F.sum('bill')).collect()[0][0]:,.0f}")
s.stop()
