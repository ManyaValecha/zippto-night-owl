-- Illustrative alternatives to the supplied cost-sheet revenue formula.
-- Shared store cost is deducted once for night orders.
WITH p AS (
 SELECT period,COUNT(*) AS orders,SUM(refunded_gmv) AS refunded_gmv,
        SUM(net_revenue-rider_cost-packaging_cost) AS variable_cm
 FROM launch_orders GROUP BY period
), s AS (
 SELECT SUM(cost) AS fixed_cost FROM store_nights
), base AS (
 SELECT p.*,c.gross_margin AS margin_rate,
        (variable_cm-CASE WHEN period='night' THEN s.fixed_cost ELSE 0 END)/orders AS baseline
 FROM p CROSS JOIN s CROSS JOIN costs c
)
SELECT period,orders,refunded_gmv,margin_rate,baseline AS baseline_cm,
       baseline-margin_rate*refunded_gmv/orders AS margin_haircut_cm,
       baseline-refunded_gmv/orders AS full_refund_cash_cm
FROM base ORDER BY period;
