-- Day 23 · Broadcast joins: platform notes (not run in this repo)

-- Force a broadcast with a hint (works in Spark SQL and Databricks)
SELECT /*+ BROADCAST(p) */ o.order_id, o.qty * p.price AS amount
FROM orders o JOIN prices p ON o.item_id = p.item_id;

-- Automatic broadcast below this estimated size (default 10 MB). -1 turns it off.
SET spark.sql.autoBroadcastJoinThreshold = 10485760;

-- AQE can switch a sort-merge join to a broadcast at runtime when a side turns out small
SET spark.sql.adaptive.enabled = true;                          -- default since Spark 3.2
SET spark.sql.adaptive.autoBroadcastJoinThreshold = 10485760;   -- runtime threshold (defaults to the one above)

-- Check what Spark chose before you run it
EXPLAIN FORMATTED SELECT o.*, p.price FROM orders o JOIN prices p ON o.item_id = p.item_id;
-- look for BroadcastHashJoin (good for a small side) vs SortMergeJoin + Exchange hashpartitioning

-- Guard rails for the phone-book trap
SET spark.sql.broadcastTimeout = 300;       -- seconds to wait for a broadcast to build
-- spark.driver.maxResultSize / driver memory cap how big a broadcast can get (hard limit 8 GB)
