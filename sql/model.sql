-- raw_orders is loaded with normalized IST timestamps by build.py.
CREATE INDEX raw_id ON raw_orders(order_id);
CREATE TABLE canonical AS
SELECT * FROM (
 SELECT r.*, ROW_NUMBER() OVER (
   PARTITION BY order_id ORDER BY CASE source_system WHEN 'app' THEN 0 ELSE 1 END, row_id
 ) AS rn FROM raw_orders r
) WHERE rn = 1;

CREATE UNIQUE INDEX canonical_id ON canonical(order_id);
CREATE TABLE refunds AS
SELECT substr(order_id, 1, length(order_id)-2) AS original_id,
       -SUM(gmv) AS refunded_gmv
FROM canonical
WHERE status='REFUNDED' AND is_test=0 AND order_id LIKE '%-R'
GROUP BY 1;

CREATE UNIQUE INDEX refunds_id ON refunds(original_id);
CREATE TABLE orders_clean AS
SELECT o.order_id, o.customer_id, o.store_id, s.city, o.placed_ist,
       date(o.placed_ist) AS order_date,
       CAST(strftime('%H',o.placed_ist) AS INTEGER) AS hour_ist,
       CASE WHEN CAST(strftime('%H',o.placed_ist) AS INTEGER) < 4 THEN 'night' ELSE 'day' END AS period,
       o.gmv, o.discount, o.delivery_fee, o.promised_minutes, o.delivered_minutes,
       COALESCE(f.refunded_gmv,0) AS refunded_gmv
FROM canonical o
JOIN stores s ON s.store_id=o.store_id
LEFT JOIN refunds f ON f.original_id=o.order_id
WHERE o.status='DELIVERED' AND o.is_test=0;

CREATE UNIQUE INDEX clean_id ON orders_clean(order_id);
CREATE INDEX clean_date ON orders_clean(order_date);
CREATE INDEX clean_customer ON orders_clean(customer_id);
CREATE VIEW launch_orders AS
SELECT o.*, h.rider_cost_per_order AS rider_cost,
       c.packaging AS packaging_cost,
       c.gross_margin * (o.gmv-o.discount) + o.delivery_fee AS net_revenue
FROM orders_clean o
JOIN rider_costs h ON h.hour=o.hour_ist
CROSS JOIN costs c
WHERE o.placed_ist >= '2026-09-28 00:00:00';

-- Include all enabled stores on each observed launch-period calendar date.
CREATE TABLE store_nights AS
WITH RECURSIVE dates(d) AS (
 SELECT date('2026-09-28')
 UNION ALL SELECT date(d,'+1 day') FROM dates
 WHERE d < (SELECT max(order_date) FROM orders_clean)
)
SELECT d AS night_date, s.store_id, s.city, c.night_store_cost AS cost
FROM dates CROSS JOIN stores s CROSS JOIN costs c
WHERE s.night_enabled=1;

CREATE VIEW night_cost_city AS
SELECT city, SUM(cost) AS store_cost FROM store_nights GROUP BY city;
