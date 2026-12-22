SELECT 'Raw rows' AS check_name, COUNT(*) AS value FROM raw_orders
UNION ALL SELECT 'Distinct order IDs', COUNT(DISTINCT order_id) FROM raw_orders
UNION ALL SELECT 'Duplicate rows removed', COUNT(*)-COUNT(DISTINCT order_id) FROM raw_orders
UNION ALL SELECT 'UTC-stamped raw rows', SUM(is_utc) FROM raw_orders
UNION ALL SELECT 'Raw test rows', SUM(is_test) FROM raw_orders
UNION ALL SELECT 'Canonical test rows', SUM(is_test) FROM canonical
UNION ALL SELECT 'Canonical cancelled rows', COUNT(*) FROM canonical WHERE status='CANCELLED'
UNION ALL SELECT 'Clean delivered orders', COUNT(*) FROM orders_clean
UNION ALL SELECT 'Linked clean orders with refunds', COUNT(*) FROM orders_clean WHERE refunded_gmv>0
UNION ALL SELECT 'Unlinked refunds', COUNT(*) FROM refunds f LEFT JOIN orders_clean o ON o.order_id=f.original_id WHERE o.order_id IS NULL
UNION ALL SELECT 'Duplicate timestamp conflicts after IST conversion', COUNT(*) FROM raw_orders r JOIN canonical c USING(order_id) WHERE r.placed_ist<>c.placed_ist
UNION ALL SELECT 'Duplicate financial conflicts', COUNT(*) FROM raw_orders r JOIN canonical c USING(order_id) WHERE ABS(r.gmv-c.gmv)>0.001 OR ABS(r.discount-c.discount)>0.001 OR ABS(r.delivery_fee-c.delivery_fee)>0.001
UNION ALL SELECT 'Enabled store-nights', COUNT(*) FROM store_nights
UNION ALL SELECT 'Enabled store-nights without orders', COUNT(*) FROM store_nights s WHERE NOT EXISTS (
 SELECT 1 FROM launch_orders o WHERE o.store_id=s.store_id AND o.order_date=s.night_date AND o.period='night')
UNION ALL SELECT 'Unassigned night orders', COUNT(*) FROM launch_orders o LEFT JOIN assignments a ON a.customer_id=o.customer_id WHERE o.period='night' AND a.customer_id IS NULL;
