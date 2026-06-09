# Load Balancing with Heavy-Tailed Tasks

Course project for Software Performance and Scalability.

The project simulates a dispatcher that assigns incoming heavy-tailed jobs to 3 identical servers.
It compares random assignment with cyclic and queue-aware dispatching policies under different
loads and Pareto tail parameters.

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 src/load_balancing_sim.py
```

### Optional command-line arguments

```bash
python3 src/load_balancing_sim.py \
  --requests 4000 \
  --seed 20260523 \
  --base-service 1.0 \
  --hedge-threshold 0.5 \
  --output-dir results
```

- `--requests`: number of requests to simulate (default `4000`).
- `--seed`: random seed for reproducible workloads.
- `--base-service`: base service multiplier for task duration.
- `--hedge-threshold`: delay before launching a backup request in the `hedged` policy.
  - `0.0` disables backup copies; `hedged` then only uses its `power_of_2` primary placement rule.
  - positive values enable backup replication after the specified time.
- `--output-dir`: directory in which to save CSV results and plots.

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
- `power_of_2`: sample two servers and choose the one with the shorter queue.
- `join_idle`: dispatch to an idle server if one exists, otherwise assign randomly.
- `size_aware`: route jobs with `x <= 0.5` to servers 0 and 1, and larger jobs to server 2.
- `hedged`: start with a `power_of_2` primary placement and launch a backup request after `--hedge-threshold` if the primary copy is still running.

## Developer Notes

Overview
- `src/simulation.py`: core simulation primitives (`Request`, `Job`, `Server`), workload generation, and `simulate()`.
- `src/strategies.py`: dispatch policies and the `STRATEGIES` mapping.
- `src/reporting.py`: summary, plotting and report generation utilities.
- `src/load_balancing_sim.py`: thin CLI that orchestrates experiments.

Quick start
1. Activate the virtualenv and install deps:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Run a small experiment:

```bash
python3 src/load_balancing_sim.py --requests 200 --output-dir results_test --hedge-threshold 0.5
```

How to add a strategy
- Implement a function in `src/strategies.py` with signature `(request, servers, now, rng) -> server_id`.
- Add the function to the `STRATEGIES` dict using a unique key.

Hedging behavior
- Backup copies are sampled independently (separate Pareto draws) to allow hedging to mitigate stragglers.
- Control hedging via `--hedge-threshold`.

Notes for developers
- Keep changes modular: simulation core in `simulation.py`, policies in `strategies.py`, plotting/reporting in `reporting.py`.
- To run the full evaluation, use `--requests 4000` and an output directory (this can take time).

Contact
- If you want changes to the module layout or additional developer docs, tell me what you prefer.
