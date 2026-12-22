WITH normalized AS (
 SELECT r.raw_city,s.city,
 CASE lower(trim(r.raw_city))
   WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
   WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
   WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
   WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad'
 END AS spelling_city
 FROM raw_orders r LEFT JOIN stores s ON s.store_id=r.store_id
)
SELECT raw_city,city AS store_city,spelling_city,COUNT(*) AS raw_rows
FROM normalized GROUP BY 1,2,3 ORDER BY 2,1;
