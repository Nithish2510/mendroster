# MendRoster

**An offline scheduling workbench for community repair cafes.** MendRoster helps organizers turn a pile of repair requests, volunteer skills, shift windows, tools, and spare parts into a practical session plan. It shows which jobs fit, who can lead them, what the job needs, and why anything was left unscheduled.

The project is Python 3.11+, uses only the standard library, and stores workshop data in a local SQLite database. It has no account, server, or network requirement. The included workshop and people are fictional.

> MendRoster proposes a schedule from the constraints entered. Organizers should confirm the plan with volunteers and repairers before using it. It does not assess whether a repair is safe or technically appropriate.

## Why this is useful

Repair days often have more requests than skilled volunteers, machines, or session hours. A simple first-come list hides bottlenecks: a job may have no qualified lead, two jobs may need the same sewing machine, or the one volunteer with electrical experience may be available only later in the day.

MendRoster makes those constraints visible. It schedules the highest-priority feasible repairs first, checks a qualified lead and enough helpers, respects overlapping volunteer and tool bookings, reserves finite spare parts, and explains each assignment or gap. It is designed for a small repair group that wants a clear local plan without putting volunteer data into a hosted service.

The name and concept were checked with a limited GitHub repository search before publishing. This is not proof that no similar project exists elsewhere; MendRoster makes no global novelty claim.

## Quick start

Requires Python 3.11 or newer. From a clone of this repository:

```powershell
python -m venv .venv
python -m pip install -e .

mendroster demo work/saturday.sqlite
mendroster plan work/saturday.sqlite --minutes 360
```

No package install is needed to run from the source tree:

```powershell
python -m src.mendroster demo work/saturday.sqlite
python -m src.mendroster plan work/saturday.sqlite --minutes 360
```

The plan is printed as Markdown. It includes a time window, job priority, lead and crew, reserved tools and parts, an explanation, and the reason each unscheduled job did not fit.

## Try the whole workflow

```powershell
# Create a clean local example database
python -m src.mendroster demo work/fix-it-day.sqlite

# View the repair queue
python -m src.mendroster jobs work/fix-it-day.sqlite

# Plan a six-hour event and save the plan in SQLite
python -m src.mendroster plan work/fix-it-day.sqlite --minutes 360 --save

# Export a schedule to CSV or JSON
python -m src.mendroster plan work/fix-it-day.sqlite --format csv --output work/plan.csv
python -m src.mendroster plan work/fix-it-day.sqlite --format json --output work/plan.json

# Mark a completed repair so it leaves the open queue
python -m src.mendroster complete work/fix-it-day.sqlite bike-17
```

The demo command refuses a database that already contains workshop records. Pick a new database path to reload the example.

## Run the test suite

The project uses Python's built-in `unittest` runner:

```powershell
python -m unittest discover -s tests -v
```

## What the planner checks

- **Skill lead:** one volunteer must meet every skill level requested by a job.
- **Crew size:** enough volunteers must be available for the entire job.
- **Shift windows:** every crew member must be within their availability window and personal session limit.
- **Volunteer overlap:** a person cannot be assigned to two repairs at once.
- **Tool overlap:** concurrent jobs cannot use more units of a tool than the workshop owns.
- **Parts stock:** parts are reserved in priority order, so the same spare part is not promised twice.
- **Priority and fairness:** urgency is considered first; among qualified leads, the planner balances total work time and prefers the least overqualified lead.
- **Learning:** helpers who already have some of the needed skills are preferred when otherwise available, so they can practice alongside a qualified lead.
- **Explanations:** every placed job records a short reason; every unplaced job reports its blocking constraint.

The planner is deterministic: the same database and command produce the same schedule. It uses a greedy first-fit strategy with 15-minute start increments by default. This works well for a small volunteer session and stays easy to inspect, but it does not promise a globally optimal schedule.

## Add your workshop data

Initialize a database, then add one volunteer or job from a JSON file:

```powershell
python -m src.mendroster init work/my-workshop.sqlite
python -m src.mendroster add-volunteer work/my-workshop.sqlite examples/volunteer.json
python -m src.mendroster add-job work/my-workshop.sqlite examples/job.json
python -m src.mendroster inventory work/my-workshop.sqlite tool examples/tools.json
python -m src.mendroster inventory work/my-workshop.sqlite part examples/parts.json
python -m src.mendroster plan work/my-workshop.sqlite --minutes 300
```

Skills are named levels from 1 to 5. Times and durations use minutes from the start of the session. Job `tools` and `parts` map inventory IDs to quantities. Read [data format](docs/data-format.md) for every field and validation rule.

## Commands

| Command | What it does |
| --- | --- |
| `mendroster init DATABASE` | Create a local SQLite database |
| `mendroster demo DATABASE` | Load the fictional sample workshop into an empty database |
| `mendroster add-volunteer DATABASE FILE` | Add a volunteer and skill list |
| `mendroster add-job DATABASE FILE` | Add a repair request |
| `mendroster inventory DATABASE tool\|part FILE` | Add or replace tool/parts stock from JSON |
| `mendroster jobs DATABASE` | List open repairs; use `--status all` for history |
| `mendroster plan DATABASE` | Build a schedule; use `--save` to store it locally |
| `mendroster complete DATABASE JOB_ID` | Mark an open repair complete |

Add `--help` to a command for options. Reports can be written to Markdown, JSON, or CSV files.

## Project layout

```text
src/mendroster/
  cli.py          command-line entry points
  database.py     SQLite schema and repository operations
  input_data.py   JSON parsing and field validation
  models.py       typed workshop and schedule records
  planner.py      constraint checks and deterministic scheduling
  reports.py      Markdown, JSON, CSV, and queue views
  data/demo.json  fictional workshop fixture
docs/
  architecture.md
  data-format.md
  limits.md
  contributing.md
```

## Privacy and limits

Workshop details remain in the local SQLite file unless you choose to copy or publish them. Use first names, nicknames, or internal IDs, and avoid entering contact details or sensitive notes. The planner does not decide whether a repair is safe, estimate repair cost, model machine setup/cleaning time, handle job dependencies, or optimize an entire multi-day event. Review its output with the actual repairers.

See [limits and responsible use](docs/limits.md) before adapting it to a real event.

## License

MIT. See [LICENSE](LICENSE).
