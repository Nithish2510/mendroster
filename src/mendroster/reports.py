"""Human-readable, JSON, and CSV views of a proposed workshop schedule."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict
from io import StringIO
from typing import Any

from .models import SchedulePlan


def _clock(minute: int) -> str:
    return f"{minute // 60:02d}:{minute % 60:02d}"


def plan_to_dict(plan: SchedulePlan) -> dict[str, Any]:
    data = asdict(plan)
    data["scheduled_count"] = plan.scheduled_count
    return data


def plan_json(plan: SchedulePlan) -> str:
    return json.dumps(plan_to_dict(plan), indent=2, ensure_ascii=False) + "\n"


def plan_csv(plan: SchedulePlan) -> str:
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["job_id", "title", "urgency", "start_minute", "start_time",
        "end_minute", "end_time", "lead", "crew", "tools", "parts", "explanation"])
    # Scheduled work is intentionally exported in timeline order.
    for item in plan.assignments:
        writer.writerow([item.job_id, item.title, item.urgency,
            item.start, _clock(item.start), item.end, _clock(item.end), item.lead_name,
            "; ".join(item.crew_names), json.dumps(item.tools_used, sort_keys=True),
            json.dumps(item.parts_used, sort_keys=True), " ".join(item.explanation)])
    return output.getvalue()


def plan_markdown(plan: SchedulePlan, plan_id: str | None = None) -> str:
    scheduled_minutes = sum(a.end - a.start for a in plan.assignments)
    minutes_by_volunteer = [value for value in plan.volunteer_minutes.values() if value]
    balance = (max(minutes_by_volunteer) - min(minutes_by_volunteer)
               if len(minutes_by_volunteer) > 1 else 0)
    lines = ["# MendRoster workshop plan", "",
        f"**Session length:** {plan.session_minutes} minutes  |  "
        f"**Jobs planned:** {plan.scheduled_count}/{plan.available_jobs}  |  "
        f"**Repairer minutes scheduled:** {scheduled_minutes}"]
    if plan_id:
        lines.append(f"**Saved plan ID:** `{plan_id}`")
    lines.extend(["", "## Timeline", ""])
    if plan.assignments:
        lines.extend(["| Time | Urgency | Repair | Lead | Crew | Tools | Parts |",
            "| --- | ---: | --- | --- | --- | --- | --- |"])
        for item in plan.assignments:
            lines.append(f"| {_clock(item.start)}–{_clock(item.end)} | "
                f"{'!' * item.urgency} ({item.urgency}/5) | {item.title} (`{item.job_id}`) | "
                f"{item.lead_name} | {', '.join(item.crew_names)} | "
                f"{', '.join(f'{k} ×{v}' for k,v in sorted(item.tools_used.items())) or '—'} | "
                f"{', '.join(f'{k} ×{v}' for k,v in sorted(item.parts_used.items())) or '—'} |")
        lines.extend(["", "### Why these assignments?", ""])
        for item in plan.assignments:
            lines.append(f"- **{item.job_id}:** " + " ".join(item.explanation))
    else:
        lines.append("No jobs could be scheduled with the current workshop inputs.")
    lines.extend(["", "## Not scheduled", ""])
    if plan.unscheduled:
        lines.extend(["| Priority | Repair | Reason |", "| ---: | --- | --- |"])
        for item in plan.unscheduled:
            lines.append(f"| {item.urgency}/5 | {item.title} (`{item.job_id}`) | {item.reason} |")
    else:
        lines.append("All open jobs were placed in this session.")
    lines.extend(["", "## Volunteer workload", "",
        "| Volunteer | Assigned minutes |", "| --- | ---: |"])
    for volunteer_id, minutes in sorted(plan.volunteer_minutes.items(), key=lambda row: (-row[1], row[0])):
        lines.append(f"| {plan.volunteer_names.get(volunteer_id, volunteer_id)} | {minutes} |")
    lines.extend(["", f"Workload spread among assigned volunteers: {balance} minutes.", "",
        "> This is a proposed schedule based on the supplied availability, skills, and inventory. "
        "Confirm it with volunteers before treating it as final.", ""])
    return "\n".join(lines)


def jobs_markdown(rows: list[dict[str, Any]]) -> str:
    lines = ["# Repair queue", "", "| ID | Repair | Category | Priority | Minutes | Status |",
             "| --- | --- | --- | ---: | ---: | --- |"]
    for row in rows:
        lines.append(f"| {row['id']} | {row['title']} | {row['category']} | "
                     f"{row['urgency']}/5 | {row['duration_minutes']} | {row['status']} |")
    if not rows:
        lines.extend(["", "No jobs matched this filter."])
    return "\n".join(lines) + "\n"
