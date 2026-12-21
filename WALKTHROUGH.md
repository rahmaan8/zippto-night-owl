# Walkthrough notes

## Why keep one record per full event ID?

A refund has an ID such as `O0306630-R`. The sale and refund are different events. Removing the suffix before deduplication would make one disappear. Normalise timestamps and cities first, then compare the economic and delivery fields within each full ID. No conflicts remained. Keep one full ID, exclude tests and cancellations, then strip the refund suffix, sum the negative amounts and join them back to the original order.

The 10,005 unique refunds all arrived six hours after the order. Thirty-six were timestamped on 23 November, after the final delivery date. Assigning them by the parent order keeps them in GMV and avoids an extra night of store cost. The order calendar runs from 3 August through 22 November 2026. Launch was 28 September at midnight in India. Midnight is included and 04:00 belongs to day. Ignoring UTC offsets changes the night classification of 17,710 raw events.

## How does the margin work?

1. For each delivered order, calculate 22% × (gross GMV − discount) + actual delivery fee. The discount is already in the data. Do not apply the promo code again.
2. Deduct the IST-hour rider tariff and ₹7 packaging. The average night delivery leaves ₹48.71.
3. Cross the 16 enabled stores with all 56 launch dates. Charge ₹2,300 on every store-night, including zero-volume dates. Sum the contribution and divide by 29,343 real night orders. The fixed bill is ₹2,060,800 and the contribution is −₹631,513.43.
4. For store and experiment slices, divide each store-night charge over its own deliveries. Every store-night in v1.1 had at least ten deliveries. The dashboard exporter stops if an empty night ever needs an explicit split across arms. The portfolio ledger already includes empty nights.
5. The cost sheet explicitly uses gross GMV less discount. Refunds reduce net GMV and enter the refund rate. Reversing the goods margin on refunds as a sensitivity gives −₹24.36 per night delivery versus ₹94.88 by day.

**A useful cross-check.** At the observed mix, ₹2,300 / ₹48.7096 = 47.22 orders per store-night. That threshold moves with the fee, volume and basket mix. Closing a store only saves money if its cost is avoidable.

## Could the experiment result be wrong?

Assignment was at customer level. Each arm includes every assigned user, even users who never purchased. A buyer-only comparison selects on a response to the treatment. It helps explain frequency, but cannot estimate the total effect by itself. AOV uses total GMV divided by orders, with a user-level ratio standard error. All reported differences are free minus control.

The 50/50 split test gave p = 0.339 and the city-mix test gave p = 0.492. Prior activity differed by 1.05 percentage points and account tenure by 2.95 days. Both are statistically detectable despite absolute standardised differences below 0.031. The adjusted model includes baseline orders, active status, GMV, tenure and city indicators with HC1 errors. It estimates +0.0969 orders per user versus +0.0966 unadjusted.

For means, use independent user-level variances. For a ratio R = ΣY / ΣX, estimate the standard error from the user values (Y − R × X) / mean(X). Lift intervals use the log of the treatment-to-control ratio. Two-sided p-values are nominal. Extremely small values can underflow to zero in CSV output and are reported as p < 0.001. Secondary comparisons and the early/late windows are exploratory.

The shared store bill does not change when a fee is waived under unchanged coverage. The allocated margin per user difference of −₹19.17 includes a change in cost shares. The pricing effect before shared fixed cost is −₹12.48 per assigned user (95% CI −₹14.16 to −₹10.80). Full-cost intervals condition on realised allocations. Congestion or shared supply could make customers affect one another.

For persistence, compare each user's weekly average in weeks 7–8 to weeks 1–2, then compare those changes between arms. The treatment gap shrank by 0.0222 weekly orders per user (p < 0.001). The post-launch experiment tests the waiver. All customers had night access. To test the value of the service itself, compare paid opening and closure across matched store catchments and track daytime substitution, on-time delivery and total contribution. Follow the original arms after fees return to test durable habits.

## Daytime activity and forecast

Night buyers averaged 3.439 daytime orders after launch versus 3.437 for others. Grouping by future night use is descriptive. Random assignment raised daytime frequency by 0.0326 (95% CI −0.0260 to 0.0912). That interval includes no change.

As of 22 November, the projected volume for 23 November–20 December was 14,152 night orders under unchanged coverage and pricing. A last-week baseline had a mean absolute error of 55 orders across four rolling origins, compared with 89 for a four-week mean and 150 for an expanding mean. A driftless random walk uses the root mean square of seven observed changes as shock scale. Weekly variance grows with horizon h, and variance of the four-week total uses the factor 1² + 2² + 3² + 4² = 30 because the errors share shocks. The model-based 95% range is 12,853–15,451. Eight observations give weak evidence about seasonal patterns or changes in volatility. The [stable-level alternative](results/forecast_mean4.csv) gives 14,280 orders.

## Where AI helped and where it was wrong

AI assisted with profiling, DuckDB SQL, user-level statistical code, the dashboard and report drafting. An initial full-row duplicate check found 1,133 redundant rows. That approach would leave 2,569 excess events because the same ID can arrive with different time formats or city aliases. Checking ID counts, normalising time and comparing the remaining fields exposed the error. The final approach removes 3,702 excess rows before excluding tests. A separate pandas calculation reproduces the answers and all dashboard cells from the raw CSV files.
