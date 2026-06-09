from __future__ import annotations

import hashlib
import heapq
import math
import random
from dataclasses import dataclass, field
from typing import Callable

import pandas as pd

# Shared constants
NUM_SERVERS = 3


@dataclass(frozen=True)
class Request:
    # Represents an incoming request with arrival and service-time parameters.
    request_id: int
    arrival_time: float
    x: float
    service_time: float
    alpha: float


@dataclass
class Job:
    # A queued or running job created from a request.
    request: Request
    start_time: float | None = None
    is_backup: bool = False
    hedge_time: float | None = None


@dataclass
class Server:
    # Tracks the state of a single server in the simulation.
    server_id: int
    queue: list[Job] = field(default_factory=list)
    current: Job | None = None
    current_finish_time: float | None = None
    busy_time: float = 0.0
    completed: int = 0

    def pending_count(self) -> int:
        # Count the current job plus queued jobs.
        return len(self.queue) + (1 if self.current is not None else 0)

    def current_job_age(self, now: float) -> float:
        # Age of the running job, available to strategies that use service-age information.
        if self.current is None or self.current.start_time is None:
            return 0.0
        return now - self.current.start_time


Strategy = Callable[[Request, list[Server], float, random.Random], int]


def pareto_service_time(x: float, alpha: float, base_service: float, rng: random.Random) -> float:
    # Generate a heavy-tailed service time for a request.
    return base_service * x * rng.paretovariate(alpha)


def sample_request_size(rng: random.Random) -> float:
    # Most requests are small, while a few are substantially harder.
    return rng.lognormvariate(mu=0.0, sigma=0.8)


def start_next_job(
    server: Server,
    now: float,
    event_queue: list[tuple],
) -> None:
    # If the server is idle and has queued jobs, start the next job immediately.
    if server.current is not None or not server.queue:
        return
    job = server.queue.pop(0)
    job.start_time = now
    server.current = job
    server.current_finish_time = now + job.request.service_time
    server.busy_time += job.request.service_time
    heapq.heappush(event_queue, (server.current_finish_time, "complete", server.server_id))


def stable_seed(*parts: object) -> int:
    # Deterministic hashing helper used to produce reproducible RNG seeds.
    seed_material = ":".join(str(part) for part in parts).encode("utf-8")
    return int.from_bytes(hashlib.sha256(seed_material).digest()[:4], "big")


def generate_workload(
    scenario: object,
    num_requests: int,
    seed: int,
    base_service: float,
) -> list[Request]:
    # Generate a synthetic arrival trace for a given scenario.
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
    scenario: object,
    workload: list[Request],
    seed: int,
    strategies: dict[str, Strategy],
    base_service: float,
    hedge_threshold: float = 0.0,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    # Run the event-driven server simulation for one strategy and scenario.
    # This simulates arrivals, completions, and optional hedged backup requests.
    rng = random.Random(stable_seed(seed, scenario.name, strategy_name, "dispatcher"))
    strategy = strategies[strategy_name]
    servers = [Server(server_id=i) for i in range(NUM_SERVERS)]
    event_queue: list[tuple] = []
    completions: list[dict[str, float | int | str]] = []
    completed_requests: set[int] = set()
    pending_hedges: dict[int, tuple[int, float]] = {}  # request_id -> (primary_server_id, hedge_time)

    arrival_index = 0
    now = 0.0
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

                if request_id in completed_requests:
                    # This completion belongs to a stale backup job after the request was already finished.
                    server.current = None
                    server.current_finish_time = None
                    start_next_job(server, now, event_queue)
                    continue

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

                if request_id in completed_requests:
                    if request_id in pending_hedges:
                        del pending_hedges[request_id]
                    continue

                if request_id in pending_hedges:
                    del pending_hedges[request_id]

                request = workload[request_id]

                candidates = [s for s in servers if s.server_id != primary_server_id]
                if not candidates:
                    continue
                backup_server = min(candidates, key=lambda server: (server.pending_count(), server.server_id))

                # create independent backup Request sample
                backup_request = Request(
                    request_id=request.request_id,
                    arrival_time=request.arrival_time,
                    x=request.x,
                    service_time=pareto_service_time(request.x, request.alpha, base_service, rng),
                    alpha=request.alpha,
                )

                backup_server.queue.append(Job(request=backup_request, is_backup=True, hedge_time=now))
                start_next_job(backup_server, now, event_queue)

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
