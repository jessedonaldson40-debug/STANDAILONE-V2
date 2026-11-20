---
name: standailone-domain-release
description: Validate and freeze an approved StandAIlone domain commit using exact committed-tree packaging, clean extraction, fresh Python validation, SHA-256, and acceptance evidence. Use only after an authorized local commit.
compatibility: StandAIlone repository; PowerShell, Git, Python 3.14; zero GitHub Actions minutes.
metadata:
  author: standailone
  version: "1.0"
---

# StandAIlone domain release

1. Read `AGENTS.md` and the accepted commit report.
2. Do not add features or modify committed domain source during release validation.
3. Review or create a domain-specific `scripts/Invoke-DomainNNNN-Release.ps1` wrapper containing exact branch, commit, parent, frozen paths, focused test path/count, total count, contracts, boundaries, and follow-ups.
4. Run the wrapper around `scripts/Validate-DomainRelease.ps1` locally.
5. Require exact committed-tree export, byte/manifest equality, contamination exclusion, root-relative ZIP, fresh extraction, Python 3.14 venv, editable install from extracted artifact, fresh Ruff/tests, unchanged source repository, SHA-256, and final summary.
6. Treat any failed gate as rejection. Do not mark ACCEPTED manually.
7. Do not push, merge, tag, publish, deploy, modify `main`, use GitHub Actions, or begin the next domain.
8. Report artifact path, size, SHA-256, commit, file count, source/fresh counts, contamination result, discrepancy, summary path, and unresolved follow-ups.

See [release evidence requirements](./references/release-evidence.md).
