SELECT ROUND(100.0*SUM(period='night')/COUNT(*),4) AS night_share_pct
FROM launch_orders;
