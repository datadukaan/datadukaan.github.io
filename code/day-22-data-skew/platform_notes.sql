-- Day 22 · Data skew: platform notes (not run in this repo)

-- ── Find it ──────────────────────────────────────────────────────
-- Spark UI → Stages → the slow stage → "Summary Metrics": compare Max vs Median
-- of Duration and Shuffle Read Size. Max ≫ median = skew.
SELECT city, COUNT(*) AS rows FROM orders GROUP BY city ORDER BY rows DESC LIMIT 10;   -- the hot keys

-- ── Fix 1: broadcast the small side ──────────────────────────────
SELECT /*+ BROADCAST(c) */ o.*, c.state FROM orders o JOIN cities c ON o.city = c.city;
SET spark.sql.autoBroadcastJoinThreshold = 10485760;   -- 10 MB default; tables below this are broadcast automatically

-- ── Fix 2: salting (when both sides are big) ─────────────────────
WITH o AS (SELECT *, CAST(rand() * 10 AS INT) AS salt FROM orders),
     c AS (SELECT c.*, s.id AS salt FROM cities c CROSS JOIN range(10) s)
SELECT o.order_id, o.amount, c.state FROM o JOIN c ON o.city = c.city AND o.salt = c.salt;

-- ── Fix 3: AQE skew join (Spark 3.0+, on by default since 3.2) ───
SET spark.sql.adaptive.enabled = true;
SET spark.sql.adaptive.skewJoin.enabled = true;
SET spark.sql.adaptive.skewJoin.skewedPartitionFactor = 5;               -- > 5x the median …
SET spark.sql.adaptive.skewJoin.skewedPartitionThresholdInBytes = 256MB; -- … and > 256 MB

-- Databricks also supports a skew hint on a table and key:
-- SELECT /*+ SKEW('orders', 'city', 'Mumbai') */ ...
