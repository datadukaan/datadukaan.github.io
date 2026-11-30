"""Raju's Diwali orders, skewed: 60% from Mumbai. Plus a tiny city table."""
import os, random
import pyarrow as pa, pyarrow.parquet as pq
random.seed(22); N = 3_000_000
OTHERS = ["Delhi", "Bengaluru", "Pune", "Chennai", "Kolkata", "Hyderabad", "Jaipur", "Lucknow", "Surat"]
cities = ["Mumbai" if random.random() < 0.6 else random.choice(OTHERS) for _ in range(N)]
os.makedirs("data", exist_ok=True)
pq.write_table(pa.table({"order_id": pa.array(range(N), pa.int64()), "city": pa.array(cities),
                         "amount": pa.array([random.randint(50, 5000) for _ in range(N)], pa.int64())}), "data/orders.parquet")
pq.write_table(pa.table({"city": ["Mumbai"] + OTHERS,
                         "state": ["Maharashtra", "Delhi", "Karnataka", "Maharashtra", "Tamil Nadu", "West Bengal",
                                   "Telangana", "Rajasthan", "Uttar Pradesh", "Gujarat"],
                         "gst_zone": ["W", "N", "S", "W", "S", "E", "S", "N", "N", "W"]}), "data/cities.parquet")
print(f"{N:,} orders ({cities.count('Mumbai') / N:.0%} Mumbai) -> data/orders.parquet; 10 cities -> data/cities.parquet")
