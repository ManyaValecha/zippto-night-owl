WITH a AS (
     SELECT order_date AS date, city, period, COUNT(*) AS orders,
      SUM(gmv) AS gmv, SUM(refunded_gmv) AS refunds,
      SUM(delivered_minutes<=promised_minutes) AS on_time,
      COUNT(delivered_minutes) AS timed_orders,
      SUM(net_revenue) AS revenue, SUM(rider_cost) AS rider,
      SUM(packaging_cost) AS packaging, SUM(net_revenue-rider_cost-packaging_cost) AS contribution
     FROM launch_orders GROUP BY 1,2,3
    ), s AS (
     SELECT night_date AS date, city, SUM(cost) AS store_cost
     FROM store_nights GROUP BY 1,2
    )
    SELECT a.date,a.city,a.period,a.orders,a.gmv,a.refunds,a.on_time,a.timed_orders,
      a.revenue, a.rider, a.packaging,
      CASE WHEN a.period='night' THEN COALESCE(s.store_cost,0) ELSE 0 END AS store_cost,
      a.contribution-CASE WHEN a.period='night' THEN COALESCE(s.store_cost,0) ELSE 0 END AS contribution
    FROM a LEFT JOIN s ON a.date=s.date AND a.city=s.city
    UNION ALL
    SELECT s.date,s.city,'night',0,0,0,0,0,0,0,0,s.store_cost,-s.store_cost
    FROM s WHERE NOT EXISTS (
      SELECT 1 FROM a WHERE a.date=s.date AND a.city=s.city AND a.period='night'
    )
    ORDER BY 1,2,3;
