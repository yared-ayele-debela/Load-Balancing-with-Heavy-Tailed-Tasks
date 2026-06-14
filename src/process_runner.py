from __future__ import annotations

import heapq
import multiprocessing as mp
import os
import random
import time
from dataclasses import dataclass
from queue import Empty
from typing import Any
from pathlib import Path

import pandas as pd

from workload import Request, generate_workload, execute_work_units, sample_work_units, stable_seed
from strategies import STRATEGIES


NUM_WORKERS = 3


@dataclass
class LiveServerState:
    server_id: int
    pending: int = 0
    busy_time: float = 0.0
    completed: int = 0
    current_job_start: float | None = None

    def pending_count(self) -> int:
        return self.pending

    @property
    def current(self) -> object | None:
        return None if self.current_job_start is None else self

    def current_job_age(self, now: float) -> float:
        if self.current_job_start is None:
            return 0.0
        return now - self.current_job_start


def _set_affinity(core_id: int) -> None:
    try:
        if hasattr(os, "sched_setaffinity"):
            os.sched_setaffinity(0, {core_id})
            return
    except Exception:
        pass

    try:
        import ctypes

        handle = ctypes.windll.kernel32.GetCurrentProcess()
        mask = 1 << core_id
        ctypes.windll.kernel32.SetProcessAffinityMask(handle, mask)
    except Exception:
        pass


def _worker_main(
    worker_id: int,
    inbox: mp.Queue,
    results_queue: mp.Queue,
    pin_cores: bool,
) -> None:
    if pin_cores:
        _set_affinity(worker_id)

    while True:
        message = inbox.get()
        if message["type"] == "stop":
            return

        request: Request = message["request"]
        arrival_wall_time = message["arrival_wall_time"]
        dispatch_wall_time = message["dispatch_wall_time"]
        is_backup = message["is_backup"]

        start_wall_time = time.perf_counter()
        results_queue.put(
            {
                "type": "started",
                "worker_id": worker_id,
                "request_id": request.request_id,
                "start_wall_time": start_wall_time,
            }
        )

        execute_work_units(request.work_units)
        completion_wall_time = time.perf_counter()

        results_queue.put(
            {
                "type": "completed",
                "worker_id": worker_id,
                "request": request,
                "arrival_wall_time": arrival_wall_time,
                "dispatch_wall_time": dispatch_wall_time,
                "start_wall_time": start_wall_time,
                "completion_wall_time": completion_wall_time,
                "is_backup": is_backup,
            }
        )


def _load_tester_main(
    workload: list[Request],
    request_queue: mp.Queue,
    experiment_start_wall: float,
    time_scale: float,
    pin_cores: bool,
) -> None:
    if pin_cores:
        _set_affinity(4)

    for request in workload:
        target_wall_time = experiment_start_wall + request.arrival_time * time_scale
        while True:
            remaining = target_wall_time - time.perf_counter()
            if remaining <= 0:
                break
            time.sleep(min(remaining, 0.01))

        request_queue.put(
            {
                "type": "request",
                "request": request,
                "arrival_wall_time": time.perf_counter(),
            }
        )

    request_queue.put({"type": "done"})


def _drain_worker_results(
    results_queue: mp.Queue,
    servers: list[LiveServerState],
    completed_requests: set[int],
    responses: list[dict[str, Any]],
    scenario_name: str,
    strategy_name: str,
    experiment_start_wall: float,
    time_scale: float,
) -> None:
    while True:
        try:
            result = results_queue.get_nowait()
        except Empty:
            return

        if result["type"] == "started":
            worker_id = result["worker_id"]
            logical_start = (result["start_wall_time"] - experiment_start_wall) / time_scale
            servers[worker_id].current_job_start = logical_start
            continue

        worker_id = result["worker_id"]
        request: Request = result["request"]
        server = servers[worker_id]
        server.pending = max(0, server.pending - 1)
        server.current_job_start = None
        server.busy_time += request.service_time

        request_id = request.request_id
        if request_id in completed_requests:
            continue

        completed_requests.add(request_id)
        server.completed += 1

        arrival_time = (result["arrival_wall_time"] - experiment_start_wall) / time_scale
        dispatch_time = (result["dispatch_wall_time"] - experiment_start_wall) / time_scale
        completion_time = (result["completion_wall_time"] - experiment_start_wall) / time_scale
        response_time = completion_time - arrival_time

        responses.append(
            {
                "scenario": scenario_name,
                "strategy": strategy_name,
                "request_id": request_id,
                "server_id": worker_id,
                "arrival_time": arrival_time,
                "dispatch_time": dispatch_time,
                "completion_time": completion_time,
                "x": request.x,
                "service_time": request.service_time,
                "response_time": response_time,
                "is_backup": result["is_backup"],
            }
        )


def _send_request_to_worker(
    request: Request,
    server_id: int,
    worker_queues: list[mp.Queue],
    servers: list[LiveServerState],
    arrival_wall_time: float,
    dispatch_wall_time: float,
    is_backup: bool,
) -> None:
    servers[server_id].pending += 1
    worker_queues[server_id].put(
        {
            "type": "request",
            "request": request,
            "arrival_wall_time": arrival_wall_time,
            "dispatch_wall_time": dispatch_wall_time,
            "is_backup": is_backup,
        }
    )


def _dispatch_backup_if_needed(
    request: Request,
    primary_server_id: int,
    strategy_name: str,
    rng: random.Random,
    servers: list[LiveServerState],
    worker_queues: list[mp.Queue],
    hedge_threshold: float,
    hedge_events: list[tuple[float, int, int, Request]],
    current_wall_time: float,
    dispatch_wall_time: float,
    time_scale: float,
    base_work: float,
) -> None:
    if strategy_name != "hedged" or hedge_threshold <= 0:
        return

    deadline_wall_time = current_wall_time + hedge_threshold * time_scale
    heapq.heappush(hedge_events, (deadline_wall_time, request.request_id, primary_server_id, request))


def _fire_due_hedges(
    hedge_events: list[tuple[float, int, int, Request]],
    completed_requests: set[int],
    servers: list[LiveServerState],
    worker_queues: list[mp.Queue],
    rng: random.Random,
    time_scale: float,
    base_work: float,
) -> None:
    now = time.perf_counter()
    while hedge_events and hedge_events[0][0] <= now:
        _, request_id, primary_server_id, request = heapq.heappop(hedge_events)
        if request_id in completed_requests:
            continue

        candidates = [server for server in servers if server.server_id != primary_server_id]
        if not candidates:
            continue

        backup_server = min(candidates, key=lambda server: (server.pending_count(), server.server_id))
        backup_request = Request(
            request_id=request.request_id,
            arrival_time=request.arrival_time,
            x=request.x,
            work_units=sample_work_units(request.x, request.alpha, base_work, rng),
            alpha=request.alpha,
        )
        _send_request_to_worker(
            backup_request,
            backup_server.server_id,
            worker_queues,
            servers,
            time.perf_counter(),
            time.perf_counter(),
            True,
        )


def _dispatcher_main(
    scenario_name: str,
    strategy_name: str,
    request_queue: mp.Queue,
    worker_queues: list[mp.Queue],
    results_queue: mp.Queue,
    response_queue: mp.Queue,
    load_queue: mp.Queue,
    seed: int,
    base_work: float,
    hedge_threshold: float,
    experiment_start_wall: float,
    time_scale: float,
    pin_cores: bool,
) -> None:
    if pin_cores:
        _set_affinity(3)

    rng = random.Random(stable_seed(seed, scenario_name, strategy_name, "dispatcher-process"))
    strategy = STRATEGIES[strategy_name]
    servers = [LiveServerState(server_id=i) for i in range(NUM_WORKERS)]
    completed_requests: set[int] = set()
    hedge_events: list[tuple[float, int, int, Request]] = []
    load_done = False
    responses: list[dict[str, Any]] = []

    while True:
        _drain_worker_results(
            results_queue,
            servers,
            completed_requests,
            responses,
            scenario_name,
            strategy_name,
            experiment_start_wall,
            time_scale,
        )

        _fire_due_hedges(
            hedge_events,
            completed_requests,
            servers,
            worker_queues,
            rng,
            time_scale,
            base_work,
        )

        if load_done and not hedge_events and all(server.pending == 0 for server in servers):
            break

        try:
            message = request_queue.get(timeout=0.01)
        except Empty:
            continue

        if message["type"] == "done":
            load_done = True
            continue

        request: Request = message["request"]
        arrival_wall_time = message["arrival_wall_time"]
        dispatch_wall_time = time.perf_counter()
        logical_now = (dispatch_wall_time - experiment_start_wall) / time_scale

        selected_server_id = strategy(request, servers, logical_now, rng)
        _send_request_to_worker(
            request,
            selected_server_id,
            worker_queues,
            servers,
            arrival_wall_time,
            dispatch_wall_time,
            False,
        )

        _dispatch_backup_if_needed(
            request,
            selected_server_id,
            strategy_name,
            rng,
            servers,
            worker_queues,
            hedge_threshold,
            hedge_events,
            arrival_wall_time,
            dispatch_wall_time,
            time_scale,
            base_work,
        )

    _drain_worker_results(
        results_queue,
        servers,
        completed_requests,
        responses,
        scenario_name,
        strategy_name,
        experiment_start_wall,
        time_scale,
    )

    response_df = pd.DataFrame(responses)
    makespan = float(response_df["completion_time"].max()) if not response_df.empty else 0.0
    load_rows = [
        {
            "scenario": scenario_name,
            "strategy": strategy_name,
            "server_id": server.server_id,
            "completed": server.completed,
            "busy_time": server.busy_time,
            "utilization": server.busy_time / makespan if makespan else 0.0,
        }
        for server in servers
    ]

    response_queue.put(response_df)
    load_queue.put(pd.DataFrame(load_rows))


def run_process_experiments(
    scenarios: list,
    strategies: dict,
    num_requests: int,
    seed: int,
    base_work: float,
    output_dir: Path,
    hedge_threshold: float = 0.0,
    time_scale: float = 0.00001,
    pin_cores: bool = True,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    context = mp.get_context("spawn")
    responses: list[pd.DataFrame] = []
    loads: list[pd.DataFrame] = []

    for scenario in scenarios:
        workload = generate_workload(
            scenario=scenario,
            num_requests=num_requests,
            seed=seed,
            base_work=base_work,
        )

        for strategy_name in strategies:
            request_queue = context.Queue()
            results_queue = context.Queue()
            response_queue = context.Queue()
            load_queue = context.Queue()
            worker_queues = [context.Queue() for _ in range(NUM_WORKERS)]

            experiment_start_wall = time.perf_counter() + 0.25

            workers = [
                context.Process(
                    target=_worker_main,
                    args=(worker_id, worker_queues[worker_id], results_queue, pin_cores),
                )
                for worker_id in range(NUM_WORKERS)
            ]
            dispatcher = context.Process(
                target=_dispatcher_main,
                args=(
                    scenario.name,
                    strategy_name,
                    request_queue,
                    worker_queues,
                    results_queue,
                    response_queue,
                    load_queue,
                    seed,
                    base_work,
                    hedge_threshold,
                    experiment_start_wall,
                    time_scale,
                    pin_cores,
                ),
            )
            load_tester = context.Process(
                target=_load_tester_main,
                args=(workload, request_queue, experiment_start_wall, time_scale, pin_cores),
            )

            for process in workers + [dispatcher, load_tester]:
                process.start()

            load_tester.join()
            dispatcher.join()

            for worker_queue in worker_queues:
                worker_queue.put({"type": "stop"})
            for worker in workers:
                worker.join()

            responses.append(response_queue.get())
            loads.append(load_queue.get())

    all_responses = pd.concat(responses, ignore_index=True)
    all_loads = pd.concat(loads, ignore_index=True)
    return all_responses, all_loads
