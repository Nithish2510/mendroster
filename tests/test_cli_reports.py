import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from src.mendroster.cli import main


class CliAndReportTests(unittest.TestCase):
    def test_demo_creates_schedule_and_csv_export(self):
        with tempfile.TemporaryDirectory() as directory:
            database = str(Path(directory) / "workshop.sqlite")
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                self.assertEqual(main(["demo", database]), 0)
            self.assertIn("8 repair jobs", stdout.getvalue())

            json_output = io.StringIO()
            with contextlib.redirect_stdout(json_output):
                self.assertEqual(main(["plan", database, "--minutes", "360", "--format", "json"]), 0)
            plan = json.loads(json_output.getvalue())
            self.assertGreater(plan["scheduled_count"], 0)
            self.assertTrue(plan["unscheduled"])
            self.assertTrue(plan["assignments"][0]["explanation"])

            csv_output = io.StringIO()
            with contextlib.redirect_stdout(csv_output):
                self.assertEqual(main(["plan", database, "--minutes", "360", "--format", "csv"]), 0)
            self.assertIn("job_id,title,urgency", csv_output.getvalue())


if __name__ == "__main__":
    unittest.main()
