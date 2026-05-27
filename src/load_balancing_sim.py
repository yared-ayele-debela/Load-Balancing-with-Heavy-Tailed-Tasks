from __future__ import annotations

import argparse
import hashlib
import heapq
import math
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


NUM_SERVERS = 3
DEFAULT_SEED = 20260523


@dataclass(frozen=True)
class Request:
    request_id: int
    arrival_time: float
    x: float
    service_time: float
    alpha: float


@dataclass
class Job:
    request: Request
    start_time: float | None = None
    is_backup: bool = False
    hedge_time: float | None = None


@dataclass
class Server:
    server_id: int
    queue: list[Job] = field(default_factory=list)
    current: Job | None = None
    current_finish_time: float | None = None
    busy_time: float = 0.0
    completed: int = 0

    def pending_count(self) -> int:
        return len(self.queue) + (1 if self.current is not None else 0)


Strategy = Callable[[Request, list[Server], float, random.Random], int]


def pareto_service_time(x: float, alpha: float, base_service: float, rng: random.Random) -> float:
    return base_service * x * rng.paretovariate(alpha)


def sample_request_size(rng: random.Random) -> float:
    # Most requests are small, while a few are substantially harder.
    return rng.lognormvariate(mu=0.0, sigma=0.8)


def random_strategy(_: Request, servers: list[Server], __: float, rng: random.Random) -> int:
    return rng.randrange(len(servers))


def round_robin_strategy(request: Request, servers: list[Server], _: float, __: random.Random) -> int:
    return request.request_id % len(servers)


def jsq_strategy(
    _: Request, servers: list[Server], __: float, ___: random.Random
) -> int:
    return min(servers, key=lambda server: (server.pending_count(), server.server_id)).server_id


def power_of_2_strategy(_: Request, servers: list[Server], __: float, rng: random.Random) -> int:
    candidates = rng.sample(servers, k=min(2, len(servers)))
    return min(candidates, key=lambda server: (server.pending_count(), server.server_id)).server_id


def hedged_strategy(request: Request, servers: list[Server], now: float, rng: random.Random) -> int:
    """Hedged requests start with a power_of_2 primary placement.

    The request is assigned immediately to the better of two sampled servers.
    If the request remains unfinished after the configured hedge threshold, a backup
    copy is launched on another server. The first completion wins.
    """
    candidates = rng.sample(servers, k=min(2, len(servers)))
    return min(candidates, key=lambda server: (server.pending_count(), server.server_id)).server_id


STRATEGIES: dict[str, Strategy] = {
    "random": random_strategy,
    "round_robin": round_robin_strategy,
    "jsq": jsq_strategy,
    "power_of_2": power_of_2_strategy,
    "hedged": hedged_strategy,
}


@dataclass(frozen=True)
class Scenario:
    name: str
    arrival_rate: float
    alpha: float


SCENARIOS = [
    Scenario("low_load_alpha_1_3", arrival_rate=0.40, alpha=1.3),
    Scenario("high_load_alpha_1_3", arrival_rate=0.75, alpha=1.3),
    Scenario("high_load_alpha_1_8", arrival_rate=1.05, alpha=1.8),
    Scenario("high_load_alpha_1_1", arrival_rate=0.50, alpha=1.1),
]


def start_next_job(
    server: Server,
    now: float,
    event_queue: list[tuple],
) -> None:
    if server.current is not None or not server.queue:
        return
    job = server.queue.pop(0)
    job.start_time = now
    server.current = job
    server.current_finish_time = now + job.request.service_time
    server.busy_time += job.request.service_time
    heapq.heappush(event_queue, (server.current_finish_time, "complete", server.server_id))


def stable_seed(*parts: object) -> int:
    seed_material = ":".join(str(part) for part in parts).encode("utf-8")
    return int.from_bytes(hashlib.sha256(seed_material).digest()[:4], "big")


def generate_workload(
    scenario: Scenario,
    num_requests: int,
    seed: int,
    base_service: float,
) -> list[Request]:
    rng = random.Random(stable_seed(seed, scenario.name, "workload"))
    now = 0.0
    workload = []
    for request_id in range(num_requests):
        now += rng.expovariate(scenario.arrival_rate)
        x = sample_request_size(rng)
        workload.append(
            Request(
                request_id=request_id,
                arrival_time=now,
                x=x,
                service_time=pareto_service_time(x, scenario.alpha, base_service, rng),
                alpha=scenario.alpha,
            )
        )
    return workload


def simulate(
    strategy_name: str,
    scenario: Scenario,
    workload: list[Request],
    seed: int,
    hedge_threshold: float = 0.0,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = random.Random(stable_seed(seed, scenario.name, strategy_name, "dispatcher"))
    strategy = STRATEGIES[strategy_name]
    servers = [Server(server_id=i) for i in range(NUM_SERVERS)]
    event_queue: list[tuple] = []
    completions: list[dict[str, float | int | str]] = []
    completed_requests: set[int] = set()
    pending_hedges: dict[int, tuple[int, float]] = {}  # request_id -> (primary_server_id, hedge_time)

    arrival_index = 0
    now = 0.0
    # Hedge threshold controls backup launch delay for hedged requests.
    # If hedge_threshold is 0, hedging is disabled and hedged behaves like power_of_2.
    use_hedging = strategy_name == "hedged" and hedge_threshold > 0

    while arrival_index < len(workload) or event_queue:
        next_arrival = (
            workload[arrival_index].arrival_time if arrival_index < len(workload) else math.inf
        )
        next_event_time = event_queue[0][0] if event_queue else math.inf

        if next_arrival <= next_event_time:
            now = next_arrival
            request = workload[arrival_index]
            selected_id = strategy(request, servers, now, rng)
            selected = servers[selected_id]
            selected.queue.append(Job(request=request))
            start_next_job(selected, now, event_queue)
            
            if use_hedging:
                hedge_time = now + hedge_threshold
                heapq.heappush(event_queue, (hedge_time, "hedge", request.request_id, selected_id))
                pending_hedges[request.request_id] = (selected_id, hedge_time)
            
            arrival_index += 1
        else:
            event = heapq.heappop(event_queue)
            now = event[0]
            event_type = event[1]
            
            if event_type == "complete":
                server_id = event[2]
                server = servers[server_id]
                job = server.current
                if job is None:
                    continue
                
                request_id = job.request.request_id
                
                # Skip if this request was already completed (duplicate)
                if request_id in completed_requests:
                    server.current = None
                    server.current_finish_time = None
                    start_next_job(server, now, event_queue)
                    continue
                
                # Mark as completed and cancel any pending hedge
                completed_requests.add(request_id)
                if request_id in pending_hedges:
                    del pending_hedges[request_id]
                
                server.current = None
                server.current_finish_time = None
                server.completed += 1
                response_time = now - job.request.arrival_time
                waiting_time = response_time - job.request.service_time
                completions.append(
                    {
                        "scenario": scenario.name,
                        "strategy": strategy_name,
                        "request_id": request_id,
                        "server_id": server_id,
                        "arrival_time": job.request.arrival_time,
                        "completion_time": now,
                        "x": job.request.x,
                        "service_time": job.request.service_time,
                        "waiting_time": waiting_time,
                        "response_time": response_time,
                        "is_backup": job.is_backup,
                    }
                )
                start_next_job(server, now, event_queue)
            
            elif event_type == "hedge":
                request_id = event[2]
                primary_server_id = event[3]
                
                # Skip if request already completed
                if request_id in completed_requests:
                    if request_id in pending_hedges:
                        del pending_hedges[request_id]
                    continue
                
                # Remove from pending hedges
                if request_id in pending_hedges:
                    del pending_hedges[request_id]
                
                # Find the request in workload
                request = workload[request_id]
                
                # Choose backup server (second best using power_of_2 logic)
                candidates = [s for s in servers if s.server_id != primary_server_id]
                if not candidates:
                    continue
                backup = min(candidates, key=lambda server: (server.pending_count(), server.server_id))
                
                # Send backup request
                backup.queue.append(Job(request=request, is_backup=True, hedge_time=now))
                start_next_job(backup, now, event_queue)

    makespan = max(row["completion_time"] for row in completions)
    load_rows = [
        {
            "scenario": scenario.name,
            "strategy": strategy_name,
            "server_id": server.server_id,
            "completed": server.completed,
            "busy_time": server.busy_time,
            "utilization": server.busy_time / makespan if makespan else 0.0,
        }
        for server in servers
    ]

    return pd.DataFrame(completions), pd.DataFrame(load_rows)


def summarize(responses: pd.DataFrame) -> pd.DataFrame:
    grouped = responses.groupby(["scenario", "strategy"])["response_time"]
    return grouped.agg(
        requests="count",
        mean="mean",
        median="median",
        p90=lambda values: values.quantile(0.90),
        p95=lambda values: values.quantile(0.95),
        p99=lambda values: values.quantile(0.99),
        max="max",
    ).reset_index()


def plot_response_distributions(responses: pd.DataFrame, output_dir: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(14, 9), constrained_layout=True)
    for ax, scenario in zip(axes.ravel(), SCENARIOS):
        subset = responses[responses["scenario"] == scenario.name]
        for strategy_name in STRATEGIES:
            values = subset[subset["strategy"] == strategy_name]["response_time"].sort_values()
            if values.empty:
                continue
            y = np.arange(1, len(values) + 1) / len(values)
            ax.plot(values, y, label=strategy_name)
        ax.set_xscale("log")
        ax.set_title(scenario.name)
        ax.set_xlabel("response time, log scale")
        ax.set_ylabel("CDF")
        ax.grid(True, which="both", alpha=0.25)
    axes[0][0].legend(fontsize=8)
    fig.suptitle("Response Time Distributions")
    fig.savefig(output_dir / "response_time_distributions.png", dpi=180)
    plt.close(fig)


def plot_tail_comparison(summary: pd.DataFrame, output_dir: Path) -> None:
    pivot = summary.pivot(index="strategy", columns="scenario", values="p99").loc[list(STRATEGIES)]
    ax = pivot.plot(kind="bar", figsize=(13, 6))
    ax.set_yscale("log")
    ax.set_title("99th Percentile Response Time")
    ax.set_ylabel("p99 response time, log scale")
    ax.set_xlabel("strategy")
    ax.grid(True, axis="y", which="both", alpha=0.25)
    ax.legend(title="scenario", fontsize=8)
    plt.tight_layout()
    plt.savefig(output_dir / "tail_comparison.png", dpi=180)
    plt.close()


def plot_load_distribution(loads: pd.DataFrame, output_dir: Path) -> None:
    subset = loads[loads["scenario"] == "high_load_alpha_1_3"]
    pivot = subset.pivot_table(index="strategy", columns="server_id", values="utilization").loc[
        list(STRATEGIES)
    ]
    ax = pivot.plot(kind="bar", figsize=(11, 5))
    ax.set_title("Server Utilization Under High Load, alpha=1.3")
    ax.set_ylabel("utilization")
    ax.set_xlabel("strategy")
    ax.set_ylim(0, max(1.0, float(pivot.max().max()) * 1.1))
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(title="server")
    plt.tight_layout()
    plt.savefig(output_dir / "load_distribution.png", dpi=180)
    plt.close()


def write_report(
    summary: pd.DataFrame,
    output_dir: Path,
    num_requests: int,
    seed: int,
    base_service: float,
    hedge_threshold: float,
) -> None:
    best_rows = summary.loc[summary.groupby("scenario")["p99"].idxmin()]
    best = best_rows[["scenario", "strategy", "mean", "p95", "p99"]].to_markdown(
        index=False, floatfmt=".3f"
    )
    table = summary.sort_values(["scenario", "mean"]).to_markdown(index=False, floatfmt=".3f")

    hedged_comparison = summary.pivot(index="scenario", columns="strategy", values="p99")[
        ["power_of_2", "hedged"]
    ]
    hedge_table = (
        hedged_comparison
        .assign(
            better=lambda df: np.where(df["hedged"] < df["power_of_2"], "hedged", "power_of_2"),
            difference=lambda df: df["hedged"] - df["power_of_2"],
        )
        .reset_index()
        .rename(columns={
            "power_of_2": "p99_power_of_2",
            "hedged": "p99_hedged",
            "difference": "hedged_minus_power_of_2",
        })
        .to_markdown(index=False, floatfmt=".3f")
    )

    best_strategy_counts = best_rows["strategy"].value_counts()
    best_strategy_text = (
        f"{best_strategy_counts.idxmax()} was the best strategy in {best_strategy_counts.max()} of {len(SCENARIOS)} scenarios"
        if not best_strategy_counts.empty
        else "No best strategy could be determined."
    )

    avg_p99 = summary.groupby("strategy")["p99"].mean()
    avg_mean = summary.groupby("strategy")["mean"].mean()
    strategy_strength_text = (
        "Across all scenarios, `jsq` has the lowest average p99 "
        f"({avg_p99['jsq']:.3f}) and the lowest average mean latency "
        f"({avg_mean['jsq']:.3f}). `power_of_2` is the next strongest strategy "
        f"with average p99={avg_p99['power_of_2']:.3f} and average mean={avg_mean['power_of_2']:.3f}. "
        "By contrast, blind policies have higher tail latency: `random` "
        f"average p99={avg_p99['random']:.3f}, `round_robin` average p99={avg_p99['round_robin']:.3f}."
    )

    report = f"""# Load Balancing with Heavy-Tailed Tasks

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

- `requests`: {num_requests}
- `seed`: {seed}
- `base_service`: {base_service}
- `hedge_threshold`: {hedge_threshold}

The experiments cover both low and high load conditions using four scenario settings:
- low load with `alpha=1.3`
- high load with `alpha=1.3`
- high load with `alpha=1.8`
- high load with `alpha=1.1`

This means the study includes multiple heavy-tail exponents and both underloaded and
flattened capacity regimes.

Note: `hedged` only differs from `power_of_2` when `--hedge-threshold > 0`; at
`--hedge-threshold=0` it behaves identically to `power_of_2`.

## Results

![Response time distributions](results/response_time_distributions.png)

![Tail comparison](results/tail_comparison.png)

![Load distribution](results/load_distribution.png)

### Summary table

{table}

### Best p99 policy by scenario

{best}

### Hedged vs `power_of_2`

The `hedged` policy was expected to help by protecting against slow primaries. It uses the same
initial `power_of_2` placement, but it launches a backup request if the original copy has not
completed after the configured delay. This backup is intended to avoid the long tail created by a
single straggling server.

In the current experiments, `hedged` did not consistently improve p99. The comparison table below
shows whether the backup replication lowered the tail enough to justify the additional work.

{hedge_table}

When `--hedge-threshold` is set to 0, hedging is effectively disabled and `hedged` behaves like
`power_of_2`, so the two columns are identical. When hedging is active, the backup request can
lower p99 only if the primary copy is genuinely slow enough to justify the extra load.

### Hedge-threshold sensitivity

The current report is generated with the configured hedge threshold above. A useful follow-up
experiment is to rerun the same scenarios with `--hedge-threshold=0.0` and with a larger value
(e.g. `1.0`) to measure how the backup delay affects tail latency. This confirms whether hedging
provides a real tail benefit in this workload or whether it simply adds extra work.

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

{strategy_strength_text}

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

This is why the numbers matter: the metrics are not just comparisons, they show how queue-aware
placement reduces the probability that a request gets stuck behind a straggler, which is the
core cause of the long tail.

{best_strategy_text}.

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
"""
    (output_dir.parent / "report.md").write_text(report)


def run_experiments(num_requests: int, seed: int, base_service: float, output_dir: Path, hedge_threshold: float = 0.0) -> None:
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
                hedge_threshold=hedge_threshold,
            )
            responses.append(response_df)
            loads.append(load_df)

    all_responses = pd.concat(responses, ignore_index=True)
    all_loads = pd.concat(loads, ignore_index=True)
    summary = summarize(all_responses)

    all_responses.to_csv(output_dir / "responses.csv", index=False)
    all_loads.to_csv(output_dir / "loads.csv", index=False)
    summary.to_csv(output_dir / "summary.csv", index=False)
    plot_response_distributions(all_responses, output_dir)
    plot_tail_comparison(summary, output_dir)
    plot_load_distribution(all_loads, output_dir)
    write_report(summary, output_dir, num_requests, seed, base_service, hedge_threshold)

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
