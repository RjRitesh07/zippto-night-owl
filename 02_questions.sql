-- The 12 questions. Needs the tables from 01_cleaning.sql.
-- "Since launch" and night/day always follow the ORDER's IST time.

-- Q1 Clean delivered orders, all 16 weeks
SELECT count(*) AS delivered_orders FROM orders_clean;

-- Q2 Net GMV by city since launch, ranked
SELECT city, round(sum(gmv - refund_amt), 2) AS net_gmv
FROM orders_clean WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;

-- Q3 Night share of orders since launch (%)
SELECT round(100.0 * avg(is_night::INT), 2) AS night_share_pct
FROM orders_clean WHERE since_launch;

-- Q4 Average order value (GMV), night vs day
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(avg(gmv), 2) AS aov
FROM orders_clean WHERE since_launch GROUP BY period ORDER BY period;

-- Q5 On-time %, night vs day
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
  round(100.0 * avg((delivered_minutes <= promised_minutes)::INT), 2) AS on_time_pct
FROM orders_clean WHERE since_launch GROUP BY period ORDER BY period;

-- Margin building block: one row per order, before night store cost
CREATE OR REPLACE TABLE order_margin AS
SELECT o.*,
  0.22 * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
  c.rider_cost_per_order AS rider_cost,
  7.0 AS packaging_cost
FROM orders_clean o
JOIN read_csv('cost_rider_by_hour.csv') c ON c.hour = hour(o.created_ist);

-- Q6 Contribution margin per order. Store cost = Rs 2300 x every night-enabled
-- store x every night since launch, including nights with no orders.
WITH store_cost AS (
  SELECT 2300.0
    * (SELECT count(*) FROM read_csv('stores.csv') WHERE night_enabled)
    * (SELECT date_diff('day', DATE '2026-09-28', max(created_ist)::DATE) + 1 FROM orders_clean) AS total
)
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
  round((sum(net_revenue - rider_cost - packaging_cost)
         - CASE WHEN is_night THEN any_value(total) ELSE 0 END) / count(*), 2) AS margin_per_order
FROM order_margin, store_cost WHERE since_launch
GROUP BY is_night ORDER BY period;

-- Q7 Night margin per order by city (first row = most negative)
WITH nights AS (
  SELECT date_diff('day', DATE '2026-09-28', max(created_ist)::DATE) + 1 AS n FROM orders_clean
), store_cost AS (
  SELECT city, 2300.0 * count(*) * any_value(n) AS total
  FROM read_csv('stores.csv'), nights WHERE night_enabled GROUP BY city
)
SELECT m.city,
  round((sum(net_revenue - rider_cost - packaging_cost) - any_value(s.total)) / count(*), 2) AS night_margin_per_order
FROM order_margin m JOIN store_cost s ON m.city = s.city
WHERE since_launch AND is_night
GROUP BY m.city ORDER BY night_margin_per_order;

-- Q8 Night repeat rate
SELECT round(100.0 * avg((n >= 2)::INT), 2) AS night_repeat_pct
FROM (SELECT customer_id, count(*) AS n FROM orders_clean
      WHERE since_launch AND is_night GROUP BY customer_id);

-- Q9 Refund rate (% of GMV), night vs day
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period,
  round(100.0 * sum(refund_amt) / sum(gmv), 2) AS refund_rate_pct
FROM orders_clean WHERE since_launch GROUP BY period ORDER BY period;

-- Q10 Duplicate rows removed
SELECT (SELECT count(*) FROM std) - (SELECT count(*) FROM dedup) AS duplicate_rows;

-- Q11 Raw rows stamped in UTC
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';

-- Q12 Night orders per ASSIGNED user (users with zero orders count too)
WITH per_user AS (
  SELECT e.experiment_group, e.customer_id, count(o.order_id) AS night_orders
  FROM read_csv('experiment_assignment.csv') e
  LEFT JOIN orders_clean o
    ON o.customer_id = e.customer_id AND o.since_launch AND o.is_night
  GROUP BY ALL
), g AS (
  SELECT experiment_group, count(*) AS users, avg(night_orders) AS per_user
  FROM per_user GROUP BY experiment_group
)
SELECT f.users AS free_users, round(f.per_user, 4) AS free_per_user,
  c.users AS control_users, round(c.per_user, 4) AS control_per_user,
  round(100 * (f.per_user / c.per_user - 1), 2) AS lift_pct
FROM g f, g c
WHERE f.experiment_group = 'free_delivery' AND c.experiment_group = 'control';
