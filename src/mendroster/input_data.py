"""Input file parsing and validation for volunteers, jobs, and demo bundles."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class InputError(ValueError):
    """An input file is malformed or fails a field constraint."""


def _text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise InputError(f"{field} must be a non-empty string")
    return value.strip()


def _integer(value: Any, field: str, minimum: int, maximum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise InputError(f"{field} must be an integer >= {minimum}")
    if maximum is not None and value > maximum:
        raise InputError(f"{field} must be at most {maximum}")
    return value


def _mapping(value: Any, field: str, *, levels: bool = False) -> dict[str, int]:
    if not isinstance(value, dict):
        raise InputError(f"{field} must be an object mapping names to integers")
    result = {}
    for key, count in value.items():
        name = _text(key, f"{field} key")
        result[name.lower()] = _integer(count, f"{field}.{name}", 1, 5 if levels else None)
    return result


def validate_volunteer(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise InputError("volunteer input must be a JSON object")
    start = _integer(data.get("available_from", 0), "available_from", 0)
    end = _integer(data.get("available_until", 360), "available_until", 1)
    if start >= end:
        raise InputError("available_from must be earlier than available_until")
    return {"id": _text(data.get("id"), "id"), "name": _text(data.get("name"), "name"),
        "skills": _mapping(data.get("skills", {}), "skills", levels=True),
        "available_from": start, "available_until": end,
        "max_minutes": _integer(data.get("max_minutes", end - start), "max_minutes", 1)}


def validate_job(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise InputError("job input must be a JSON object")
    status = str(data.get("status", "open")).lower()
    if status not in {"open", "complete", "cancelled"}:
        raise InputError("status must be open, complete, or cancelled")
    return {"id": _text(data.get("id"), "id"), "title": _text(data.get("title"), "title"),
        "category": str(data.get("category", "general")).strip().lower() or "general",
        "urgency": _integer(data.get("urgency", 3), "urgency", 1, 5),
        "duration_minutes": _integer(data.get("duration_minutes"), "duration_minutes", 15),
        "min_helpers": _integer(data.get("min_helpers", 1), "min_helpers", 1, 8),
        "skills": _mapping(data.get("skills", {}), "skills", levels=True),
        "tools": _mapping(data.get("tools", {}), "tools"),
        "parts": _mapping(data.get("parts", {}), "parts"),
        "description": str(data.get("description", "")), "status": status}


def read_json(path: str | Path) -> Any:
    file = Path(path)
    try:
        return json.loads(file.read_text(encoding="utf-8"))
    except OSError as exc:
        raise InputError(f"cannot read {file}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise InputError(f"invalid JSON in {file}:{exc.lineno}:{exc.colno}: {exc.msg}") from exc
