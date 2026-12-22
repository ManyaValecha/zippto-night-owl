SELECT period, ROUND(AVG(gmv),2) AS aov FROM launch_orders GROUP BY period;
