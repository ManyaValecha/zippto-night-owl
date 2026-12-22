WITH per_group AS (
 SELECT a.experiment_group, COUNT(DISTINCT a.customer_id) AS assigned_users,
 COUNT(o.order_id) AS night_orders,
 1.0*COUNT(o.order_id)/COUNT(DISTINCT a.customer_id) AS orders_per_user
 FROM assignments a LEFT JOIN launch_orders o
 ON o.customer_id=a.customer_id AND o.period='night'
 GROUP BY a.experiment_group
)
SELECT experiment_group, assigned_users, night_orders,
 ROUND(orders_per_user,6) AS orders_per_user,
 ROUND(100.0*((SELECT orders_per_user FROM per_group WHERE experiment_group='free_delivery')
 / (SELECT orders_per_user FROM per_group WHERE experiment_group='control')-1),6) AS lift_pct
FROM per_group ORDER BY experiment_group;
