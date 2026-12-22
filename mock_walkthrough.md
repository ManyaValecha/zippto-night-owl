# Walkthrough practice

Use this as a practice session. Answer aloud in your own words and run the code when useful.

## Minutes 0–3 · Business problem

**What decision does the CFO need?**

Explain the tension between increased order frequency and contribution. Night orders are 16.89% of launch orders. The cost-sheet margin is negative INR 21.52 per night order. Free delivery increases night orders per assigned user by about 14.85%, while the estimated night variable contribution per assigned user falls by INR 12.48.

**What would you recommend?**

Explain the proposed limited pricing and staffing tests. Discuss why a long-run rollout needs evidence on contribution, service and refunds.

## Minutes 3–7 · Cleaning and code

**Where does the pipeline begin?**

Open `build.py`, then `sql/model.sql`. Trace one raw timestamp through IST conversion, deduplication and classification. Explain why naive timestamps are treated as IST.

**How are refunds counted?**

Explain the `-R` link. A refund timestamp can differ from the original order timestamp. The original order determines city, period and launch eligibility.

**What broke during development?**

The initial insert had a placeholder mismatch. Repeated windowed views and unindexed refund joins made SQLite slow. The assistant corrected the insert and materialized indexed tables. Describe your own verification and any changes you personally made.

## Minutes 7–11 · Unit economics

**Build the night margin aloud.**

Start with INR 113.71 cost-sheet revenue per order. Subtract INR 58 rider cost, INR 7 packaging and INR 70.23 fixed store cost per order. The result is INR -21.52.

**Why cross stores with dates?**

Fixed costs accrue for every enabled store-night. The model includes zero-order nights. The observed data has none, but the cost model handles them.

**What does the scenario slider mean?**

At constant variable contribution and fixed cost, about 42,308 night orders would break even. Explain why this is not a forecast and why fee changes may change demand.

## Minutes 11–15 · Experiment

**What is the denominator?**

Include all assigned users. Free delivery has 21,098 users and 15,754 night orders. Control has 20,902 users and 13,589 night orders. Users with no orders contribute zero.

**Could the result be wrong?**

Explain the approximate 95% lift interval of 10.09% to 19.83%, the user-level bootstrap check and the sample-ratio check. Discuss assignment integrity, interference and the observation window. City estimates are exploratory.

**Why look at contribution per assigned user?**

Order lift alone misses the fee change and cost of serving orders. The contribution comparison excludes shared fixed costs and any additional refund adjustment. Across all orders the estimated difference is INR -7.47 per assigned user, with an approximate 95% interval from INR -13.77 to INR -1.16.

## Minutes 15–18 · AI judgment and demonstration

**Where did AI help?**

Review `ai_judgment.md`. The assistant generated the initial code, SQL, report and dashboard. Describe the checks you actually performed and any corrections you personally made. Disclose assistance accurately.

**Show the live dashboard.**

Choose Hyderabad and night, then change the volume slider. Explain why the experiment tab stays on the full assigned cohort.

**What limitation matters most?**

Choose one you understand. The cost sheet gives a revenue formula without a separate refund adjustment, and fixed store costs may change under a full rollout. Explain how you would test that assumption.
