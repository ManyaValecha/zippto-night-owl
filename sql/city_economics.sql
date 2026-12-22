WITH p AS (
 SELECT city,period,COUNT(*) AS orders,SUM(net_revenue) AS revenue,
        SUM(rider_cost) AS rider,SUM(packaging_cost) AS packaging,
        SUM(gmv) AS gmv,SUM(refunded_gmv) AS refunds
 FROM launch_orders GROUP BY city,period
)
SELECT p.*, CASE WHEN p.period='night' THEN COALESCE(s.store_cost,0) ELSE 0 END AS store_cost,
       p.revenue-p.rider-p.packaging-
       CASE WHEN p.period='night' THEN COALESCE(s.store_cost,0) ELSE 0 END AS contribution
FROM p LEFT JOIN night_cost_city s ON s.city=p.city ORDER BY city,period;
