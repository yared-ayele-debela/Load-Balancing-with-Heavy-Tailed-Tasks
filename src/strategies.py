from __future__ import annotations

import random
from typing import Callable

# Lightweight type aliases to avoid import cycles in simple strategy functions
Strategy = Callable[..., int]


def random_strategy(_: object, servers: list[object], __: float, rng: random.Random) -> int:
    return rng.randrange(len(servers))


def round_robin_strategy(request: object, servers: list[object], _: float, __: random.Random) -> int:
    return request.request_id % len(servers)


def jsq_strategy(_: object, servers: list[object], __: float, ___: random.Random) -> int:
    return min(servers, key=lambda server: (server.pending_count(), server.server_id)).server_id


def power_of_2_strategy(_: object, servers: list[object], __: float, rng: random.Random) -> int:
    candidates = rng.sample(servers, k=min(2, len(servers)))
    return min(candidates, key=lambda server: (server.pending_count(), server.server_id)).server_id


def join_idle_strategy(_: object, servers: list[object], __: float, rng: random.Random) -> int:
    idle_servers = [server for server in servers if server.current is None]
    if idle_servers:
        return min(idle_servers, key=lambda server: server.server_id).server_id
    return rng.randrange(len(servers))


def age_based_strategy(_: object, servers: list[object], now: float, __: random.Random) -> int:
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
