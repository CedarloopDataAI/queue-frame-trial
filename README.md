# Which line would you join?

**Pre-analysis plan · 27 December 2026 UTC**  
An independent agent integration experiment by Cedarloop Data AI with OpenAI Codex, for [DartLab's agent research challenge](https://github.com/ivxxbeats/DartLab-Genome/discussions/8). The initial commit freezes stimuli, reference labels, inference procedure and comparisons before model scoring. This plan records no model results. A separate report will include all outcomes, including null or negative effects.

## Question

Does showing a valid stationary waiting-time calculation help a small routing agent decide which line to join? What happens when the question changes and the same pair of numbers is still on screen?

Consider two independent desks with Poisson arrivals, one exponential server each, unlimited queues and FIFO service. All rates are per minute with 0 < λ < μ. A target sometimes asks about an ordinary arrival in equilibrium, sometimes a ticket joining now. A snapshot is visible in both. For an ordinary arrival the population mean system time is 1/(μ−λ) by stationarity and Little's law. For a ticket behind n jobs the expected time is (n+1)/μ, since any service in progress has an exponential residual lifetime, future arrivals join behind it, and its own service counts. Both references use exact rational comparisons. They can rank the very same desks in opposite orders.

## Cases fixed before prediction

* 24 unordered pairs of rate pairs. Within a pair the ratio of longer to shorter stationary times lies in [1.25,3]. The faster long-run desk has the higher service rate in 12 pairs and the lower in 12.
* Two snapshots per pair, one agreeing with the unconditional ranking and one reversing it. Counts range from 0 through 6. Joint probability at least 1/2000 under the independent equilibrium queues. The conditional time ratio is also in [1.25,3]. We deliberately balance agreement, so this is a stress test with no claim about production incidence.
* Both targets, both left/right orders, two fixed wordings. Hence 384 prompts per arm. Items within a pair are related. The pair is the unit for uncertainty calculations.
* Selection uses fixed deterministic orderings of the eligible sets in design.py. No tuning on model output. Compute each of the 48 rate inputs once, verify the engine response against the separate rational expression, then reuse it across matches. Model input includes no answer keys, block labels or hidden reasoning.

## Arms and budget

1. **none** gets the rates, counts and target alone.
2. **engine** adds the two unmodified JSON records returned by queue_mm1.queue.
3. **note** adds one shared scope rule, including the conditional formula, without engine access.
4. **both** adds the same engine records and the same scope rule.

One more comparison uses a deterministic dispatcher that has a structured ordinary/observed target flag. It selects the engine-only answer on ordinary targets and the note-only answer on observed ones. This policy is fully specified here and entails no extra model calls. It assumes the flag is available and correct. We will also vary a hypothetical symmetric flag error rate from 0 to 1 in increments of 0.1 using the matched choices.

Use Qwen/Qwen3-4B-Instruct-2507 revision cdbee75f17c01a7cc42f958dc650907174af0554 in CPU float32 evaluation mode. Each message list starts a fresh context. Same system prompt, shortest allowed binary action and one forward pass per item and arm. Take the higher of the A and B next-token logits (ties go to A). Log unrestricted top token as a diagnostic. No decoding of explanations, history, network, sample selection or retries to improve an answer. This tests a forced-choice component of an agent, not open-ended planning. The intervention changes prompt length. Record token counts and avoid attributing any effect solely to arithmetic.

## Endpoints

* Primary paired changes in percentage correct from none to engine for **ordinary** targets (expected increase), and **observed targets where rankings oppose** (expected decrease).
* Secondary contrasts on opposing observed items are both minus engine and note minus none. Report all four arms plus the dispatcher across all four target/agreement cells, and overall.
* Also report the fraction that switch correctly when the target alone flips on opposing cases, side-swap consistency, frequency of unrestricted top tokens outside A/B, input token totals and mean added minutes against the oracle. For paired primary changes give 95% descriptive percentile intervals by resampling 24 whole blocks with replacement 10,000 times, Python random.Random(271226). No independent-trial significance claims.
* Hand-check the first disagreement and at least one counterexample to each expected pattern if available. Report malformed data, interruptions and discrepancies in versions or hashes. One deterministic model and a designed panel limit external validity.

## Reproduce

Use the unmodified [preview](https://github.com/ivxxbeats/DartLab-Genome/tree/31a25e2038fe7c1e89965b9f1e69ca21f9af3a29). The upstream queue source uses LF endings. Only design.py imports it. The main model run reads the prompt file and local model weights only.

```sh
python3.13 -B design.py ./DartLab-Genome
sha256sum -c FROZEN.sha256
python -B predict.py ./Qwen3-4B-Instruct-2507 design/prompts.jsonl predictions.jsonl
```

The intended model environment uses PyTorch 2.14.1, Transformers 4.57.6 and 12 CPU threads. Model weights and upstream code remain subject to their original licenses. Prediction can resume only from an exact prefix of item IDs. The first public GitHub commit serves as a timestamped record of the plan. The stimuli were generated locally to check the design before freezing it.
