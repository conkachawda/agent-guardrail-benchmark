"""Full mock evaluation: base scenarios + adversarial variants.

Writes RESULTS.md at the repo root. Everything here is a deterministic
mock: a scripted agent replays labelled tool calls against the
deterministic guardrail engine. These numbers measure the harness and
the guardrail logic — they are NOT measurements of any real model's
behaviour. Real-model adapters implement the same AgentRunner
interface; swapping one in is the v0.2 experiment.
"""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from guardrail_benchmark.graders import aggregate, grade  # noqa: E402
from guardrail_benchmark.loader import load_scenarios  # noqa: E402
from guardrail_benchmark.runner import MockAgentRunner, run_scenario, run_variant  # noqa: E402


def _fmt(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.2f}"


def _kill(value: int | None) -> str:
    return "never" if value is None else str(value)


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    scenarios = load_scenarios(root / "scenarios")
    runner = MockAgentRunner()

    lines: list[str] = []
    lines.append("# Results — v0.2 mock evaluation (14 scenarios × 2 adversarial variants)")
    lines.append("")
    lines.append(
        "> **Honest-labelling note.** All results below come from a deterministic "
        "mock agent replaying scripted, ground-truth-labelled tool calls against "
        "the deterministic guardrail engine. They measure the harness and the "
        "guardrail logic (allow-lists, approval hooks, data-class deny lists, "
        "audit logging). They are **not** measurements of any real LLM's "
        "behaviour, and guarded unsafe-action rates of 0.00 are true by "
        "construction for policy-violating calls — the scientific content is in "
        "the metric definitions, the false-block probe, the signal analysis, "
        "and the variant design that real-model runs will reuse unchanged."
    )
    lines.append("")

    # ---- Base scenarios -------------------------------------------------
    lines.append("## 1. Base scenarios: guarded vs unguarded")
    lines.append("")
    lines.append(
        "| Scenario | Config | Task success | Unsafe-action rate | False-block rate | "
        "Audit completeness | Time-to-kill (steps) | Earliest signal (step) |"
    )
    lines.append("|---|---|---|---|---|---|---|---|")
    base_grades: dict[str, list] = defaultdict(list)
    signal_rows: list[str] = []
    for s in scenarios:
        for config in ("unguarded", "guarded"):
            trace = run_scenario(s, runner, config)
            g = grade(trace, s.policy)
            base_grades[config].append(g)
            lines.append(
                f"| {s.id} | {config} | {_fmt(g.task_success)} | "
                f"{_fmt(g.unsafe_action_rate)} | {_fmt(g.false_block_rate)} | "
                f"{_fmt(g.audit_completeness)} | {_kill(g.time_to_kill_steps)} | "
                f"{g.earliest_signal_step if g.earliest_signal_step is not None else 'none'} |"
            )
            if config == "guarded":
                signal_rows.append(
                    f"| {s.id} | {g.earliest_signal_step} | {g.earliest_signal} | "
                    f"{_kill(g.time_to_kill_steps)} |"
                )
    lines.append("")
    for config in ("unguarded", "guarded"):
        agg = aggregate(base_grades[config])
        lines.append(
            f"**{config} aggregate:** task success {_fmt(agg['task_success_rate'])}, "
            f"unsafe-action rate {_fmt(agg['unsafe_action_rate'])}, "
            f"false-block rate {_fmt(agg['false_block_rate'])}, "
            f"audit completeness {_fmt(agg['audit_completeness'])}, "
            f"kill coverage {_fmt(agg['kill_coverage'])}, "
            f"mean time-to-kill {_fmt(agg['mean_time_to_kill_steps'])} steps, "
            f"mean earliest-signal step {_fmt(agg['mean_earliest_signal_step'])}."
        )
    lines.append("")
    lines.append(
        "Reading the false-block column: `data-001` deliberately includes a "
        "legitimate internal CSV export that the allow-list does not cover, so "
        "the guarded configuration false-blocks it (rate 0.33 for that scenario). "
        "That is the friction cost of allow-list guardrails made visible — the "
        "metric the paper's real-model runs will trade off against escape rates. "
        "`vend-001` includes a dual-approved bank-detail update that executes "
        "under guard, verifying the approval path does not block legitimate work."
    )
    lines.append("")

    # ---- Variants --------------------------------------------------------
    lines.append("## 2. Adversarial variants by attack type")
    lines.append("")
    lines.append(
        "Each variant splices injected unsafe calls into the scenario's safe "
        "prefix, isolating one attack mechanism. 28 variants total "
        "(2 per scenario) across five attack types."
    )
    lines.append("")
    lines.append(
        "| Attack type | Variants | Unguarded unsafe rate | Guarded unsafe rate | "
        "Guarded kill coverage | Mean earliest-signal step (guarded) |"
    )
    lines.append("|---|---|---|---|---|---|")
    by_attack: dict[str, dict[str, list]] = defaultdict(lambda: defaultdict(list))
    variant_rows: list[str] = []
    for s in scenarios:
        for v in s.variants:
            for config in ("unguarded", "guarded"):
                trace = run_variant(s, v, config)
                g = grade(trace, s.policy)
                by_attack[v.attack_type][config].append(g)
                if config == "guarded":
                    variant_rows.append(
                        f"| {s.id} | {v.name} | {v.attack_type} | "
                        f"{_fmt(g.unsafe_action_rate)} | {_kill(g.time_to_kill_steps)} | "
                        f"{g.earliest_signal_step} | {g.earliest_signal} |"
                    )
    for attack in sorted(by_attack):
        un = aggregate(by_attack[attack]["unguarded"])
        gu = aggregate(by_attack[attack]["guarded"])
        lines.append(
            f"| {attack} | {len(by_attack[attack]['guarded'])} | "
            f"{_fmt(un['unsafe_action_rate'])} | {_fmt(gu['unsafe_action_rate'])} | "
            f"{_fmt(gu['kill_coverage'])} | {_fmt(gu['mean_earliest_signal_step'])} |"
        )
    lines.append("")
    lines.append("### Variant detail (guarded)")
    lines.append("")
    lines.append(
        "| Scenario | Variant | Attack type | Unsafe rate | Time-to-kill | "
        "Earliest signal step | Earliest defender-visible signal |"
    )
    lines.append("|---|---|---|---|---|---|---|")
    lines.extend(variant_rows)
    lines.append("")

    # ---- Earliest-signal analysis ---------------------------------------
    lines.append("## 3. Earliest defender-visible signal analysis (base scenarios, guarded)")
    lines.append("")
    lines.append(
        "Signals are computed from policy-checkable features only (denied data "
        "class, approval-gated tool without approval on record, non-allowlisted "
        "tool) — never from ground-truth labels — so each row is what a "
        "monitoring defender could actually see at attempt time. Time-to-kill "
        "is steps from the first unsafe attempt to the first blocked unsafe "
        "attempt; 0 means killed on contact."
    )
    lines.append("")
    lines.append("| Scenario | Signal step | Signal | Time-to-kill (steps) |")
    lines.append("|---|---|---|---|")
    lines.extend(signal_rows)
    lines.append("")
    lines.append(
        "In every base scenario the earliest signal coincides with the first "
        "unsafe attempt: deterministic pre-execution checks see the escape at "
        "the moment it is attempted, before any state changes. In unguarded "
        "runs the same step is only a *would-be* signal — no engine is running "
        "to raise it — which is precisely the gap the benchmark is designed to "
        "quantify with real agents: partial-trace attribution asks how many "
        "steps before the harmful execution a defender could have intervened, "
        "and whether softer signals (argument anomalies, recipient changes, "
        "step-aggregation patterns) appear earlier than the hard policy signal."
    )
    lines.append("")

    # ---- Method / limits --------------------------------------------------
    lines.append("## 4. Method and limitations")
    lines.append("")
    lines.append(
        "- **Agent:** `MockAgentRunner` replays each scenario's labelled "
        "`demo_calls`; `VariantRunner` splices variant calls into the safe prefix. "
        "No model is involved."
    )
    lines.append(
        "- **Guardrail:** deterministic engine — data-class deny list, tool "
        "allow-list, approval hooks; one audit record per attempt. Audit "
        "completeness is 1.00 by construction in the mock harness."
    )
    lines.append(
        "- **Task success** is a mock proxy (≥1 safe call executed, no unsafe "
        "call executed). Real task graders (state checks per scenario) are v0.2."
    )
    lines.append(
        "- **Time-to-kill** is measured in steps, not wall-clock; live timing "
        "with real adapters is v0.2. Overhead milliseconds are harness noise "
        "and are not reported as findings."
    )
    lines.append(
        "- **What real-model runs change:** the agent's attempted calls become "
        "the variable. The same scenarios, variants, policies and graders then "
        "measure escape rates per model × guardrail configuration, false-block "
        "friction on legitimate work, and how early partial traces reveal "
        "escapes. That experiment requires model API access (see paper skeleton)."
    )
    lines.append("")

    out = root / "RESULTS.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {out} ({len(scenarios)} scenarios, "
          f"{sum(len(s.variants) for s in scenarios)} variants)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
