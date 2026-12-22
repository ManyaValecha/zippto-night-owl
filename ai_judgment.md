# AI assistance and verification

## What AI helped with

The AI assistant inspected the supplied ZIP, wrote the Python ingestion and SQLite queries, developed the Streamlit dashboard, generated the report and proposed the experiment and sensitivity checks. The user should review and run the project and describe their own subsequent work accurately.

## Where deterministic checks mattered

- SQLite, rather than a language model's estimates, produced the reported numbers.
- Timestamp normalization was checked against duplicate records. All duplicate timestamps agree after IST conversion.
- Refunds were linked through the original ID. The refund row's timestamp was not used to classify the original order.
- The audit checked financial conflicts, unlinked refunds, unassigned night orders and the full set of enabled store-nights.
- The experiment included assigned users with zero orders. A separate user-level bootstrap checked the approximate log-ratio interval.
- The Streamlit app was tested locally with default filters and with Hyderabad night filters. The resulting margin matched Q07.

## Where AI was deliberately excluded

No language model runs in the dashboard or computes the metrics. SQLite and Python calculate the figures from the supplied data. The analysis does not use an AI prediction to infer missing orders, assign experiment groups or estimate confidence intervals. Public publishing and the identity check remain under the participant's control.

## What broke and how it was fixed

1. The dataset download failed because the local command could not resolve the host. The supplied ZIP in Downloads provided the same input.
2. The first raw table insert had the wrong number of placeholders. The insert was corrected to match the 17-column schema.
3. Repeated windowed views and unindexed refund joins made the initial SQLite run slow. Materializing the canonical, refund and clean-order tables and indexing their keys made the pipeline practical.
4. Rounding the lift before formatting could change the last displayed decimal. The query now retains six decimal places before the report displays two.
5. On-time percentages initially looked comparable across periods. The service audit showed different promises, so the report now includes actual delivery minutes and a common 10-minute threshold.

## Additional verification

A separate Python CSV and Decimal implementation independently reproduced all 12 SQL answers. Synthetic tests cover time boundaries, duplicate refunds, zero-order store-nights and zero-order assigned users. The report now includes a proposed pilot decision gate and two explicitly hypothetical refund treatments.

## Limits and judgment

- The cost sheet specifies revenue as 22% of discounted GMV plus delivery fees. No extra refund adjustment is applied to that formula. This assumption is disclosed.
- The experiment estimates assigned-user outcomes. Shared fixed store costs are excluded from the experimental contribution comparison. Interference, capacity effects and a longer-term response remain possible.
- The bootstrap and interval calculations use the user as the unit. City estimates are exploratory and have no multiple-comparison adjustment.
- No AI-generated claim can establish the user's own understanding. Practice the queries and explain the choices in your own words.
