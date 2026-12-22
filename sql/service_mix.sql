-- Promises differ by period, so on-time rates are not directly comparable.
SELECT period,COUNT(*) AS orders,AVG(promised_minutes) AS promised_minutes,
       AVG(delivered_minutes) AS delivered_minutes,
       100.0*AVG(delivered_minutes<=promised_minutes) AS on_time_pct,
       100.0*AVG(delivered_minutes<=10) AS within_10_pct
FROM launch_orders GROUP BY period ORDER BY period;
