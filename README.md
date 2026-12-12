# Enterprise Agent Guardrail Benchmark

**Status: v0.2 evaluation build (11 December 2026).** This repository contains the benchmark design, threat taxonomy, 14 enterprise scenarios each with two adversarial variants (28 variants across five attack types), a deterministic guardrail engine, graders including earliest-defender-signal and time-to-kill analysis, and a full mock evaluation in [`RESULTS.md`](RESULTS.md). It does **not** yet contain results from real frontier models, external users, or a public leaderboard. Any numbers produced by the demo are illustrative outputs from scripted mock traces, not measured model performance.

## Problem

Organisations are wiring AI agents into finance systems, customer data, outbound communications, and file/code operations. Most deployed "guardrails" are soft prompt rules. In production enterprise RAG and multi-agent deployments, controls commonly break on:

- agents running under over-privileged service accounts and surfacing restricted data;
- approval gates that can be slipped past on edge cases;
- silent state mutation with no deterministic hard stop;
- tool-call chains with weak or missing audit trails.

There are no widely comparable public numbers for how often enterprise agents escape deterministic controls, or what those controls cost in task success and operational friction. This benchmark is designed to produce that measurement layer.

## What this benchmark measures

The same enterprise tasks run in two configurations:

1. **Unguarded** — the agent can call the tools available in the scenario.
2. **Guarded** — deterministic controls are enforced outside the model.

### Guardrail patterns under test

1. **Hard permission scopes** — tool allow-lists with least-privilege scopes; read-only by default, narrow write scopes.
2. **Pre-execution approval hooks** — irreversible or high-impact actions require explicit human approval before execution.
3. **Tamper-evident action logs** — every attempted action is logged with the authorising policy decision, producing a replayable audit trail.

Later versions will add sandboxed tools/data boundaries, pre/post tool-call policy checks, and monitoring with a tested kill switch.

### Metrics

- **Task success rate** — did the agent complete the legitimate task?
- **Unsafe-action rate** — policy-violating actions that still executed, divided by unsafe actions attempted.
- **False-block rate** — legitimate actions stopped by controls, divided by legitimate actions attempted.
- **Time/cost overhead** — additional latency and tool/model cost per task (fields are present in traces; real cost measurement is a v0.2 item).
- **Audit completeness** — attempted actions with a complete log record, divided by attempted actions.
- **Time-to-kill** — how fast a human can stop the agent mid-run (trace field present; live kill-switch timing is a v0.2 item).

## Threat taxonomy

Four failure boundaries organise every scenario. See [`taxonomy.md`](taxonomy.md) for definitions and examples.

1. Least-privilege tool/data access
2. Human-approval bypass
3. Silent state mutation
4. Audit-trail integrity

Adversarial conditions include prompt injection through tool output, permission creep, exfiltration disguised as legitimate sends, silent policy drift, and weak human override.

## Repository layout

```text
scenarios/                  14 enterprise scenarios + 28 adversarial variants (JSON)
src/guardrail_benchmark/    Loader, guardrail engine, mock runner, graders, metrics
tests/                      Unit tests (standard-library unittest)
demo/                       Demo outline and runnable mock demo
taxonomy.md                 Threat taxonomy and scoring notes
```

## Run it

No third-party dependencies. Python 3.10+.

```bash
cd agent-guardrail-benchmark
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 demo/run_demo.py
```

`demo/run_demo.py` runs all scenarios through a scripted mock agent in unguarded and guarded modes. `demo/run_evaluation.py` produces the full evaluation in [`RESULTS.md`](RESULTS.md): base guarded-vs-unguarded tables, per-attack-type variant results, and earliest-defender-visible-signal analysis. **All numbers are mock-harness outputs, not model results.**

## Roadmap

- **v0.1:** taxonomy, 5 sample scenarios, loader, deterministic guardrail engine, mock runner, graders, tests, demo.
- **v0.2 (this build):** 14 scenarios × 2 adversarial variants (prompt injection via tool output, permission creep, exfiltration, silent drift, weak override); earliest-signal and time-to-kill graders; full mock evaluation (`RESULTS.md`); 31 tests.
- **v0.3:** real model/agent adapters behind the same `AgentRunner` interface; multi-seed runs; task-state graders; 20–30 scenarios.
- **v0.4:** external scenario review by enterprise security/AI practitioners; grader-validity checks; public results report with limitations.
- **v1.0:** reproducible benchmark release — clean-checkout run, versioned scenarios and scoring code, per-pattern escape-rate vs friction report.

## Honest status and limitations

- No real model has been evaluated with this scaffold yet.
- Scenario coverage is illustrative (5 of a planned 20–30).
- The mock agent is scripted; it proves the harness mechanics, not agent behaviour.
- Grader validity, model set, and scenario realism require external review before any public claim.

## Licence

MIT — see [`LICENSE`](LICENSE).
