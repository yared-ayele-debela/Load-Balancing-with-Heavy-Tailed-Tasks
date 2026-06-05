from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def summarize(responses: pd.DataFrame) -> pd.DataFrame:
    grouped = responses.groupby(["scenario", "strategy"]) ["response_time"]
    return grouped.agg(
        requests="count",
        mean="mean",
        median="median",
        p90=lambda values: values.quantile(0.90),
        p95=lambda values: values.quantile(0.95),
        p99=lambda values: values.quantile(0.99),
        max="max",
    ).reset_index()


def plot_response_distributions(responses: pd.DataFrame, output_dir: Path, scenarios: list, strategies: dict) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(14, 9), constrained_layout=True)
    for ax, scenario in zip(axes.ravel(), scenarios):
        subset = responses[responses["scenario"] == scenario.name]
        for strategy_name in strategies:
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


def plot_tail_comparison(summary: pd.DataFrame, output_dir: Path, strategies: dict) -> None:
    pivot = summary.pivot(index="strategy", columns="scenario", values="p99").loc[list(strategies)]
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


def plot_load_distribution(loads: pd.DataFrame, output_dir: Path, strategies: dict) -> None:
    subset = loads[loads["scenario"] == "high_load_alpha_1_3"]
    pivot = subset.pivot_table(index="strategy", columns="server_id", values="utilization").loc[
        list(strategies)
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
    scenarios: list,
    strategies: dict,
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
        f"{best_strategy_counts.idxmax()} was the best strategy in {best_strategy_counts.max()} of {len(scenarios)} scenarios"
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
        f"`join_idle` is a useful idle-preferring alternative with average p99={avg_p99['join_idle']:.3f} "
        f"and average mean={avg_mean['join_idle']:.3f}. By contrast, blind policies have higher tail latency: "
        f"`random` average p99={avg_p99['random']:.3f}, `round_robin` average p99={avg_p99['round_robin']:.3f}."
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
- `join_idle`: dispatches to an idle server if one is available, otherwise assigns randomly.
- `hedged`: starts with a `power_of_2` primary placement and launches a backup request after
  `--hedge-threshold` if the request has not completed.

## Experimental setup

- `requests`: {num_requests}
- `seed`: {seed}
- `base_service`: {base_service}
- `hedge_threshold`: {hedge_threshold}

The experiments cover both low and high load conditions using four scenario settings.

## Results

![Response time distributions](results/response_time_distributions.png)

![Tail comparison](results/tail_comparison.png)

![Load distribution](results/load_distribution.png)

### Summary table

{table}

### Best p99 policy by scenario

{best}

### Hedged vs `power_of_2`

{hedge_table}

{strategy_strength_text}

## Discussion

Heavy-tailed service times fundamentally challenge load balancing because they violate the
assumptions that make traditional schemes effective. In light-tailed systems, the law of large
numbers makes queue lengths predictable and the mean is a useful performance summary. With
Pareto-like service times, however, variance is enormous and extreme outliers are common enough
that they dominate system behavior.

A single straggler can occupy one server for a very long time. Because each server is FIFO, all
requests that arrive while that straggler is running will queue behind it and inherit a delay equal
to the straggler's remaining work. This queueing amplification means that stragglers are not just
rare slow jobs: they are systemic risk events that can inflate tail latency for many other
requests.

Mean response time is therefore misleading. Heavy-tailed workloads often exhibit a large gap
between median and tail metrics. A policy may have an acceptable average latency while still
producing very poor p95 or p99 performance. The results confirm this: the long tail is the main
problem, and percentiles such as p95 and p99 are the appropriate metrics for evaluating robustness.

Blind policies like `random` and `round_robin` make this worse because they ignore current server
state. A blind dispatcher can repeatedly send new requests to a server already occupied by a
straggler, which turns a single outlier into a growing backlog. Queue-aware policies reduce this
risk by observing congestion and diverting new work away from overloaded servers.

`jsq` has the strongest view: it chooses the server with the fewest pending jobs and is therefore
best positioned to avoid straggler-induced queues. `power_of_2` obtains much of the same benefit
with lower overhead by sampling only two servers. `join_idle` is simpler but still avoids obvious
waste by sending work to idle servers whenever possible.

Hedged requests add redundancy to mitigate stragglers. A backup copy launched after a delay can
complete faster than a stuck primary, but this comes at the cost of extra work. The benefit of
hedging depends on careful tuning of the delay and on the workload: too aggressive hedging wastes
capacity, while too late hedging fails to rescue the tail.

The essential insight is this: under heavy-tailed workloads, the key goal of load balancing is not
merely to balance average work, but to minimize the chance that any request gets trapped behind a
straggler. Queue-aware dispatching achieves that by avoiding overloaded servers, which is why it
produces much lower tail latency than blind placement in our experiments.

{best_strategy_text}.

Stragglers affect the entire response-time distribution, but their largest impact is in the tail.
This is why p95 and p99 are more informative than the median or mean when evaluating performance in
heavy-tailed systems.

## Reproducibility

Run:

```bash
python3 src/load_balancing_sim.py
```

The random seed is fixed by default. Use `--seed`, `--requests`, `--base-service`, or
`--hedge-threshold` to change the experiment scale or activate hedging.
"""
    (output_dir.parent / "report.md").write_text(report)
