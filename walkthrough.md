# Walkthrough notes

## Start with the decision

Night orders lose INR 21.52 of contribution per order under the supplied cost formula. Day orders contribute INR 97.17. Hyderabad has the lowest night contribution at INR -52.14. Free delivery increases night orders per assigned user by about 14.85%. A profitable rollout still needs evidence of incremental contribution.

## Explain the pipeline

1. `build.py` reads the ZIP with Python's standard library. It converts explicitly zoned timestamps to IST and treats unzoned timestamps as IST.
2. `canonical` uses `ROW_NUMBER()` within each order ID. The app row wins when sources overlap. The duplicate rows in this dataset agree after time conversion.
3. `refunds` strips the `-R` suffix and sums negative refund rows as positive refund amounts. `orders_clean` joins them to delivered orders and uses store IDs for city names.
4. `launch_orders` filters on the IST launch timestamp, classifies hours 0 through 3 as night and joins rider costs by hour.
5. `store_nights` generates every launch-period date and crosses it with enabled stores. It counts 896 store-nights at INR 2,300 each. This preserves the fixed cost even when a store has zero orders.
6. The 12 SQL queries aggregate these tables. The dashboard sums daily components before dividing, so filtered ratios remain weighted by orders.

## Explain the tricky questions

- **Net GMV** subtracts linked refunds from original GMV. AOV uses original GMV.
- **On-time** counts delivered minutes less than or equal to promised minutes. Its denominator is orders with a delivery time.
- **Contribution** uses 0.22 × (GMV minus discount) plus delivery fee, minus rider and packaging costs. Night contribution also deducts every enabled store-night. The supplied revenue formula has no separate refund adjustment.
- **Repeat rate** counts distinct night customers with at least two launch-period night orders, divided by all launch-period night customers.
- **Experiment lift** divides night orders by all assigned users in each group. Free delivery has 15,754 orders over 21,098 users. Control has 13,589 orders over 20,902 users. The ratio of these unrounded rates minus one gives lift.
- **UTC count** refers to raw rows with explicit UTC timestamps before deduplication.

## Explain the bonus evidence

- The user-level 95% lift interval is 10.09% to 19.83%. A 2,000-resample user bootstrap gives 10.16% to 19.74%. The sample-ratio check has p = 0.339.
- Night variable contribution per assigned user is INR 27.82 for free delivery and INR 40.30 for control. The difference is INR -12.48. Shared fixed costs are excluded.
- The cost bridge is INR 113.71 revenue minus INR 58 rider, INR 7 packaging and INR 70.23 fixed store cost per night order.
- The service promise is 15 minutes at night and 10 by day. A higher on-time rate does not establish faster delivery.
- The Unit economics tab models volume and cost changes. Explain why the break-even volume is conditional on unchanged mix and cost.
- AI generated the initial pipeline and report. Explain which checks you personally ran and any changes you made. See [AI assistance](ai_judgment.md).

## Questions to practice

- Why can averaging city margins give a different overall margin? Cities have different order counts. Sum contribution and divide by total orders.
- Why include users without orders in the experiment? They were assigned to a group, and excluding them would condition on behavior after assignment.
- Why include empty store-nights? Fixed costs still accrue when no orders arrive.
- Does the repeat rate prove free delivery caused retention? No. It describes customers who ordered at night. The experiment measures order-frequency lift across assigned users.
- What would you test next? Randomize a fee or minimum-basket policy and measure incremental contribution per assigned user, with service and refund guardrails.
