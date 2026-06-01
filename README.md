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
  - `0.0` disables hedging and makes `hedged` behave like `power_of_2`.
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
- `age_based`: prefers idle servers; otherwise chooses the server with the youngest current job.
- `hedged`: start with a `power_of_2` primary placement and launch a backup request after `--hedge-threshold` if the primary copy is still running.

