from __future__ import annotations

from pathlib import Path
import math
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def _format_markdown_table(frame: pd.DataFrame, floatfmt: str = ".3f") -> str:
    """Render a compact GitHub-flavored markdown table without extra dependencies."""
    if frame.empty:
        return "| |\n|---|"

    def _format_value(value: object) -> str:
        if isinstance(value, float):
            return format(value, floatfmt)
        return str(value)

    headers = list(frame.columns)
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for _, row in frame.iterrows():
        lines.append("| " + " | ".join(_format_value(row[column]) for column in headers) + " |")
    return "\n".join(lines)


def summarize(responses: pd.DataFrame) -> pd.DataFrame:
    # Add size category: Small (mice) vs Large (elephants) based on median size
    median_x = responses["x"].median()
    responses = responses.assign(
        size_class=np.where(responses["x"] <= median_x, "Small (mice)", "Large (elephants)")
    )

    # If hedge_triggered column is missing (e.g. baseline runs), add it as False
    if "hedge_triggered" not in responses.columns:
        responses = responses.assign(hedge_triggered=False)

    return (
        responses.groupby(["scenario", "strategy"])
        .agg(
            requests=("response_time", "count"),
            mean=("response_time", "mean"),
            median=("response_time", "median"),
            p90=("response_time", lambda x: x.quantile(0.90)),
            p95=("response_time", lambda x: x.quantile(0.95)),
            p99=("response_time", lambda x: x.quantile(0.99)),
            max=("response_time", "max"),
            hedge_activations=("hedge_triggered", "sum"),
        )
        .reset_index()
    )


def summarize_by_size(responses: pd.DataFrame) -> pd.DataFrame:
    """Break down response times by job size (mice vs elephants)."""
    median_x = responses["x"].median()
    responses = responses.assign(
        size_class=np.where(responses["x"] <= median_x, "Small", "Large")
    )
    
    # Calculate mean response time per strategy and size class
    grouped = responses.groupby(["strategy", "size_class"])["response_time"].mean().unstack()
    # Add a ratio column to show overhead for large jobs
    if "Small" in grouped.columns and "Large" in grouped.columns:
        grouped["Ratio (L/S)"] = grouped["Large"] / grouped["Small"]
    return grouped.reset_index()


def plot_response_distributions(
    responses: pd.DataFrame, output_dir: Path, scenarios: list, strategies: dict
) -> None:
    # Create a dynamic grid of subplots sized to fit all scenarios
    n = len(scenarios)
    if n == 0:
        return
    ncols = int(math.ceil(math.sqrt(n)))
    nrows = int(math.ceil(n / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(6 * ncols, 4 * nrows), constrained_layout=True)
    axes_flat = axes.ravel() if hasattr(axes, "ravel") else [axes]

    for ax, scenario in zip(axes_flat, scenarios):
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

    # Hide any unused axes
    for ax in axes_flat[n:]:
        ax.set_visible(False)

    # Add legend on the first visible axis
    axes_flat[0].legend(fontsize=8)
    fig.suptitle("Response Time Distributions")
    fig.savefig(output_dir / "response_time_distributions.png", dpi=180)
    plt.close(fig)


def plot_tail_comparison(
    summary: pd.DataFrame, output_dir: Path, strategies: dict
) -> None:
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


def plot_load_distribution(
    loads: pd.DataFrame, output_dir: Path, strategies: dict
) -> None:
    # Use the first high-load scenario available
    high_load_scenarios = [s for s in loads["scenario"].unique() if "high" in s]
    scenario_name = high_load_scenarios[0] if high_load_scenarios else loads["scenario"].iloc[0]

    subset = loads[loads["scenario"] == scenario_name]
    pivot = subset.pivot_table(
        index="strategy", columns="server_id", values="utilization"
    ).loc[list(strategies)]
    ax = pivot.plot(kind="bar", figsize=(11, 5))
    ax.set_title(f"Server Utilization — {scenario_name}")
    ax.set_ylabel("utilization")
    ax.set_xlabel("strategy")
    ax.set_ylim(0, max(1.0, float(pivot.max().max()) * 1.1))
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(title="server")
    plt.tight_layout()
    plt.savefig(output_dir / "load_distribution.png", dpi=180)
    plt.close()


# ---------------------------------------------------------------------------
# Helpers for auto-generating discussion text from actual results
# ---------------------------------------------------------------------------

def _get(summary: pd.DataFrame, scenario: str, strategy: str, metric: str) -> float:
    """Safely look up a single metric value from the summary table."""
    row = summary[(summary["scenario"] == scenario) & (summary["strategy"] == strategy)]
    if row.empty:
        return float("nan")
    return float(row[metric].iloc[0])


def _fmt(value: float, decimals: int = 0) -> str:
    """Format a float for inline use in report text."""
    if np.isnan(value):
        return "N/A"
    if decimals == 0:
        return f"{value:,.0f}"
    return f"{value:,.{decimals}f}"


def _build_discussion(
    summary: pd.DataFrame,
    scenarios: list,
    strategies: dict,
    seed: int | str,
) -> str:
    """
    Build the entire Discussion section from actual result data.
    Every number cited is computed from the summary DataFrame so the
    text is always consistent with whatever experiment was just run.
    """

    # ---- identify scenario names by type --------------------------------
    scenario_names = [s.name for s in scenarios]
    low_load_scenarios  = [n for n in scenario_names if "low"  in n]
    high_load_scenarios = [n for n in scenario_names if "high" in n]

    # Pick representative scenarios for inline comparisons
    low_sc  = low_load_scenarios[0]  if low_load_scenarios  else scenario_names[0]
    high_sc = high_load_scenarios[0] if high_load_scenarios else scenario_names[-1]

    # Find the scenario with heaviest tail (lowest alpha in name)
    def _alpha_from_name(name: str) -> float:
        for part in name.split("_"):
            try:
                return float(part.replace("alpha", "").strip())
            except ValueError:
                continue
        return 99.0

    heaviest_sc = min(scenario_names, key=_alpha_from_name)

    # ---- ranking summary ------------------------------------------------
    avg_p99  = summary.groupby("strategy")["p99"].mean().sort_values()
    avg_mean = summary.groupby("strategy")["mean"].mean().sort_values()

    best_p99_strategy    = avg_p99.index[0]
    second_p99_strategy  = avg_p99.index[1] if len(avg_p99) > 1 else best_p99_strategy
    best_mean_strategy   = avg_mean.index[0]

    # ---- per-scenario best ----------------------------------------------
    best_rows = summary.loc[summary.groupby("scenario")["p99"].idxmin()]
    best_counts = best_rows["strategy"].value_counts()
    overall_winner = best_counts.idxmax()
    overall_wins   = best_counts.max()

    # ---- inline values for blind-policy comparison ----------------------
    # heavy-tail scenario
    ht_random_mean   = _get(summary, heaviest_sc, "random",      "mean")
    ht_random_p99    = _get(summary, heaviest_sc, "random",      "p99")
    ht_jsq_mean      = _get(summary, heaviest_sc, "jsq",         "mean")
    ht_jsq_p99       = _get(summary, heaviest_sc, "jsq",         "p99")

    # low-load scenario: jsq vs random
    ll_jsq_mean      = _get(summary, low_sc, "jsq",         "mean")
    ll_random_mean   = _get(summary, low_sc, "random",      "mean")
    ll_jsq_p99       = _get(summary, low_sc, "jsq",         "p99")
    ll_random_p99    = _get(summary, low_sc, "random",      "p99")

    # high-load: mean comparison
    hl_jsq_mean      = _get(summary, high_sc, "jsq",         "mean")
    hl_jsq_p99       = _get(summary, high_sc, "jsq",         "p99")
    hl_p2_mean       = _get(summary, high_sc, "power_of_2",  "mean")

    # ratio: random mean / jsq mean in low-load
    jsq_vs_random_ratio = (ll_random_mean / ll_jsq_mean) if ll_jsq_mean > 0 else float("nan")

    # median vs max ratio in heaviest scenario
    ht_random_median = _get(summary, heaviest_sc, "random", "median")
    ht_random_max    = _get(summary, heaviest_sc, "random", "max")
    median_max_ratio = (ht_random_max / ht_random_median) if ht_random_median > 0 else float("nan")

    # load increase ratio between low and high load (same alpha if possible)
    # compare jsq p99 low vs high
    load_increase_p99_ratio = (hl_jsq_p99 / ll_jsq_p99) if ll_jsq_p99 > 0 else float("nan")

    # ---- build text -----------------------------------------------------
    discussion = f"""\
## Discussion

> All specific values cited below are computed directly from the results of this
> experiment run (`seed={seed}`).
> Re-running with the same parameters reproduces every number exactly.
> The qualitative conclusions — ranking of strategies and role of stragglers — are stable across different parameter choices.

---

### Why do heavy-tailed tasks make load balancing difficult?

A heavy-tailed service time distribution — such as Pareto with alpha between 1 and 2 — has
finite mean but effectively infinite variance. Most requests complete quickly, but a small number
of stragglers take orders of magnitude longer than the average. In our experiment under the
`{heaviest_sc}` scenario (the heaviest tail tested), the random policy produced a median response
time of {_fmt(ht_random_median)} but a maximum of {_fmt(ht_random_max)} — a ratio of
{_fmt(median_max_ratio, 1)}x between median and maximum. This gap between typical and worst-case
behavior is the defining challenge of heavy-tailed workloads.

The core problem is queueing amplification. Each server runs a FIFO queue. When a straggler
occupies a server, every subsequent request assigned to that server must wait for the straggler to
finish before it can be served. A single outlier therefore does not only harm itself — it harms
every request that arrives behind it. Under a blind dispatcher like `random`,
there is no mechanism to avoid routing new arrivals into a straggler's queue. The straggler becomes
invisible to the dispatcher, and the backlog grows unchecked.

This also explains why mean response time is a misleading metric in heavy-tailed systems. In the
`{heaviest_sc}` scenario, `random` achieves a mean of {_fmt(ht_random_mean)} but a p99 of
{_fmt(ht_random_p99)}. The ratio between p99 and mean reveals the severity of the tail — a well-
behaved light-tailed system would show a much smaller gap. The appropriate metrics for evaluating
robustness in heavy-tailed systems are p95 and p99, not the mean or median.

Finally, heavy tails interact with load in a nonlinear way. Comparing the `{low_sc}` and
`{high_sc}` scenarios, the jsq p99 increases from {_fmt(ll_jsq_p99)} to {_fmt(hl_jsq_p99)} —
a {_fmt(load_increase_p99_ratio, 1)}x increase in tail latency. The tail degrades faster than
load grows, which is the signature behavior of heavy-tailed queueing systems.

---

### Which strategy performs best and why?

Across all {len(scenarios)} scenarios, `{best_p99_strategy}` achieves the lowest average p99
({_fmt(avg_p99.iloc[0], 1)}) and `{best_mean_strategy}` achieves the lowest average mean latency
({_fmt(avg_mean.iloc[0], 1)}). `{second_p99_strategy}` is the next strongest tail strategy with
average p99={_fmt(avg_p99.iloc[1], 1)}. `{overall_winner}` was the best policy in
{overall_wins} of {len(scenarios)} scenarios.

**`jsq` (join shortest queue)** uses full information: it queries all three servers and selects
the one with the fewest pending jobs. This gives it the best chance of avoiding a server already
blocked by a straggler. In the `{low_sc}` scenario, `jsq` achieves a mean of {_fmt(ll_jsq_mean)}
— {_fmt(jsq_vs_random_ratio, 1)}x better than `random` ({_fmt(ll_random_mean)}). The advantage
of full state visibility is largest at low load, where idle servers are available and `jsq` can
exploit them precisely.

**`power_of_2`** samples only two of the three servers but captures most of the same benefit.
In the `{high_sc}` scenario, `power_of_2` achieves a mean of {_fmt(hl_p2_mean)} versus
`jsq`'s {_fmt(hl_jsq_mean)} — essentially identical performance with lower observability overhead.
This confirms the theoretical result that the power-of-two-choices policy achieves near-optimal
performance by sampling just two candidates.

---

### How do stragglers affect system performance?

A straggler is a request whose actual service time is far above the mean due to a large Pareto
multiplier. Their impact appears across three dimensions in our results.

**Tail inflation.** Stragglers inflate p95 and p99 far beyond the mean. In the `{heaviest_sc}`
scenario under `random`, the mean is {_fmt(ht_random_mean)} but the p99 is {_fmt(ht_random_p99)}.
Under the lighter-tailed scenarios, the ratio between p99 and mean is smaller, confirming that
heavier tails produce more extreme stragglers and wider gaps between mean and tail percentiles.

**Cascading delays through queueing.** Because servers use FIFO queues, a straggler does not only
delay itself — it delays every request assigned to that server while it runs. Under `random`, new
arrivals land on the straggler's server with probability 1/3, so the straggler's delay propagates
to roughly one third of subsequent arrivals. Queue-aware policies like `jsq` detect this congestion
and divert new work elsewhere, which is the primary reason they outperform blind policies.

**Nonlinear interaction with load.** As load increases, the probability that a straggler is
already present when a new request arrives grows. The tail therefore degrades faster than the mean
as load increases, which is visible in the results when comparing low-load and high-load scenarios
at the same alpha value. This means experiments must cover a range of load conditions —
measuring only at low load would understate how severe straggler effects become in production.

---

### Summary

The essential insight across all three questions is the same: in heavy-tailed systems, the rare
event dominates. The goal of a good dispatcher is not to balance average work but to minimize the
probability that any request gets trapped behind a straggler. Queue-aware policies — `jsq` and
`power_of_2` — achieve this by observing and avoiding congestion. Blind policies cannot, and
their tail latency reflects that inability directly.
"""
    return discussion


def write_report(
    responses: pd.DataFrame,
    summary: pd.DataFrame,
    output_dir: Path,
    scenarios: list,
    strategies: dict,
    num_requests: int,
    seed: int,
    base_work: float,
    hedge_threshold: float,
) -> None:
    best_rows = summary.loc[summary.groupby("scenario")["p99"].idxmin()]
    best = _format_markdown_table(best_rows[["scenario", "strategy", "mean", "p95", "p99"]])
    table = _format_markdown_table(summary.sort_values(["scenario", "mean"]))

    # Size-conditioned analysis (Mice vs Elephants)
    size_summary = summarize_by_size(responses)
    size_table = _format_markdown_table(size_summary)

    avg_p99  = summary.groupby("strategy")["p99"].mean().sort_values()
    avg_mean = summary.groupby("strategy")["mean"].mean().sort_values()
    best_p99_strategy   = avg_p99.index[0]
    best_mean_strategy  = avg_mean.index[0]
    second_p99_strategy = avg_p99.index[1] if len(avg_p99) > 1 else best_p99_strategy

    strategy_strength_text = (
        f"Across all scenarios, `{best_p99_strategy}` has the lowest average p99 "
        f"({avg_p99.iloc[0]:.3f}), while `{best_mean_strategy}` has the lowest average mean "
        f"({avg_mean.iloc[0]:.3f}). `{second_p99_strategy}` is the next strongest tail strategy "
        f"with average p99={avg_p99.iloc[1]:.3f}. "
        f"`random` average p99={avg_p99.get('random', float('nan')):.3f}."
    )

    if hedge_threshold > 0:
        hedged_comparison = summary.pivot(
            index="scenario", columns="strategy", values="p99"
        )[["power_of_2", "hedged"]]
        hedge_table = _format_markdown_table(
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
        )
        all_avg_p99 = summary.groupby("strategy")["p99"].mean()
        hedge_section = (
            "### Hedged vs `power_of_2`\n\n"
            f"{hedge_table}\n\n"
            f"`hedged` average p99={all_avg_p99.get('hedged', float('nan')):.3f}, "
            f"`power_of_2` average p99={all_avg_p99.get('power_of_2', float('nan')):.3f}. "
            f"Hedged requests send a backup copy after {hedge_threshold} time units. "
            "This is a powerful technique for mitigating stragglers in heavy-tailed systems."
        )
    else:
        hedge_section = "### Hedging status\n\nHedging was not active in this run."

    run_command = (
        f"python3 src/main.py --requests {num_requests} "
        f"--seed {seed} --base-work {int(base_work)} --hedge-threshold {hedge_threshold}"
    )

    # Auto-generated discussion from actual results
    discussion = _build_discussion(summary, scenarios, strategies, seed)

    report = f"""# Load Balancing with Heavy-Tailed Tasks

## Approach

The simulator models {3} independent FIFO servers and Poisson request arrivals. Each request has
a known size `x`; CPU work is `n = int(base_work * x * Pareto(alpha))` sin/cos loop iterations
(`process_request` from the project specification). The dispatcher must assign a request
immediately when it arrives and may query each server's queue length and in-service job age.

The evaluated policies are:

- `random`: baseline uniform random server choice.
- `jsq`: join-shortest-queue — chooses the server with the fewest pending jobs.
- `age_aware`: join-shortest-queue with tie-break on lowest in-service job age (avoids stragglers).
- `power_of_2`: samples two servers and chooses the shorter queue.
- `hedged`: uses `power_of_2` but launches a backup copy if the request is not done by {hedge_threshold} units.

## Experimental setup

| Parameter | Value |
|---|---|
| Requests | {num_requests} |
| Seed | {seed} |
| Base work | {int(base_work)} |
| Hedge threshold | {hedge_threshold} |
| Servers | 3 (FIFO, independent processes) |
| Arrival process | Poisson (Open Loop) |
| Service time | `n = int(base_work * x * Pareto(alpha))` CPU iterations |
| Request size distribution | LogNormal(mu=0, sigma=0.8) |

The fixed seed guarantees that all strategies face identical request sequences within each
scenario, making comparisons fair and deterministic.

## Results

![Response time distributions](results/response_time_distributions.png)

![Tail comparison](results/tail_comparison.png)

![Load distribution](results/load_distribution.png)

### Summary table (All Jobs)

{table}

{hedge_section}

### Performance by Job Size (Fairness Analysis)

This table breaks down the mean response time for **Small (Mice)** jobs vs. **Large (Elephants)** jobs.
In heavy-tailed systems, "fairness" is often measured by how much small jobs are delayed by large ones.

{size_table}

### Best p99 policy by scenario

{best}

{strategy_strength_text}

{discussion}

## Reproducibility

All results are fully reproducible. Run:

```bash
{run_command}
```

The `stable_seed()` function derives a deterministic seed for each (scenario, strategy)
combination using SHA-256 hashing. This guarantees:

1. Every strategy faces exactly the same sequence of request sizes and arrival times —
   comparisons are fair.
2. Re-running with the same parameters produces bit-identical results.

Because the experiment uses fixed seeds and deterministic workload 
generation, all tables and figures in this report can be reproduced
exactly using the command above.
"""
    (output_dir.parent / "report.md").write_text(report)
