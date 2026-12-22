WITH n AS (
 SELECT customer_id, COUNT(*) AS orders FROM launch_orders
 WHERE period='night' GROUP BY customer_id
)
SELECT COUNT(*) AS night_customers, SUM(orders>=2) AS repeat_customers,
 ROUND(100.0*SUM(orders>=2)/COUNT(*),4) AS repeat_pct FROM n;
