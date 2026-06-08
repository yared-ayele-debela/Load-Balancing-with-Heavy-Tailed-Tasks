from __future__ import annotations

import random
from typing import Callable

# Strategy functions pick a server index for each incoming request.
# The signature is intentionally generic to keep implementations simple
# and to avoid import cycles with the simulation/servers modules.
Strategy = Callable[..., int]


def random_strategy(_: object, servers: list[object], __: float, rng: random.Random) -> int:
    # Select a server uniformly at random.
    return rng.randrange(len(servers))


def round_robin_strategy(request: object, servers: list[object], _: float, __: random.Random) -> int:
    # Assign requests in a deterministic cyclic order based on request id.
    return request.request_id % len(servers)


def jsq_strategy(_: object, servers: list[object], __: float, ___: random.Random) -> int:
    # Join the shortest queue: choose the server with the fewest pending requests.
    return min(servers, key=lambda server: (server.pending_count(), server.server_id)).server_id


def power_of_2_strategy(_: object, servers: list[object], __: float, rng: random.Random) -> int:
    # Power-of-two-choices: sample two servers, then choose the shorter queue.
    candidates = rng.sample(servers, k=min(2, len(servers)))
    return min(candidates, key=lambda server: (server.pending_count(), server.server_id)).server_id


def join_idle_strategy(_: object, servers: list[object], __: float, rng: random.Random) -> int:
    # If any server is idle, assign to the lowest-idle server.
    # Otherwise fall back to a random selection.
    idle_servers = [server for server in servers if server.current is None]
    if idle_servers:
        return min(idle_servers, key=lambda server: server.server_id).server_id
    return rng.randrange(len(servers))


def age_based_strategy(_: object, servers: list[object], now: float, __: random.Random) -> int:
    # Prefer idle servers first, then choose the server with the oldest current job.
    # Ties are broken by pending queue length and server id.
    idle_servers = [server for server in servers if server.current is None]
    if idle_servers:
        return min(idle_servers, key=lambda server: server.server_id).server_id

    return min(
        servers,
        key=lambda server: (
            server.current_job_age(now),
            server.pending_count(),
            server.server_id,
        ),
    ).server_id


def hedged_strategy(request: object, servers: list[object], now: float, rng: random.Random) -> int:
    # Use two random choices to mimic hedged requests.
    # The selection is still based on queue length among sampled servers.
    candidates = rng.sample(servers, k=min(2, len(servers)))
    return min(candidates, key=lambda server: (server.pending_count(), server.server_id)).server_id


STRATEGIES: dict[str, Strategy] = {
    "random": random_strategy,
    "round_robin": round_robin_strategy,
    "jsq": jsq_strategy,
    "power_of_2": power_of_2_strategy,
    "join_idle": join_idle_strategy,
    "age_based": age_based_strategy,
    "hedged": hedged_strategy,
}
