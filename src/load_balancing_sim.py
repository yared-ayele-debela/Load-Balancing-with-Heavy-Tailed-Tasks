from __future__ import annotations

import argparse
from pathlib import Path
from dataclasses import dataclass

from simulation import generate_workload, simulate
from strategies import STRATEGIES
import reporting

DEFAULT_SEED = 20260523


@dataclass(frozen=True)
class Scenario:
    # Represents a workload scenario for the simulation.
    # - name: human-readable identifier used in output and plots
    # - arrival_rate: request arrival intensity relative to service capacity
    # - alpha: Pareto tail parameter controlling service time variability
    name: str
    arrival_rate: float
    alpha: float


SCENARIOS = [
    Scenario("low_load_alpha_1_3", arrival_rate=0.40, alpha=1.3),
    Scenario("high_load_alpha_1_3", arrival_rate=0.75, alpha=1.3),
    Scenario("high_load_alpha_1_8", arrival_rate=1.05, alpha=1.8),
    Scenario("high_load_alpha_1_1", arrival_rate=0.50, alpha=1.1),
    Scenario("high_load_alpha_2_0", arrival_rate=0.75, alpha=2.0),  # ADD THIS
]


def run_experiments(num_requests: int, seed: int, base_service: float, output_dir: Path, hedge_threshold: float = 0.0) -> None:
    # Run the full set of experiments for all scenarios and strategies.
    # Generates workloads, runs each dispatching strategy, collects outputs,
    # and saves aggregated results, plots, and a summary report.
    output_dir.mkdir(parents=True, exist_ok=True)
    responses = []
    loads = []
    for scenario in SCENARIOS:
        workload = generate_workload(
            scenario=scenario,
            num_requests=num_requests,
            seed=seed,
            base_service=base_service,
        )
        for strategy_name in STRATEGIES:
            response_df, load_df = simulate(
                strategy_name=strategy_name,
                scenario=scenario,
                workload=workload,
                seed=seed,
                strategies=STRATEGIES,
                base_service=base_service,
                hedge_threshold=hedge_threshold,
            )
            responses.append(response_df)
            loads.append(load_df)

    all_responses = __import__('pandas').concat(responses, ignore_index=True)
    all_loads = __import__('pandas').concat(loads, ignore_index=True)
    summary = reporting.summarize(all_responses)

    all_responses.to_csv(output_dir / "responses.csv", index=False)
    all_loads.to_csv(output_dir / "loads.csv", index=False)
    summary.to_csv(output_dir / "summary.csv", index=False)
    reporting.plot_response_distributions(all_responses, output_dir, SCENARIOS, STRATEGIES)
    reporting.plot_tail_comparison(summary, output_dir, STRATEGIES)
    reporting.plot_load_distribution(all_loads, output_dir, STRATEGIES)
    reporting.write_report(summary, output_dir, SCENARIOS, STRATEGIES, num_requests, seed, base_service, hedge_threshold)

    print(summary.sort_values(["scenario", "mean"]).to_string(index=False))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requests", type=int, default=4000)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--base-service", type=float, default=1.0)
    parser.add_argument("--output-dir", type=Path, default=Path("results"))
    parser.add_argument("--hedge-threshold", type=float, default=0.0,
                        help="Hedge threshold for hedged requests (0 = disabled)")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_experiments(args.requests, args.seed, args.base_service, args.output_dir, args.hedge_threshold)
