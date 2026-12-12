"""Typed records shared by the MendRoster importer, planner, and reports."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Volunteer:
    id: str
    name: str
    skills: dict[str, int]
    available_from: int
    available_until: int
    max_minutes: int


@dataclass(frozen=True)
class WorkOrder:
    id: str
    title: str
    category: str
    urgency: int
    duration_minutes: int
    min_helpers: int
    skills: dict[str, int]
    tools: dict[str, int]
    parts: dict[str, int]
    description: str = ""
    status: str = "open"
    created_order: int = 0


@dataclass(frozen=True)
class Resource:
    id: str
    name: str
    quantity: int


@dataclass(frozen=True)
class Workshop:
    volunteers: tuple[Volunteer, ...]
    jobs: tuple[WorkOrder, ...]
    tools: dict[str, int]
    parts: dict[str, int]


@dataclass(frozen=True)
class Assignment:
    job_id: str
    title: str
    urgency: int
    start: int
    end: int
    lead_id: str
    lead_name: str
    crew_ids: tuple[str, ...]
    crew_names: tuple[str, ...]
    tools_used: dict[str, int]
    parts_used: dict[str, int]
    explanation: tuple[str, ...]


@dataclass(frozen=True)
class UnscheduledJob:
    job_id: str
    title: str
    urgency: int
    reason: str


@dataclass(frozen=True)
class SchedulePlan:
    session_minutes: int
    assignments: tuple[Assignment, ...]
    unscheduled: tuple[UnscheduledJob, ...]
    volunteer_minutes: dict[str, int]
    volunteer_names: dict[str, str]
    available_jobs: int
    resource_warnings: tuple[str, ...] = field(default_factory=tuple)

    @property
    def scheduled_count(self) -> int:
        return len(self.assignments)
