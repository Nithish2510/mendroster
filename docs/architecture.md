# Architecture

MendRoster separates local storage, parsing, planning, and reporting. There are no runtime dependencies outside Python's standard library.

## Command path

1. `cli.py` parses the command and opens a SQLite database.
2. `input_data.py` checks JSON fields before data enters storage.
3. `database.py` writes records in transactions or assembles a typed workshop snapshot.
4. `planner.py` considers open work orders, volunteer windows, skill levels, tools, and parts to build an in-memory schedule.
5. `reports.py` renders the same schedule as Markdown, JSON, or CSV.

```mermaid
flowchart LR
  JSON[Volunteer and job JSON] --> INPUT[Validate input]
  INPUT --> SQLITE[(Local SQLite)]
  SQLITE --> SNAPSHOT[Workshop snapshot]
  SNAPSHOT --> PLAN[Constraint-aware planner]
  PLAN --> MARKDOWN[Markdown]
  PLAN --> JSONOUT[JSON]
  PLAN --> CSV[CSV]
  PLAN --> SQLITE
```

## Planning algorithm

The planner sorts open jobs by descending urgency, then shorter duration, then intake order and ID. For each job it checks stock, finds volunteers whose declared skills meet all lead thresholds, then scans start times at the configured increment. A slot is feasible when the required crew fits the full interval, their shift and maximum-minute constraints hold, no crew member overlaps another assignment, and simultaneous use stays within each tool's quantity.

The least-loaded qualified lead is chosen, with a preference for smaller skill-level slack. Helpers are picked from the least-loaded eligible volunteers, giving a small preference to people with partial exposure to a required skill. Parts are consumed only when the repair is scheduled. This produces a deterministic, explainable first-fit schedule. It is not a global optimizer and does not search all possible permutations.

When a job cannot be placed, the planner emits the most relevant blocking condition it observed: missing skill qualification, stock shortage, a tool booked at every feasible time, no overlapping crew window, or no session time remaining.

## Persistence

SQLite stores volunteers, skill levels, open work orders, per-job requirements, inventory, saved plan headers, and assignment explanations. The schema uses foreign keys and basic range constraints. A saved plan records its crew, time, resources, and explanation; it does not lock inventory or change job status. `complete` is a separate explicit action.

## Reproducibility

There is no random behavior. Given the same database, session length, and slot size, the planner returns the same plan. A saved plan ID and database file allow a local organizer to keep a history. The system intentionally does not create cloud sync or volunteer accounts.
