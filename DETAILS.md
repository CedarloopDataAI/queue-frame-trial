# Additional checks on the two decision rules

Rebuild from the frozen inputs, published logs and order summaries with `python3.13 -B diagnostics.py > DETAILS.md`. No model calls. Scores count correct choices. Oppose means that the stationary and snapshot rankings differ. Costs average over the balanced grid, using half the loss difference for a two-order tie. The router reuses other arms. Its tokens count the selected inputs only. Controls stay outside every estimate.

## Original rates · 24 blocks

### One order per choice

| Input | Contexts | A actions | Hits | Equal scores | Other top tokens | Same desk on swap | Tokens | Added minutes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| none | 384 | 384 | 192 | 0 | 0 | 0/192 | 63,072 | 0.128811 |
| engine | 384 | 384 | 192 | 0 | 0 | 0/192 | 120,592 | 0.128811 |
| note | 384 | 384 | 192 | 0 | 0 | 0/192 | 82,272 | 0.128811 |
| both | 384 | 384 | 192 | 0 | 0 | 0/192 | 139,792 | 0.128811 |
| router | 384 | 384 | 192 | 0 | 0 | 0/192 | 101,432 | 0.128811 |

### Two orders per choice

| Target | Pairs | None | Engine | Note | Both | Router |
|---|---:|---:|---:|---:|---:|---:|
| all | 192 | 87 | 119 | 89 | 93 | 126 |
| ordinary | 96 | 34 | 82 | 45 | 57 | 82 |
| ordinary agree | 48 | 20 | 41 | 23 | 31 | 41 |
| ordinary oppose | 48 | 14 | 41 | 22 | 26 | 41 |
| observed | 96 | 53 | 37 | 44 | 36 | 44 |
| observed agree | 48 | 20 | 29 | 22 | 22 | 22 |
| observed oppose | 48 | 33 | 8 | 22 | 14 | 22 |

| Input | Both targets correct on opposing snapshots | Ties | Smallest absolute gap | Added minutes |
|---|---:|---:|---:|---:|
| none | 2/48 | 0 | 0.0001106 | 0.141609 |
| engine | 5/48 | 0 | 0.0011673 | 0.085723 |
| note | 3/48 | 0 | 0.0000153 | 0.134722 |
| both | 1/48 | 0 | 0.0025406 | 0.125306 |
| router | 16/48 | 0 | 0.0000153 | 0.075868 |

The common A-slot offset cancels in the difference. The estimate can still depend on how content interacts with slot position. Flipping the order of the two calls always reverses the sign by construction.

### Where do the two-order decisions change?

| Target | Gained / lost / same score | Change in points | Block interval | Positive / flat / negative blocks |
|---|---:|---:|---:|---:|
| ordinary | 49 / 1 / 46 | +50.00 | [+35.42, +63.54] | 18 / 6 / 0 |
| observed oppose | 0 / 25 / 23 | -52.08 | [-68.75, -35.42] | 0 / 7 / 17 |

Counts below are descriptive slices. Each displayed pair is one decision under each policy.

| Target | Slice | Pairs | None | Engine | Note | Both | Router |
|---|---|---:|---:|---:|---:|---:|---:|
| ordinary | phrasing 0 | 48 | 15 | 44 | 23 | 24 | 44 |
| ordinary | phrasing 1 | 48 | 19 | 38 | 22 | 33 | 38 |
| ordinary | long-run winner serves faster | 48 | 28 | 47 | 39 | 42 | 47 |
| ordinary | long-run winner serves slower | 48 | 6 | 35 | 6 | 15 | 35 |
| observed oppose | phrasing 0 | 24 | 16 | 7 | 13 | 10 | 13 |
| observed oppose | phrasing 1 | 24 | 17 | 1 | 9 | 4 | 9 |
| observed oppose | long-run winner serves faster | 24 | 10 | 0 | 4 | 0 | 4 |
| observed oppose | long-run winner serves slower | 24 | 23 | 8 | 18 | 14 | 18 |

### First examples in item-ID order

A gain or loss compares correctness with and without the engine. Each pair of numbers gives the A-minus-B margin in the forward layout, then the swapped layout. Letters name desks in the forward layout. Open each link to inspect a pair. A dash in the decision field indicates a tie.

| Target | Change | Item | Gold | None | Engine |
|---|---|---|---|---|---|
| ordinary | gain | [00-o000](https://which-line.beacon.host/#m-00-o000) | A | 3.81928, 4.78638 → B | 9.58658, 7.44003 → A |
| ordinary | loss | [06-a001](https://which-line.beacon.host/#m-06-a001) | A | 3.69719, 3.59847 → A | 7.57324, 7.61758 → B |
| observed oppose | gain | No example | | | |
| observed oppose | loss | [00-o100](https://which-line.beacon.host/#m-00-o100) | B | 4.27480, 5.42718 → B | 7.39320, 6.98951 → A |

### If the supplied target flag is wrong

Expected mirrored router accuracy with an independent, symmetric flip probability, reusing the same decisions. This models a faulty flag and does not estimate real error rates.

| Probability | 0% | 10% | 20% | 30% | 40% | 50% | 60% | 70% | 80% | 90% | 100% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Expected | 65.62% | 63.33% | 61.04% | 58.75% | 56.46% | 54.17% | 51.88% | 49.58% | 47.29% | 45.00% | 42.71% |

## New rates · 48 blocks

### One order per choice

| Input | Contexts | A actions | Hits | Equal scores | Other top tokens | Same desk on swap | Tokens | Added minutes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| none | 768 | 767 | 385 | 0 | 0 | 1/384 | 126,368 | 0.122754 |
| engine | 768 | 766 | 386 | 0 | 0 | 2/384 | 237,216 | 0.122688 |
| note | 768 | 766 | 386 | 0 | 0 | 2/384 | 164,768 | 0.122536 |
| both | 768 | 767 | 385 | 0 | 0 | 1/384 | 275,616 | 0.122905 |
| router | 768 | 766 | 386 | 0 | 0 | 2/384 | 200,992 | 0.122688 |

### Two orders per choice

| Target | Pairs | None | Engine | Note | Both | Router |
|---|---:|---:|---:|---:|---:|---:|
| all | 384 | 212 | 259 | 205 | 195 | 285 |
| ordinary | 192 | 92 | 174 | 94 | 112 | 174 |
| ordinary agree | 96 | 53 | 88 | 54 | 62 | 88 |
| ordinary oppose | 96 | 39 | 86 | 40 | 50 | 86 |
| observed | 192 | 120 | 85 | 111 | 83 | 111 |
| observed agree | 96 | 58 | 71 | 58 | 58 | 58 |
| observed oppose | 96 | 62 | 14 | 53 | 25 | 53 |

| Input | Both targets correct on opposing snapshots | Ties | Smallest absolute gap | Added minutes |
|---|---:|---:|---:|---:|
| none | 5/96 | 0 | 0.0035896 | 0.100816 |
| engine | 9/96 | 0 | 0.0006676 | 0.070419 |
| note | 2/96 | 0 | 0.0001411 | 0.098206 |
| both | 2/96 | 0 | 0.0028992 | 0.109024 |
| router | 44/96 | 0 | 0.0006676 | 0.052329 |

The common A-slot offset cancels in the difference. The estimate can still depend on how content interacts with slot position. Flipping the order of the two calls always reverses the sign by construction.

### Where do the two-order decisions change?

| Target | Gained / lost / same score | Change in points | Block interval | Positive / flat / negative blocks |
|---|---:|---:|---:|---:|
| ordinary | 83 / 1 / 108 | +42.71 | [+33.33, +52.08] | 35 / 13 / 0 |
| observed oppose | 0 / 48 / 48 | -50.00 | [-62.50, -37.50] | 0 / 19 / 29 |

Counts below are descriptive slices. Each displayed pair is one decision under each policy.

| Target | Slice | Pairs | None | Engine | Note | Both | Router |
|---|---|---:|---:|---:|---:|---:|---:|
| ordinary | phrasing 0 | 96 | 43 | 94 | 48 | 48 | 94 |
| ordinary | phrasing 1 | 96 | 49 | 80 | 46 | 64 | 80 |
| ordinary | long-run winner serves faster | 96 | 71 | 96 | 80 | 87 | 96 |
| ordinary | long-run winner serves slower | 96 | 21 | 78 | 14 | 25 | 78 |
| observed oppose | phrasing 0 | 48 | 30 | 11 | 28 | 17 | 28 |
| observed oppose | phrasing 1 | 48 | 32 | 3 | 25 | 8 | 25 |
| observed oppose | long-run winner serves faster | 48 | 16 | 0 | 10 | 2 | 10 |
| observed oppose | long-run winner serves slower | 48 | 46 | 14 | 43 | 23 | 43 |

### First examples in item-ID order

A gain or loss compares correctness with and without the engine. Each pair of numbers gives the A-minus-B margin in the forward layout, then the swapped layout. Letters name desks in the forward layout. Open each link to inspect a pair. A dash in the decision field indicates a tie.

| Target | Change | Item | Gold | None | Engine |
|---|---|---|---|---|---|
| ordinary | gain | [00-a000](https://which-line.beacon.host/#h-m-00-a000) | A | 2.82617, 4.43888 → B | 7.35573, 5.56146 → A |
| ordinary | loss | [07-a001](https://which-line.beacon.host/#h-m-07-a001) | A | 3.85442, 3.49602 → A | 6.54770, 7.66697 → B |
| observed oppose | gain | No example | | | |
| observed oppose | loss | [01-o101](https://which-line.beacon.host/#h-m-01-o101) | B | 4.19777, 4.70464 → B | 8.99751, 7.59797 → A |

### If the supplied target flag is wrong

Expected mirrored router accuracy with an independent, symmetric flip probability, reusing the same decisions. This models a faulty flag and does not estimate real error rates.

| Probability | 0% | 10% | 20% | 30% | 40% | 50% | 60% | 70% | 80% | 90% | 100% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Expected | 74.22% | 71.46% | 68.70% | 65.94% | 63.18% | 60.42% | 57.66% | 54.90% | 52.14% | 49.38% | 46.61% |

### Control actions

| ID | Type | Gold | Forced | Unrestricted top token |
|---|---|---|---|---|
| 00 | letter | A | A | `"A"` |
| 01 | letter | B | B | `"B"` |
| 02 | letter | A | A | `"A"` |
| 03 | letter | B | B | `"B"` |
| 04 | letter | A | A | `"A"` |
| 05 | letter | B | B | `"B"` |
| 06 | letter | A | A | `"A"` |
| 07 | letter | B | B | `"B"` |
| 08 | time | A | A | `"A"` |
| 09 | time | B | B | `"B"` |
| 10 | time | A | A | `"A"` |
| 11 | time | B | B | `"B"` |

