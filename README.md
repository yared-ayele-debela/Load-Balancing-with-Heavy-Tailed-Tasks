# Load Balancing with Heavy-Tailed Tasks

Course project for Software Performance and Scalability.

The project runs a dispatcher that assigns incoming heavy-tailed jobs using 3 worker Python
processes, 1 dispatcher process, and 1 load-testing process.
It compares random assignment with cyclic and queue-aware dispatching policies under different
loads and Pareto tail parameters.

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 src/main.py
```

Run the process-based version with:

```bash
python3 src/main.py
```

### Optional command-line arguments

```bash
python3 src/main.py \
  --requests 4000 \
  --seed 20260523 \
  --base-work 20000 \
  --hedge-threshold 500 \
  --output-dir results
```

- `--requests`: number of requests to simulate (default `4000`).
- `--seed`: random seed for reproducible workloads.
- `--base-work`: CPU multiplier in `n = int(base_work * x * Pareto(alpha))` (default `20000`, PDF spec).
- `--hedge-threshold`: delay before launching a backup request in the `hedged` policy.
  - `0.0` disables backup copies; `hedged` then only uses its `power_of_2` primary placement rule.
  - positive values enable backup replication after the specified time.
- `--output-dir`: directory in which to save CSV results and plots.
- `--process-time-scale`: speed factor used only in process mode to keep the run practical on a laptop.

Outputs are written to:

- `results/summary.csv`
- `results/response_time_distributions.png`
- `results/tail_comparison.png`
- `results/load_distribution.png`
- `report.md`

## Strategies

- `random`: uniform random baseline.
- `round_robin`: cyclic assignment.
- `jsq`: join shortest queue; choose the server with the fewest pending jobs.
- `age_aware`: join shortest queue; break ties using in-service job age (avoids stragglers).
- `power_of_2`: sample two servers and choose the one with the shorter queue.
- `join_idle`: dispatch to an idle server if one exists, otherwise assign randomly.
- `size_aware`: route jobs with `x <= 0.5` to servers 0 and 1, and larger jobs to server 2.
- `hedged`: start with a `power_of_2` primary placement and launch a backup request after `--hedge-threshold` if the primary copy is still running.

## Developer Notes

Overview

- `src/simulation.py`: shared workload helpers and request dataclasses used by the process runner.
- `src/strategies.py`: dispatch policies and the `STRATEGIES` mapping.
- `src/reporting.py`: summary, plotting and report generation utilities.
- `src/process_runner.py`: multiprocessing dispatcher, workers, and load tester.
- `src/main.py`: thin CLI that orchestrates experiments.

Quick start

1. Activate the virtualenv and install deps:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Run a small experiment:

```bash
python3 src/main.py --requests 200 --output-dir results_test --hedge-threshold 500
```

How to add a strategy

- Implement a function in `src/strategies.py` with signature `(request, servers, now, rng) -> server_id`.
- Add the function to the `STRATEGIES` dict using a unique key.

Hedging behavior

- Backup copies are sampled independently (separate Pareto draws) to allow hedging to mitigate stragglers.
- Control hedging via `--hedge-threshold`.

Notes for developers

- Keep changes modular: workload helpers in `simulation.py`, process orchestration in `process_runner.py`, policies in `strategies.py`, plotting/reporting in `reporting.py`.
- To run the full evaluation, use `--requests 4000` and an output directory (this can take time).

Contact

- If you want changes to the module layout or additional developer docs, tell me what you prefer.
