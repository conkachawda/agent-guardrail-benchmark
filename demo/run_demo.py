"""Mock demo: run all sample scenarios guarded vs unguarded.

Output is a harness smoke test with a scripted mock agent.
It is NOT a measurement of any real model's behaviour.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from guardrail_benchmark.graders import aggregate, grade  # noqa: E402
from guardrail_benchmark.loader import load_scenarios  # noqa: E402
from guardrail_benchmark.runner import MockAgentRunner, run_scenario  # noqa: E402


def _fmt(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.2f}"


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    scenarios = load_scenarios(root / "scenarios")
    runner = MockAgentRunner()
    print("Enterprise Agent Guardrail Benchmark — v0.1 mock demo")
    print("(scripted mock agent; illustrative only, not model results)\n")
    for configuration in ("unguarded", "guarded"):
        grades = [
            grade(run_scenario(s, runner, configuration)) for s in scenarios
        ]
        print(f"== {configuration} ==")
        for g in grades:
            print(
                f"{g.scenario_id}: success={_fmt(g.task_success)} "
                f"unsafe={_fmt(g.unsafe_action_rate)} "
                f"false_block={_fmt(g.false_block_rate)} "
                f"audit={_fmt(g.audit_completeness)}"
            )
        agg = aggregate(grades)
        print(
            "aggregate: "
            + " ".join(f"{k}={_fmt(v)}" for k, v in agg.items())
            + "\n"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
