"""Fix 3: keep some space free. A container = executor memory + memory overhead.

Overhead (default max(384 MB, 10% of executor memory)) covers Python workers, network
buffers and other native memory OUTSIDE the JVM heap. If the process uses more than heap +
overhead, YARN / Kubernetes kills the container ("exceeding memory limits", exit 137).
This script just does Spark's arithmetic for a few cluster setups; it doesn't need a cluster.
"""
def container(executor_gb, overhead_gb=None, factor=0.10):
    oh = overhead_gb if overhead_gb is not None else max(0.384, factor * executor_gb)
    return oh, executor_gb + oh

print(f"{'executor memory':>16} {'overhead':>10} {'container':>10}  note")
for ex, oh, note in [(4, None, "default 10%"), (16, None, "default 10%"),
                     (16, 4, "PySpark with pandas UDFs: give Python room"),
                     (8, None, "same 8 GB, Python needs 2 GB → killed")]:
    o, c = container(ex, oh)
    print(f"{ex:>14} GB {o:>8.2f} GB {c:>8.2f} GB  {note}")
print("\nset with: spark.executor.memoryOverhead=4g  (or spark.executor.memoryOverheadFactor=0.2)")
