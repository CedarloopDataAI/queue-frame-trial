# When one bit doubles the time

A routing desk reports **busy**. What should an agent put into the field for the number of jobs? Leaving the count unknown is safer than writing 1. Under the same assumptions as the stationary engine, an agent can use that one bit directly.

This is an **exploratory calculation** on the two sets of rate pairs. It uses only the [frozen inputs](README.md) and engine records. No model outputs enter it. It estimates the value of a snapshot for **one extra job arriving now**, independently of either queue. It makes no prediction about how a language model would perform on fresh snapshots.

## A case to try by hand

Try [pair 12 in the explorer](https://which-line.beacon.host/#busy) (panel 1, zero-based block 11). Rates are per minute. Include the job in service in the count. Each desk serves one job at a time in order of arrival.

| Desk | Arrival, service | Stationary total | If empty | If busy | If exactly one job |
|---|---|---:|---:|---:|---:|
| A | 3, 5 | 30 s | 12 s | 42 s | 24 s |
| B | 11, 12 | 60 s | 5 s | 65 s | 10 s |

The last two columns answer different questions. The conditional mean number already present at B when it is busy is twelve.

* With no counter, use A. Mean time to completion is 30 seconds.
* With busy read as one, even B's worst estimate (10 s) beats A's best (12 s). Every ticket goes to B. Its unconditional mean is 60 seconds.
* With a correctly interpreted bit, use B when it is empty and A otherwise. B is empty with probability 1/12. By independence, A's mean when B is busy is still 30 seconds. This gives (5 + 11 × 30) / 12 = **27.9167 seconds**.
* With both exact counts, the best choice averages 22.0102 seconds here. A dispatcher only sees the counts. Future service durations remain random.

This example illustrates a possible caller error. The released engine never asks for a busy bit.

## How many values should a counter report?

For each rate pair I integrated over the **full independent stationary distribution**, including ties and counts above six. Each pair then gets equal weight within its panel. The two hand-picked snapshots per pair in the model experiment serve a different purpose. A reversal is strictly preferring the other desk when the actual counts are known. A tie is equality of the two conditional expectations.

| Panel | Rate pairs | Reversal | Tie | Fixed choice | Full counts | Time saved |
|---|---:|---:|---:|---:|---:|---:|
| First | 24 | 31.71% | 0.64% | 16.292 s | 12.478 s | 3.813 s |
| Second | 48 | 31.35% | 0.22% | 14.792 s | 11.304 s | 3.488 s |

Below, each desk reports the smaller of its actual count and K. The last value means **at least K**. Each percentage is total time saved divided by total time saved with exact counts, so a pair with larger potential savings carries more weight in the percentage. Extra cost is the mean penalty from treating the last value literally instead. The literal policy breaks forecast ties in favor of the better long-run desk.

| Bits per desk | K | Saved, first | Share | Extra cost if literal | Saved, second | Share | Extra cost if literal |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 1.863 s | 48.85% | 5.741 s | 1.831 s | 52.51% | 2.791 s |
| 2 | 3 | 3.171 s | 83.15% | 1.696 s | 2.956 s | 84.75% | 1.059 s |
| 3 | 7 | 3.696 s | 96.92% | 0.313 s | 3.381 s | 96.93% | 0.283 s |
| 4 | 15 | 3.804 s | 99.76% | 0.029 s | 3.480 s | 99.77% | 0.030 s |

On average, a literal busy bit costs **3.878** and **0.959** seconds compared with ignoring the bit. It is strictly worse than ignoring it in 9/24 and 16/48 pairs. With the correct meaning, three bits per desk capture over 96% of the available mean saving in each panel. The lowest individual share on panel 2 is only 83.48%. This does not establish a universal precision requirement.

## An interface that keeps the distinction

Make the observation a tagged field. A caller sending a number must say whether it is exact or a lower bound from a saturated counter. Require a fresh simultaneous observation, rates per minute and counts that include any job in service. If the metadata are missing, ask for clarification. Return the source of each estimate with the decision. A stationary response alone cannot tell a caller how many jobs are present.

| Observation | Mean total time in minutes | Required assumptions |
|---|---|---|
| Unobserved stationary queue | W = 1 / (μ − λ) | Stable queue at equilibrium |
| Exactly N | (N + 1) / μ | FIFO, exponential service, known occupancy |
| Counter saturated at K | K / μ + W | Same service assumptions and equilibrium conditional on N ≥ K |

For example, a saturated counter reading 1 at B means 1/12 + 1 = 13/12 minutes. A tool returning the stationary W already supplies the second term. The [simple adapter](scope.py) supports only ordinary and **exact** observations. The [bin implementation](equilibrium.py) demonstrates the additional saturated case separately.

## Exact sums

Write p = λ₁/m and q = λ₂/n for the two utilizations, with m and n the integer service rates. Detailed balance gives P(N₁ ≥ i) = pⁱ and likewise for desk 2. Given N₁ ≥ K, the excess N₁ − K has the same geometric distribution as N₁. Thus the last bin has mass pᴷ and conditional mean K/m + W₁. Each smaller count i has mass (1 − p)pⁱ and conditional mean (i + 1)/m. Multiply the two independent bin probabilities and average the smaller of the two conditional means. For background on stationary sampling see [Columbia's continuous-time Markov chain notes, §1.15](https://www.columbia.edu/~ks20/4106-18-Fall/Notes-CTMC.pdf#page=23).

For the unrestricted counts let T₁ = (N₁ + 1)/m and T₂ = (N₂ + 1)/n. Label desk 1 the better long-run option. Set g = gcd(m, n), u = m/g, v = n/g and r = pᵘqᵛ.

* Condition on N₂ + 1 = j. Desk 1 loses strictly when N₁ ≥ k, with k = floor(jm/n). The mass of that event at j is (1 − q)q^(j−1)p^k. Its conditional loss is (k + 1/(1 − p))/m − j/n.
* Advancing j by v adds u to k, so the loss repeats and the mass scales by r. Sum the first v masses divided by 1 − r for the reversal probability. Weight them by their losses for the time saved with full counts. Ties start at (u, v) and repeat at all positive multiples, giving (1 − p)(1 − q)p^(u−1)q^(v−1)/(1 − r).
* Independently integrate P(T₁ > t, T₂ > t) = p^floor(mt) q^floor(nt) over t ≥ 0. This staircase is constant between ticks spaced 1/lcm(m,n) apart. Integrate its first 1/g minutes and divide by 1 − r. The result must equal W₁ minus the expected loss and W₂ minus the loss after swapping the desks.

The derivation assumes a single tagged ticket, independent exogenous traffic and instantaneous counters. Routing a stream of arrivals would change the queues. The calculations omit observation latency, service heterogeneity, state dependence between queues and inference cost. All rates were selected for a stress test.

## Reproduce

Generate both input directories as in [the report](REPORT.md). Run `python3.13 -B -m unittest test_equilibrium` and `python3.13 -B equilibrium.py --csv`. The script checks the replayed engine values, integrates with rational arithmetic, compares both derivations exactly on all 72 pairs and checks that increasing counter resolution never raises the optimal expected cost. The [tests](test_equilibrium.py) include a direct calculation on a 96 × 96 grid. [All per-pair results](equilibrium.csv) round only on export. Time columns are seconds.
