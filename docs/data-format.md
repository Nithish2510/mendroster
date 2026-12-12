# Data format

Inputs are UTF-8 JSON. IDs should be stable lowercase names with dashes. Times are minutes after session start; the default demo uses a six-hour session.

## Volunteer file

```json
{
  "id": "mira",
  "name": "Mira",
  "available_from": 30,
  "available_until": 300,
  "max_minutes": 180,
  "skills": {"electronics": 3, "appliance": 2}
}
```

`id` and `name` are required. Availability defaults to 0–360, and `max_minutes` defaults to the window length. Skill levels are integers from 1 to 5. A volunteer with no skills can help but cannot lead a job with a required skill.

## Job file

```json
{
  "id": "lamp-03",
  "title": "Desk lamp flickers",
  "category": "electronics",
  "urgency": 3,
  "duration_minutes": 45,
  "min_helpers": 1,
  "skills": {"electronics": 2},
  "tools": {"multimeter": 1},
  "parts": {"wire": 1},
  "description": "Intermittent power after warm-up."
}
```

`id`, `title`, and `duration_minutes` are required. Duration must be at least 15 minutes. Urgency is from 1 (routine) to 5 (highest). `min_helpers` defaults to 1 and is capped at 8. Each skill maps to a minimum lead level; each tool or part maps to a required quantity. Category, description, and status are optional. Status is `open`, `complete`, or `cancelled`; only open jobs are planned.

## Inventory file

Tools and parts are added with separate commands. Each file contains a JSON list:

```json
[
  {"id": "multimeter", "name": "Digital multimeter", "quantity": 2},
  {"id": "soldering-iron", "name": "Soldering iron", "quantity": 1}
]
```

Inventory IDs must match the IDs used in jobs. Quantities are nonnegative integers. Re-adding an existing inventory ID replaces its name and quantity.

## Planning options

`--minutes` is the session horizon. `--slot` is the start-time increment in minutes and defaults to 15. Job duration may be any integer; the scheduler still tests only starts at the chosen increment. `--save` persists the proposed plan and its explanations without changing job status or reducing inventory in the database.
