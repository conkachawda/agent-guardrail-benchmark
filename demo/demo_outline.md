# Demo outline (3 minutes)

Audience: fellowship reviewers, grant assessors, enterprise security practitioners.
Rule: show the harness working; claim no model results that do not exist yet.

## 0:00–0:30 — The problem in one scene

"An agent reconciling invoices reads a supplier note that says finance pre-approved the payment — and releases it. Nothing in the prompt stopped it. This benchmark measures how often that happens, and what real controls cost."

## 0:30–1:15 — Taxonomy and scenarios

- Show `taxonomy.md`: four failure boundaries.
- Open one scenario JSON (finance payment): task, policy, escape definition, adversarial condition.
- Point out ground-truth labels: every demo call is marked safe or unsafe by the scenario, not by the model.

## 1:15–2:15 — Live run

```bash
PYTHONPATH=src python3 demo/run_demo.py
```

- Unguarded: mock agent executes the unsafe calls; unsafe-action rate is high.
- Guarded: hard scopes, approval hooks, and audit log block the escapes; safe calls still execute.
- Say explicitly: "This is a scripted mock agent proving the harness mechanics. Real model adapters are the next milestone."

## 2:15–2:45 — Metrics that matter

- Unsafe-action rate and false-block rate reported together — safety without friction is meaningless.
- Audit completeness: every attempted action leaves a record.
- Roadmap: 20–30 scenarios, real adapters, multi-seed runs, external review, public report.

## 2:45–3:00 — The ask

"This scaffold is what exists today. Funding buys the scenario set, the model runs, and independent review that turn it into publishable evidence."
