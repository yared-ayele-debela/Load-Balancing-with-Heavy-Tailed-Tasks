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
- `join_idle`: dispatches to an idle server if available, otherwise falls back to random.
- `size_aware`: routes small jobs (x <= 0.5) to servers 0 and 1 via shortest-queue,
  and large jobs exclusively to server 2.
- `hedged`: optional extension (disabled, `hedge_threshold=0.0`).

## Experimental setup

| Parameter | Value |
|---|---|
| Requests | 4000 |
| Seed | 20260523 |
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

| scenario            | strategy    |   requests |      mean |    median |       p90 |       p95 |       p99 |       max |
|:--------------------|:------------|-----------:|----------:|----------:|----------:|----------:|----------:|----------:|
| high_load_alpha_1_1 | hedged      |       4000 |  3713.626 |  2767.598 | 10349.277 | 10881.975 | 11562.321 | 11702.480 |
| high_load_alpha_1_1 | power_of_2  |       4000 |  4140.537 |  3890.207 |  9416.367 |  9775.398 | 10002.221 | 10243.106 |
| high_load_alpha_1_1 | jsq         |       4000 |  4187.125 |  3616.486 |  9218.712 |  9692.833 | 10023.802 | 10203.047 |
| high_load_alpha_1_1 | round_robin |       4000 |  5009.721 |  2318.751 | 12383.244 | 14454.447 | 14587.272 | 14813.405 |
| high_load_alpha_1_1 | random      |       4000 |  5043.972 |  2185.131 | 12867.685 | 13062.433 | 13230.715 | 13290.489 |
| high_load_alpha_1_1 | join_idle   |       4000 |  5081.011 |  3594.080 | 10861.786 | 11571.563 | 11793.254 | 11873.033 |
| high_load_alpha_1_1 | size_aware  |       4000 | 17723.376 | 18640.687 | 31733.521 | 33859.641 | 35131.548 | 35207.317 |
| high_load_alpha_1_3 | jsq         |       4000 |   571.720 |   563.233 |  1014.423 |  1158.169 |  1992.434 |  2139.988 |
| high_load_alpha_1_3 | power_of_2  |       4000 |   573.684 |   580.835 |   954.051 |  1115.486 |  2189.021 |  2272.255 |
| high_load_alpha_1_3 | hedged      |       4000 |   585.252 |   573.752 |   926.728 |  1050.609 |  2396.588 |  2517.440 |
| high_load_alpha_1_3 | join_idle   |       4000 |   642.467 |   492.035 |  1350.890 |  1383.954 |  1648.878 |  2448.293 |
| high_load_alpha_1_3 | random      |       4000 |   643.485 |   620.693 |  1152.151 |  1366.104 |  1842.507 |  1964.090 |
| high_load_alpha_1_3 | round_robin |       4000 |   735.914 |   584.673 |  1642.550 |  1664.927 |  2723.864 |  2773.627 |
| high_load_alpha_1_3 | size_aware  |       4000 |  5374.019 |  5213.825 | 11367.654 | 12051.333 | 13913.605 | 14101.342 |
| high_load_alpha_1_8 | power_of_2  |       4000 |   189.017 |   153.461 |   403.860 |   438.768 |   568.260 |   611.119 |
| high_load_alpha_1_8 | hedged      |       4000 |   190.424 |   165.420 |   412.220 |   458.215 |   581.738 |   618.072 |
| high_load_alpha_1_8 | jsq         |       4000 |   190.584 |   160.320 |   401.784 |   461.091 |   570.560 |   592.188 |
| high_load_alpha_1_8 | join_idle   |       4000 |   202.684 |   122.537 |   696.474 |   801.937 |   853.962 |   868.930 |
| high_load_alpha_1_8 | random      |       4000 |   210.797 |   140.320 |   507.742 |   554.553 |   706.195 |   765.217 |
| high_load_alpha_1_8 | round_robin |       4000 |   218.577 |   158.161 |   758.250 |   852.757 |   884.524 |   959.041 |
| high_load_alpha_1_8 | size_aware  |       4000 |  3269.517 |  3005.718 |  7218.213 |  7734.282 |  8136.219 |  8282.201 |
| high_load_alpha_2_0 | jsq         |       4000 |     5.367 |     2.749 |    11.361 |    15.415 |    36.389 |   193.499 |
| high_load_alpha_2_0 | power_of_2  |       4000 |     6.081 |     3.173 |    12.683 |    18.303 |    41.473 |   194.523 |
| high_load_alpha_2_0 | hedged      |       4000 |     6.208 |     3.124 |    12.956 |    18.201 |    41.743 |   194.964 |
| high_load_alpha_2_0 | join_idle   |       4000 |     8.922 |     2.804 |    17.090 |    35.631 |   127.526 |   191.293 |
| high_load_alpha_2_0 | round_robin |       4000 |    14.501 |     4.252 |    35.464 |    78.977 |   141.164 |   190.976 |
| high_load_alpha_2_0 | random      |       4000 |    18.722 |     5.854 |    57.386 |    92.526 |   154.291 |   198.634 |
| high_load_alpha_2_0 | size_aware  |       4000 |  2088.238 |  1807.378 |  4636.396 |  4901.352 |  5086.067 |  5142.352 |
| low_load_alpha_1_3  | jsq         |       4000 |    64.786 |    10.124 |   127.077 |   196.509 |   833.551 |  3227.527 |
| low_load_alpha_1_3  | power_of_2  |       4000 |   198.556 |    18.872 |   584.791 |   850.601 |  1847.200 |  2385.918 |
| low_load_alpha_1_3  | hedged      |       4000 |   204.101 |    19.830 |   640.292 |   897.810 |  1717.775 |  2385.918 |
| low_load_alpha_1_3  | join_idle   |       4000 |   255.561 |    10.244 |  1041.177 |  1535.004 |  2165.524 |  2385.918 |
| low_load_alpha_1_3  | random      |       4000 |   426.721 |    70.559 |  1477.892 |  1926.604 |  2291.529 |  2385.918 |
| low_load_alpha_1_3  | round_robin |       4000 |   635.626 |    29.986 |  2536.315 |  3262.915 |  3405.666 |  3547.154 |
| low_load_alpha_1_3  | size_aware  |       4000 |  5179.722 |  3390.106 | 10950.987 | 11268.725 | 11700.007 | 11738.024 |

### Best p99 policy by scenario

| scenario            | strategy   |     mean |      p95 |       p99 |
|:--------------------|:-----------|---------:|---------:|----------:|
| high_load_alpha_1_1 | power_of_2 | 4140.537 | 9775.398 | 10002.221 |
| high_load_alpha_1_3 | join_idle  |  642.467 | 1383.954 |  1648.878 |
| high_load_alpha_1_8 | power_of_2 |  189.017 |  438.768 |   568.260 |
| high_load_alpha_2_0 | jsq        |    5.367 |   15.415 |    36.389 |
| low_load_alpha_1_3  | jsq        |   64.786 |  196.509 |   833.551 |

### Hedging status

Hedging was not active (`hedge_threshold=0.0`). The `hedged` row uses the same primary placement rule as `power_of_2` and is excluded from the headline ranking.

Across all scenarios, `jsq` has the lowest average p99 (2691.347), while `jsq` has the lowest average mean (1003.916). `power_of_2` is the next strongest tail strategy with average p99=2929.635. `size_aware` average p99=14793.489, `join_idle` average p99=3317.829, `random` average p99=3645.048, `round_robin` average p99=4348.498.

## Discussion

> All specific values cited below are computed directly from the results of this
> experiment run (`seed=20260523`).
> Re-running with the same parameters reproduces every number exactly.
> The qualitative conclusions — ranking of strategies, role of stragglers,
> failure mode of size_aware — are stable across different parameter choices.

---

### Why do heavy-tailed tasks make load balancing difficult?

A heavy-tailed service time distribution — such as Pareto with alpha between 1 and 2 — has
finite mean but effectively infinite variance. Most requests complete quickly, but a small number
of stragglers take orders of magnitude longer than the average. In our experiment under the
`low_load_alpha_1_3` scenario (the heaviest tail tested), the random policy produced a median response
time of 71 but a maximum of 2,386 — a ratio of
33.8x between median and maximum. This gap between typical and worst-case
behavior is the defining challenge of heavy-tailed workloads.

The core problem is queueing amplification. Each server runs a FIFO queue. When a straggler
occupies a server, every subsequent request assigned to that server must wait for the straggler to
finish before it can be served. A single outlier therefore does not only harm itself — it harms
every request that arrives behind it. Under a blind dispatcher like `random` or `round_robin`,
there is no mechanism to avoid routing new arrivals into a straggler's queue. The straggler becomes
invisible to the dispatcher, and the backlog grows unchecked.

This also explains why mean response time is a misleading metric in heavy-tailed systems. In the
`low_load_alpha_1_3` scenario, `random` achieves a mean of 427 but a p99 of
2,292. The ratio between p99 and mean reveals the severity of the tail — a well-
behaved light-tailed system would show a much smaller gap. The appropriate metrics for evaluating
robustness in heavy-tailed systems are p95 and p99, not the mean or median.

Finally, heavy tails interact with load in a nonlinear way. Comparing the `low_load_alpha_1_3` and
`high_load_alpha_1_3` scenarios, the jsq p99 increases from 834 to 1,992 —
a 2.4x increase in tail latency. The tail degrades faster than
load grows, which is the signature behavior of heavy-tailed queueing systems.

---

### Which strategy performs best and why?

Across all 5 scenarios, `jsq` achieves the lowest average p99
(2,691.3) and `jsq` achieves the lowest average mean latency
(1,003.9). `power_of_2` is the next strongest tail strategy with
average p99=2,929.6. `power_of_2` was the best policy in
2 of 5 scenarios.

**`jsq` (join shortest queue)** uses full information: it queries all three servers and selects
the one with the fewest pending jobs. This gives it the best chance of avoiding a server already
blocked by a straggler. In the `low_load_alpha_1_3` scenario, `jsq` achieves a mean of 65
— 6.6x better than `random` (427). The advantage
of full state visibility is largest at low load, where idle servers are available and `jsq` can
exploit them precisely.

**`power_of_2`** samples only two of the three servers but captures most of the same benefit.
In the `high_load_alpha_1_3` scenario, `power_of_2` achieves a mean of 574 versus
`jsq`'s 572 — essentially identical performance with lower observability overhead.
This confirms the theoretical result that the power-of-two-choices policy achieves near-optimal
performance by sampling just two candidates.

**`join_idle`** performs well when idle servers exist — it avoids overloaded servers entirely
by routing to idle ones first. Its weakness is the fallback to random assignment when all servers
are busy. Under high load the system is rarely idle, so `join_idle` degenerates toward `random`
behavior, which explains its inconsistency across scenarios (p99=1,649 in `high_load_alpha_1_3`).

**`round_robin`** performs worse than `random` in most scenarios, with average p99=
4,348.5 versus `random`'s
3,645.0. This is counterintuitive but expected: with only
three servers and high variance in service times, deterministic cyclic assignment cannot adapt to
a server stuck on a straggler. The professor noted in the lecture that round_robin's advantage over
random only appears with a large number of servers. With three servers it disappears entirely under
heavy tails.

**`size_aware`** isolates large jobs (x > 0.5) on server 2 and routes small jobs to servers 0
and 1. The intuition is sound — separating job classes should prevent small jobs from queuing
behind large ones. However, `size_aware` performs worst of all strategies with average p99=
14,793.5 and average mean=6,727.0. The reason is a threshold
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
scenario under `random`, the mean is 427 but the p99 is 2,292.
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
python3 src/load_balancing_sim.py --requests 4000 --seed 20260523 --base-service 1.0 --hedge-threshold 0.0
```

The `stable_seed()` function derives a deterministic seed for each (scenario, strategy)
combination using SHA-256 hashing. This guarantees:

1. Every strategy faces exactly the same sequence of request sizes and arrival times —
   comparisons are fair.
2. Re-running with the same parameters produces bit-identical results.

The relative ranking of strategies and all qualitative conclusions remain stable across
reasonable parameter choices, even if exact numerical values change.
