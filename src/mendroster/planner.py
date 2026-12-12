"""Greedy, constraint-aware session planner with explicit unscheduled reasons."""

from __future__ import annotations

from .models import Assignment, SchedulePlan, UnscheduledJob, Volunteer, WorkOrder, Workshop


def _overlap(start: int, end: int, other_start: int, other_end: int) -> bool:
    return start < other_end and other_start < end


def build_plan(workshop: Workshop, session_minutes: int = 360,
               slot_minutes: int = 15) -> SchedulePlan:
    """Place urgent repair jobs into slots while respecting people and stock.

    The highest urgency jobs are considered first. A qualified lead must meet
    every skill threshold; helpers can be learning volunteers. The first
    feasible time slot is selected, with volunteer load and skill slack used
    to choose an explainable crew.
    """
    if isinstance(session_minutes, bool) or not isinstance(session_minutes, int) or session_minutes < 1:
        raise ValueError("session_minutes must be a positive integer")
    if isinstance(slot_minutes, bool) or not isinstance(slot_minutes, int) or slot_minutes < 1:
        raise ValueError("slot_minutes must be a positive integer")
    volunteers = {item.id: item for item in workshop.volunteers}
    names = {item.id: item.name for item in workshop.volunteers}
    loads = {item.id: 0 for item in workshop.volunteers}
    assignments: list[Assignment] = []
    unscheduled: list[UnscheduledJob] = []
    remaining_parts = dict(workshop.parts)

    jobs = sorted(workshop.jobs, key=lambda job: (-job.urgency, job.duration_minutes,
                                                   job.created_order, job.id))
    for job in jobs:
        required_parts = {key: value for key, value in job.parts.items()
                          if remaining_parts.get(key, 0) < value}
        if required_parts:
            details = ", ".join(f"{key} needs {need}, has {remaining_parts.get(key, 0)}"
                                 for key, need in sorted(required_parts.items()))
            unscheduled.append(UnscheduledJob(job.id, job.title, job.urgency,
                f"insufficient parts: {details}"))
            continue

        lead_options = [v for v in workshop.volunteers
            if all(v.skills.get(skill, 0) >= level for skill, level in job.skills.items())]
        if not lead_options:
            missing = ", ".join(f"{skill} level {level}" for skill, level in sorted(job.skills.items()))
            unscheduled.append(UnscheduledJob(job.id, job.title, job.urgency,
                f"no volunteer meets required skills: {missing or 'any workshop skill'}"))
            continue

        tool_inventory_gaps = {key: value for key, value in job.tools.items()
                               if workshop.tools.get(key, 0) < value}
        if tool_inventory_gaps:
            details = ", ".join(f"{key} needs {need}, has {workshop.tools.get(key, 0)}"
                                 for key, need in sorted(tool_inventory_gaps.items()))
            unscheduled.append(UnscheduledJob(job.id, job.title, job.urgency,
                f"insufficient tools in inventory: {details}"))
            continue

        chosen: tuple[int, list[Volunteer]] | None = None
        saw_tool_conflict = False
        saw_too_few_volunteers = False
        saw_available_team = False
        last_start = session_minutes - job.duration_minutes
        for start in range(0, max(-1, last_start) + 1, slot_minutes):
            end = start + job.duration_minutes
            eligible = [v for v in workshop.volunteers
                if v.available_from <= start and v.available_until >= end
                and loads[v.id] + job.duration_minutes <= v.max_minutes
                and not any(a.start < end and start < a.end and v.id in a.crew_ids
                            for a in assignments)]
            eligible_leads = [v for v in eligible if v in lead_options]
            if len(eligible_leads) == 0 or len(eligible) < job.min_helpers:
                if eligible_leads:
                    saw_too_few_volunteers = True
                continue
            saw_available_team = True
            tools_available = True
            for tool_id, amount in job.tools.items():
                concurrent = sum(a.tools_used.get(tool_id, 0) for a in assignments
                    if _overlap(start, end, a.start, a.end))
                if concurrent + amount > workshop.tools.get(tool_id, 0):
                    tools_available = False
                    saw_tool_conflict = True
                    break
            if not tools_available:
                continue

            def lead_score(v: Volunteer) -> tuple[int, int, str]:
                slack = sum(v.skills[skill] - level for skill, level in job.skills.items())
                return loads[v.id], slack, v.id

            lead = min(eligible_leads, key=lead_score)
            helpers = [v for v in eligible if v.id != lead.id]
            # Prefer helpers who can practice one of the needed skills, then
            # balance total minutes so the same volunteer is not always chosen.
            helpers.sort(key=lambda v: (-sum(0 < v.skills.get(skill, 0) < level
                for skill, level in job.skills.items()), loads[v.id], v.id))
            crew = [lead, *helpers[:job.min_helpers - 1]]
            chosen = (start, crew)
            break

        if chosen is None:
            if last_start < 0:
                reason = f"does not fit in the {session_minutes}-minute session"
            elif saw_tool_conflict:
                reason = "required tools are already booked during every feasible slot"
            elif saw_too_few_volunteers or not saw_available_team:
                reason = "qualified volunteers do not have an overlapping available slot or remaining time"
            else:
                reason = "no feasible slot remains after higher-urgency jobs"
            unscheduled.append(UnscheduledJob(job.id, job.title, job.urgency, reason))
            continue

        start, crew = chosen
        end = start + job.duration_minutes
        lead = crew[0]
        skill_text = ", ".join(f"{skill} {lead.skills[skill]}/{level}"
                                for skill, level in sorted(job.skills.items())) or "no special skill"
        helper_names = ", ".join(v.name for v in crew[1:]) or "none required"
        explanation = (f"{lead.name} is the qualified lead ({skill_text}).",
            f"Helpers: {helper_names}.",
            f"All crew members are available from {start} to {end} minutes and within their time limits.",
            "Required tools are available for this time window; required parts are reserved.")
        assignments.append(Assignment(job.id, job.title, job.urgency, start, end, lead.id, lead.name,
            tuple(v.id for v in crew), tuple(v.name for v in crew), dict(job.tools),
            dict(job.parts), explanation))
        for volunteer in crew:
            loads[volunteer.id] += job.duration_minutes
        for part, amount in job.parts.items():
            remaining_parts[part] = remaining_parts.get(part, 0) - amount

    assignments.sort(key=lambda a: (a.start, a.end, a.job_id))
    unscheduled.sort(key=lambda item: (-item.urgency, item.job_id))
    return SchedulePlan(session_minutes, tuple(assignments), tuple(unscheduled), loads,
                        names, len(workshop.jobs))
