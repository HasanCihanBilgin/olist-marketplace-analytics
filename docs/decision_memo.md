# Memo: fix delivery to fix reviews; fix retention separately

**To:** Head of Operations, Head of Growth · **From:** Hasan Cihan Bilgin, Data Analyst · **Data:** 99,441 Olist orders, January 2017 – August 2018

## The short version

1. **Late deliveries cause about 26% of our 1–2 star reviews** (≈2,925 in the last 12 months). A late order is 6.7 times as likely to be rated 1–2 stars as an on-time one.
2. **72% of late orders left the seller on time.** The problem is mainly in carrier transit, concentrated in Rio de Janeiro, the Northeast, and three peak months.
3. **Retention is a separate problem.** Only 2.2% of customers ever order again, and better delivery alone will not change that much.

## What the data shows

**Lateness drives bad reviews, strongly and consistently.**
- 1–2 star rate: 9% when the order arrives on time or early, 32% at 1–3 days late, 68% at 4–7 days late, 80% at 8–14 days late.
- Controlling for order value, freight share, distance, category, state and month, being late adds 51 percentage points (95% CI 49–52) to the probability of a bad review.
- Month by month, the late rate and the average review move together (r = −0.87).

**The carrier, not the seller, is usually the cause.**
- When a seller misses its shipping deadline, 21% of those orders arrive late. When it ships on time, 5% do.
- Sellers ship on time ten times as often, so 72% of all late orders were already with the carrier on time.
- Rio de Janeiro has 13% of deliveries but 23% of late deliveries (12.1% late vs 4.5% in São Paulo). Every Northeast state is late 2–5 times as often as São Paulo.
- November 2017 (Black Friday), February and March 2018 produced 55% of the last 12 months' late orders. In the other months the late rate was 4.9%.

**The promised date is padded.** Checkout promises 24 days on average; the median order arrives in 10 days and 92% arrive early. This protects reviews but may cost conversions. We cannot measure that without checkout data.

**Customers do not come back, whether delivery was late or not.** 2.0% of on-time first-time buyers order again within 180 days versus 1.6% after a late first order. After controls the difference is not statistically significant (odds ratio 0.81, 95% CI 0.61–1.06).

## Recommendations

| # | Action | Owner | Impact (12 months) | How we measure it |
|---|---|---|---|---|
| 1 | Carrier on-time SLA in RJ, BA, CE, MA; second carrier for the worst zip codes | Operations | ~1,460 fewer bad reviews if the late rate is halved | late rate and 1–2 star rate by state, monthly |
| 2 | Peak plan: carrier capacity booked and seller cut-offs moved earlier before Black Friday and Q1 | Operations | addresses 55% of late orders | late rate in peak months vs 4.9% baseline |
| 3 | A/B test a shorter promised date in São Paulo (late rate 4.5%) | Product | conversion upside; not measurable with current data | conversion and late rate, test vs control |
| 4 | Retention program: post-delivery offer and reminder around day 74 | Growth | ~R$126k GMV per +1 pp of returning customers | 180-day return rate by cohort |
| 5 | Improvement plan for 28 problem sellers (≥30 orders, 2x average bad-review rate) | Seller success | they produce 5.9% of bad reviews with 2.3% of GMV | bad-review rate of the group, quarterly |

## Caveats

- The data is observational. The lateness effect is large, dose-dependent and survives controls, but it is not an experiment.
- Impact figures are estimates for prioritisation, not forecasts. Each action should start as a pilot with a control group.
- The public dataset ends in August 2018.

Analysis, code and tests: see the repository README.
