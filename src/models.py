"""
Core data structures for the load-balancing simulation.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Deque, List, Optional


@dataclass
class Process:
    """A single CPU-bound task (process) with arrival and burst characteristics."""

    pid: int
    arrival_time: int
    burst_time: int
    remaining_time: int = field(init=False)
    completion_time: Optional[int] = None
    first_start_time: Optional[int] = None  # when execution first begins (for response/wait metrics)
    assigned_core: Optional[int] = None

    def __post_init__(self) -> None:
        self.remaining_time = self.burst_time

    @property
    def is_finished(self) -> bool:
        return self.remaining_time <= 0

    def remaining_work(self) -> int:
        """Burst work still left (used for load balancing)."""
        return max(0, self.remaining_time)


@dataclass
class Core:
    """One CPU core with a ready queue and at most one running process."""

    core_id: int
    ready_queue: Deque[Process] = field(default_factory=deque)
    running: Optional[Process] = None

    def total_load(self) -> int:
        """Approximate load: sum of remaining burst for queued + running work."""
        load = sum(p.remaining_work() for p in self.ready_queue)
        if self.running is not None:
            load += self.running.remaining_work()
        return load
