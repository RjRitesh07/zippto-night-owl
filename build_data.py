"""Makes the small file the dashboard reads. Run:  python build_data.py"""
import os
from pathlib import Path
import duckdb

root = Path(__file__).parent
os.chdir(root / "data")
con = duckdb.connect()
for f in ["cleaning.sql", "questions.sql"]:
    con.execute((root / f).read_text(encoding="utf-8"))

# Night store cost (Rs 2300 x 7 nights) is shared across that store-week's night orders.
out = (root / "dashboard_data.parquet").as_posix()
con.execute(f"""
COPY (
WITH m AS (
  SELECT o.*, date_trunc('week', created_ist)::DATE AS week,
         s.night_enabled,
         count(*) OVER (PARTITION BY o.store_id, date_trunc('week', created_ist), is_night) AS peers
  FROM order_margin o JOIN read_csv('stores.csv') s USING (store_id)
)
SELECT order_id, dense_rank() OVER (ORDER BY customer_id) AS customer,
  city, store_id, created_ist, week, since_launch,
  CASE WHEN is_night THEN '00-04 night' WHEN hour(created_ist)<6 THEN '04-06'
       WHEN hour(created_ist)<12 THEN '06-12' WHEN hour(created_ist)<18 THEN '12-18'
       ELSE '18-24' END AS hour_band,
  coalesce(e.experiment_group, 'not assigned') AS experiment_group,
  gmv, refund_amt,
  (delivered_minutes <= promised_minutes) AS on_time,
  net_revenue - rider_cost - packaging_cost
    - CASE WHEN is_night AND since_launch AND night_enabled THEN 2300.0*7/peers ELSE 0 END AS margin
FROM m LEFT JOIN read_csv('experiment_assignment.csv') e USING (customer_id)
) TO '{out}' (FORMAT parquet, COMPRESSION zstd)
""")
print("Saved", out, round(os.path.getsize(out)/1e6, 1), "MB")
