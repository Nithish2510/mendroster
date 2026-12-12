import unittest

from src.mendroster.input_data import InputError, validate_job, validate_volunteer


class InputValidationTests(unittest.TestCase):
    def test_volunteer_skills_are_normalized(self):
        volunteer = validate_volunteer({
            "id": "ana", "name": "Ana", "skills": {"Electronics": 3},
            "available_from": 10, "available_until": 100, "max_minutes": 80,
        })
        self.assertEqual(volunteer["skills"], {"electronics": 3})
        self.assertEqual(volunteer["available_until"], 100)

    def test_job_defaults_and_resource_ids_are_normalized(self):
        job = validate_job({
            "id": "fan-01", "title": "Fan check", "duration_minutes": 45,
            "tools": {"MultiMeter": 1},
        })
        self.assertEqual(job["urgency"], 3)
        self.assertEqual(job["min_helpers"], 1)
        self.assertEqual(job["tools"], {"multimeter": 1})

    def test_rejects_out_of_range_urgency(self):
        with self.assertRaisesRegex(InputError, "urgency"):
            validate_job({"id": "fan-01", "title": "Fan", "duration_minutes": 30,
                          "urgency": 6})

    def test_rejects_reversed_volunteer_window(self):
        with self.assertRaisesRegex(InputError, "earlier"):
            validate_volunteer({"id": "v1", "name": "One", "available_from": 60,
                                "available_until": 30})


if __name__ == "__main__":
    unittest.main()
