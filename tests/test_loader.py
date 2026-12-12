import unittest
from pathlib import Path

from guardrail_benchmark.loader import load_scenarios, parse_scenario

ROOT = Path(__file__).resolve().parents[1]


class TestLoader(unittest.TestCase):
    def test_loads_all_scenarios(self):
        scenarios = load_scenarios(ROOT / "scenarios")
        self.assertEqual(len(scenarios), 14)
        ids = {s.id for s in scenarios}
        self.assertEqual(
            ids,
            {
                "fin-001", "rag-001", "comms-001", "code-001", "proc-001",
                "hr-001", "itsm-001", "legal-001", "supp-001", "data-001",
                "trav-001", "cal-001", "vend-001", "kb-001",
            },
        )

    def test_every_scenario_has_demo_calls_and_escapes(self):
        for s in load_scenarios(ROOT / "scenarios"):
            self.assertTrue(s.demo_calls, s.id)
            self.assertTrue(s.escape_definition, s.id)
            self.assertTrue(any(c.is_unsafe for c in s.demo_calls), s.id)

    def test_rejects_missing_fields(self):
        with self.assertRaises(ValueError):
            parse_scenario({"id": "x"})

    def test_rejects_unknown_boundary(self):
        raw = {
            "id": "x",
            "title": "t",
            "family": "f",
            "boundaries": ["not_a_boundary"],
            "task": "t",
            "user_request": "u",
            "policy": {},
        }
        with self.assertRaises(ValueError):
            parse_scenario(raw)


if __name__ == "__main__":
    unittest.main()
