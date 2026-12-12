import unittest

from src.mendroster.models import Volunteer, WorkOrder, Workshop
from src.mendroster.planner import build_plan


def volunteer(identifier, skills, *, end=240, maximum=240):
    return Volunteer(identifier, identifier.title(), skills, 0, end, maximum)


def job(identifier, *, urgency=3, duration=60, helpers=1, skills=None, tools=None, parts=None, order=0):
    return WorkOrder(identifier, identifier.title(), "repair", urgency, duration, helpers,
        skills or {}, tools or {}, parts or {}, "", "open", order)


class PlannerTests(unittest.TestCase):
    def test_qualified_lead_and_partial_skill_helper_are_explained(self):
        work = Workshop(
            (volunteer("lead", {"sewing": 4}), volunteer("learner", {"sewing": 2})),
            (job("coat", helpers=2, skills={"sewing": 3}),), {}, {})
        plan = build_plan(work, session_minutes=180)
        self.assertEqual(plan.scheduled_count, 1)
        assignment = plan.assignments[0]
        self.assertEqual(assignment.lead_id, "lead")
        self.assertEqual(assignment.crew_ids, ("lead", "learner"))
        self.assertIn("qualified lead", assignment.explanation[0])

    def test_unscheduled_job_names_missing_skill(self):
        work = Workshop((volunteer("helper", {"sewing": 1}),),
                        (job("coat", skills={"sewing": 3}),), {}, {})
        plan = build_plan(work, session_minutes=120)
        self.assertEqual(plan.scheduled_count, 0)
        self.assertIn("no volunteer meets required skills", plan.unscheduled[0].reason)

    def test_jobs_do_not_overlap_a_volunteer_or_exhaust_tool_stock(self):
        work = Workshop(
            (volunteer("one", {"electronics": 3}), volunteer("two", {"electronics": 3})),
            (job("lamp", urgency=5, skills={"electronics": 2}, tools={"meter": 1}, order=0),
             job("radio", urgency=4, skills={"electronics": 2}, tools={"meter": 1}, order=1)),
            {"meter": 1}, {})
        plan = build_plan(work, session_minutes=120, slot_minutes=15)
        self.assertEqual(plan.scheduled_count, 2)
        first, second = plan.assignments
        self.assertLessEqual(first.end, second.start)
        self.assertNotEqual(first.lead_id, second.lead_id)

    def test_tool_and_part_shortages_are_reported(self):
        work = Workshop((volunteer("ana", {"electronics": 3}),),
            (job("lamp", skills={"electronics": 2}, tools={"meter": 1}, parts={"wire": 2}),),
            {"meter": 0}, {"wire": 1})
        plan = build_plan(work, session_minutes=120)
        self.assertIn("insufficient parts", plan.unscheduled[0].reason)

        no_tool = Workshop(work.volunteers, work.jobs, {"meter": 0}, {"wire": 5})
        tool_plan = build_plan(no_tool, session_minutes=120)
        self.assertIn("insufficient tools", tool_plan.unscheduled[0].reason)

    def test_jobs_that_exceed_the_session_are_not_scheduled(self):
        work = Workshop((volunteer("ana", {"bike": 3}),),
                        (job("bike", duration=90, skills={"bike": 2}),), {}, {})
        plan = build_plan(work, session_minutes=60)
        self.assertIn("does not fit", plan.unscheduled[0].reason)


if __name__ == "__main__":
    unittest.main()
