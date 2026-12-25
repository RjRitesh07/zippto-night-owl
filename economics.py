"""M2 unit economics. Run:  python economics.py"""
import os
from pathlib import Path
import duckdb

root = Path(__file__).parent
os.chdir(root / "data")
con = duckdb.connect()
for f in ["cleaning.sql", "questions.sql"]:
    con.execute((root / f).read_text(encoding="utf-8"))

# Night store cost is spread over the night orders of the same city.
con.execute("""
CREATE TABLE econ AS
WITH nights AS (SELECT date_diff('day', DATE '2026-09-28', max(created_ist)::DATE)+1 n FROM orders_clean),
store AS (SELECT city, 2300.0*count(*)*any_value(n) cost FROM read_csv('stores.csv'), nights
          WHERE night_enabled GROUP BY city),
night_n AS (SELECT city, count(*) orders FROM order_margin WHERE since_launch AND is_night GROUP BY city)
SELECT m.*,
  CASE WHEN hour(created_ist)<4 THEN '1) 00-04 night' WHEN hour(created_ist)<6 THEN '2) 04-06'
       WHEN hour(created_ist)<12 THEN '3) 06-12' WHEN hour(created_ist)<18 THEN '4) 12-18'
       ELSE '5) 18-24' END AS hour_band,
  CASE WHEN is_night THEN s.cost/n.orders ELSE 0 END AS store_cost
FROM order_margin m JOIN store s USING (city) JOIN night_n n USING (city)
WHERE since_launch
""")

def show(title, sql):
    df = con.execute(sql).df()
    print(f"\n{title}\n{df.to_string(index=False)}")
    return df

margin = "avg(net_revenue - rider_cost - packaging_cost - store_cost)"
show("Margin build-up per order", f"""
SELECT hour_band, count(*) orders, round(avg(gmv),1) gmv, round(avg(discount),1) discount,
 round(avg(net_revenue),1) net_revenue, round(avg(rider_cost),1) rider,
 avg(packaging_cost) packaging, round(avg(store_cost),1) store, round({margin},2) margin
FROM econ GROUP BY 1 ORDER BY 1""")
show("Margin per order by city and hour band", f"""
PIVOT (SELECT city, hour_band, round({margin},2) m FROM econ GROUP BY 1,2)
ON hour_band USING first(m) ORDER BY city""")
show("Night margin by experiment group", f"""
SELECT experiment_group, count(*) orders, round(avg(delivery_fee),2) fee, round({margin},2) margin
FROM econ JOIN read_csv('experiment_assignment.csv') USING (customer_id)
WHERE is_night GROUP BY 1""")
show("Sensitivity: night margin if refunds are also deducted", f"""
SELECT round({margin},2) base, round({margin} - avg(refund_amt),2) full_refund_deducted
FROM econ WHERE is_night""")
show("Break-even: night orders per store per night", f"""
SELECT round(count(*)*1.0/(16*56),1) actual,
 round(2300/avg(net_revenue - rider_cost - packaging_cost),1) needed FROM econ WHERE is_night""")
