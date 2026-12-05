"""Two years of milk deliveries: 1,000 households x 730 days, stored by month (raw zone)."""
import os, random, datetime as dt
import pyarrow as pa, pyarrow.parquet as pq
random.seed(26); HOUSES = 1000; START = dt.date(2024, 12, 1)
rows = {"house_id": [], "day": [], "litres": []}
for d in range(730):
    day = START + dt.timedelta(days=d)
    for h in range(HOUSES):
        rows["house_id"].append(h); rows["day"].append(day); rows["litres"].append(random.choice([0.5, 1.0, 1.0, 1.5, 2.0]))
t = pa.table(rows).append_column("month", pa.array([d.strftime("%Y-%m") for d in rows["day"]]))
pq.write_to_dataset(t, "data/raw_deliveries", partition_cols=["month"], existing_data_behavior="delete_matching")
print(f"{t.num_rows:,} deliveries across {len(set(t['month'].to_pylist()))} months -> data/raw_deliveries/month=YYYY-MM/")
