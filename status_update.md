# Project Status Update

# important from claude

The size_aware threshold issue (row 9) is the one you should think about carefully. Since request sizes are drawn from a lognormal distribution with μ=0 and σ=0.8, the median size is e^0 = 1.0, and fewer than half your requests will be below 0.5. This means most traffic goes to server 2 alone, which defeats the isolation purpose. You should either change the threshold to 1.0 (the median), or add --size-threshold as a CLI flag so you can vary it in experiments. Either way, be prepared to explain this choice at the oral — the examiner will likely ask.

## Assignment Checklist

| Requirement from PDF                          | Status | Evidence                                                                                             |
| --------------------------------------------- | ------ | ---------------------------------------------------------------------------------------------------- |
| 3 identical servers                           | Done   | [src/simulation.py](src/simulation.py)                                                               |
| Requests assigned immediately on arrival      | Done   | [src/simulation.py](src/simulation.py), [src/process_runner.py](src/process_runner.py)               |
| Request size parameter `x` used in processing | Done   | [src/simulation.py](src/simulation.py)                                                               |
| Heavy-tailed service times                    | Done   | [src/simulation.py](src/simulation.py)                                                               |
| Baseline random dispatching                   | Done   | [src/strategies.py](src/strategies.py)                                                               |
| Load balancing strategy implemented           | Done   | [src/strategies.py](src/strategies.py)                                                               |
| Compare against baseline                      | Done   | [report.md](report.md)                                                                               |
| Low-load experiment                           | Done   | [src/load_balancing_sim.py](src/load_balancing_sim.py), [report.md](report.md)                       |
| High-load experiment                          | Done   | [src/load_balancing_sim.py](src/load_balancing_sim.py), [report.md](report.md)                       |
| Different heavy-tail parameters               | Done   | [src/load_balancing_sim.py](src/load_balancing_sim.py)                                               |
| Average response time measured                | Done   | [src/reporting.py](src/reporting.py)                                                                 |
| Response time distribution analyzed           | Done   | [src/reporting.py](src/reporting.py), [report.md](report.md)                                         |
| Load distribution across servers analyzed     | Done   | [src/reporting.py](src/reporting.py), [results/load_distribution.png](results/load_distribution.png) |
| Plots included in report                      | Done   | [report.md](report.md)                                                                               |
| Source code delivered                         | Done   | [src/load_balancing_sim.py](src/load_balancing_sim.py)                                               |
| Written report delivered                      | Done   | [report.md](report.md)                                                                               |

## Implemented Strategies

| Strategy      | Status | Notes                             |
| ------------- | ------ | --------------------------------- |
| `random`      | Done   | Baseline uniform assignment       |
| `round_robin` | Done   | Cyclic dispatch                   |
| `jsq`         | Done   | Join shortest queue               |
| `age_aware`   | Done   | Uses queue length and job age     |
| `power_of_2`  | Done   | Power-of-two choices              |
| `join_idle`   | Done   | Prefers idle servers              |
| `size_aware`  | Done   | Routes by request size threshold  |
| `hedged`      | Done   | Implemented as optional extension |

## Optional / Extra Features

| Feature                             | Status          | Notes                                                                          |
| ----------------------------------- | --------------- | ------------------------------------------------------------------------------ |
| Hedged requests                     | Partial         | Implemented, but disabled in the current report run with `hedge_threshold=0.0` |
| Limited observability variant       | Not implemented | Not currently present                                                          |
| Adaptive or learning-based strategy | Not implemented | Not currently present                                                          |

## Gaps To Be Aware Of

- The current report run uses `--requests 10`, so it is good for a demo but light for a final statistical evaluation.
- Hedging exists in code, but the report does not evaluate it because the threshold is set to `0.0`.

## Bottom Line

The required core project is implemented and documented. The main remaining issue is not missing functionality, but experiment depth: if you want a stronger submission, run more requests and, if desired, evaluate hedging with a positive threshold.
