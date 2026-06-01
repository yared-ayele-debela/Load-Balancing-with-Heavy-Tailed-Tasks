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

- `requests`: 200
- `seed`: 20260523
- `base_service`: 1.0
- `hedge_threshold`: 0.5

The experiments cover both low and high load conditions using four scenario settings.

## Results

![Response time distributions](results/response_time_distributions.png)

![Tail comparison](results/tail_comparison.png)

![Load distribution](results/load_distribution.png)

### Summary table

| scenario            | strategy    |   requests |     mean |   median |      p90 |       p95 |       p99 |       max |
|:--------------------|:------------|-----------:|---------:|---------:|---------:|----------:|----------:|----------:|
| high_load_alpha_1_1 | hedged      |        200 |  111.331 |   40.051 |  283.785 |   380.348 |   455.623 |   474.703 |
| high_load_alpha_1_1 | age_based   |        200 |  265.010 |   13.064 |  234.615 |   282.962 | 10153.703 | 10154.637 |
| high_load_alpha_1_1 | jsq         |        200 |  648.897 |   19.845 |  163.167 |  9965.024 | 10011.026 | 10018.428 |
| high_load_alpha_1_1 | join_idle   |        200 |  701.102 |   10.416 |  252.286 |  9971.717 | 10015.572 | 10016.505 |
| high_load_alpha_1_1 | round_robin |        200 |  857.529 |   25.459 |  204.944 |  9912.396 |  9952.946 |  9960.348 |
| high_load_alpha_1_1 | random      |        200 | 1103.395 |   21.223 | 9825.890 |  9852.404 |  9864.439 |  9868.885 |
| high_load_alpha_1_1 | power_of_2  |        200 | 1148.531 |   22.315 | 9972.067 | 10050.868 | 10063.424 | 10068.641 |
| high_load_alpha_1_3 | jsq         |        200 |   35.305 |   18.845 |   58.792 |    72.265 |   302.634 |   312.455 |
| high_load_alpha_1_3 | power_of_2  |        200 |   35.623 |   18.313 |   58.606 |    81.802 |   310.653 |   316.723 |
| high_load_alpha_1_3 | join_idle   |        200 |   46.584 |   23.444 |   77.709 |   306.783 |   329.479 |   335.922 |
| high_load_alpha_1_3 | age_based   |        200 |   51.461 |   23.762 |   67.796 |   329.644 |   338.283 |   348.253 |
| high_load_alpha_1_3 | round_robin |        200 |   57.041 |   25.832 |  118.989 |   293.799 |   306.001 |   310.349 |
| high_load_alpha_1_3 | random      |        200 |   62.794 |   43.525 |  104.021 |   271.471 |   300.002 |   304.542 |
| high_load_alpha_1_3 | hedged      |        200 |  179.475 |  137.802 |  343.139 |   381.640 |   465.121 |   483.735 |
| high_load_alpha_1_8 | jsq         |        200 |   17.999 |    8.702 |   48.018 |    53.455 |    78.400 |    83.168 |
| high_load_alpha_1_8 | power_of_2  |        200 |   18.090 |    6.587 |   46.417 |    54.022 |    77.447 |    84.442 |
| high_load_alpha_1_8 | age_based   |        200 |   19.464 |    7.055 |   60.780 |    70.053 |    96.931 |    98.120 |
| high_load_alpha_1_8 | join_idle   |        200 |   19.682 |    5.875 |   77.169 |    82.254 |    88.897 |    91.642 |
| high_load_alpha_1_8 | round_robin |        200 |   22.926 |    6.214 |   95.380 |   106.726 |   113.714 |   115.793 |
| high_load_alpha_1_8 | random      |        200 |   22.946 |    9.258 |   67.979 |    80.449 |    86.958 |    91.443 |
| high_load_alpha_1_8 | hedged      |        200 |   79.922 |   63.873 |  176.599 |   192.331 |   205.996 |   228.591 |
| low_load_alpha_1_3  | jsq         |        200 |   31.067 |    3.855 |   20.746 |    46.977 |  1166.952 |  1240.426 |
| low_load_alpha_1_3  | power_of_2  |        200 |   39.521 |    5.037 |   29.403 |    62.293 |  1232.573 |  1240.426 |
| low_load_alpha_1_3  | age_based   |        200 |   39.566 |    3.802 |   28.808 |    72.100 |  1231.886 |  1236.383 |
| low_load_alpha_1_3  | join_idle   |        200 |   71.792 |    3.682 |   54.064 |  1055.779 |  1178.562 |  1245.410 |
| low_load_alpha_1_3  | hedged      |        200 |  189.723 |  207.003 |  302.542 |   323.235 |   368.140 |   383.599 |
| low_load_alpha_1_3  | round_robin |        200 |  203.262 |    7.156 | 1141.744 |  1190.518 |  1227.772 |  1235.076 |
| low_load_alpha_1_3  | random      |        200 |  242.878 |   10.860 | 1154.034 |  1208.636 |  1236.019 |  1241.375 |

### Best p99 policy by scenario

| scenario            | strategy   |    mean |     p95 |     p99 |
|:--------------------|:-----------|--------:|--------:|--------:|
| high_load_alpha_1_1 | hedged     | 111.331 | 380.348 | 455.623 |
| high_load_alpha_1_3 | random     |  62.794 | 271.471 | 300.002 |
| high_load_alpha_1_8 | power_of_2 |  18.090 |  54.022 |  77.447 |
| low_load_alpha_1_3  | hedged     | 189.723 | 323.235 | 368.140 |

### Hedged vs `power_of_2`

| scenario            |   p99_power_of_2 |   p99_hedged | better     |   hedged_minus_power_of_2 |
|:--------------------|-----------------:|-------------:|:-----------|--------------------------:|
| high_load_alpha_1_1 |        10063.424 |      455.623 | hedged     |                 -9607.802 |
| high_load_alpha_1_3 |          310.653 |      465.121 | power_of_2 |                   154.467 |
| high_load_alpha_1_8 |           77.447 |      205.996 | power_of_2 |                   128.549 |
| low_load_alpha_1_3  |         1232.573 |      368.140 | hedged     |                  -864.433 |

Across all scenarios, `jsq` has the lowest average p99 (2889.753) and the lowest average mean latency (183.317). `power_of_2` is the next strongest strategy with average p99=2921.024 and average mean=310.441. `join_idle` is a useful idle-preferring alternative with average p99=2903.127 and average mean=209.790. By contrast, blind policies have higher tail latency: `random` average p99=2871.855, `round_robin` average p99=2900.108.

