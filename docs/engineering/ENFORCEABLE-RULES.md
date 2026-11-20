# StandAIlone Enforceable Engineering Rules

This document maps constitutional requirements to deterministic controls. Agent instructions guide behavior; scripts, tests, Git, and review provide enforcement.

## Controls

### GATE-001: Exact repository checkpoint
- **Rule:** Work begins from the reviewed branch, commit, and worktree state.
- **Enforcement:** `git branch --show-current`, `git rev-parse HEAD`, `git status --porcelain`; release validator requires exact values.
- **Failure:** Stop before editing, packaging, or committing.

### GATE-002: Frozen-domain protection
- **Rule:** Frozen predecessor files cannot change for convenience.
- **Enforcement:** Domain wrapper supplies predecessor commit and frozen paths to `Validate-DomainRelease.ps1`; implementation review checks `git diff` against approved boundaries.
- **Failure:** Require explicit defect, impact analysis, corrective scope, full regression, and new acceptance artifact.

### GATE-003: Approved change boundary
- **Rule:** Only approved paths may change or enter a commit.
- **Enforcement:** Compare `git status --short`, `git diff --name-only`, and `git diff --cached --name-only` to the approved list.
- **Failure:** Do not stage or commit.

### GATE-004: Source quality
- **Rule:** Repository-wide Ruff lint and format checks must pass.
- **Enforcement:** `Validate-StandAIlone.ps1` and `Validate-DomainRelease.ps1`.
- **Failure:** Correct the source; do not suppress valid diagnostics without architectural approval.

### GATE-005: Focused and regression tests
- **Rule:** The approved focused count and complete regression count must pass exactly.
- **Enforcement:** Validation scripts parse pytest output and fail closed on count mismatch or nonzero exit.
- **Failure:** Correct implementation or tests. Never weaken a valid test to force green status.

### GATE-006: Whitespace and staged-diff integrity
- **Rule:** Unstaged and staged diffs must pass Git whitespace checks.
- **Enforcement:** `git diff --check` and `git diff --cached --check`.
- **Failure:** Stop before commit.

### GATE-007: Exact committed-tree artifact
- **Rule:** Release artifact is built from the accepted commit, not the live working directory.
- **Enforcement:** `git archive`; manifest comparison with `git ls-tree`; byte comparison with `git show`.
- **Failure:** Artifact is rejected.

### GATE-008: Contamination exclusion
- **Rule:** Artifacts exclude Git metadata, environments, caches, compiled files, logs, editor state, coverage output, and package metadata.
- **Enforcement:** Release validator scans staging, ZIP, and clean extraction.
- **Failure:** Artifact is rejected.

### GATE-009: Fresh-environment reproducibility
- **Rule:** Artifact must install and validate in a new Python 3.14 environment.
- **Enforcement:** Fresh venv, editable install, Ruff, focused tests, full suite.
- **Failure:** Domain cannot freeze.

### GATE-010: Artifact identity
- **Rule:** Accepted artifact has exact path, size, manifest, and SHA-256 recorded.
- **Enforcement:** Release validator generates the validation summary and rechecks final metadata.
- **Failure:** Domain cannot freeze.

### GATE-011: Local-first resource control
- **Rule:** Routine validation consumes zero GitHub Actions minutes and zero paid AI credits.
- **Enforcement:** Local scripts are the default. Do not add `.github/workflows` without explicit approval and recorded cost/resource justification.
- **Failure:** Reject unapproved cloud-compute configuration.

### GATE-012: No unauthorized terminal actions
- **Rule:** No automatic push, merge, rebase, tag, publish, deployment, branch deletion, history rewrite, or modification of `main`.
- **Enforcement:** Agent Skills require explicit approval; Git review verifies branch/history; credentials are not exposed to agents.
- **Failure:** Stop immediately and inspect repository integrity.

### GATE-013: Architectural boundary tests
- **Rule:** Public contracts must prove immutability, exact types, identity uniqueness, dimensional/semantic integrity, and absence of deferred concerns.
- **Enforcement:** Focused unit tests plus adversarial review checklist.
- **Failure:** Domain cannot commit or freeze.

### GATE-014: AI authority boundary
- **Rule:** AI may propose or implement approved software scope but cannot approve calibration, safety, release, or deployment.
- **Enforcement:** Contract tests verify absence of authority fields/behaviors; human approval required for staging/commit/release decisions.
- **Failure:** Redesign before acceptance.

## Required evidence at freeze
- exact branch and commit;
- focused and total test counts;
- Ruff lint/format results;
- frozen-path result;
- exact committed-file count;
- staging/Git byte equality;
- contamination result;
- fresh install and validation results;
- artifact path and size;
- SHA-256;
- unresolved engineering follow-ups;
- statement of no push, merge, tag, publication, deployment, or `main` modification.
