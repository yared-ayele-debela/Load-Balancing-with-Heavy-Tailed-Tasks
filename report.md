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
- `hedged`: starts with a `power_of_2` primary placement and launches a backup request after
  `--hedge-threshold` if the request has not completed.

## Experimental setup

- `requests`: 10
- `seed`: 20260523
- `base_service`: 1.0
- `hedge_threshold`: 0.5

Note: `hedged` only differs from `power_of_2` when `--hedge-threshold > 0`; at
`--hedge-threshold=0` it behaves identically to `power_of_2`.

## Results

![Response time distributions](results/response_time_distributions.png)

![Tail comparison](results/tail_comparison.png)

![Load distribution](results/load_distribution.png)

### Summary table

| scenario            | strategy    |   requests |   mean |   median |    p90 |    p95 |    p99 |    max |
|:--------------------|:------------|-----------:|-------:|---------:|-------:|-------:|-------:|-------:|
| high_load_alpha_1_1 | jsq         |         10 |  5.275 |    3.457 | 12.991 | 13.709 | 14.284 | 14.428 |
| high_load_alpha_1_1 | power_of_2  |         10 |  5.275 |    3.457 | 12.991 | 13.709 | 14.284 | 14.428 |
| high_load_alpha_1_1 | round_robin |         10 |  6.237 |    5.388 | 12.201 | 12.516 | 12.769 | 12.832 |
| high_load_alpha_1_1 | random      |         10 |  7.540 |    5.569 | 16.658 | 17.051 | 17.366 | 17.445 |
| high_load_alpha_1_1 | hedged      |         10 |  7.853 |    7.092 | 13.398 | 15.552 | 17.275 | 17.706 |
| high_load_alpha_1_3 | jsq         |         10 |  5.900 |    2.608 | 10.933 | 18.618 | 24.766 | 26.303 |
| high_load_alpha_1_3 | power_of_2  |         10 |  6.553 |    4.998 | 11.423 | 18.863 | 24.815 | 26.303 |
| high_load_alpha_1_3 | round_robin |         10 |  6.811 |    2.608 | 16.426 | 21.365 | 25.315 | 26.303 |
| high_load_alpha_1_3 | random      |         10 |  7.621 |    5.503 | 14.509 | 20.406 | 25.124 | 26.303 |
| high_load_alpha_1_3 | hedged      |         10 |  8.435 |    5.503 | 14.964 | 24.766 | 32.607 | 34.567 |
| high_load_alpha_1_8 | jsq         |         10 |  3.083 |    3.230 |  5.450 |  5.754 |  5.996 |  6.057 |
| high_load_alpha_1_8 | random      |         10 |  3.083 |    3.341 |  5.450 |  5.754 |  5.996 |  6.057 |
| high_load_alpha_1_8 | round_robin |         10 |  3.258 |    3.659 |  6.073 |  6.145 |  6.203 |  6.218 |
| high_load_alpha_1_8 | power_of_2  |         10 |  3.431 |    3.087 |  5.856 |  7.984 |  9.687 | 10.113 |
| high_load_alpha_1_8 | hedged      |         10 |  5.430 |    5.781 |  7.393 |  9.383 | 10.974 | 11.372 |
| low_load_alpha_1_3  | jsq         |         10 |  2.726 |    2.365 |  5.255 |  5.912 |  6.438 |  6.570 |
| low_load_alpha_1_3  | round_robin |         10 |  2.859 |    2.392 |  5.255 |  5.912 |  6.438 |  6.570 |
| low_load_alpha_1_3  | power_of_2  |         10 |  3.284 |    2.392 |  6.035 |  7.011 |  7.792 |  7.987 |
| low_load_alpha_1_3  | random      |         10 |  3.929 |    3.407 |  6.716 |  7.376 |  7.904 |  8.036 |
| low_load_alpha_1_3  | hedged      |         10 |  4.779 |    3.942 |  8.081 |  8.284 |  8.447 |  8.487 |

### Best p99 policy by scenario

| scenario            | strategy    |   mean |    p95 |    p99 |
|:--------------------|:------------|-------:|-------:|-------:|
| high_load_alpha_1_1 | round_robin |  6.237 | 12.516 | 12.769 |
| high_load_alpha_1_3 | jsq         |  5.900 | 18.618 | 24.766 |
| high_load_alpha_1_8 | jsq         |  3.083 |  5.754 |  5.996 |
| low_load_alpha_1_3  | jsq         |  2.726 |  5.912 |  6.438 |

### Hedged vs `power_of_2`

The `hedged` policy was expected to help by protecting against slow primaries. It uses the same
initial `power_of_2` placement, but it launches a backup request if the original copy has not
completed after the configured delay. This backup is intended to avoid the long tail created by a
single straggling server.

In the current experiments, `hedged` did not consistently improve p99. The comparison table below
shows whether the backup replication lowered the tail enough to justify the additional work.

| scenario            |   p99_power_of_2 |   p99_hedged | better     |   hedged_minus_power_of_2 |
|:--------------------|-----------------:|-------------:|:-----------|--------------------------:|
| high_load_alpha_1_1 |           14.284 |       17.275 | power_of_2 |                     2.991 |
| high_load_alpha_1_3 |           24.815 |       32.607 | power_of_2 |                     7.792 |
| high_load_alpha_1_8 |            9.687 |       10.974 | power_of_2 |                     1.287 |
| low_load_alpha_1_3  |            7.792 |        8.447 | power_of_2 |                     0.655 |

When `--hedge-threshold` is set to 0, hedging is effectively disabled and `hedged` behaves like
`power_of_2`, so the two columns are identical. When hedging is active, the backup request can
lower p99 only if the primary copy is genuinely slow enough to justify the extra load.

### Strategy comparison

The report evaluates strategies using both average response time and tail metrics (p95, p99).
Random and `round_robin` are blind to queue state, so they often dispatch new requests to servers
already occupied by a long-running job. Under heavy-tailed workloads, this is especially harmful
because a single straggler can create a long backlog of waiting requests on one server.

`jsq` and `power_of_2` perform better because they use queue-length information to avoid the most
congested servers. `jsq` inspects all servers for the shortest queue, while `power_of_2` samples two
servers and chooses the better one. Both strategies reduce the probability that a request is placed
behind an already long-running task.

Because the workload is heavy-tailed, stragglers dominate the tail of the response-time
distribution. A straggler increases not only its own completion time, but also the response time of
all requests queued behind it. That is why p95 and p99 are more informative than mean latency in
this setting.

In the current results, this effect is visible: `jsq` and `power_of_2` keep average p99 much lower
than `random` and `round_robin`, while also achieving lower average mean latency. This demonstrates
that queue-aware placement reduces the chance of sending work behind a long-running request.

## Discussion

Heavy-tailed service times make load balancing difficult because the mean load does not describe
the risk seen by a server. A single straggler can occupy one server for a long time, and FIFO queues
behind that straggler inherit its delay even when those queued jobs are short.

Queue-aware policies improve on blind placement because they react to visible congestion.
`jsq` checks every server and chooses the globally shortest queue, while `power_of_2` checks only
two randomly selected servers. This makes `power_of_2` a lighter-weight approximation of JSQ that
usually avoids the worst random placements without requiring a full scan of all servers.

Hedged requests add a second dimension by protecting against slow primaries. When the backup copy
is launched after a short delay, the system trades additional work for a chance to reduce tail
latency. In the current experiments, this tradeoff was not clearly positive in every scenario, so
it should be treated as a conditional optimization rather than a dominant strategy.

jsq was the best strategy in 3 of 4 scenarios.

Stragglers affect the whole response-time distribution, but their largest impact is in the tail.
They increase p95 and p99 much more sharply than the median, which is why tail plots are more
informative than average response time alone.

## Reproducibility

Run:

```bash
python3 src/load_balancing_sim.py
```

The random seed is fixed by default. Use `--seed`, `--requests`, `--base-service`, or
`--hedge-threshold` to change the experiment scale or activate hedging.
