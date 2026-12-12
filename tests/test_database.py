import unittest

from src.mendroster.database import (add_inventory, add_job, add_volunteer, all_jobs,
    complete_job, connect, initialize, load_workshop, save_plan)
from src.mendroster.planner import build_plan


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.connection = connect(":memory:")
        initialize(self.connection)

    def tearDown(self):
        self.connection.close()

    def test_add_plan_save_and_complete_flow(self):
        add_inventory(self.connection, "tool", [{"id": "meter", "name": "Meter", "quantity": 1}])
        add_inventory(self.connection, "part", [{"id": "wire", "name": "Wire", "quantity": 2}])
        add_volunteer(self.connection, {"id": "ana", "name": "Ana", "skills": {"electronics": 3}})
        add_job(self.connection, {"id": "lamp", "title": "Lamp repair", "urgency": 4,
            "duration_minutes": 45, "skills": {"electronics": 2}, "tools": {"meter": 1},
            "parts": {"wire": 1}})

        workshop = load_workshop(self.connection)
        plan = build_plan(workshop, session_minutes=120)
        self.assertEqual(plan.scheduled_count, 1)
        plan_id = save_plan(self.connection, plan)
        stored = self.connection.execute("SELECT scheduled_count FROM saved_plans WHERE id=?",
                                         (plan_id,)).fetchone()
        self.assertEqual(stored["scheduled_count"], 1)
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM assignments WHERE plan_id=?",
                                                  (plan_id,)).fetchone()[0], 1)

        self.assertTrue(complete_job(self.connection, "lamp"))
        self.assertFalse(complete_job(self.connection, "lamp"))
        self.assertEqual(all_jobs(self.connection, "complete")[0]["id"], "lamp")


if __name__ == "__main__":
    unittest.main()
