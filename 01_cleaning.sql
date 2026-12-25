-- Zippto Night Owl: step 1, cleaning (DuckDB). Run from the folder holding the CSVs.

-- Raw load. created_at stays as text so we can see which rows are UTC.
CREATE OR REPLACE TABLE raw AS
SELECT * FROM read_csv('orders.csv', header=true, types={'created_at':'VARCHAR'});

-- Fix timestamps (UTC ends in 'Z'; IST = UTC + 5:30) and city spellings.
CREATE OR REPLACE TABLE std AS
SELECT * EXCLUDE (city, created_at),
  CASE lower(trim(city))
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'mumbai' THEN 'Mumbai'       WHEN 'bombay' THEN 'Mumbai'
    WHEN 'gurugram' THEN 'Gurugram'   WHEN 'gurgaon' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad'
  END AS city,
  CASE WHEN created_at LIKE '%Z'
       THEN strptime(created_at, '%Y-%m-%dT%H:%M:%SZ') + INTERVAL '330 minutes'
       ELSE strptime(created_at, '%Y-%m-%d %H:%M:%S') END AS created_ist
FROM raw;

-- One row per order_id (the copies match once time and city are fixed).
CREATE OR REPLACE TABLE dedup AS
SELECT * FROM std
QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system) = 1;

CREATE OR REPLACE TABLE no_test AS SELECT * FROM dedup WHERE NOT is_test;

-- Refunds are separate rows (order_id ends '-R'), stamped 6 hours after the order.
-- Attach each one to its parent so it takes the ORDER's day/night, not its own.
CREATE OR REPLACE TABLE refunds AS
SELECT regexp_replace(order_id, '-R$', '') AS order_id, -gmv AS refund_amt
FROM no_test WHERE status = 'REFUNDED';

CREATE OR REPLACE TABLE orders_clean AS
SELECT o.*, coalesce(r.refund_amt, 0) AS refund_amt,
  hour(o.created_ist) < 4 AS is_night,
  o.created_ist >= TIMESTAMP '2026-09-28 00:00:00' AS since_launch
FROM no_test o LEFT JOIN refunds r USING (order_id)
WHERE o.status = 'DELIVERED';

-- Audit trail for the report
SELECT '1 raw rows' AS step, count(*) AS n FROM raw
UNION ALL SELECT '2 rows stamped UTC (raw)', count(*) FROM raw WHERE created_at LIKE '%Z'
UNION ALL SELECT '3 non-canonical city rows (raw)', count(*) FROM raw
  WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad')
UNION ALL SELECT '4 duplicate rows removed', (SELECT count(*) FROM std) - (SELECT count(*) FROM dedup)
UNION ALL SELECT '5 test rows removed', (SELECT count(*) FROM dedup) - (SELECT count(*) FROM no_test)
UNION ALL SELECT '6 cancelled orders excluded', count(*) FROM no_test WHERE status='CANCELLED'
UNION ALL SELECT '7 refund rows (netted to parent)', count(*) FROM refunds
UNION ALL SELECT '8 clean delivered orders', count(*) FROM orders_clean
UNION ALL SELECT '9 unmapped cities (must be 0)', count(*) FROM std WHERE city IS NULL
ORDER BY step;
