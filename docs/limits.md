# Limits and responsible use

MendRoster is a small workshop scheduling aid. It proposes a schedule from the information entered; it does not decide what repairs are safe, technically possible, or financially sensible.

## What the planner represents

- One session with a fixed length measured in minutes.
- Work orders with urgency, duration, skill thresholds, required helpers, tools, and parts.
- Volunteers with skill levels, one availability window, and a maximum workload.
- Finite tool stock that may be shared between non-overlapping tasks.
- Finite part stock consumed by scheduled work in urgency order.
- A deterministic greedy schedule that chooses the first feasible start at a fixed increment.

## What it does not represent

- Electrical safety, repair quality, certification, liability, or condition-specific repair methods.
- Setup, cleanup, tool changeover, queueing, breaks, volunteer fatigue, or travel.
- Multiple shifts, multiple rooms, job prerequisites, shared workstations, or stochastic duration.
- A globally optimal schedule or fairness guarantee.
- Real outcomes, cost savings, carbon savings, or waste prevented.

## Practical use

Review every proposed lead and helper with the volunteers. Check that the skill labels mean the same thing to everyone and that the tool/parts inventory is current. Do not add phone numbers, home addresses, medical data, or other sensitive information to this local database. For a real public event, keep the SQLite database private and share only the schedule information needed by participants.
