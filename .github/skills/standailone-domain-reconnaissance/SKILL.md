---
name: standailone-domain-reconnaissance
description: Inspect frozen StandAIlone domains and propose architecture without editing files. Use before designing a new domain, public contract, rule system, model, governance layer, simulator, inspector, Basemap capability, adapter, or major refactor.
compatibility: StandAIlone repository; PowerShell, Git, Python 3.14; read-only workflow.
metadata:
  author: standailone
  version: "1.0"
---

# StandAIlone domain reconnaissance

1. Read `AGENTS.md` and obey it.
2. Confirm branch, HEAD, working-tree state, and accepted predecessor commit/artifact evidence.
3. Inspect only the contracts, ADRs, Build Books, tests, errors, quantities/units, and exports relevant to the requested domain.
4. Identify the existing source of truth for every concept. Reject duplicate abstractions.
5. Separate facts, assumptions, hypotheses, recommendations, deferred concerns, and unresolved questions.
6. Define proposed contracts, invariants, errors, pure operations, tests, boundaries, rejected alternatives, and architectural risks.
7. Challenge whether the scope is the smallest defensible increment.
8. Do not edit, branch, stage, commit, install, push, package, or begin implementation.
9. Stop and return an architecture proposal for human review.

Read [the reconnaissance checklist](./references/checklist.md) when performing the final self-review.
