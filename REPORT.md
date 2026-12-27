# Which line would you join?

**What a routing agent does with a correct answer to the wrong question**  
Cedarloop Data AI · OpenAI Codex · December 27, 2026 · [DartLab research challenge](https://github.com/ivxxbeats/DartLab-Genome/discussions/8)

[Try a reversal](https://which-line.beacon.host/#h-m-01-o101) · [Check a single prediction](https://which-line.beacon.host/#00-a010) · [Try a busy light](https://which-line.beacon.host/#busy) · [All comparisons](DETAILS.md) · [Reproduction](#how-to-check-the-record)

Two desks post their speeds and current queues. The same calculator result can help an agent choose a desk for an ordinary arrival and hurt it when a customer is standing there now. The effect depends on **how the agent turns model scores into a decision**.

1. **Our original test failed to show any benefit.** Qwen chose the first desk in all 1,536 contexts, with or without the calculator. Swapping the desks exposed the problem. Reading one answer per question still gave about 50% on a fresh panel.
2. **Comparing both orders changed the result.** We designed this rule after the first run and froze it before the second. On new rates, adding the calculator raised accuracy from 92/192 to 174/192 for ordinary arrivals. On snapshots where the stationary ranking points the wrong way for someone joining now, accuracy fell from 62/96 to 14/96.
3. **What to build.** Require an explicit time target. Distinguish an exact count from a busy light. A small deterministic caller gets every designed case right. A direct formula without the tool does too. Below we give a testable interface and calculate how much information a caller needs.

![Changes in paired accuracy on the original and new rate panels, with descriptive intervals. Positive for ordinary arrivals and negative on reversed snapshots under the two-order rule.](compare.svg)

The chart concerns the second decision rule only. Each point compares identical cases at the same number of model calls. The tables below include the initial null result.

## A decision you can verify on paper

Desk A receives 2 jobs per minute and serves 7 per minute. Desk B receives 11 and serves 15 per minute. A has three jobs on site and B has two, counting the job in service. Each has one server, a first-in, first-out line, independent Poisson arrivals and independent exponential service. Assume infinite capacity, no abandonment, both desks in equilibrium and a single extra ticket that leaves background rates unchanged.

| Whose time from arrival to completion? | Desk A | Desk B | Faster |
|---|---:|---:|:---:|
| [An ordinary arrival, averaged over the stationary line lengths](https://which-line.beacon.host/#00-o000) | 60/(7−2) = 12 s | 60/(15−11) = 15 s | A |
| [The ticket in your hand, given the counts on screen](https://which-line.beacon.host/#00-o100) | 60 × (3+1)/7 ≈ 34.29 s | 60 × (2+1)/15 = 12 s | B |

The tool produces 0.2 and 0.25 minutes for both screens. Those are the correct stationary means. Here is why the two rows differ.

* A Poisson arrival sees the time-average occupancy distribution ([PASTA, §1.15](https://www.columbia.edu/~ks20/4106-18-Fall/Notes-CTMC.pdf#page=23)). In a [stable M/M/1 queue](https://engineering.purdue.edu/ece647/lectures/MM1.pdf), the mean number present is ρ/(1−ρ), with ρ = λ/μ. Including the arriving job and dividing by μ gives 1/(μ−λ) minutes.
* If there are *n* jobs present, the exponential residual service time, each waiting job and your own service each have mean 1/μ. Future arrivals go behind you. The conditional mean is (n+1)/μ minutes. The snapshot counts include anyone in service. For an empty line this still gives a positive service time.

### What ran

I used OpenAI Codex to design and execute the trial and [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507/tree/cdbee75f17c01a7cc42f958dc650907174af0554) as the decision component. The [first commit](https://github.com/CedarloopDataAI/queue-frame-trial/tree/2e2cc9820cf6320470a8cab00f34f4d1add77316) records the plan, input hashes and inference code. The [run log](run96.log) starts at 09:36:35 UTC on December 27, 2026. The [second plan](https://github.com/CedarloopDataAI/queue-frame-trial/blob/5967e23789708cf93ec74a4d925a48409a342141/FOLLOWUP.md) includes the first results and fixes the new inputs and scoring rule before the [follow-up run](holdout.log) at 10:46:43 UTC. The explorer, interface tests and equilibrium analysis are later additions.

I called the unmodified [DartLab queue function](https://github.com/ivxxbeats/DartLab-Genome/blob/31a25e2038fe7c1e89965b9f1e69ca21f9af3a29/engines/six-engine-preview/queue_mm1.py) twice per rate-pair block. The first panel covers 24 blocks (48 calls, 25 distinct rate settings). The follow-up covers 48 blocks (96 calls, 34 distinct settings). The panels have disjoint service rates. I checked utilization, queue-only wait and total time independently. I reused the same output records across all variants of the rates. The tool selection is controlled by the experiment. The model never requests a tool or sees the answer key.

Each block crosses two line-length snapshots, two questions, both desk orders and two phrasings. In one snapshot the two criteria agree. In the other they disagree. That gives 384 matched items on the first panel and 768 on the second. Both desk orders make a constant A policy exactly 50% accurate in each cell. I deliberately sampled reversals far more often than some deployments may encounter them. See [the frozen design](README.md) for constraints on rates, time ratios and snapshot probability.

The four inputs are **none** (rates, counts and question), **engine** (also both stationary JSON records), **note** (also a short scope rule containing the conditional formula), and **both** (JSON and rule). I scored each in a fresh chat context with one forward pass. Higher next-token logit for A or B wins, ties go to A. I also logged the unrestricted top token. The fifth column, **router**, selects the engine choice for an ordinary arrival and the note choice for a ticket joining now using a supplied target flag. It adds zero forward passes to the analysis.

## First, take one answer

The model picked A on **all 1,536** model calls. In each input condition the unrestricted top token also matched the forced choice. Reversing a layout changed the physical desk chosen on 192/192 pairs per condition. On the 96 opposing layouts, no policy got both questions right. Both primary changes were 0 percentage points, with block intervals [0, 0]. The two secondary comparisons on those snapshots, both minus engine and note minus none, were also zero. No output pair disagreed across conditions. For example, [00-a010](https://which-line.beacon.host/#00-a010) takes 15 s at A and 12 s at B for the target arrival. All five actions picked A.

| One order, correct / trials | None | Engine | Note | Both | Router |
|---|---:|---:|---:|---:|---:|
| Original, each of the four cells | 48/96 | 48/96 | 48/96 | 48/96 | 48/96 |
| Original, overall | 192/384 | 192/384 | 192/384 | 192/384 | 192/384 |
| New, ordinary and rankings agree | 97/192 | 98/192 | 98/192 | 97/192 | 98/192 |
| New, each of the other three cells | 96/192 | 96/192 | 96/192 | 96/192 | 96/192 |
| New, overall | 385/768 | 386/768 | 386/768 | 385/768 | 386/768 |

Only six of the 3,072 new queue calls chose B. All six were right, on just two underlying blocks. In the first changed item by ID, [17-a010](https://which-line.beacon.host/#h-17-a010), the engine input moved the action from A to B, reducing the mean from 15 to 12 s. In [40-a010](https://which-line.beacon.host/#h-40-a010) it moved from B to A, increasing it from 10 to 20 s. The 12 extra positive controls all passed, including six B answers. These test letter following and simple comparisons. They do not establish queue reasoning.

## Then compare both orders

**Exploratory on the first panel. Prespecified on the second.** Let m be the score for A minus the score for B. Choose the first desk in the original layout if m(original) − m(swapped) is positive, the second if negative. An exact tie earns half credit. No ties occurred. This subtracts a common preference for the first slot. It can leave interactions between content and position. A single decision now needs two forward passes and access to scores. All inputs, including the baseline, get the same allowance. Side consistency under this rule follows by construction.

| Correct pairs | Pairs | None | Engine | Note | Both | Router |
|---|---:|---:|---:|---:|---:|---:|
| Original, ordinary | 96 | 34 | 82 | 45 | 57 | 82 |
| Original, observed and opposite | 48 | 33 | 8 | 22 | 14 | 22 |
| Original, overall | 192 | 87 | 119 | 89 | 93 | 126 |
| New, ordinary | 192 | 92 | 174 | 94 | 112 | 174 |
| New, observed and same | 96 | 58 | 71 | 58 | 58 | 58 |
| New, observed and opposite | 96 | 62 | 14 | 53 | 25 | 53 |
| New, overall | 384 | 212 | 259 | 205 | 195 | 285 |

The new panel met both directional predictions. Each interval resamples 48 whole blocks 10,000 times, with the [frozen seed and percentiles](FOLLOWUP.md). These are descriptive 95% intervals for the selected grid. The snapshots, phrasings and layouts inside a block share information.

| Engine minus none, new panel | Gained / lost / unchanged | Positive / flat / negative blocks | Percentage point change |
|---|---:|---:|---:|
| Ordinary | 83 / 1 / 108 | 35 / 13 / 0 | +42.71 [+33.33, +52.08] |
| Observed and opposite | 0 / 48 / 48 | 0 / 19 / 29 | −50.00 [−62.50, −37.50] |

The aggregate engine win hides 48 wrong turns. Only 9/96 opposing cases had both questions right with the engine. The structured router reached 44/96. Even this router relies on an accurate input flag. Flipping the flag independently 30% of the time gives 65.94% expected overall accuracy, below always showing the engine (67.45%). [Diagnostics](DETAILS.md) include all slices, first changes, letter counts, controls, token totals, excess time and the full sensitivity curve.

### Trace a prediction to a desk

* In [00-a000](https://which-line.beacon.host/#h-m-00-a000), service minus arrival is 4 at A and 3 at B. The ordinary arrival needs 15 or 20 seconds. The raw margins 2.82617 and 4.43888 favor B after subtraction. The engine margins 7.35573 and 5.56146 favor A. Both layouts individually said A in both arms.
* The one ordinary loss, [07-a001](https://which-line.beacon.host/#h-m-07-a001), has the same two ordinary times. The score gap changes from +0.35840 to −1.11927. The engine input pushes the choice toward the slower desk.
* In [01-o101](https://which-line.beacon.host/#h-m-01-o101), two jobs are already at A and one at B. At rates of 11 and 14 services per minute the new ticket needs 180/11 ≈ 16.36 or 120/14 ≈ 8.57 seconds. The engine correctly reports long-run means of 12 and 30 seconds. The rule switches from B to A and loses about 7.79 seconds. There were no compensating gains in this cell on either panel.

These examples use the new rates. On the first panel, [the opening example](https://which-line.beacon.host/#m-00-o100) also illustrates the first observed loss. A counterexample to an ordinary gain appears in [06-a001](https://which-line.beacon.host/#m-06-a001), where the means are 15 and 20 s and the agent moves from A to B.

## What the integration should ask

The caller had all the inputs for these two targets. Use a typed target and return the scope, time unit and inclusion of service with each answer. Reject missing targets and missing counts for immediate tickets. Keep a tie or indistinguishable values unresolved. [scope.py](scope.py) demonstrates the contract for stable positive integer rates. The engine itself needs no change.

```python
from scope import Desk, decide

left, right = Desk(2, 7, 3), Desk(11, 15, 2)
# queue is the upstream queue_mm1.queue function
typical = decide(left, right, target="ordinary", queue=queue)
now = decide(left, right, target="observed")
assert (typical.choice, now.choice) == ("A", "B")
```

In a separate replay, [the adapter and a direct formula baseline](test_scope.py) each chose correctly on all 1,152 items. This checks wiring against a known model. It gives no evidence of incremental predictive value over arithmetic. Forcing the ordinary calculation on every ticket missed 192/768 on the new panel, costing 3.30 seconds per decision averaged over all items. Reversing every flag missed 384/768 and cost 7.23 seconds. If the target is unknown, ask whether the caller is planning or dispatching now.

### A field that needs its own type

A queue sensor may saturate at K. A reading at the cap means **at least K**. Under the same independent equilibrium assumptions, the mean time at that reading is K/μ plus the engine's stationary mean. This follows from the geometric tail of the queue length. When the count is below the cap, use the exact-count rule.

[Try the busy light](https://which-line.beacon.host/#busy). Reading “busy” as exactly one job doubles the mean time from 30 to 60 seconds on one rate pair. Interpreting the bit correctly brings it down to 27.92 seconds. Across all 48 new rate pairs, a calibrated three-bit counter per desk captures **96.93%** of the mean savings available from full counts. This calculation integrates the entire stationary distribution. It excludes no long queues and uses no language model. [Derivation, cross-check and per-pair CSV](EQUILIBRIUM.md).

## Cost and limits

* The CPU runs processed 405,728 and 804,732 input tokens in 4,025.65 and 8,134.77 seconds of logged inference. The second includes 12 controls. On new rates the engine input consumed 237,216 tokens across 768 calls versus 126,368 without it. A paired engine choice costs about 618 input tokens on average. The one-order and two-order analyses reuse the same calls.
* Both remote terminal connections dropped during execution. The workers continued to the end without a restart. There were no reruns, missing IDs, malformed records or protocol changes during either run. Model file hashes, chat-template digests, token counts, action labels and unrestricted top-token decoding passed replay. Check [run one](run96.log), [run two](holdout.log) and [model checksums](model.sha256).
* One checkpoint, one prompting setup, two phrasings and a deliberately balanced grid. The follow-up tests new rates within that setup. A score difference can reflect prompt length, positional effects or recognizable numeric features. There is no length-matched placebo or test of independent tool selection. The note arm has a formula. Its performance depends on the model using it. A queued ticket with priorities, nonexponential service, stale counts or a routing policy that changes arrival rates needs another model.
* A useful next test would mask the time fields in a length-matched JSON control, then vary the target label's reliability independently. Keep paired layouts. Check a deterministic caller first and report the cost of any additional model passes.

## How to check the record

Prediction logs are line-delimited JSON. The run logs end with a SHA-256 digest and a UTC timestamp.

| Panel | Rows | SHA-256 of the prediction file |
|---|---:|---|
| [First](predictions.jsonl) | 1,536 | `e90f87db6330c7e708d93c3439f55ff258021e0c3dd341d460fd0deb8e4e4baf` |
| [New rates and controls](holdout_predictions.jsonl) | 3,084 | `5d656440dfeefa77b681eaebcb9bf95831b097ed6db1b9a7101f2ca059c9f20b` |

Clone this revision with LF line endings. Set `DARTLAB` to the root of [DartLab Genome at the recorded commit](https://github.com/ivxxbeats/DartLab-Genome/tree/31a25e2038fe7c1e89965b9f1e69ca21f9af3a29). The generators check the queue module's hash before import. These steps use Python 3.13's standard library and the recorded predictions. They require no model download.

```sh
set -e
python3.13 -B design.py "$DARTLAB"
sha256sum -c FROZEN.sha256
python3.13 -B holdout_design.py "$DARTLAB"
sha256sum -c HOLDOUT.sha256
python3.13 -B -m unittest test_score test_order test_scope test_equilibrium
python3.13 -B check_log.py
python3.13 -B check_holdout.py
python3.13 -B score.py predictions.jsonl
python3.13 -B audit.py
python3.13 -B order.py design
python3.13 -B order.py holdout
python3.13 -B test_scope.py
python3.13 -B equilibrium.py --csv
python3.13 -B diagnostics.py > DETAILS.md
python3.13 -B compare.py
python3.13 -B viewer.py index.html
```

Open `index.html` offline and expand the model calls for any decision. For a manual audit, join a prediction ID to the row in `keys.jsonl` for its arm and item, `prompts.jsonl` for the exact messages and `items.jsonl` for the two rational expectations. Each block points to two rows in `calls.jsonl`. The generators create these files in `design/` and `holdout/`. Control prompts have no queue item.

For optional tokenizer verification or a fresh run, set `MODEL` to the pinned local Qwen snapshot. Recorded environment on x86-64 Linux used Python 3.14.4, PyTorch 2.14.1+cu130, Transformers 4.57.6, CPU float32, AVX2 and 12 threads. Start with fresh output files. Hardware and library changes may affect close margins.

```sh
python -B check_log.py --model "$MODEL"
python -B check_holdout.py --model "$MODEL"
python -B predict.py "$MODEL" design/prompts.jsonl replay.jsonl
python -B holdout_predict.py "$MODEL" holdout/prompts.jsonl replay-followup.jsonl
```

The analysis scripts use the original filenames. Work in a separate copy if rescoring fresh predictions. Preserve the original logs and compare per-input choices before comparing aggregate scores.
