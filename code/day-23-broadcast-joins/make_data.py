"""Raju's Diwali orders (big) and his price list (small)."""
import os, random
import pyarrow as pa, pyarrow.parquet as pq
random.seed(23); N, ITEMS = 4_000_000, 500
os.makedirs("data", exist_ok=True)
pq.write_table(pa.table({"order_id": pa.array(range(N), pa.int64()),
                         "item_id": pa.array([random.randrange(ITEMS) for _ in range(N)], pa.int64()),
                         "qty": pa.array([random.randint(1, 5) for _ in range(N)], pa.int64())}), "data/orders.parquet")
pq.write_table(pa.table({"item_id": pa.array(range(ITEMS), pa.int64()),
                         "price": pa.array([random.randint(20, 2000) for _ in range(ITEMS)], pa.int64())}), "data/prices.parquet")
# a big "catalog" (2M rows) for the AQE and phone-book demos
pq.write_table(pa.table({"item_id": pa.array(range(2_000_000), pa.int64()),
                         "desc": pa.array([f"item number {i} with a long description" for i in range(2_000_000)])}), "data/catalog.parquet")
sz = lambda p: os.path.getsize(p) / 1e6
print(f"orders {N:,} rows ({sz('data/orders.parquet'):.1f} MB) · prices {ITEMS} rows ({sz('data/prices.parquet')*1000:.0f} KB)"
      f" · catalog 2,000,000 rows ({sz('data/catalog.parquet'):.1f} MB)")
