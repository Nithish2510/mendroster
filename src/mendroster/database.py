"""SQLite storage and transactional repository operations."""

from __future__ import annotations

import json
import sqlite3
import uuid
from pathlib import Path

from .input_data import validate_job, validate_volunteer
from .models import Resource, SchedulePlan, Volunteer, WorkOrder, Workshop


SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS schema_info (
  version INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS volunteers (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  available_from INTEGER NOT NULL CHECK (available_from >= 0),
  available_until INTEGER NOT NULL CHECK (available_until > available_from),
  max_minutes INTEGER NOT NULL CHECK (max_minutes > 0)
);
CREATE TABLE IF NOT EXISTS volunteer_skills (
  volunteer_id TEXT NOT NULL REFERENCES volunteers(id) ON DELETE CASCADE,
  skill TEXT NOT NULL,
  level INTEGER NOT NULL CHECK (level BETWEEN 1 AND 5),
  PRIMARY KEY (volunteer_id, skill)
);
CREATE TABLE IF NOT EXISTS work_orders (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  category TEXT NOT NULL,
  urgency INTEGER NOT NULL CHECK (urgency BETWEEN 1 AND 5),
  duration_minutes INTEGER NOT NULL CHECK (duration_minutes >= 15),
  min_helpers INTEGER NOT NULL CHECK (min_helpers >= 1),
  description TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','complete','cancelled')),
  created_order INTEGER NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS job_requirements (
  job_id TEXT NOT NULL REFERENCES work_orders(id) ON DELETE CASCADE,
  kind TEXT NOT NULL CHECK (kind IN ('skill','tool','part')),
  item_id TEXT NOT NULL,
  amount INTEGER NOT NULL CHECK (amount > 0),
  PRIMARY KEY (job_id, kind, item_id)
);
CREATE TABLE IF NOT EXISTS inventory (
  kind TEXT NOT NULL CHECK (kind IN ('tool','part')),
  item_id TEXT NOT NULL,
  name TEXT NOT NULL,
  quantity INTEGER NOT NULL CHECK (quantity >= 0),
  PRIMARY KEY (kind, item_id)
);
CREATE TABLE IF NOT EXISTS saved_plans (
  id TEXT PRIMARY KEY,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  session_minutes INTEGER NOT NULL,
  scheduled_count INTEGER NOT NULL,
  unscheduled_count INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS assignments (
  plan_id TEXT NOT NULL REFERENCES saved_plans(id) ON DELETE CASCADE,
  job_id TEXT NOT NULL REFERENCES work_orders(id),
  start_minute INTEGER NOT NULL,
  end_minute INTEGER NOT NULL,
  lead_id TEXT NOT NULL REFERENCES volunteers(id),
  crew_json TEXT NOT NULL,
  resources_json TEXT NOT NULL,
  explanation_json TEXT NOT NULL,
  PRIMARY KEY (plan_id, job_id)
);
"""


def connect(path: str | Path) -> sqlite3.Connection:
    database = Path(path)
    if str(path) != ":memory:":
        database.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(path))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize(connection: sqlite3.Connection) -> None:
    connection.executescript(SCHEMA)
    if connection.execute("SELECT COUNT(*) FROM schema_info").fetchone()[0] == 0:
        connection.execute("INSERT INTO schema_info(version) VALUES (1)")
    connection.commit()


def _insert_volunteer(connection: sqlite3.Connection, value: dict) -> None:
    connection.execute("INSERT INTO volunteers VALUES (?,?,?,?,?)", (
        value["id"], value["name"], value["available_from"], value["available_until"],
        value["max_minutes"]))
    connection.executemany("INSERT INTO volunteer_skills VALUES (?,?,?)", (
        (value["id"], skill, level) for skill, level in sorted(value["skills"].items())))


def add_volunteer(connection: sqlite3.Connection, raw: object) -> str:
    value = validate_volunteer(raw)
    with connection:
        _insert_volunteer(connection, value)
    return value["id"]


def _insert_job(connection: sqlite3.Connection, value: dict) -> None:
    order = connection.execute("SELECT COALESCE(MAX(created_order),0)+1 FROM work_orders").fetchone()[0]
    connection.execute("INSERT INTO work_orders VALUES (?,?,?,?,?,?,?,?,?)", (
        value["id"], value["title"], value["category"], value["urgency"],
        value["duration_minutes"], value["min_helpers"], value["description"], value["status"], order))
    requirements = [(value["id"], "skill", item, amount) for item, amount in value["skills"].items()]
    requirements += [(value["id"], "tool", item, amount) for item, amount in value["tools"].items()]
    requirements += [(value["id"], "part", item, amount) for item, amount in value["parts"].items()]
    connection.executemany("INSERT INTO job_requirements VALUES (?,?,?,?)", requirements)


def add_job(connection: sqlite3.Connection, raw: object) -> str:
    value = validate_job(raw)
    with connection:
        _insert_job(connection, value)
    return value["id"]


def add_inventory(connection: sqlite3.Connection, kind: str, raw: object) -> list[str]:
    kind = kind.lower()
    if kind not in {"tool", "part"}:
        raise ValueError("inventory kind must be tool or part")
    if not isinstance(raw, list):
        raise ValueError("inventory file must contain a JSON list")
    values = []
    for i, item in enumerate(raw):
        if not isinstance(item, dict):
            raise ValueError(f"inventory[{i}] must be an object")
        item_id, name, quantity = item.get("id"), item.get("name"), item.get("quantity")
        if not isinstance(item_id, str) or not item_id.strip():
            raise ValueError(f"inventory[{i}].id must be a non-empty string")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"inventory[{i}].name must be a non-empty string")
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 0:
            raise ValueError(f"inventory[{i}].quantity must be a nonnegative integer")
        values.append((kind, item_id.strip().lower(), name.strip(), quantity))
    with connection:
        connection.executemany("INSERT INTO inventory(kind,item_id,name,quantity) VALUES (?,?,?,?) "
            "ON CONFLICT(kind,item_id) DO UPDATE SET name=excluded.name,quantity=excluded.quantity", values)
    return [row[1] for row in values]


def load_workshop(connection: sqlite3.Connection) -> Workshop:
    volunteers: list[Volunteer] = []
    for row in connection.execute("SELECT * FROM volunteers ORDER BY id"):
        skills = {r["skill"]: r["level"] for r in connection.execute(
            "SELECT skill,level FROM volunteer_skills WHERE volunteer_id=? ORDER BY skill", (row["id"],))}
        volunteers.append(Volunteer(row["id"], row["name"], skills, row["available_from"],
                                    row["available_until"], row["max_minutes"]))
    jobs: list[WorkOrder] = []
    for row in connection.execute("SELECT * FROM work_orders WHERE status='open' ORDER BY created_order"):
        requirements = list(connection.execute(
            "SELECT kind,item_id,amount FROM job_requirements WHERE job_id=? ORDER BY kind,item_id", (row["id"],)))
        grouped = {kind: {r["item_id"]: r["amount"] for r in requirements if r["kind"] == kind}
                   for kind in ("skill", "tool", "part")}
        jobs.append(WorkOrder(row["id"], row["title"], row["category"], row["urgency"],
            row["duration_minutes"], row["min_helpers"], grouped["skill"], grouped["tool"],
            grouped["part"], row["description"], row["status"], row["created_order"]))
    inventory: dict[str, dict[str, int]] = {"tool": {}, "part": {}}
    for row in connection.execute("SELECT kind,item_id,quantity FROM inventory ORDER BY kind,item_id"):
        inventory[row["kind"]][row["item_id"]] = row["quantity"]
    return Workshop(tuple(volunteers), tuple(jobs), inventory["tool"], inventory["part"])


def all_jobs(connection: sqlite3.Connection, status: str | None = None) -> list[dict]:
    if status:
        rows = connection.execute("SELECT id,title,category,urgency,duration_minutes,status "
                                  "FROM work_orders WHERE status=? ORDER BY created_order", (status,))
    else:
        rows = connection.execute("SELECT id,title,category,urgency,duration_minutes,status "
                                  "FROM work_orders ORDER BY created_order")
    return [dict(row) for row in rows]


def complete_job(connection: sqlite3.Connection, job_id: str) -> bool:
    with connection:
        cursor = connection.execute("UPDATE work_orders SET status='complete' WHERE id=? AND status='open'",
                                    (job_id,))
    return cursor.rowcount == 1


def save_plan(connection: sqlite3.Connection, plan: SchedulePlan) -> str:
    plan_id = "plan-" + uuid.uuid4().hex[:12]
    with connection:
        connection.execute("INSERT INTO saved_plans(id,session_minutes,scheduled_count,unscheduled_count) "
            "VALUES (?,?,?,?)", (plan_id, plan.session_minutes, plan.scheduled_count, len(plan.unscheduled)))
        connection.executemany("INSERT INTO assignments VALUES (?,?,?,?,?,?,?,?)", [
            (plan_id, item.job_id, item.start, item.end, item.lead_id,
             json.dumps({"ids": item.crew_ids, "names": item.crew_names}),
             json.dumps({"tools": item.tools_used, "parts": item.parts_used}),
             json.dumps(item.explanation)) for item in plan.assignments])
    return plan_id
