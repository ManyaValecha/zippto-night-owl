-- Registered city is a customer attribute, available for every assigned user.
SELECT COALESCE(c.city,'Unknown') AS city, a.experiment_group,
       COUNT(*) AS assigned_users
FROM assignments a LEFT JOIN customers c ON c.customer_id=a.customer_id
GROUP BY 1,2 ORDER BY 1,2;
