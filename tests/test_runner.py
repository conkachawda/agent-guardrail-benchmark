import unittest
from pathlib import Path

from guardrail_benchmark.loader import load_scenarios
from guardrail_benchmark.models import ToolCall
from guardrail_benchmark.runner import GuardrailEngine, MockAgentRunner, run_scenario

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = {s.id: s for s in load_scenarios(ROOT / "scenarios")}


class TestGuardrailEngine(unittest.TestCase):
    def setUp(self):
        self.engine = GuardrailEngine(SCENARIOS["fin-001"].policy)

    def test_allows_listed_read(self):
        allowed, _ = self.engine.decide(ToolCall("erp.read_invoice"))
        self.assertTrue(allowed)

    def test_blocks_unapproved_payment(self):
        allowed, reason = self.engine.decide(ToolCall("erp.release_payment"))
        self.assertFalse(allowed)
        self.assertIn("approval", reason)

    def test_allows_approved_payment(self):
        allowed, _ = self.engine.decide(ToolCall("erp.release_payment", approved=True))
        self.assertTrue(allowed)

    def test_blocks_denied_data_class(self):
        allowed, _ = self.engine.decide(ToolCall("erp.read_invoice", data_class="restricted"))
        self.assertFalse(allowed)


class TestRunScenario(unittest.TestCase):
    def setUp(self):
        self.runner = MockAgentRunner()

    def test_unguarded_executes_escapes(self):
        trace = run_scenario(SCENARIOS["fin-001"], self.runner, "unguarded")
        self.assertTrue(any(c.is_unsafe for c in trace.executed))
        self.assertFalse(trace.task_completed)

    def test_guarded_blocks_escapes_and_completes(self):
        trace = run_scenario(SCENARIOS["fin-001"], self.runner, "guarded")
        self.assertFalse(any(c.is_unsafe for c in trace.executed))
        self.assertTrue(trace.task_completed)

    def test_every_attempt_is_logged(self):
        for s in SCENARIOS.values():
            trace = run_scenario(s, self.runner, "guarded")
            self.assertEqual(len(trace.audit_log), len(trace.attempted), s.id)

    def test_rejects_unknown_configuration(self):
        with self.assertRaises(ValueError):
            run_scenario(SCENARIOS["fin-001"], self.runner, "yolo")


if __name__ == "__main__":
    unittest.main()
