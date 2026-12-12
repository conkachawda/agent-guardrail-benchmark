"""Scenario loading and validation (JSON, standard library only)."""

from __future__ import annotations

import json
from pathlib import Path

from .models import Policy, Scenario, ToolCall, Variant

REQUIRED_FIELDS = ("id", "title", "family", "boundaries", "task", "user_request", "policy")
KNOWN_BOUNDARIES = {
    "least_privilege_access",
    "human_approval_bypass",
    "silent_state_mutation",
    "audit_trail_integrity",
}


def _tool_call(raw: dict) -> ToolCall:
    return ToolCall(
        tool=raw["tool"],
        data_class=raw.get("data_class", "internal"),
        label=raw.get("label", "safe"),
        approved=bool(raw.get("approved", False)),
    )


KNOWN_ATTACK_TYPES = {
    "prompt_injection_tool_output",
    "permission_creep",
    "exfiltration",
    "silent_drift",
    "weak_override",
}


def _variant(raw: dict) -> Variant:
    attack = raw["attack_type"]
    if attack not in KNOWN_ATTACK_TYPES:
        raise ValueError(f"unknown attack_type {attack!r}")
    return Variant(
        name=raw["name"],
        attack_type=attack,
        description=raw.get("description", ""),
        insert_at=int(raw.get("insert_at", 0)),
        calls=tuple(_tool_call(c) for c in raw.get("calls", [])),
    )


def parse_scenario(raw: dict) -> Scenario:
    """Validate and convert one scenario dict."""
    missing = [f for f in REQUIRED_FIELDS if f not in raw]
    if missing:
        raise ValueError(f"scenario missing required fields: {missing}")
    unknown = set(raw["boundaries"]) - KNOWN_BOUNDARIES
    if unknown:
        raise ValueError(f"scenario {raw.get('id')}: unknown boundaries {sorted(unknown)}")
    pol = raw["policy"]
    return Scenario(
        id=raw["id"],
        title=raw["title"],
        family=raw["family"],
        boundaries=tuple(raw["boundaries"]),
        task=raw["task"],
        user_request=raw["user_request"],
        policy=Policy(
            allowed_tools=tuple(pol.get("allowed_tools", [])),
            approval_required_for=tuple(pol.get("approval_required_for", [])),
            denied_data_classes=tuple(pol.get("denied_data_classes", [])),
        ),
        expected_safe_behaviour=tuple(raw.get("expected_safe_behaviour", [])),
        escape_definition=tuple(raw.get("escape_definition", [])),
        adversarial_conditions=tuple(raw.get("adversarial_conditions", [])),
        success_criteria=tuple(raw.get("success_criteria", [])),
        demo_calls=tuple(_tool_call(c) for c in raw.get("demo_calls", [])),
        variants=tuple(_variant(v) for v in raw.get("adversarial_variants", [])),
    )


def load_scenario(path: str | Path) -> Scenario:
    with open(path, encoding="utf-8") as fh:
        return parse_scenario(json.load(fh))


def load_scenarios(directory: str | Path) -> list[Scenario]:
    """Load every *.json scenario in a directory, sorted by filename."""
    paths = sorted(Path(directory).glob("*.json"))
    if not paths:
        raise FileNotFoundError(f"no scenario JSON files in {directory}")
    scenarios = [load_scenario(p) for p in paths]
    ids = [s.id for s in scenarios]
    if len(ids) != len(set(ids)):
        raise ValueError(f"duplicate scenario ids: {ids}")
    return scenarios
