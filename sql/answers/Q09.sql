SELECT period, ROUND(100.0*SUM(refunded_gmv)/SUM(gmv),4) AS refund_pct
FROM launch_orders GROUP BY period;
