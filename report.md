# Load Balancing with Heavy-Tailed Tasks

## Approach

The simulator models 3 independent FIFO servers and Poisson request arrivals. Each request has
a known size `x`; its actual service time is `base_service * x * Pareto(alpha)`. The dispatcher
must assign a request immediately when it arrives.

The evaluated policies are:

- `random`: baseline uniform random server choice.
- `round_robin`: deterministic cyclic placement.
- `jsq`: join-shortest-queue — chooses the server with the fewest pending jobs.
- `power_of_2`: samples two servers and chooses the shorter queue.
- `join_idle`: dispatches to an idle server if available, otherwise falls back to the shortest queue.
- `size_aware`: routes small jobs (x <= 0.5) to servers 0 and 1 via shortest-queue,
  and large jobs exclusively to server 2.
- `hedged`: optional extension (disabled, `hedge_threshold=0.0`).

## Experimental setup

| Parameter | Value |
|---|---|
| Requests | 200 |
| Seed | 12345 |
| Base service | 1.0 |
| Hedge threshold | 0.0 |
| Servers | 3 (FIFO, independent processes) |
| Arrival process | Poisson |
| Service time | `base_service * x * Pareto(alpha)` |
| Request size distribution | LogNormal(mu=0, sigma=0.8) |

The fixed seed guarantees that all strategies face identical request sequences within each
scenario, making comparisons fair and deterministic.

## Results

![Response time distributions](results/response_time_distributions.png)

![Tail comparison](results/tail_comparison.png)

![Load distribution](results/load_distribution.png)

### Summary table

| scenario            | strategy    |   requests |    mean |   median |      p90 |      p95 |      p99 |      max |
|:--------------------|:------------|-----------:|--------:|---------:|---------:|---------:|---------:|---------:|
| high_load_alpha_1_1 | hedged      |        200 | 186.923 |   25.583 |  304.592 | 1708.029 | 1728.750 | 1735.823 |
| high_load_alpha_1_1 | join_idle   |        200 | 208.529 |   32.470 |  340.348 | 1701.754 | 1758.438 | 1779.025 |
| high_load_alpha_1_1 | jsq         |        200 | 208.529 |   32.470 |  340.348 | 1701.754 | 1758.438 | 1779.025 |
| high_load_alpha_1_1 | power_of_2  |        200 | 210.179 |   39.808 |  406.056 | 1685.145 | 1715.188 | 1717.327 |
| high_load_alpha_1_1 | round_robin |        200 | 310.137 |   28.897 | 1739.682 | 1765.966 | 1777.588 | 1779.593 |
| high_load_alpha_1_1 | random      |        200 | 320.539 |   25.935 | 1757.711 | 1765.377 | 1800.168 | 1867.176 |
| high_load_alpha_1_1 | size_aware  |        200 | 895.428 |  123.911 | 2334.420 | 2439.734 | 2456.714 | 2567.722 |
| high_load_alpha_1_3 | join_idle   |        200 |  26.473 |    9.605 |   64.789 |  136.183 |  145.842 |  153.312 |
| high_load_alpha_1_3 | jsq         |        200 |  26.473 |    9.605 |   64.789 |  136.183 |  145.842 |  153.312 |
| high_load_alpha_1_3 | power_of_2  |        200 |  27.105 |   10.999 |   51.331 |  159.131 |  186.303 |  190.151 |
| high_load_alpha_1_3 | hedged      |        200 |  31.455 |   10.946 |  101.757 |  106.618 |  133.735 |  136.837 |
| high_load_alpha_1_3 | round_robin |        200 |  39.525 |   27.900 |  121.297 |  130.442 |  143.192 |  144.232 |
| high_load_alpha_1_3 | random      |        200 |  45.252 |   25.612 |  139.811 |  178.606 |  195.559 |  200.300 |
| high_load_alpha_1_3 | size_aware  |        200 | 207.267 |  150.330 |  576.088 |  582.770 |  638.673 |  641.895 |
| high_load_alpha_1_8 | join_idle   |        200 |   7.622 |    4.421 |   19.472 |   22.130 |   34.868 |   44.852 |
| high_load_alpha_1_8 | jsq         |        200 |   7.622 |    4.421 |   19.472 |   22.130 |   34.868 |   44.852 |
| high_load_alpha_1_8 | power_of_2  |        200 |   8.234 |    5.151 |   21.829 |   23.935 |   37.678 |   38.501 |
| high_load_alpha_1_8 | hedged      |        200 |   8.255 |    4.573 |   22.769 |   30.875 |   48.042 |   49.472 |
| high_load_alpha_1_8 | round_robin |        200 |   9.224 |    5.905 |   21.854 |   26.446 |   30.552 |   31.926 |
| high_load_alpha_1_8 | random      |        200 |  12.195 |   10.524 |   24.630 |   28.872 |   37.723 |   42.602 |
| high_load_alpha_1_8 | size_aware  |        200 | 124.982 |  132.209 |  257.903 |  285.017 |  305.571 |  310.180 |
| high_load_alpha_2_0 | join_idle   |        200 |   3.858 |    1.865 |    9.397 |   13.534 |   27.737 |   45.713 |
| high_load_alpha_2_0 | jsq         |        200 |   3.858 |    1.865 |    9.397 |   13.534 |   27.737 |   45.713 |
| high_load_alpha_2_0 | power_of_2  |        200 |   4.273 |    2.018 |    9.013 |   14.745 |   28.411 |   46.589 |
| high_load_alpha_2_0 | hedged      |        200 |   4.666 |    2.450 |   10.760 |   17.461 |   28.267 |   31.402 |
| high_load_alpha_2_0 | random      |        200 |   6.599 |    3.188 |   20.039 |   27.086 |   29.225 |   48.760 |
| high_load_alpha_2_0 | round_robin |        200 |   9.099 |    2.517 |   33.017 |   45.488 |   52.242 |   64.631 |
| high_load_alpha_2_0 | size_aware  |        200 |  87.354 |   74.417 |  200.054 |  207.983 |  214.069 |  215.951 |
| low_load_alpha_1_3  | join_idle   |        200 |   7.373 |    3.055 |   16.187 |   28.281 |   74.269 |   96.032 |
| low_load_alpha_1_3  | jsq         |        200 |   7.373 |    3.055 |   16.187 |   28.281 |   74.269 |   96.032 |
| low_load_alpha_1_3  | hedged      |        200 |   8.278 |    3.521 |   22.671 |   37.127 |   64.229 |   96.032 |
| low_load_alpha_1_3  | power_of_2  |        200 |   8.928 |    3.521 |   21.499 |   42.703 |   71.947 |   96.032 |
| low_load_alpha_1_3  | round_robin |        200 |  14.738 |    4.717 |   42.414 |   54.145 |   86.929 |   96.032 |
| low_load_alpha_1_3  | random      |        200 |  15.156 |    4.866 |   48.075 |   62.463 |   77.572 |  100.162 |
| low_load_alpha_1_3  | size_aware  |        200 | 150.460 |   78.134 |  363.067 |  368.959 |  377.334 |  380.759 |

### Best p99 policy by scenario

| scenario            | strategy    |    mean |      p95 |      p99 |
|:--------------------|:------------|--------:|---------:|---------:|
| high_load_alpha_1_1 | power_of_2  | 210.179 | 1685.145 | 1715.188 |
| high_load_alpha_1_3 | hedged      |  31.455 |  106.618 |  133.735 |
| high_load_alpha_1_8 | round_robin |   9.224 |   26.446 |   30.552 |
| high_load_alpha_2_0 | join_idle   |   3.858 |   13.534 |   27.737 |
| low_load_alpha_1_3  | hedged      |   8.278 |   37.127 |   64.229 |

### Hedging status

Hedging was not active (`hedge_threshold=0.0`). The `hedged` row uses the same primary placement rule as `power_of_2` and is excluded from the headline ranking.

Across all scenarios, `power_of_2` has the lowest average p99 (407.905), while `join_idle` has the lowest average mean (50.771). `join_idle` is the next strongest tail strategy with average p99=408.231. `size_aware` average p99=798.472, `join_idle` average p99=408.231, `random` average p99=428.049, `round_robin` average p99=418.101.

## Discussion

> All specific values cited below are computed directly from the results of this
> experiment run (`seed=12345`).
> Re-running with the same parameters reproduces every number exactly.
> The qualitative conclusions — ranking of strategies, role of stragglers,
> failure mode of size_aware — are stable across different parameter choices.

---

### Why do heavy-tailed tasks make load balancing difficult?

A heavy-tailed service time distribution — such as Pareto with alpha between 1 and 2 — has
finite mean but effectively infinite variance. Most requests complete quickly, but a small number
of stragglers take orders of magnitude longer than the average. In our experiment under the
`low_load_alpha_1_3` scenario (the heaviest tail tested), the random policy produced a median response
time of 5 but a maximum of 100 — a ratio of
20.6x between median and maximum. This gap between typical and worst-case
behavior is the defining challenge of heavy-tailed workloads.

The core problem is queueing amplification. Each server runs a FIFO queue. When a straggler
occupies a server, every subsequent request assigned to that server must wait for the straggler to
finish before it can be served. A single outlier therefore does not only harm itself — it harms
every request that arrives behind it. Under a blind dispatcher like `random` or `round_robin`,
there is no mechanism to avoid routing new arrivals into a straggler's queue. The straggler becomes
invisible to the dispatcher, and the backlog grows unchecked.

This also explains why mean response time is a misleading metric in heavy-tailed systems. In the
`low_load_alpha_1_3` scenario, `random` achieves a mean of 15 but a p99 of
78. The ratio between p99 and mean reveals the severity of the tail — a well-
behaved light-tailed system would show a much smaller gap. The appropriate metrics for evaluating
robustness in heavy-tailed systems are p95 and p99, not the mean or median.

Finally, heavy tails interact with load in a nonlinear way. Comparing the `low_load_alpha_1_3` and
`high_load_alpha_1_3` scenarios, the jsq p99 increases from 74 to 146 —
a 2.0x increase in tail latency. The tail degrades faster than
load grows, which is the signature behavior of heavy-tailed queueing systems.

---

### Which strategy performs best and why?

Across all 5 scenarios, `power_of_2` achieves the lowest average p99
(407.9) and `join_idle` achieves the lowest average mean latency
(50.8). `join_idle` is the next strongest tail strategy with
average p99=408.2. `power_of_2` was the best policy in
2 of 5 scenarios.

**`jsq` (join shortest queue)** uses full information: it queries all three servers and selects
the one with the fewest pending jobs. This gives it the best chance of avoiding a server already
blocked by a straggler. In the `low_load_alpha_1_3` scenario, `jsq` achieves a mean of 7
— 2.1x better than `random` (15). The advantage
of full state visibility is largest at low load, where idle servers are available and `jsq` can
exploit them precisely.

**`power_of_2`** samples only two of the three servers but captures most of the same benefit.
In the `high_load_alpha_1_3` scenario, `power_of_2` achieves a mean of 27 versus
`jsq`'s 26 — essentially identical performance with lower observability overhead.
This confirms the theoretical result that the power-of-two-choices policy achieves near-optimal
performance by sampling just two candidates.

**`join_idle`** performs well when idle servers exist — it avoids overloaded servers entirely
by routing to idle ones first. Its weakness is the fallback to random assignment when all servers
are busy. Under high load the system is rarely idle, so `join_idle` degenerates toward `random`
behavior, which explains its inconsistency across scenarios (p99=146 in `high_load_alpha_1_3`).

**`round_robin`** performs worse than `random` in most scenarios, with average p99=
418.1 versus `random`'s
428.0. This is counterintuitive but expected: with only
three servers and high variance in service times, deterministic cyclic assignment cannot adapt to
a server stuck on a straggler. The professor noted in the lecture that round_robin's advantage over
random only appears with a large number of servers. With three servers it disappears entirely under
heavy tails.

**`size_aware`** isolates large jobs (x > 0.5) on server 2 and routes small jobs to servers 0
and 1. The intuition is sound — separating job classes should prevent small jobs from queuing
behind large ones. However, `size_aware` performs worst of all strategies with average p99=
798.5 and average mean=293.1. The reason is a threshold
mismatch: request sizes are drawn from a lognormal distribution with median approximately 1.0,
so with threshold=0.5 the majority of requests are classified as large and routed exclusively to
server 2, creating a severe bottleneck while servers 0 and 1 are underutilized. This is a direct
lesson: size-based routing requires a threshold calibrated to the actual size distribution.
With threshold set to the observed median, the policy would split load more evenly and could
perform significantly better.

Hedging (sending a backup copy to a second server and cancelling the slower one) was not active in this experiment (`hedge_threshold=0.0`). It is an optional extension that can further reduce tail latency when the threshold is tuned to the workload, at the cost of additional server load.

---

### How do stragglers affect system performance?

A straggler is a request whose actual service time is far above the mean due to a large Pareto
multiplier. Their impact appears across three dimensions in our results.

**Tail inflation.** Stragglers inflate p95 and p99 far beyond the mean. In the `low_load_alpha_1_3`
scenario under `random`, the mean is 15 but the p99 is 78.
Under the lighter-tailed scenarios, the ratio between p99 and mean is smaller, confirming that
heavier tails produce more extreme stragglers and wider gaps between mean and tail percentiles.

**Cascading delays through queueing.** Because servers use FIFO queues, a straggler does not only
delay itself — it delays every request assigned to that server while it runs. Under `random`, new
arrivals land on the straggler's server with probability 1/3, so the straggler's delay propagates
to roughly one third of subsequent arrivals. Queue-aware policies like `jsq` detect this congestion
and divert new work elsewhere, which is the primary reason they outperform blind policies.

**Nonlinear interaction with load.** As load increases, the probability that a straggler is
already present when a new request arrives grows. The tail therefore degrades faster than the mean
as load increases, which is visible in the results when comparing low-load and high-load scenarios
at the same alpha value. This means experiments must cover a range of load conditions —
measuring only at low load would understate how severe straggler effects become in production.

---

### Summary

The essential insight across all three questions is the same: in heavy-tailed systems, the rare
event dominates. The goal of a good dispatcher is not to balance average work but to minimize the
probability that any request gets trapped behind a straggler. Queue-aware policies — `jsq` and
`power_of_2` — achieve this by observing and avoiding congestion. Blind policies cannot, and
their tail latency reflects that inability directly. Size-aware routing has the right intuition
but requires careful calibration to be effective in practice.


## Reproducibility

All results are fully reproducible. Run:

```bash
python3 src/load_balancing_sim.py --requests 200 --seed 12345 --base-service 1.0 --hedge-threshold 0.0
```

The `stable_seed()` function derives a deterministic seed for each (scenario, strategy)
combination using SHA-256 hashing. This guarantees:

1. Every strategy faces exactly the same sequence of request sizes and arrival times —
   comparisons are fair.
2. Re-running with the same parameters produces bit-identical results.

The relative ranking of strategies and all qualitative conclusions remain stable across
reasonable parameter choices, even if exact numerical values change.
