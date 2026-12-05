"""Fix 3: don't stop today's milk. An Airflow backfill DAG that can't starve the daily pipeline.

Not run in this repo (needs Airflow). Key ideas:
- a SEPARATE DAG (and Spark cluster / job queue) for the backfill
- max_active_runs + a pool cap how many months run at once
- the daily DAG keeps its own schedule and cluster
"""
from datetime import datetime
from airflow import DAG
from airflow.operators.bash import BashOperator

with DAG(
    dag_id="milk_bills_backfill",
    start_date=datetime(2024, 12, 1),
    end_date=datetime(2026, 11, 30),
    schedule="@monthly",          # one run = one month = one partition
    catchup=True,                 # create a run for every past month
    max_active_runs=3,            # at most 3 months at a time
    tags=["backfill"],
) as dag:
    BashOperator(
        task_id="rebuild_month",
        pool="backfill_pool",     # shared slots so backfills never take everything
        retries=2,                # a failed month retries on its own
        bash_command="spark-submit --queue backfill rebuild_month.py --month {{ ds[:7] }}",
    )
# Or for an existing DAG:  airflow dags backfill daily_bills -s 2024-12-01 -e 2026-11-30
