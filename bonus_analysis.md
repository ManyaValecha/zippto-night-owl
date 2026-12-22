# Bonus analysis

## 1. Contribution bridge and break-even

Night contribution before store costs is INR 48.71 per order. The full bridge is INR 113.71 cost-sheet revenue, minus INR 58.00 rider cost, INR 7.00 packaging and INR 70.23 fixed store cost per order. This gives INR -21.52 per night order.

The 896 enabled store-nights cost INR 2,060,800. No enabled store-night in this dataset had zero orders, but the model includes them if they occur.

With constant variable contribution and fixed cost, break-even needs about 42,308 night orders, 44.18% above the observed 29,343. This is a scenario, not a demand forecast.

| Night volume change | Scenario CM per order |
|---|---:|
| -20% | INR -39.08 |
| 0% | INR -21.52 |
| +10% | INR -15.14 |
| +20% | INR -9.82 |
| +40% | INR -1.46 |
| +50% | INR 1.89 |

The Unit economics tab lets you change volume, fixed cost savings and retained revenue per order. The model holds the other components constant. Any effect on demand or mix needs testing.

## 2. City economics

| City | Night orders | CM per night order |
|---|---:|---:|
| Bengaluru | 10,070 | INR -1.77 |
| Mumbai | 8,973 | INR -9.41 |
| Gurugram | 5,239 | INR -50.65 |
| Hyderabad | 5,061 | INR -52.14 |

All four cities are negative under the cost-sheet formula. Hyderabad is the lowest. The same INR 515,200 of fixed store cost is assigned to each city, so volume has a large effect on unit cost. See [city economics SQL](sql/city_economics.sql).

## 3. Experiment uncertainty

The unit is an assigned user, including users with zero night orders. Free delivery produced 15,754 orders among 21,098 users. Control produced 13,589 orders among 20,902 users.

- Relative lift is 14.85%. The approximate 95% log-ratio delta-method interval is 10.09% to 19.83%.
- A 2,000-replicate user-level percentile bootstrap gives 10.16% to 19.74%. The fixed seed is 20261222.
- The sample-ratio check against a 50:50 split gives Pearson chi-square 0.915 and p = 0.339. It does not prove randomization was flawless.
- Registered-city assignment counts are available in [balance.json](balance.json). All 42,000 assigned users have a registered city. The dashboard shows exploratory city estimates using registered customer city. Intervals are unadjusted and cannot establish city differences.

The delta method uses sample variance of each user's order count and independent-group standard errors. The bootstrap resamples users within each arm. Both assume the user is the appropriate independent unit.

See [count SQL](sql/experiment_detail.sql), [balance SQL](sql/assignment_balance.sql), [city SQL](sql/experiment_city.sql) and [estimation code](analytics.py).

## 4. Experiment economics

Night variable contribution per assigned user is INR 27.82 in free delivery and INR 40.30 in control. The difference is INR -12.48, with an approximate 95% interval of INR -14.16 to INR -10.80.

Across all orders, the difference is INR -7.47 per assigned user, with an approximate 95% interval of INR -13.77 to INR -1.16. This includes potential changes in day orders. The estimates exclude shared fixed store costs and any extra refund adjustment. They do not establish the long-run profit effect of a full rollout.

See [contribution SQL](sql/experiment_contribution.sql).

## 5. Service comparison

Night on-time delivery is 80.31%, but night promises are 15 minutes. Day on-time delivery is 66.58% with 10-minute promises. Actual delivery averages 12.51 minutes at night and 9.12 by day. At a common 10-minute threshold, 28.35% of night orders and 66.58% of day orders qualify.

See [service SQL](sql/service_mix.sql).

## 6. Data-quality evidence

The audit records 340,249 raw rows, 3,702 duplicate rows, 102,224 UTC-stamped rows and 316,981 clean delivered orders. Duplicate records have no timestamp conflicts after IST conversion and no GMV, discount or fee conflicts. There are no unlinked refunds or unassigned night orders in the cleaned model.

See [audit SQL](sql/quality_audit.sql) and [audit output](quality.json).

## 7. Assignment balance

| Registered city | Free delivery | Control |
|---|---:|---:|
| Bengaluru | 7,255 | 7,119 |
| Mumbai | 6,387 | 6,254 |
| Gurugram | 3,729 | 3,798 |
| Hyderabad | 3,727 | 3,731 |

These counts are descriptive checks of the observed assignment. They cannot establish balance on unmeasured characteristics. See [assignment balance SQL](sql/assignment_balance.sql).

## 8. Refund sensitivity and pilot decision

The cost sheet specifies revenue as 22% of discounted GMV plus delivery fees. Q06 follows that formula. If the 22% margin on refunded GMV is lost, night CM becomes INR -24.36 per order and day CM becomes INR 94.88. If the full refund is treated as an additional cash outflow, night CM becomes INR -34.44 and day CM becomes INR 86.76. These scenarios assume no additional fee reversal or recovery. Actual accounting treatment needs confirmation.

The proposed pilot runs for at least four weeks and uses a sample size set by a power calculation. Scale only if the lower 95% confidence bound for incremental contribution per assigned user, after incremental fixed costs, is above zero. Keep the on-time decline within 2 percentage points and the refund-rate increase within 0.5 points. Test pricing and staffing separately. These are proposed decision thresholds.

See [refund sensitivity SQL](sql/refund_sensitivity.sql) and [scenario output](refund_sensitivity.json).
