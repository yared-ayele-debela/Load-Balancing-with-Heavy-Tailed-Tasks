from __future__ import annotations

import random
from typing import Callable

# Strategy functions pick a server index for each incoming request.
# The signature is intentionally generic to keep implementations simple
Strategy = Callable[..., int]


def dispatch(request: object, servers: list[object]) -> object:
    """Reference two-argument dispatcher required by the project PDF.

    This exposes the exact `dispatch(request, servers) -> server` surface while
    keeping the richer strategy implementations used by the simulator.
    """
    return min(servers, key=lambda server: (server.pending_count(), server.server_id))


def random_strategy(_: object, servers: list[object], __: float, rng: random.Random) -> int:
    # Select a server uniformly at random.
    return rng.randrange(len(servers))


def jsq_strategy(_: object, servers: list[object], __: float, ___: random.Random) -> int:
    # Join the shortest queue: choose the server with the fewest pending requests.
    return min(servers, key=lambda server: (server.pending_count(), server.server_id)).server_id


def age_aware_strategy(_: object, servers: list[object], now: float, __: random.Random) -> int:
    # Join shortest queue; break ties by avoiding servers running older jobs (likely stragglers).
    return min(
        servers,
        key=lambda server: (server.pending_count(), server.current_job_age(now), server.server_id),
    ).server_id


def power_of_2_strategy(_: object, servers: list[object], __: float, rng: random.Random) -> int:
    # Power-of-two-choices: sample two servers, then choose the shorter queue.
    candidates = rng.sample(servers, k=min(2, len(servers)))
    return min(candidates, key=lambda server: (server.pending_count(), server.server_id)).server_id


def hedged_strategy(_: object, servers: list[object], __: float, rng: random.Random) -> int:
    # Primary placement for hedging: choose the shorter queue among two sampled servers.
    # Backup copies are launched by the simulator when --hedge-threshold is positive.
    candidates = rng.sample(servers, k=min(2, len(servers)))
    return min(candidates, key=lambda server: (server.pending_count(), server.server_id)).server_id


STRATEGIES: dict[str, Strategy] = {
    "random": random_strategy,
    "jsq": jsq_strategy,
    "age_aware": age_aware_strategy,
    "power_of_2": power_of_2_strategy,
    "hedged": hedged_strategy,
}
