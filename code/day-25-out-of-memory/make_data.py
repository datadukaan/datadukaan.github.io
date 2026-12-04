"""Wedding photos as data: 4,000,000 'media' rows with a fat-ish caption column."""
import os, random
import pyarrow as pa, pyarrow.parquet as pq
random.seed(25); N = 4_000_000
os.makedirs("data", exist_ok=True)
pq.write_table(pa.table({
    "media_id": pa.array(range(N), pa.int64()),
    "kind": pa.array([random.choice(["photo"] * 12 + ["video", "forward"]) for _ in range(N)]),
    "size_kb": pa.array([random.randint(200, 9000) for _ in range(N)], pa.int64()),
    "caption": pa.array([f"cousin wedding pic {i} {random.getrandbits(48):x}" for i in range(N)]),
}), "data/media.parquet")
print(f"{N:,} media rows ({os.path.getsize('data/media.parquet')/1e6:.0f} MB)")
