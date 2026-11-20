---
name: standailone-adversarial-review
description: Audit a completed StandAIlone increment against explicit invariants before commit. Use after implementation gates pass and before staging, committing, packaging, or freezing.
compatibility: StandAIlone repository; read-heavy review with corrections only for demonstrated defects.
metadata:
  author: standailone
  version: "1.0"
---

# StandAIlone adversarial review

1. Read `AGENTS.md`, the approved architecture, ADR, Build Book, implementation, tests, and exact diff.
2. Verify branch, HEAD, changed paths, frozen paths, and unstaged/staged state.
3. Test every approved invariant and every prohibited behavior explicitly.
4. Distinguish implementation defect from deferred capability.
5. Do not redesign opportunistically. If an invariant fails, identify the exact defect and make the smallest approved-scope correction with a regression test.
6. Re-run deterministic validation and synchronize setup artifacts after any correction.
7. Confirm no authority, mutation, adapter, arbitrary-code, cloud-cost, or safety leakage.
8. Return PASS/FAIL per audit item, corrections, counts, diff/status, frozen-path result, unresolved risks, and commit recommendation.
9. Stop before staging or committing.

Use [the adversarial checklist](./references/checklist.md) as a minimum; add domain-specific audit points from the approved architecture.
