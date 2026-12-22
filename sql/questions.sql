-- Q01
SELECT COUNT(*) AS delivered_orders FROM orders_clean;
-- Q02
SELECT city, ROUND(SUM(gmv-refunded_gmv),2) AS net_gmv
FROM launch_orders GROUP BY city ORDER BY net_gmv DESC;
-- Q03
SELECT ROUND(100.0*SUM(period='night')/COUNT(*),4) AS night_share_pct
FROM launch_orders;
-- Q04
SELECT period, ROUND(AVG(gmv),2) AS aov FROM launch_orders GROUP BY period;
-- Q05
SELECT period, ROUND(100.0*SUM(delivered_minutes<=promised_minutes)
 /COUNT(delivered_minutes),4) AS on_time_pct
FROM launch_orders GROUP BY period;
-- Q06
WITH p AS (
 SELECT period, COUNT(*) AS n, SUM(net_revenue-rider_cost-packaging_cost) AS before_store
 FROM launch_orders GROUP BY period
), s AS (SELECT SUM(cost) AS cost FROM store_nights)
SELECT period, n, ROUND((before_store-CASE WHEN period='night' THEN s.cost ELSE 0 END)/n,2) AS cm_per_order
FROM p CROSS JOIN s;
-- Q07
WITH n AS (
 SELECT city, COUNT(*) AS orders, SUM(net_revenue-rider_cost-packaging_cost) AS before_store
 FROM launch_orders WHERE period='night' GROUP BY city
)
SELECT n.city, ROUND((n.before_store-COALESCE(s.store_cost,0))/n.orders,2) AS cm_per_night_order
FROM n LEFT JOIN night_cost_city s ON n.city=s.city
ORDER BY (n.before_store-COALESCE(s.store_cost,0))/n.orders ASC LIMIT 1;
-- Q08
WITH n AS (
 SELECT customer_id, COUNT(*) AS orders FROM launch_orders
 WHERE period='night' GROUP BY customer_id
)
SELECT COUNT(*) AS night_customers, SUM(orders>=2) AS repeat_customers,
 ROUND(100.0*SUM(orders>=2)/COUNT(*),4) AS repeat_pct FROM n;
-- Q09
SELECT period, ROUND(100.0*SUM(refunded_gmv)/SUM(gmv),4) AS refund_pct
FROM launch_orders GROUP BY period;
-- Q10
SELECT COUNT(*)-COUNT(DISTINCT order_id) AS duplicate_rows_removed FROM raw_orders;
-- Q11
SELECT SUM(is_utc) AS utc_raw_rows FROM raw_orders;
-- Q12
WITH per_group AS (
 SELECT a.experiment_group, COUNT(DISTINCT a.customer_id) AS assigned_users,
 COUNT(o.order_id) AS night_orders,
 1.0*COUNT(o.order_id)/COUNT(DISTINCT a.customer_id) AS orders_per_user
 FROM assignments a LEFT JOIN launch_orders o
 ON o.customer_id=a.customer_id AND o.period='night'
 GROUP BY a.experiment_group
)
SELECT experiment_group, assigned_users, night_orders,
 ROUND(orders_per_user,6) AS orders_per_user,
 ROUND(100.0*((SELECT orders_per_user FROM per_group WHERE experiment_group='free_delivery')
 / (SELECT orders_per_user FROM per_group WHERE experiment_group='control')-1),6) AS lift_pct
FROM per_group ORDER BY experiment_group;
