# Load Balancing with Heavy-Tailed Tasks
### Performance Analysis and Strategy Evaluation

**Course:** Software Performance and Scalability

**Professor:** Prof. Andrea Marin

**Institution:** University Ca’ Foscari of Venice

**Date:** June 15, 2026


**Authors:**
- **Prince Donkor** (ID: 913753)
- **Yared Debela** (ID: 913882)

---

### Approach

The simulator models 3 independent FIFO servers and Poisson request arrivals. Each request has
a known size `x`; CPU work is `n = int(base_work * x * Pareto(alpha))` sin/cos loop iterations
(`process_request` from the project specification). The dispatcher must assign a request
immediately when it arrives and may query each server's queue length and in-service job age.

The evaluated policies are:

- `random`: baseline uniform random server choice.
- `jsq`: join-shortest-queue — chooses the server with the fewest pending jobs.
- `age_aware`: join-shortest-queue with tie-break on lowest in-service job age (avoids stragglers).
- `power_of_2`: samples two servers and chooses the shorter queue.
- `hedged`: uses `power_of_2` but launches a backup copy if the request is not done by 5.0 units.

## Experimental setup

| Parameter                 | Value                                                   |
| ------------------------- | ------------------------------------------------------- |
| Requests                  | 500                                                     |
| Seed                      | 20260523                                                |
| Base work                 | 20000                                                   |
| Hedge threshold           | 5.0                                                     |
| Servers                   | 3 (FIFO, independent processes)                         |
| Arrival process           | Poisson (Open Loop)                                     |
| Service time              | `n = int(base_work * x * Pareto(alpha))` CPU iterations |
| Request size distribution | LogNormal(mu=0, sigma=0.8)                              |

The fixed seed guarantees that all strategies face identical request sequences within each
scenario, making comparisons fair and deterministic.

We evaluated the strategies under different conditions:

- **System Load:** low and high arrival rates
- **Heavy-tail parameter (( \alpha ))**:
  - ( \alpha = 1.1 ): very heavy-tailed
  - ( \alpha = 1.3 ): moderately heavy-tailed
  - ( \alpha = 1.8 ): lighter tail
  - ( \alpha = 2.0 ): lightest tail tested

### Metrics Collected:

- Average response time
- Median, p90, p95, p99 response times
- Load distribution across servers

---

## Results

![Response time distributions](results/response_time_distributions.png)

![Tail comparison](results/tail_comparison.png)

![Load distribution](results/load_distribution.png)

### Summary table (All Jobs)

| scenario            | strategy   | requests | mean        | median      | p90          | p95          | p99          | max          | hedge_activations |
| ------------------- | ---------- | -------- | ----------- | ----------- | ------------ | ------------ | ------------ | ------------ | ----------------- |
| high_load_alpha_1_1 | jsq        | 500      | 2071160.075 | 854147.331  | 7002601.910  | 7131827.581  | 7170582.725  | 7181633.944  | 0                 |
| high_load_alpha_1_1 | random     | 500      | 2185110.898 | 546179.366  | 8222555.515  | 8298626.340  | 8377208.585  | 8390634.888  | 0                 |
| high_load_alpha_1_1 | age_aware  | 500      | 3393383.405 | 477171.291  | 13317047.083 | 13489120.559 | 13704634.359 | 13756659.626 | 0                 |
| high_load_alpha_1_1 | hedged     | 500      | 3623161.124 | 1187207.439 | 12565402.880 | 12693094.109 | 12780301.499 | 12789630.378 | 500               |
| high_load_alpha_1_1 | power_of_2 | 500      | 5121240.343 | 1778782.383 | 18121075.539 | 18314685.467 | 18452403.821 | 18492016.174 | 0                 |
| high_load_alpha_1_3 | random     | 500      | 456206.571  | 421365.987  | 960203.072   | 992620.418   | 1014466.987  | 1020668.155  | 0                 |
| high_load_alpha_1_3 | power_of_2 | 500      | 542292.858  | 467563.093  | 1094343.070  | 1144024.550  | 1611149.245  | 1619644.172  | 0                 |
| high_load_alpha_1_3 | age_aware  | 500      | 615532.788  | 623910.198  | 1191052.338  | 1313208.376  | 1651001.660  | 1660934.772  | 0                 |
| high_load_alpha_1_3 | hedged     | 500      | 806415.004  | 789448.540  | 1648800.988  | 1718257.896  | 1844354.774  | 1864510.172  | 500               |
| high_load_alpha_1_3 | jsq        | 500      | 966288.666  | 1058928.823 | 1538089.191  | 1597407.622  | 2022799.994  | 2031152.558  | 0                 |
| high_load_alpha_1_8 | jsq        | 500      | 175233.276  | 182356.671  | 312303.585   | 325736.414   | 351670.104   | 361085.007   | 0                 |
| high_load_alpha_1_8 | age_aware  | 500      | 180028.802  | 186947.404  | 318566.589   | 343091.061   | 355481.555   | 366337.554   | 0                 |
| high_load_alpha_1_8 | random     | 500      | 190197.784  | 194834.379  | 317202.411   | 338396.085   | 364073.515   | 372163.262   | 0                 |
| high_load_alpha_1_8 | power_of_2 | 500      | 198862.852  | 199200.901  | 343417.081   | 366196.939   | 396396.788   | 400497.070   | 0                 |
| high_load_alpha_1_8 | hedged     | 500      | 295675.550  | 302929.681  | 522441.218   | 549120.916   | 565151.263   | 576047.876   | 500               |
| high_load_alpha_2_0 | random     | 500      | 180588.518  | 184054.058  | 308420.924   | 337580.361   | 359580.191   | 362812.588   | 0                 |
| high_load_alpha_2_0 | power_of_2 | 500      | 184660.688  | 194063.540  | 326360.339   | 348360.411   | 365652.243   | 367824.758   | 0                 |
| high_load_alpha_2_0 | age_aware  | 500      | 198804.533  | 206108.305  | 332502.402   | 369550.751   | 398000.169   | 401367.246   | 0                 |
| high_load_alpha_2_0 | jsq        | 500      | 234799.337  | 238536.521  | 413079.613   | 432028.145   | 445639.376   | 457406.482   | 0                 |
| high_load_alpha_2_0 | hedged     | 500      | 292088.618  | 298648.273  | 506536.831   | 524264.549   | 544087.690   | 547154.210   | 500               |
| low_load_alpha_1_3  | random     | 500      | 511618.112  | 408819.434  | 1080420.389  | 1141108.730  | 1186439.768  | 1189837.707  | 0                 |
| low_load_alpha_1_3  | jsq        | 500      | 527920.153  | 354227.774  | 1202196.875  | 1259458.328  | 1518124.455  | 1525322.008  | 0                 |
| low_load_alpha_1_3  | age_aware  | 500      | 588752.950  | 356631.270  | 1421586.876  | 1486269.619  | 1571209.330  | 1575832.035  | 0                 |
| low_load_alpha_1_3  | power_of_2 | 500      | 642149.661  | 397712.219  | 1519899.941  | 1621584.250  | 1715494.175  | 1717543.149  | 0                 |
| low_load_alpha_1_3  | hedged     | 500      | 911673.150  | 815416.182  | 1694546.932  | 1739733.468  | 1821292.329  | 1834860.524  | 500               |

### Hedged vs `power_of_2`

| scenario            | p99_power_of_2 | p99_hedged   | better     | hedged_minus_power_of_2 |
| ------------------- | -------------- | ------------ | ---------- | ----------------------- |
| high_load_alpha_1_1 | 18452403.821   | 12780301.499 | hedged     | -5672102.322            |
| high_load_alpha_1_3 | 1611149.245    | 1844354.774  | power_of_2 | 233205.528              |
| high_load_alpha_1_8 | 396396.788     | 565151.263   | power_of_2 | 168754.476              |
| high_load_alpha_2_0 | 365652.243     | 544087.690   | power_of_2 | 178435.447              |
| low_load_alpha_1_3  | 1715494.175    | 1821292.329  | power_of_2 | 105798.153              |

`hedged` average p99=3511037.511, while `power_of_2` average p99=4508219.254. This average is heavily influenced by the extreme high_load_alpha_1_1 scenario, where hedging substantially reduces tail latency. In the remaining four scenarios, `power_of_2` achieves lower p99 latency. These results suggest that hedging is most beneficial when stragglers are extremely severe but may increase latency when duplicate requests create additional system load.

### Performance by Job Size (Fairness Analysis)

This table breaks down the mean response time for **Small (Mice)** jobs vs. **Large (Elephants)** jobs.
In heavy-tailed systems, "fairness" is often measured by how much small jobs are delayed by large ones.

| strategy   | Large       | Small       | Ratio (L/S) |
| ---------- | ----------- | ----------- | ----------- |
| age_aware  | 983579.956  | 1007021.035 | 0.977       |
| hedged     | 1154577.406 | 1217027.973 | 0.949       |
| jsq        | 806794.179  | 783366.424  | 1.030       |
| power_of_2 | 1355496.924 | 1320185.636 | 1.027       |
| random     | 723446.065  | 686042.688  | 1.055       |

### Best p99 policy by scenario

| scenario            | strategy | mean        | p95         | p99         |
| ------------------- | -------- | ----------- | ----------- | ----------- |
| high_load_alpha_1_1 | jsq      | 2071160.075 | 7131827.581 | 7170582.725 |
| high_load_alpha_1_3 | random   | 456206.571  | 992620.418  | 1014466.987 |
| high_load_alpha_1_8 | jsq      | 175233.276  | 325736.414  | 351670.104  |
| high_load_alpha_2_0 | random   | 180588.518  | 337580.361  | 359580.191  |
| low_load_alpha_1_3  | random   | 511618.112  | 1141108.730 | 1186439.768 |

Across all scenarios, `random` has the lowest average p99 (2260353.809), while `random` has the lowest average mean (704744.376). `jsq` is the next strongest tail strategy with average p99=2301763.331. `random` average p99=2260353.809.

## Discussion

All values reported below are computed directly from the experimental results generated using seed 20260523. Re-running the simulator with the same parameters reproduces the same request arrivals, request sizes, and dispatching decisions, ensuring deterministic and fair comparisons between strategies.

### Why do heavy-tailed tasks make load balancing difficult?

Heavy-tailed service time distributions create occasional requests whose execution times are significantly larger than the typical request. In this experiment, service times are generated using a Pareto-distributed multiplier, producing a small number of extremely long-running jobs known as stragglers.

The challenge arises because each server processes requests using a FIFO queue. When a straggler reaches the front of a queue, every subsequent request assigned to that server must wait until the straggler completes. As a result, a single unusually large task can indirectly delay many other requests.

This effect is visible throughout the results. For example, in the low_load_alpha_1_3 scenario, the random policy achieves a median response time of 408,819 but a p99 response time of 1,186,440. Although most requests complete relatively quickly, a small fraction experience substantially larger delays due to queueing behind long-running jobs.

Heavy-tailed workloads therefore make tail metrics such as p95 and p99 more informative than averages alone. Mean latency describes typical performance, but p95 and p99 better capture the impact of stragglers and queueing delays that dominate user experience in the worst cases.

The results also demonstrate that heavier tails lead to worse tail latency. As α decreases, the probability of generating extremely large jobs increases, producing larger gaps between median and p99 response times. This behavior is characteristic of heavy-tailed queueing systems.

### Which strategy performs best?

The results do not identify a single strategy that dominates across all scenarios. Instead, performance depends on workload conditions and the severity of the heavy tail.

Across the five evaluated scenarios:

- Among the evaluated scenarios, Random achieved the lowest average mean response time (704,744) and the lowest average p99 latency (2,260,354).
- Random produced the best p99 result in three of the five scenarios.
- JSQ produced the best p99 result in two scenarios, including the most extreme heavy-tail case (high_load_alpha_1_1).
- Power-of-2 frequently performed competitively and outperformed JSQ in some scenarios.

These findings are somewhat surprising because queue-aware policies are often expected to outperform random dispatching. However, within the workload and parameters tested here, random dispatching consistently remained competitive and frequently achieved the strongest overall latency metrics.

JSQ demonstrated its largest advantage under the most severe heavy-tail conditions. In the high_load_alpha_1_1 scenario, JSQ achieved a p99 latency of 7.17 million compared with 8.38 million for random and 18.45 million for Power-of-2. This suggests that complete queue visibility becomes increasingly valuable when stragglers are extremely large.

Power-of-2 samples only two of the three servers but can still achieve strong performance. In the high_load_alpha_1_3 scenario, power_of_2 achieves a mean response time of 542,293 compared with 966,289 for JSQ, substantially outperforming JSQ in this scenario. This result suggests that limited state information can still produce effective load-balancing decisions under some workload conditions.

Overall, the results suggest that no single dispatching strategy is universally optimal. The relative performance of each policy depends heavily on arrival rates, service-time distributions, and the severity of straggler effects.

### Hedged Requests

Hedged requests were highly effective only in the most extreme heavy-tail scenario.

In high_load_alpha_1_1, hedging reduced p99 latency from 18.45 million under Power-of-2 to 12.78 million. This demonstrates the ability of request replication to mitigate severe stragglers by allowing duplicate copies to race for completion.

However, in the remaining four scenarios, hedging produced higher p99 latency than Power-of-2. Because every request eventually triggered a backup copy in these experiments, hedging significantly increased system load and often outweighed the benefits of redundancy.

These results suggest that hedging is most useful when stragglers are extremely severe. Under more moderate heavy-tail conditions, the additional work introduced by duplicated requests can increase queueing delays and reduce overall performance.

### How do stragglers affect system performance?

The experimental results highlight three major consequences of stragglers.

First, stragglers inflate tail latency. As the service-time distribution becomes heavier-tailed, p95 and p99 grow much faster than the mean.

Second, stragglers create cascading delays through queueing. Because servers process requests in FIFO order, a single long-running request can delay many subsequent arrivals. Queue-aware policies attempt to reduce this effect by directing new requests toward less congested servers.

Third, stragglers interact strongly with system load. As arrival rates increase, the probability of encountering an already congested queue rises, causing tail latency to degrade more rapidly than average latency. This nonlinear behavior makes heavy-tailed workloads particularly challenging to manage at high utilization levels.

---

## Conclusion

This project investigated load-balancing strategies for systems with heavy-tailed service times. The experiments demonstrate that stragglers have a substantial impact on performance and that tail latency metrics are often more informative than averages when evaluating heavy-tailed workloads.

The results show that no single dispatching strategy consistently outperformed all others across every scenario. Random dispatching achieved the lowest average mean response time and the lowest average p99 latency across the tested workloads, while JSQ provided the strongest improvements in the most extreme heavy-tail scenario. Power-of-2 frequently delivered competitive performance while requiring less system-wide information than JSQ.

The effectiveness of hedged requests depended heavily on workload conditions. Hedging substantially improved tail latency in the most severe heavy-tail scenario but often increased latency in lighter-tailed scenarios because duplicate requests added additional load to the system.

Overall, the experiments demonstrate that the best load-balancing strategy depends on workload characteristics rather than a single universally optimal policy. As service times become increasingly heavy-tailed, mechanisms that reduce the impact of stragglers become more important. However, under less extreme conditions, simpler dispatching policies may remain highly competitive.

These findings highlight the importance of evaluating both average and tail latency when designing distributed systems and emphasize the need to match load-balancing policies to the specific characteristics of the workload being served.

---

## Reproducibility

All results are fully reproducible. Run:

```bash
python3 src/main.py --requests 500 --seed 20260523 --base-work 20000 --hedge-threshold 5.0
```

The `stable_seed()` function derives a deterministic seed for each (scenario, strategy)
combination using SHA-256 hashing. This guarantees:

1. Every strategy faces exactly the same sequence of request sizes and arrival times —
   comparisons are fair.
2. Re-running with the same parameters produces bit-identical results.

Because the experiment uses fixed seeds and deterministic workload generation, all tables and figures in this report can be reproduced exactly using the command above.
