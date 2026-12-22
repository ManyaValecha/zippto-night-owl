-- One observation per assigned user, including zero-order users.
WITH n AS (
 SELECT customer_id, COUNT(*) AS n FROM launch_orders
 WHERE period='night' GROUP BY customer_id
), users AS (
 SELECT a.experiment_group, COALESCE(n.n,0) AS n
 FROM assignments a LEFT JOIN n ON n.customer_id=a.customer_id
)
SELECT experiment_group, COUNT(*) AS users, SUM(n) AS orders,
       SUM(n*n) AS sum_squares
FROM users GROUP BY experiment_group ORDER BY experiment_group;
