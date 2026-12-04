"""Fix 2: don't fill Papa's old phone. collect()/toPandas() pull everything onto the driver.

We cap what the driver may receive at 16 MB (spark.driver.maxResultSize) so the failure
is fast and safe. Writing the same data to a table never goes through the driver.
"""
from _spark import spark

s = spark(**{"spark.driver.maxResultSize": "16m"})
media = s.read.parquet("data/media.parquet")
for name, action in [("collect()", lambda: media.collect()),
                     ("toPandas()", lambda: media.toPandas()),
                     ("write to table", lambda: media.write.mode("overwrite").parquet("data/media_copy"))]:
    try:
        action(); print(f"{name:<15} OK")
    except Exception as e:
        line = next((l for l in str(e).splitlines() if "maxResultSize" in l), str(e).splitlines()[0])
        print(f"{name:<15} FAILED: {line[line.find('Total size'):] if 'Total size' in line else line[:100]}")
print("rows written:", f"{s.read.parquet('data/media_copy').count():,}")
s.stop()
