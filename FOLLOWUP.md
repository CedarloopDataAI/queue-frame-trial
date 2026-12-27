# A second test after 1,536 identical actions

**First result and follow-up protocol · 27 December 2026 UTC**  
Cedarloop Data AI with OpenAI Codex. [Original frozen plan](https://github.com/CedarloopDataAI/queue-frame-trial/tree/2e2cc9820cf6320470a8cab00f34f4d1add77316). This document records what we saw on panel 1 before running the model on panel 2.

## Original result

Every forced Qwen choice in [predictions.jsonl](predictions.jsonl) was A. The unrestricted top token was also A each time. Both predeclared changes in accuracy are 0 percentage points with block intervals [0, 0]. All five policies score 192 of 384, including 48 of 96 in each cell. Each fails all 192 side-swap checks. The engine had no observable effect on this decision rule. See [metrics](metrics.json), [log](run96.log), [protocol](README.md) and [scorer](score.py).

## A post hoc observation on the first panel

The A and B scores varied. If we could query both orders, could we use those variations? For each layout let m be the logit for A minus that for B. For the original arrangement compute d = m(original) − m(swapped). Choose its A desk when d > 0 and its B desk when d < 0. An exact tie gets half credit. The decision function reads just four scores. Subtracting cancels an additive preference for the first slot if that preference is common to both inputs. A different effect of order can survive. Each pair supplies one decision and costs two forward passes.

This is a **new policy chosen after seeing the first results**. On the original inputs the engine changes correct choices from 34 to 82 out of 96 for ordinary arrivals, and from 33 to 8 out of 48 for observed arrivals where rankings reverse. Those counts motivated the following test. [First-panel calculations](design_order.json) use [order.py](order.py).

## Frozen test on 48 new rate pairs

* Use the same model revision, software, templates, scope rule, engine, arm definitions and target questions as before. Use the [holdout generator](holdout_design.py), with service rates 6, 8, 10, 11, 13 or 14. Every service rate differs from the original set. The new panel contains 34 distinct rate settings and 96 engine calls. As before, balance which service rate is higher. Keep the first 24 eligible blocks per stratum under the same fixed ordering. No model output was used to select these cases.
* Score two orders × two questions × two snapshots × two phrasings × 48 blocks × four arms = 3,072 new contexts. The mirrored rule gives 384 decisions per policy. Add 12 positive controls, eight direct letter instructions and four simple time comparisons with six A and six B answers overall. Controls run through the same [prediction script](holdout_predict.py) and stay outside the estimates. Report them regardless of outcome.
* Primary paired contrasts for the **two-order rule** are engine minus none for ordinary arrivals (expect positive, 192 pairs) and observed arrivals with opposite rankings (expect negative, 96 pairs). Report both changes, counts, signs by block and descriptive 95% percentile intervals. Resample the 48 blocks 10,000 times with replacement, Python random.Random(271227), percentiles at sorted zero-based indices 249 and 9749. Success of the directional prediction requires both signs as specified. Intervals describe block variability on this grid. No claim of independent draws from a wider population.
* Also report single-pass accuracy and frequency of A, all four mirrored arms, the structured router, and zero differences. Reuse the same outputs. Report incomplete runs, ties, failures and any protocol departures. No calibration threshold, label tuning or selection of a better run. Only resume from an exact prefix after interruption.
* This tests the transfer of a decoder on new rates with fixed wording. The same model, templates and queue family limit generalization. Extra input tokens, an extra pass, and a potentially unreliable target flag matter in real deployments.

## Reproduce

With LF endings, set `DARTLAB` to the original upstream checkout and `MODEL` to the model directory from [README.md](README.md). Check [the model hashes](model.sha256) first.

```sh
python3.13 -B design.py "$DARTLAB"
sha256sum -c FROZEN.sha256
python3.13 -B order.py design
python3.13 -B holdout_design.py "$DARTLAB"
sha256sum -c HOLDOUT.sha256
python -B holdout_predict.py "$MODEL" holdout/prompts.jsonl holdout_predictions.jsonl
python3.13 -B order.py holdout
```

The first results and this plan are published together before launching the follow-up. The original four files remain unchanged.
