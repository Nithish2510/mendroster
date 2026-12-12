"""MendRoster command-line interface."""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from . import __version__
from .database import (add_inventory, add_job, add_volunteer, all_jobs,
                       complete_job, connect, initialize, load_workshop, save_plan)
from .input_data import InputError, read_json
from .planner import build_plan
from .reports import jobs_markdown, plan_csv, plan_json, plan_markdown


DATA_DIR = Path(__file__).parent / "data"


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


def _database(path: str) -> sqlite3.Connection:
    connection = connect(path)
    initialize(connection)
    return connection


def _write(content: str, path: str | None) -> None:
    if path:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(content, encoding="utf-8", newline="")
        print(f"Wrote {output}", file=sys.stderr)
    else:
        sys.stdout.write(content)


def _init(args: argparse.Namespace) -> int:
    with closing(_database(args.database)):
        pass
    print(f"Initialized MendRoster database: {args.database}")
    return 0


def _demo(args: argparse.Namespace) -> int:
    data = read_json(DATA_DIR / "demo.json")
    with closing(_database(args.database)) as connection:
        counts = (connection.execute("SELECT COUNT(*) FROM volunteers").fetchone()[0],
                  connection.execute("SELECT COUNT(*) FROM work_orders").fetchone()[0],
                  connection.execute("SELECT COUNT(*) FROM inventory").fetchone()[0])
        if any(counts):
            raise ValueError("demo requires an empty database; choose a new database path")
        add_inventory(connection, "tool", data["tools"])
        add_inventory(connection, "part", data["parts"])
        for volunteer in data["volunteers"]:
            add_volunteer(connection, volunteer)
        for job in data["jobs"]:
            add_job(connection, job)
    print(f"Loaded {data['name']} into {args.database}")
    print(f"  {len(data['volunteers'])} volunteers, {len(data['jobs'])} repair jobs, "
          f"{len(data['tools'])} tool types, {len(data['parts'])} part types")
    return 0


def _add_volunteer(args: argparse.Namespace) -> int:
    data = read_json(args.file)
    with closing(_database(args.database)) as connection:
        identifier = add_volunteer(connection, data)
    print(f"Added volunteer {identifier}")
    return 0


def _add_job(args: argparse.Namespace) -> int:
    data = read_json(args.file)
    with closing(_database(args.database)) as connection:
        identifier = add_job(connection, data)
    print(f"Added job {identifier}")
    return 0


def _inventory(args: argparse.Namespace) -> int:
    data = read_json(args.file)
    with closing(_database(args.database)) as connection:
        ids = add_inventory(connection, args.kind, data)
    print(f"Saved {len(ids)} {args.kind} inventory item(s)")
    return 0


def _jobs(args: argparse.Namespace) -> int:
    status = None if args.status == "all" else args.status
    with closing(_database(args.database)) as connection:
        rows = all_jobs(connection, status)
    _write(jobs_markdown(rows), args.output)
    return 0


def _plan(args: argparse.Namespace) -> int:
    with closing(_database(args.database)) as connection:
        plan = build_plan(load_workshop(connection), args.minutes, args.slot)
        plan_id = save_plan(connection, plan) if args.save else None
    if args.format == "json":
        content = plan_json(plan)
    elif args.format == "csv":
        content = plan_csv(plan)
    else:
        content = plan_markdown(plan, plan_id)
    _write(content, args.output)
    if plan_id:
        print(f"Saved plan: {plan_id}", file=sys.stderr)
    return 0


def _complete(args: argparse.Namespace) -> int:
    with closing(_database(args.database)) as connection:
        changed = complete_job(connection, args.job_id)
    if not changed:
        raise ValueError(f"open job not found: {args.job_id}")
    print(f"Marked {args.job_id} complete")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mendroster",
        description="Build explainable schedules for community repair workshops.")
    parser.add_argument("--version", action="version", version=f"MendRoster {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    init = commands.add_parser("init", help="create a local SQLite workshop database")
    init.add_argument("database")
    init.set_defaults(handler=_init)

    demo = commands.add_parser("demo", help="load the fictional repair-cafe example")
    demo.add_argument("database")
    demo.set_defaults(handler=_demo)

    volunteer = commands.add_parser("add-volunteer", help="add one volunteer from a JSON file")
    volunteer.add_argument("database")
    volunteer.add_argument("file")
    volunteer.set_defaults(handler=_add_volunteer)

    job = commands.add_parser("add-job", help="add one repair job from a JSON file")
    job.add_argument("database")
    job.add_argument("file")
    job.set_defaults(handler=_add_job)

    inventory = commands.add_parser("inventory", help="add or replace tools/parts from a JSON list")
    inventory.add_argument("database")
    inventory.add_argument("kind", choices=("tool", "part"))
    inventory.add_argument("file")
    inventory.set_defaults(handler=_inventory)

    jobs = commands.add_parser("jobs", help="view the repair queue")
    jobs.add_argument("database")
    jobs.add_argument("--status", choices=("open", "complete", "cancelled", "all"), default="open")
    jobs.add_argument("--output")
    jobs.set_defaults(handler=_jobs)

    plan = commands.add_parser("plan", help="create a resource-aware session schedule")
    plan.add_argument("database")
    plan.add_argument("--minutes", type=int, default=360, help="total workshop session length")
    plan.add_argument("--slot", type=int, default=15, help="candidate start-time increment")
    plan.add_argument("--save", action="store_true", help="save the plan and assignments in SQLite")
    plan.add_argument("--format", choices=("markdown", "json", "csv"), default="markdown")
    plan.add_argument("--output", help="report path; defaults to stdout")
    plan.set_defaults(handler=_plan)

    complete = commands.add_parser("complete", help="mark a repair job as complete")
    complete.add_argument("database")
    complete.add_argument("job_id")
    complete.set_defaults(handler=_complete)
    return parser


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except (InputError, sqlite3.Error, ValueError, OSError, KeyError) as exc:
        print(f"mendroster: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
