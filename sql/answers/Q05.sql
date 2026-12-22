SELECT period, ROUND(100.0*SUM(delivered_minutes<=promised_minutes)
 /COUNT(delivered_minutes),4) AS on_time_pct
FROM launch_orders GROUP BY period;
