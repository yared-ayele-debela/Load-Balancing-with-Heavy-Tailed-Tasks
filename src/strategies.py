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


def round_robin_strategy(request: object, servers: list[object], _: float, __: random.Random) -> int:
    # Assign requests in a deterministic cyclic order based on request id.
    return request.request_id % len(servers)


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


def join_idle_strategy(_: object, servers: list[object], __: float, rng: random.Random) -> int:
    # If any server is idle, assign to the lowest-idle server.
    # Otherwise fall back to the shortest queue among busy servers.
    idle_servers = [server for server in servers if server.current is None]
    if idle_servers:
        return min(idle_servers, key=lambda server: server.server_id).server_id
    return min(servers, key=lambda server: (server.pending_count(), server.server_id)).server_id


def size_aware_strategy(
    request: object,
    servers: list[object],
    _: float,
    __: random.Random,
    threshold: float = 0.5,
) -> int:
    # Small jobs use servers 0 and 1; large jobs are isolated on server 2.
    # Within the selected class, choose the shortest queue.
    if request.x <= threshold:
        candidates = servers[:2]
    else:
        candidates = servers[2:]

    return min(candidates, key=lambda server: (server.pending_count(), server.server_id)).server_id


def hedged_strategy(_: object, servers: list[object], __: float, rng: random.Random) -> int:
    # Primary placement for hedging: choose the shorter queue among two sampled servers.
    # Backup copies are launched by the simulator when --hedge-threshold is positive.
    candidates = rng.sample(servers, k=min(2, len(servers)))
    return min(candidates, key=lambda server: (server.pending_count(), server.server_id)).server_id


STRATEGIES: dict[str, Strategy] = {
    "random": random_strategy,
    "round_robin": round_robin_strategy,
    "jsq": jsq_strategy,
    "age_aware": age_aware_strategy,
    "power_of_2": power_of_2_strategy,
    "join_idle": join_idle_strategy,
    "size_aware": size_aware_strategy,
    "hedged": hedged_strategy,
}
