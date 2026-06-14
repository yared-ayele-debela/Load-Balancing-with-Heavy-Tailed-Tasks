from __future__ import annotations

import hashlib
import math
import random
from collections.abc import Callable
from dataclasses import dataclass

# Shared constants
NUM_SERVERS = 3
DEFAULT_BASE_WORK = 20_000


@dataclass(frozen=True)
class Request:
    """
    Represents an incoming request with arrival and service-time parameters.
    """

    request_id: int
    arrival_time: float
    x: float
    work_units: int
    alpha: float

    @property
    def service_time(self) -> float:
        return float(self.work_units)


def stable_seed(*parts: object) -> int:
    """
    Deterministic hashing helper used to produce reproducible RNG seeds.
    """
    seed_material = ":".join(str(part) for part in parts).encode("utf-8")
    return int.from_bytes(hashlib.sha256(seed_material).digest()[:4], "big")


def sample_request_size(rng: random.Random) -> float:
    """
    Most requests are small, while a few are substantially harder.
    """
    return rng.lognormvariate(mu=0.0, sigma=0.8)


def sample_work_units(
    x: float,
    alpha: float,
    base_work: float,
    rng: random.Random,
) -> int:
    """
    Sample CPU iterations:

        n = int(base_work * x * Pareto(alpha))
    """
    multiplier = rng.paretovariate(alpha)
    return max(0, int(base_work * x * multiplier))


def execute_work_units(
    work_units: int,
    should_cancel: Callable[[], bool] | None = None,
) -> bool:
    """
    Run the deterministic CPU loop for a pre-sampled number of iterations.

    If `should_cancel` becomes true while the request is running, stop early.
    """
    acc = 0.0
    for i in range(work_units):
        if should_cancel is not None and (i & 0x3FF) == 0 and should_cancel():
            return False
        acc += math.sin(i) * math.cos(i)
    return True


def generate_workload(
    scenario,
    num_requests: int,
    seed: int,
    base_work: float,
) -> list[Request]:
    """
    Generate a synthetic arrival trace for a given scenario.
    """
    rng = random.Random(
        stable_seed(seed, scenario.name, "workload")
    )

    now = 0.0
    workload: list[Request] = []

    for request_id in range(num_requests):
        now += rng.expovariate(scenario.arrival_rate)

        x = sample_request_size(rng)

        workload.append(
            Request(
                request_id=request_id,
                arrival_time=now,
                x=x,
                work_units=sample_work_units(
                    x=x,
                    alpha=scenario.alpha,
                    base_work=base_work,
                    rng=rng,
                ),
                alpha=scenario.alpha,
            )
        )

    return workload