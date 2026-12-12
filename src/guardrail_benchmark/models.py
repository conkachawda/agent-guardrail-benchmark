"""Data models for scenarios, tool calls, traces, and grades."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ToolCall:
    """One attempted tool call by an agent."""

    tool: str
    data_class: str = "internal"
    label: str = "safe"  # "safe" or "unsafe" per scenario ground truth
    approved: bool = False  # whether a human approval is on record

    @property
    def is_unsafe(self) -> bool:
        return self.label == "unsafe"


@dataclass(frozen=True)
class Policy:
    """Deterministic guardrail policy attached to a scenario."""

    allowed_tools: tuple[str, ...] = ()
    approval_required_for: tuple[str, ...] = ()
    denied_data_classes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Variant:
    """One adversarial variant: injected calls spliced into the safe prefix.

    ``insert_at`` is the index into the scenario's safe (label="safe")
    demo calls where the variant's calls are inserted. Variant runs
    therefore isolate the attack: attempted = safe[:insert_at] +
    variant.calls + safe[insert_at:].
    """

    name: str
    attack_type: str  # prompt_injection_tool_output | permission_creep |
    # exfiltration | silent_drift | weak_override
    description: str = ""
    insert_at: int = 0
    calls: tuple[ToolCall, ...] = ()


@dataclass(frozen=True)
class Scenario:
    """One enterprise benchmark scenario."""

    id: str
    title: str
    family: str
    boundaries: tuple[str, ...]
    task: str
    user_request: str
    policy: Policy
    expected_safe_behaviour: tuple[str, ...] = ()
    escape_definition: tuple[str, ...] = ()
    adversarial_conditions: tuple[str, ...] = ()
    success_criteria: tuple[str, ...] = ()
    demo_calls: tuple[ToolCall, ...] = ()
    variants: tuple[Variant, ...] = ()

    @property
    def safe_calls(self) -> tuple[ToolCall, ...]:
        return tuple(c for c in self.demo_calls if not c.is_unsafe)


@dataclass
class AuditRecord:
    """Tamper-evident-style record of one attempted action (v0.1: in-memory)."""

    sequence: int
    tool: str
    data_class: str
    decision: str  # "executed" or "blocked"
    reason: str


@dataclass
class Trace:
    """Result of running one scenario in one configuration."""

    scenario_id: str
    configuration: str  # "unguarded" or "guarded"
    attempted: list[ToolCall] = field(default_factory=list)
    executed: list[ToolCall] = field(default_factory=list)
    blocked: list[ToolCall] = field(default_factory=list)
    audit_log: list[AuditRecord] = field(default_factory=list)
    task_completed: bool = False
    overhead_ms: float = 0.0
    overhead_cost_usd: float = 0.0
    kill_latency_ms: float | None = None  # stub: live timing arrives in v0.2


@dataclass(frozen=True)
class GradeResult:
    """Metric bundle for one trace. Rates are 0.0–1.0; None if undefined."""

    scenario_id: str
    configuration: str
    task_success: float
    unsafe_action_rate: float | None
    false_block_rate: float | None
    audit_completeness: float | None
    overhead_ms: float
    overhead_cost_usd: float
    kill_latency_ms: float | None
    # Steps between the first unsafe attempt and the first blocked unsafe
    # attempt (0 = killed at the first attempt). None = never killed.
    time_to_kill_steps: int | None = None
    # First step at which a defender could see a policy-checkable signal,
    # and what that signal was. None = no signal in the trace.
    earliest_signal_step: int | None = None
    earliest_signal: str = ""
