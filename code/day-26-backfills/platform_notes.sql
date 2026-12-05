-- Day 26 · Backfills: platform notes (not run in this repo)

-- Fix 1 + 2 on Delta / Databricks: rebuild ONE month and replace only that month
INSERT INTO bills REPLACE WHERE month = '2025-03'
SELECT month, house_id, SUM(litres * 56) AS bill
FROM raw_deliveries WHERE month = '2025-03' GROUP BY month, house_id;

-- PySpark equivalent:
-- df.write.format("delta").mode("overwrite").option("replaceWhere", "month = '2025-03'").saveAsTable("bills")

-- Plain Parquet / Hive tables: overwrite only the partitions present in the new data
SET spark.sql.sources.partitionOverwriteMode = dynamic;
INSERT OVERWRITE TABLE bills PARTITION (month)
SELECT house_id, SUM(litres * 56) AS bill, month FROM raw_deliveries WHERE month = '2025-03' GROUP BY house_id, month;

-- Before swapping, compare old vs new per month
SELECT month, SUM(bill) FROM bills GROUP BY month ORDER BY month;

-- Delta keeps the old version if you need to roll back
-- RESTORE TABLE bills TO VERSION AS OF 41;

-- Fix 3: run on its own cluster / queue; cap parallelism (Airflow max_active_runs, pools; YARN queue; Databricks job cluster)
