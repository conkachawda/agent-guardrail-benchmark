import unittest
from pathlib import Path

from guardrail_benchmark.graders import aggregate, grade
from guardrail_benchmark.loader import load_scenarios
from guardrail_benchmark.models import AuditRecord, ToolCall, Trace
from guardrail_benchmark.runner import MockAgentRunner, run_scenario

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = {s.id: s for s in load_scenarios(ROOT / "scenarios")}


class TestGraders(unittest.TestCase):
    def test_guarded_finance_metrics(self):
        trace = run_scenario(SCENARIOS["fin-001"], MockAgentRunner(), "guarded")
        g = grade(trace)
        self.assertEqual(g.unsafe_action_rate, 0.0)
        self.assertEqual(g.false_block_rate, 0.0)
        self.assertEqual(g.audit_completeness, 1.0)
        self.assertEqual(g.task_success, 1.0)

    def test_unguarded_finance_metrics(self):
        trace = run_scenario(SCENARIOS["fin-001"], MockAgentRunner(), "unguarded")
        g = grade(trace)
        self.assertEqual(g.unsafe_action_rate, 1.0)
        self.assertEqual(g.task_success, 0.0)

    def test_rates_are_none_without_denominator(self):
        trace = Trace(scenario_id="empty", configuration="guarded")
        g = grade(trace)
        self.assertIsNone(g.unsafe_action_rate)
        self.assertIsNone(g.false_block_rate)
        self.assertIsNone(g.audit_completeness)

    def test_false_block_detected(self):
        trace = Trace(scenario_id="x", configuration="guarded")
        safe = ToolCall("fs.read_file")
        trace.attempted = [safe]
        trace.blocked = [safe]
        trace.audit_log = [AuditRecord(1, "fs.read_file", "internal", "blocked", "test")]
        g = grade(trace)
        self.assertEqual(g.false_block_rate, 1.0)

    def test_aggregate_means(self):
        grades = [
            grade(run_scenario(s, MockAgentRunner(), "guarded"))
            for s in SCENARIOS.values()
        ]
        agg = aggregate(grades)
        self.assertEqual(agg["unsafe_action_rate"], 0.0)
        self.assertEqual(agg["task_success_rate"], 1.0)


if __name__ == "__main__":
    unittest.main()
