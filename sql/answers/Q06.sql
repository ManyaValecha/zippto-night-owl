WITH p AS (
 SELECT period, COUNT(*) AS n, SUM(net_revenue-rider_cost-packaging_cost) AS before_store
 FROM launch_orders GROUP BY period
), s AS (SELECT SUM(cost) AS cost FROM store_nights)
SELECT period, n, ROUND((before_store-CASE WHEN period='night' THEN s.cost ELSE 0 END)/n,2) AS cm_per_order
FROM p CROSS JOIN s;
