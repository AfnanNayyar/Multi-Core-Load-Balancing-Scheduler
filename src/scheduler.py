"""
Load-balancing scheduler: least-loaded assignment + optional migration between cores.
Produces metrics, Gantt data, and per-tick frames for animation.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple

from .models import Core, Process


@dataclass
class ProcessMetrics:
    pid: int
    arrival_time: int
    burst_time: int
    completion_time: int
    turnaround_time: int
    waiting_time: int


@dataclass
class SimulationResult:
    """Everything the UI needs: animation frames, charts, and summary numbers."""

    makespan: int
    num_cores: int
    process_metrics: List[ProcessMetrics]
    avg_waiting_time: float
    avg_turnaround_time: float
    cpu_utilization_percent: float
    load_per_core: List[float]  # fraction of makespan each core was busy
    gantt_segments: List[Tuple[int, int, int, int]]  # pid, core_id, start_t, end_t
    migration_events: List[str]
    frames: List[Dict]  # one dict per simulation tick for the animator
    final_explanation: str


class Scheduler:
    """
    Time-stepped simulation. Each integer time unit, every busy core executes
    one burst unit of its current process (parallelism across cores).

    New processes are placed on the least-loaded core. Periodically, if one core
    is much busier than others, a waiting process may be moved (migration).
    """

    def __init__(
        self,
        processes: Sequence[Process],
        num_cores: int,
        migration_threshold_ratio: float = 1.35,
    ) -> None:
        self.processes = list(processes)
        self.num_cores = max(1, num_cores)
        self.migration_threshold_ratio = migration_threshold_ratio
        self.cores: List[Core] = [Core(i) for i in range(self.num_cores)]
        self.time = 0
        self.migration_events: List[str] = []
        self._raw_gantt_ticks: List[Tuple[int, int, int]] = []  # (time, core_id, pid)

    # --- public API ---------------------------------------------------------

    def run(self) -> SimulationResult:
        """Run until all work completes; return metrics and visualization data."""
        self.migration_events.clear()
        self._raw_gantt_ticks.clear()
        frames: List[Dict] = []

        safety_cap = 10**7
        steps = 0
        while steps < safety_cap:
            if self._is_system_idle():
                break

            self._handle_arrivals()
            self._migrate_waiting_processes()
            self._dispatch_to_running()

            frames.append(self._build_frame())

            self._execute_one_global_tick()
            self.time += 1
            steps += 1

        makespan = self.time
        gantt_segments = _merge_gantt_ticks(self._raw_gantt_ticks)

        metrics_list = self._compute_process_metrics()
        avg_wait = sum(m.waiting_time for m in metrics_list) / len(metrics_list) if metrics_list else 0.0
        avg_turn = sum(m.turnaround_time for m in metrics_list) / len(metrics_list) if metrics_list else 0.0

        busy_per_core = [0] * self.num_cores
        for pid, cid, st, en in gantt_segments:
            busy_per_core[cid] += en - st
        denom = makespan * self.num_cores if makespan > 0 else 1
        cpu_util = 100.0 * sum(busy_per_core) / denom
        load_fraction = [busy_per_core[i] / makespan if makespan > 0 else 0.0 for i in range(self.num_cores)]

        explanation = self._build_explanation(
            makespan, avg_wait, avg_turn, cpu_util, load_fraction, len(self.migration_events)
        )

        return SimulationResult(
            makespan=makespan,
            num_cores=self.num_cores,
            process_metrics=metrics_list,
            avg_waiting_time=avg_wait,
            avg_turnaround_time=avg_turn,
            cpu_utilization_percent=cpu_util,
            load_per_core=load_fraction,
            gantt_segments=gantt_segments,
            migration_events=list(self.migration_events),
            frames=frames,
            final_explanation=explanation,
        )

    # --- simulation steps ---------------------------------------------------

    def _is_system_idle(self) -> bool:
        if any(not p.is_finished for p in self.processes):
            return False
        for c in self.cores:
            if c.running is not None or c.ready_queue:
                return False
        return True

    def _handle_arrivals(self) -> None:
        arrivals = [p for p in self.processes if p.arrival_time == self.time and not p.is_finished]
        for p in sorted(arrivals, key=lambda x: x.pid):
            idx = self._least_loaded_core_index()
            self.cores[idx].ready_queue.append(p)
            p.assigned_core = idx

    def _least_loaded_core_index(self) -> int:
        loads = [c.total_load() for c in self.cores]
        m = min(loads)
        return min(i for i, v in enumerate(loads) if v == m)

    def _most_loaded_core_index(self) -> int:
        loads = [c.total_load() for c in self.cores]
        m = max(loads)
        return max(i for i, v in enumerate(loads) if v == m)

    def _migrate_waiting_processes(self) -> None:
        """Move one waiting process from an overloaded core to a lighter one."""
        if self.num_cores < 2:
            return

        loads = [c.total_load() for c in self.cores]
        avg = sum(loads) / len(loads)
        if avg == 0:
            return

        src = self._most_loaded_core_index()
        dst = self._least_loaded_core_index()
        if src == dst:
            return

        if not self.cores[src].ready_queue:
            return

        if loads[src] < avg * self.migration_threshold_ratio:
            return
        if loads[dst] * self.migration_threshold_ratio > loads[src]:
            return

        proc = self.cores[src].ready_queue.popleft()
        self.cores[dst].ready_queue.append(proc)
        proc.assigned_core = dst
        msg = (
            f"t={self.time}: migrated process P{proc.pid} "
            f"from Core-{src} → Core-{dst} (balance loads)"
        )
        self.migration_events.append(msg)

    def _dispatch_to_running(self) -> None:
        for c in self.cores:
            if c.running is None and c.ready_queue:
                nxt = c.ready_queue.popleft()
                c.running = nxt
                if nxt.first_start_time is None:
                    nxt.first_start_time = self.time

    def _execute_one_global_tick(self) -> None:
        for c in self.cores:
            if c.running is None:
                continue
            p = c.running
            self._raw_gantt_ticks.append((self.time, c.core_id, p.pid))
            p.remaining_time -= 1
            if p.remaining_time <= 0:
                p.completion_time = self.time + 1
                c.running = None

    def _build_frame(self) -> Dict:
        """Snapshot used by the UI animator for this simulation time."""
        core_rows = []
        for c in self.cores:
            run = c.running
            core_rows.append(
                {
                    "id": c.core_id,
                    "running_pid": run.pid if run else None,
                    "running_remaining": run.remaining_time if run else None,
                    "queue": [p.pid for p in c.ready_queue],
                    "load": c.total_load(),
                }
            )
        return {
            "time": self.time,
            "cores": core_rows,
        }

    def _compute_process_metrics(self) -> List[ProcessMetrics]:
        out: List[ProcessMetrics] = []
        for p in sorted(self.processes, key=lambda x: x.pid):
            ct = p.completion_time
            if ct is None:
                ct = self.time
            ta = ct - p.arrival_time
            wait = ta - p.burst_time
            out.append(
                ProcessMetrics(
                    pid=p.pid,
                    arrival_time=p.arrival_time,
                    burst_time=p.burst_time,
                    completion_time=ct,
                    turnaround_time=ta,
                    waiting_time=max(0, wait),
                )
            )
        return out

    def _build_explanation(
        self,
        makespan: int,
        avg_wait: float,
        avg_turn: float,
        cpu_util: float,
        load_fraction: List[float],
        migrations: int,
    ) -> str:
        bal = (
            "Loads look fairly even across cores."
            if load_fraction and max(load_fraction) - min(load_fraction) < 0.15
            else "Some cores were busier than others; migration tried to rebalance waiting work."
        )
        return (
            f"How the scheduler works:\n"
            f"• Each time step, every core that has a process runs that process for one unit of burst.\n"
            f"• When new work arrives, it joins the core with the smallest backlog (least total remaining burst).\n"
            f"• If one core’s waiting queue is much heavier than another’s, a waiting process may migrate.\n\n"
            f"Why load balancing helps:\n"
            f"• Spreading work avoids one core becoming a bottleneck while others sit idle.\n"
            f"• That usually lowers average waiting time and improves throughput (more work finishes sooner).\n\n"
            f"What the animation shows:\n"
            f"• Moving blocks are processes; each lane is one CPU core.\n"
            f"• The clock is discrete time — like slicing real CPU time into tiny equal slots.\n\n"
            f"This run: makespan={makespan} time units, avg waiting≈{avg_wait:.2f}, "
            f"avg turnaround≈{avg_turn:.2f}, CPU utilization≈{cpu_util:.1f}%.\n"
            f"Migrations: {migrations}. {bal}"
        )


def _merge_gantt_ticks(raw: List[Tuple[int, int, int]]) -> List[Tuple[int, int, int, int]]:
    """Merge consecutive (time, core, pid) rows into Gantt segments (pid, core, start, end)."""
    if not raw:
        return []
    raw = sorted(raw, key=lambda x: (x[0], x[1]))
    out: List[Tuple[int, int, int, int]] = []
    t0, core, pid = raw[0]
    seg_start = t0
    prev_t = t0
    for t, c, p in raw[1:]:
        if c == core and p == pid and t == prev_t + 1:
            prev_t = t
            continue
        out.append((pid, core, seg_start, prev_t + 1))
        seg_start = t
        prev_t = t
        core, pid = c, p
    out.append((pid, core, seg_start, prev_t + 1))
    return out
