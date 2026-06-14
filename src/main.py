from __future__ import annotations

import argparse
from pathlib import Path
from dataclasses import dataclass


from workload import DEFAULT_BASE_WORK
from strategies import STRATEGIES
import reporting
from process_runner import run_process_experiments

DEFAULT_SEED = 20260523


@dataclass(frozen=True)
class Scenario:
    # Workload configuration used for experiments.
    # - name: Human-readable identifier used in reports and plots.
    # - arrival_rate: Poisson arrival rate for generated requests
    # - alpha: Pareto tail parameter controlling service time variability
    name: str
    arrival_rate: float
    alpha: float


SCENARIOS = [
    Scenario("low_load_alpha_1_3", arrival_rate=0.40, alpha=1.3),
    Scenario("high_load_alpha_1_3", arrival_rate=0.75, alpha=1.3),
    Scenario("high_load_alpha_1_8", arrival_rate=1.05, alpha=1.8),
    Scenario("high_load_alpha_1_1", arrival_rate=0.50, alpha=1.1),
    Scenario("high_load_alpha_2_0", arrival_rate=0.75, alpha=2.0),
]


def run_experiments(
    num_requests: int,
    seed: int,
    base_work: float,
    output_dir: Path,
    hedge_threshold: float = 50.0,
    process_time_scale: float = 0.00001,
) -> None:
    # Run the full set of experiments for all scenarios and strategies.
    # Generates workloads, runs each dispatching strategy, collects outputs,
    # and saves aggregated results, plots, and a summary report.
    output_dir.mkdir(parents=True, exist_ok=True)

    all_responses, all_loads = run_process_experiments(
    scenarios=SCENARIOS,
    strategies=STRATEGIES,
    num_requests=num_requests,
    seed=seed,
    base_work=base_work,
    output_dir=output_dir,
    hedge_threshold=hedge_threshold,
    time_scale=process_time_scale,
    pin_cores=True,
)

    summary = reporting.summarize(all_responses)

    all_responses.to_csv(output_dir / "responses.csv", index=False)
    all_loads.to_csv(output_dir / "loads.csv", index=False)
    summary.to_csv(output_dir / "summary.csv", index=False)
    reporting.plot_response_distributions(all_responses, output_dir, SCENARIOS, STRATEGIES)
    reporting.plot_tail_comparison(summary, output_dir, STRATEGIES)
    reporting.plot_load_distribution(all_loads, output_dir, STRATEGIES)
    reporting.write_report(all_responses, summary, output_dir, SCENARIOS, STRATEGIES, num_requests, seed, base_work, hedge_threshold)

    print(summary.sort_values(["scenario", "mean"]).to_string(index=False))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requests", type=int, default=4000)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument(
        "--base-work",
        "--base-service",
        type=float,
        default=DEFAULT_BASE_WORK,
        dest="base_work",
        help="CPU work multiplier in n = int(base_work * x * Pareto(alpha)) (default: 200)",
    )
    parser.add_argument("--output-dir", type=Path, default=Path("results"))
    parser.add_argument(
        "--hedge-threshold",
        type=float,
        default=50.0,
        help="Delay (logical units) before launching a backup copy in 'hedged' strategy",
    )
    parser.add_argument(
        "--process-time-scale",
        type=float,
        default=0.00001,
        help="Wall-clock scale factor used only in process mode to keep experiments fast",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_experiments(
        args.requests,
        args.seed,
        args.base_work,
        args.output_dir,
        args.hedge_threshold,
        args.process_time_scale,
    )
