-- User-level variable contribution. Shared fixed store costs are excluded.
WITH o AS (
 SELECT customer_id,
   SUM(CASE WHEN period='night' THEN net_revenue-rider_cost-packaging_cost ELSE 0 END) AS night_cm,
   SUM(net_revenue-rider_cost-packaging_cost) AS all_cm
 FROM launch_orders GROUP BY customer_id
), u AS (
 SELECT a.experiment_group,COALESCE(o.night_cm,0) AS night_cm,COALESCE(o.all_cm,0) AS all_cm
 FROM assignments a LEFT JOIN o ON o.customer_id=a.customer_id
)
SELECT experiment_group,COUNT(*) AS users,
       SUM(night_cm) AS night_sum,SUM(night_cm*night_cm) AS night_squares,
       SUM(all_cm) AS all_sum,SUM(all_cm*all_cm) AS all_squares
FROM u GROUP BY experiment_group ORDER BY experiment_group;
