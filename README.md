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

