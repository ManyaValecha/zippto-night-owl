SELECT city, ROUND(SUM(gmv-refunded_gmv),2) AS net_gmv
FROM launch_orders GROUP BY city ORDER BY net_gmv DESC;
