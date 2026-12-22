# Zippto Night Owl — answer table

All figures except Q01, Q10 and Q11 use orders placed from 28 September 2026, 00:00 IST. Night covers 00:00–03:59 IST. Each query runs against the model created by `build.py`.

| Question | Answer | SQL query |
|---|---|---|
| 1. Delivered orders, all weeks | 316,981 | [Q01](sql/answers/Q01.sql) |
| 2. Net GMV by city, ranked | 1. Bengaluru INR 32,123,771.74; 2. Mumbai INR 29,164,027.49; 3. Gurugram INR 17,017,372.66; 4. Hyderabad INR 16,815,852.52 | [Q02](sql/answers/Q02.sql) |
| 3. Night share of orders | 16.89% | [Q03](sql/answers/Q03.sql) |
| 4. Average order value | Night INR 475.08; day INR 575.30 | [Q04](sql/answers/Q04.sql) |
| 5. On-time delivery | Night 80.31%; day 66.58% | [Q05](sql/answers/Q05.sql) |
| 6. Contribution per order | Night INR -21.52; day INR 97.17 | [Q06](sql/answers/Q06.sql) |
| 7. Lowest night margin city | Hyderabad · INR -52.14 per order | [Q07](sql/answers/Q07.sql) |
| 8. Night repeat rate | 85.72% (7,687 of 8,968 customers) | [Q08](sql/answers/Q08.sql) |
| 9. Refund rate | Night 2.72%; day 1.81% | [Q09](sql/answers/Q09.sql) |
| 10. Duplicate rows removed | 3,702 | [Q10](sql/answers/Q10.sql) |
| 11. UTC-stamped raw rows | 102,224 | [Q11](sql/answers/Q11.sql) |
| 12. Experiment orders per assigned user | Free delivery 0.746706; control 0.650129; lift +14.85% | [Q12](sql/answers/Q12.sql) |

## Method

Normalize timestamps to IST, deduplicate on order ID, prefer the app record when sources overlap, remove test orders and retain delivered orders. Store IDs supply canonical city names. Refund rows link to the original order by removing the -R suffix. Their amounts are attributed to the original order date and period.

Contribution uses the cost sheet formula of 22% of (GMV minus discount), plus delivery fees, less hourly rider cost and packaging. The 16 enabled stores incur INR 2,300 each per night across 56 dates, for INR 2,060,800. This includes store-nights with zero orders. The cost sheet does not specify a refund adjustment to revenue, so the margin calculation follows its stated formula. Refunds are deducted for net GMV and used for refund rates.

The experiment uses all assigned users, including those with zero night orders. Lift compares orders per assigned user, using unrounded rates. The result measures order frequency, not incremental profit.
