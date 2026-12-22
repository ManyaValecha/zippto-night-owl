WITH n AS (
 SELECT city, COUNT(*) AS orders, SUM(net_revenue-rider_cost-packaging_cost) AS before_store
 FROM launch_orders WHERE period='night' GROUP BY city
)
SELECT n.city, ROUND((n.before_store-COALESCE(s.store_cost,0))/n.orders,2) AS cm_per_night_order
FROM n LEFT JOIN night_cost_city s ON n.city=s.city
ORDER BY (n.before_store-COALESCE(s.store_cost,0))/n.orders ASC LIMIT 1;
