---
name: standailone-domain-implementation
description: Implement an approved StandAIlone domain contract on a dedicated branch with tests, documentation, validation, and frozen-domain protection. Use only after architecture approval.
compatibility: StandAIlone repository; PowerShell, Git, Python 3.14; local-first execution.
metadata:
  author: standailone
  version: "1.0"
---

# StandAIlone domain implementation

1. Read `AGENTS.md` and the approved architecture specification.
2. Verify exact predecessor commit, clean/approved worktree, artifact hash when supplied, and target branch absence.
3. Create the approved feature branch from the exact frozen predecessor commit.
4. Implement only approved contracts and paths. Do not alter frozen domains for convenience.
5. Reuse canonical identifiers, quantities, units, evidence, provenance, and existing error semantics.
6. Add ADR, Build Book, public exports, focused tests, adversarial boundary tests, and reproducible setup procedure.
7. Run focused tests frequently. Use `scripts/Validate-StandAIlone.ps1` for deterministic gates.
8. Never weaken tests, broaden scope silently, introduce paid/cloud dependencies, or bypass proposal/rule/authority boundaries.
9. Review the final diff for mutation, authority, safety, adapter, arbitrary-code, and semantic leakage.
10. Stop before staging or committing. Report files, API, counts, validation, status, risks, and recommended commit message.

Read [the implementation checklist](./references/checklist.md) before reporting completion.
