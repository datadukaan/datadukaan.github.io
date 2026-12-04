-- Day 25 · Out of memory: platform notes (not run in this repo)

-- Fix 1: more, smaller partitions (each task holds less)
SET spark.sql.shuffle.partitions = 800;          -- raise for big shuffles; aim for ~100–200 MB per task
SET spark.sql.files.maxPartitionBytes = 64MB;    -- smaller input splits
-- df.repartition(800, "customer_id")            -- before a heavy step

-- Fix 2: protect the driver
-- avoid df.collect() / df.toPandas() on big data; write instead:
-- df.write.saveAsTable("analytics.wedding_media")
SET spark.driver.maxResultSize = 4g;             -- fail fast instead of crashing the driver
-- spark.driver.memory = 8g                       -- set at cluster/job start, not mid-session

-- Fix 3: leave memory overhead
-- spark.executor.memory = 16g
-- spark.executor.memoryOverhead = 4g             -- Python workers, buffers, native memory
-- spark.executor.memoryOverheadFactor = 0.2      -- or as a fraction (default 0.10, min 384 MB)

-- Also: spark.executor.cores — fewer cores per executor = fewer tasks sharing one heap
