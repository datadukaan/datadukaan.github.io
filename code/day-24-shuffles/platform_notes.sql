-- Day 24 · Reducing and tuning shuffles: platform notes (not run in this repo)

-- Fix 1: junk first. Filter and pick columns before joins and group-bys
WITH paid AS (SELECT order_id, customer_id, city, amount FROM sales WHERE status = 'paid')
SELECT p.*, c.segment FROM paid p JOIN customers c ON p.customer_id = c.customer_id;

-- Fix 2: aggregations Spark can pre-aggregate (sum, count, min, max, avg) shrink before the shuffle;
-- collect_list / collect_set / array_agg keep every value and don't
SELECT city, SUM(amount) FROM sales GROUP BY city;

-- Fix 3: the right number of shuffle partitions
SET spark.sql.shuffle.partitions = 400;                         -- default 200; aim for ~100–200 MB per task
SET spark.sql.adaptive.enabled = true;                          -- AQE (default since 3.2)
SET spark.sql.adaptive.coalescePartitions.enabled = true;       -- merge tiny partitions after the shuffle
SET spark.sql.adaptive.advisoryPartitionSizeInBytes = 128MB;    -- AQE's target size
-- Databricks: spark.sql.shuffle.partitions = auto  (auto-optimized shuffle)

-- See shuffles before you run: look for "Exchange" in the plan
EXPLAIN FORMATTED SELECT city, SUM(amount) FROM sales GROUP BY city;
