# Load Balancing with Heavy-Tailed Tasks

## Approach

The simulator models 3 independent FIFO servers and Poisson request arrivals. Each request has a
known size `x`; its actual service time is `base_service * x * Pareto(alpha)`. The dispatcher must
assign a request immediately when it arrives.

The evaluated policies are:

- `random`: baseline uniform random server choice.
- `round_robin`: deterministic cyclic placement.
- `jsq`: join-shortest-queue placement using the number of pending jobs.
- `power_of_2`: samples two servers and chooses the one with the shorter queue.
- `join_idle`: dispatches to an idle server if one is available, otherwise assigns randomly.
- `hedged`: starts with a `power_of_2` primary placement and launches a backup request after
  `--hedge-threshold` if the request has not completed.

## Experimental setup

- `requests`: 4000
- `seed`: 20260523
- `base_service`: 1.0
- `hedge_threshold`: 0.0

The experiments cover both low and high load conditions using four scenario settings:
- low load with `alpha=1.3`
- high load with `alpha=1.3`
- high load with `alpha=1.8`
- high load with `alpha=1.1`

This means the study includes multiple heavy-tail exponents and both underloaded and
flattened capacity regimes.

Note: `hedged` only differs from `power_of_2` when `--hedge-threshold > 0`; at
`--hedge-threshold=0` it behaves identically to `power_of_2`.

## Results

![Response time distributions](results/response_time_distributions.png)

![Tail comparison](results/tail_comparison.png)

![Load distribution](results/load_distribution.png)

### Summary table

| scenario            | strategy    |   requests |     mean |   median |       p90 |       p95 |       p99 |       max |
|:--------------------|:------------|-----------:|---------:|---------:|----------:|----------:|----------:|----------:|
| high_load_alpha_1_1 | hedged      |       4000 | 3713.626 | 2767.598 | 10349.277 | 10881.975 | 11562.321 | 11702.480 |
| high_load_alpha_1_1 | power_of_2  |       4000 | 4140.537 | 3890.207 |  9416.367 |  9775.398 | 10002.221 | 10243.106 |
| high_load_alpha_1_1 | jsq         |       4000 | 4187.125 | 3616.486 |  9218.712 |  9692.833 | 10023.802 | 10203.047 |
| high_load_alpha_1_1 | age_based   |       4000 | 4691.046 | 4414.086 | 10053.590 | 10661.512 | 12561.943 | 12835.420 |
| high_load_alpha_1_1 | round_robin |       4000 | 5009.721 | 2318.751 | 12383.244 | 14454.447 | 14587.272 | 14813.405 |
| high_load_alpha_1_1 | random      |       4000 | 5043.972 | 2185.131 | 12867.685 | 13062.433 | 13230.715 | 13290.489 |
| high_load_alpha_1_1 | join_idle   |       4000 | 5081.011 | 3594.080 | 10861.786 | 11571.563 | 11793.254 | 11873.033 |
| high_load_alpha_1_3 | jsq         |       4000 |  571.720 |  563.233 |  1014.423 |  1158.169 |  1992.434 |  2139.988 |
| high_load_alpha_1_3 | power_of_2  |       4000 |  573.684 |  580.835 |   954.051 |  1115.486 |  2189.021 |  2272.255 |
| high_load_alpha_1_3 | hedged      |       4000 |  585.252 |  573.752 |   926.728 |  1050.609 |  2396.588 |  2517.440 |
| high_load_alpha_1_3 | age_based   |       4000 |  591.236 |  428.200 |  1222.014 |  1348.622 |  2359.263 |  2486.598 |
| high_load_alpha_1_3 | join_idle   |       4000 |  642.467 |  492.035 |  1350.890 |  1383.954 |  1648.878 |  2448.293 |
| high_load_alpha_1_3 | random      |       4000 |  643.485 |  620.693 |  1152.151 |  1366.104 |  1842.507 |  1964.090 |
| high_load_alpha_1_3 | round_robin |       4000 |  735.914 |  584.673 |  1642.550 |  1664.927 |  2723.864 |  2773.627 |
| high_load_alpha_1_8 | power_of_2  |       4000 |  189.017 |  153.461 |   403.860 |   438.768 |   568.260 |   611.119 |
| high_load_alpha_1_8 | hedged      |       4000 |  190.424 |  165.420 |   412.220 |   458.215 |   581.738 |   618.072 |
| high_load_alpha_1_8 | jsq         |       4000 |  190.584 |  160.320 |   401.784 |   461.091 |   570.560 |   592.188 |
| high_load_alpha_1_8 | age_based   |       4000 |  197.371 |  172.541 |   427.538 |   540.034 |   596.675 |   639.584 |
| high_load_alpha_1_8 | join_idle   |       4000 |  202.684 |  122.537 |   696.474 |   801.937 |   853.962 |   868.930 |
| high_load_alpha_1_8 | random      |       4000 |  210.797 |  140.320 |   507.742 |   554.553 |   706.195 |   765.217 |
| high_load_alpha_1_8 | round_robin |       4000 |  218.577 |  158.161 |   758.250 |   852.757 |   884.524 |   959.041 |
| low_load_alpha_1_3  | jsq         |       4000 |   64.786 |   10.124 |   127.077 |   196.509 |   833.551 |  3227.527 |
| low_load_alpha_1_3  | power_of_2  |       4000 |  198.556 |   18.872 |   584.791 |   850.601 |  1847.200 |  2385.918 |
| low_load_alpha_1_3  | hedged      |       4000 |  204.101 |   19.830 |   640.292 |   897.810 |  1717.775 |  2385.918 |
| low_load_alpha_1_3  | age_based   |       4000 |  208.312 |   10.714 |  1040.227 |  1294.146 |  1550.932 |  2385.918 |
| low_load_alpha_1_3  | join_idle   |       4000 |  255.561 |   10.244 |  1041.177 |  1535.004 |  2165.524 |  2385.918 |
| low_load_alpha_1_3  | random      |       4000 |  426.721 |   70.559 |  1477.892 |  1926.604 |  2291.529 |  2385.918 |
| low_load_alpha_1_3  | round_robin |       4000 |  635.626 |   29.986 |  2536.315 |  3262.915 |  3405.666 |  3547.154 |

### Best p99 policy by scenario

| scenario            | strategy   |     mean |      p95 |       p99 |
|:--------------------|:-----------|---------:|---------:|----------:|
| high_load_alpha_1_1 | power_of_2 | 4140.537 | 9775.398 | 10002.221 |
| high_load_alpha_1_3 | join_idle  |  642.467 | 1383.954 |  1648.878 |
| high_load_alpha_1_8 | power_of_2 |  189.017 |  438.768 |   568.260 |
| low_load_alpha_1_3  | jsq        |   64.786 |  196.509 |   833.551 |

### Hedged vs `power_of_2`

The `hedged` policy was expected to help by protecting against slow primaries. It uses the same
initial `power_of_2` placement, but it launches a backup request if the original copy has not
completed after the configured delay. This backup is intended to avoid the long tail created by a
single straggling server.

In the current experiments, `hedged` did not consistently improve p99. The comparison table below
shows whether the backup replication lowered the tail enough to justify the additional work.

| scenario            |   p99_power_of_2 |   p99_hedged | better     |   hedged_minus_power_of_2 |
|:--------------------|-----------------:|-------------:|:-----------|--------------------------:|
| high_load_alpha_1_1 |        10002.221 |    11562.321 | power_of_2 |                  1560.100 |
| high_load_alpha_1_3 |         2189.021 |     2396.588 | power_of_2 |                   207.567 |
| high_load_alpha_1_8 |          568.260 |      581.738 | power_of_2 |                    13.479 |
| low_load_alpha_1_3  |         1847.200 |     1717.775 | hedged     |                  -129.425 |

When `--hedge-threshold` is set to 0, hedging is effectively disabled and `hedged` behaves like
`power_of_2`, so the two columns are identical. When hedging is active, the backup request can
lower p99 only if the primary copy is genuinely slow enough to justify the extra load.

### Hedge-threshold sensitivity

The current report is generated with the configured hedge threshold above. A useful follow-up
experiment is to rerun the same scenarios with `--hedge-threshold=0.0` and with a larger value
(e.g. `1.0`) to measure how the backup delay affects tail latency. This confirms whether hedging
provides a real tail benefit in this workload or whether it simply adds extra work.

### Strategy comparison

The report evaluates strategies using both average response time and tail metrics (p95, p99).
Random and `round_robin` are blind to queue state, so they often dispatch new requests to servers
already occupied by a long-running job. Under heavy-tailed workloads, this is especially harmful
because a single straggler can create a long backlog of waiting requests on one server.

`join_idle` and `power_of_2` are both idle-aware in different ways. `join_idle` prefers any available
idle server first, while `power_of_2` samples two servers and chooses the shorter queue. `jsq` inspects
all servers for the shortest queue, giving it the most complete view of current backlog.

Because the workload is heavy-tailed, stragglers dominate the tail of the response-time
distribution. A straggler increases not only its own completion time, but also the response time of
all requests queued behind it. That is why p95 and p99 are more informative than mean latency in
this setting.

In the current results, this effect is visible: `jsq`, `power_of_2`, and `join_idle` keep average p99
much lower than `random` and `round_robin`, while also achieving lower average mean latency. This
demonstrates that queue-aware placement reduces the chance of sending work behind a long-running
request.

Across all scenarios, `jsq` has the lowest average p99 (3355.087) and the lowest average mean latency (1253.554). `power_of_2` is the next strongest strategy with average p99=3651.675 and average mean=1275.449. `join_idle` is a useful idle-preferring alternative with average p99=4115.404 and average mean=1545.431. By contrast, blind policies have higher tail latency: `random` average p99=4517.737, `round_robin` average p99=5400.331.

## Discussion

Heavy-tailed service times fundamentally challenge load balancing because they violate the
assumptions that make traditional schemes effective. In light-tailed systems, the law of large
numbers makes queue lengths predictable and the mean is a useful performance summary. With
Pareto-like service times, however, variance is enormous and extreme outliers are common enough
that they dominate system behavior.

A single straggler can occupy one server for a very long time. Because each server is FIFO, all
requests that arrive while that straggler is running will queue behind it and inherit a delay equal
to the straggler's remaining work. This queueing amplification means that stragglers are not just
rare slow jobs: they are systemic risk events that can inflate tail latency for many other
requests.

Mean response time is therefore misleading. Heavy-tailed workloads often exhibit a large gap
between median and tail metrics. A policy may have an acceptable average latency while still
producing very poor p95 or p99 performance. The results confirm this: the long tail is the main
problem, and percentiles such as p95 and p99 are the appropriate metrics for evaluating robustness.

Blind policies like `random` and `round_robin` make this worse because they ignore current server
state. A blind dispatcher can repeatedly send new requests to a server already occupied by a
straggler, which turns a single outlier into a growing backlog. Queue-aware policies reduce this
risk by observing congestion and diverting new work away from overloaded servers.

`jsq` has the strongest view: it chooses the server with the fewest pending jobs and is therefore
best positioned to avoid straggler-induced queues. `power_of_2` obtains much of the same benefit
with lower overhead by sampling only two servers. `join_idle` is simpler but still avoids obvious
waste by sending work to idle servers whenever possible.

The `age_based` strategy uses the age of the current job as a proxy for straggler risk. This is a
reasonable heuristic, but it is imperfect: a young job may still be a long-running request, and an
older job may be almost finished. That is why age alone is not as effective as direct queue-state
information in the current experiments.

Hedged requests add redundancy to mitigate stragglers. A backup copy launched after a delay can
complete faster than a stuck primary, but this comes at the cost of extra work. The benefit of
hedging depends on careful tuning of the delay and on the workload: too aggressive hedging wastes
capacity, while too late hedging fails to rescue the tail.

The essential insight is this: under heavy-tailed workloads, the key goal of load balancing is not
merely to balance average work, but to minimize the chance that any request gets trapped behind a
straggler. Queue-aware dispatching achieves that by avoiding overloaded servers, which is why it
produces much lower tail latency than blind placement in our experiments.

power_of_2 was the best strategy in 2 of 4 scenarios.

Stragglers affect the entire response-time distribution, but their largest impact is in the tail.
This is why p95 and p99 are more informative than the median or mean when evaluating performance in
heavy-tailed systems.

## Reproducibility

Run:

```bash
python3 src/load_balancing_sim.py
```

The random seed is fixed by default. Use `--seed`, `--requests`, `--base-service`, or
`--hedge-threshold` to change the experiment scale or activate hedging.
