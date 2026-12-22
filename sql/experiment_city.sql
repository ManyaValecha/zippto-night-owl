-- Exploratory slices by registered city, retaining assigned users with zero orders.
WITH n AS (
 SELECT customer_id,COUNT(*) AS n FROM launch_orders
 WHERE period='night' GROUP BY customer_id
), u AS (
 SELECT c.city,a.experiment_group,COALESCE(n.n,0) AS n
 FROM assignments a LEFT JOIN customers c ON c.customer_id=a.customer_id
 LEFT JOIN n ON n.customer_id=a.customer_id
)
SELECT city,experiment_group,COUNT(*) AS users,SUM(n) AS orders,
       SUM(n*n) AS sum_squares
FROM u GROUP BY city,experiment_group ORDER BY city,experiment_group;
