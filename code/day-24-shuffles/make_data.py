"""Raju's Diwali sales with 'junk' columns (notes, raw JSON) that rarely matter, plus a customers table."""
import os, random
import pyarrow as pa, pyarrow.parquet as pq
random.seed(24); N, CUST = 3_000_000, 200_000
CITIES = ["Mumbai", "Delhi", "Bengaluru", "Pune", "Chennai", "Kolkata", "Hyderabad", "Jaipur"]
os.makedirs("data", exist_ok=True)
pq.write_table(pa.table({
    "order_id": pa.array(range(N), pa.int64()),
    "customer_id": pa.array([random.randrange(CUST) for _ in range(N)], pa.int64()),
    "city": pa.array([random.choice(CITIES) for _ in range(N)]),
    "amount": pa.array([random.randint(50, 5000) for _ in range(N)], pa.int64()),
    "status": pa.array([random.choice(["paid", "paid", "paid", "cancelled"]) for _ in range(N)]),
    "notes": pa.array([f"gift wrap please, deliver after {random.randint(5, 9)} pm, call before ringing bell" for _ in range(N)]),
    "raw_json": pa.array([f'{{"app":"v{random.randint(1,9)}.{random.randint(0,99)}","device":"android","session":"{random.getrandbits(64):x}"}}' for _ in range(N)]),
}), "data/sales.parquet")
pq.write_table(pa.table({"customer_id": pa.array(range(CUST), pa.int64()),
                         "segment": pa.array([random.choice(["new", "regular", "vip"]) for _ in range(CUST)])}), "data/customers.parquet")
print(f"{N:,} sales rows, 7 columns ({os.path.getsize('data/sales.parquet')/1e6:.0f} MB) · {CUST:,} customers")
