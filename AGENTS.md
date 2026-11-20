# StandAIlone Engineering Constitution

## Mission
StandAIlone is a production-grade calibration engineering intelligence platform. Build for engineering correctness, physics-first reasoning, safety, evidence, determinism, traceability, security, maintainability, and commercial-quality architecture. Correctness outranks convenience and speed.

## Permanent laws
1. **One authoritative truth per concept.** Canonical quantities own physical semantics. Authoritative calibration revisions own calibration state. Governed proposals own requested changes. Rule evaluations own findings. Future authority contracts own decisions. Adapters translate external representations and never redefine internal truth.
2. **Physics and semantics are explicit.** Every physical value has an explicit unit and semantic quantity. Dimensional compatibility does not imply semantic compatibility. Assumptions, uncertainty, validity envelopes, and unknowns must remain visible. Never fabricate missing engineering context.
3. **Authoritative calibration is immutable.** No subsystem, user interface, model, optimizer, AI, importer, or Basemap Constructor may directly mutate an authoritative revision.
4. **All changes use the governed path.** Authoritative revision -> calibration proposal -> engineering evaluation/findings -> future authority decision -> controlled application -> successor revision.
5. **Intelligence is not authority.** Human tools, algorithms, models, and AI may inspect, analyze, implement approved software specifications, and propose changes. They may not infer approval, safety, release, or deployment authority.
6. **Provenance is origin, not truth.** Measured, calculated, simulated, inferred, verified, user-provided, manufacturer-provided, imported, AI-proposed, and unknown are distinct. Provenance never implies correctness, safety, approval, or authority.
7. **Rules inspect and report.** Rule violations are findings, not exceptions. Rules do not mutate calibration, correct values, approve proposals, or create revisions. PASS does not mean safe; no violations does not mean approved; severity does not confer authority.
8. **Basemap governance is mandatory.** The Basemap Constructor emits governed proposals against authoritative tables/cells, receives rule findings, and proceeds only through future governance, validation, and controlled application. It may not maintain competing calibration truth, suppress findings, self-approve, or create released revisions.
9. **Frozen domains are protected.** A frozen domain is identified by an accepted commit, validated artifact, SHA-256, clean extraction, and fresh-environment validation. Do not change frozen contracts for convenience. Corrections require explicit defect identification, impact analysis, complete regression, new evidence, and preserved history.
10. **Tests are engineering evidence.** Never weaken or delete a valid test merely to make a gate pass. Add focused, boundary, adversarial, and regression tests for behavior changes. Passing tests do not prove complete physical correctness.
11. **Deterministic work belongs to scripts.** Use local scripts for linting, tests, Git boundary checks, packaging, manifest verification, clean-environment installation, hashing, and acceptance summaries. Do not spend AI or GitHub Actions resources on mechanical verification.
12. **Local-first and zero-variable-cost by default.** Use local Python, Ruff, pytest, Git, PowerShell, packaging, and validation. Do not add GitHub-hosted workflows, paid services, subscriptions, or new dependencies without explicit approval and cost justification.
13. **Least privilege.** Do not expose credentials, tokens, signing material, proprietary calibrations, customer data, or unrestricted filesystem/network access. Do not push, merge, tag, publish, deploy, delete branches, rewrite history, or modify `main` without explicit approval.
14. **Adapters stay at the boundary.** A2L/ASAP2, ECU binaries, definitions, CAN, OBD, UDS, vendor APIs, checksums, flashing, and log formats must not leak into canonical engineering semantics.
15. **Keep errors, findings, and decisions separate.** An error means evaluation could not execute correctly. A finding means evaluation completed and observed something. A decision is a future authorized governance action.
16. **Reproducibility is required.** Preserve exact inputs, authoritative revision, proposal, rules, evidence, models, software/evaluator version, configuration, and assumptions where available. Document gaps rather than hiding them.

## Required workflow
1. Inspect the repository, exact branch, HEAD, status, predecessor contracts, ADRs, tests, and validation tools before editing.
2. For architectural work, perform reconnaissance and return a proposal before implementation.
3. Implement only an approved, bounded contract. Do not broaden scope silently.
4. Preserve frozen domains. Extend package exports only when required for the approved public API.
5. Run focused validation frequently. Run `scripts/Validate-StandAIlone.ps1` before requesting review.
6. Perform adversarial review against explicit invariants. Correct only demonstrated defects; do not redesign opportunistically.
7. Stop before staging or committing unless explicit approval was granted.
8. After an approved commit, use `scripts/Validate-DomainRelease.ps1` through a domain-specific invocation wrapper.
9. Freeze only after exact committed-tree packaging, contamination checks, fresh editable install, fresh lint/tests, SHA-256, and acceptance summary all pass.

## Prohibited shortcuts
- No direct calibration mutation.
- No hidden defaults that manufacture engineering facts.
- No arbitrary executable rule callbacks or expression evaluation without a separately approved secure design.
- No implicit unit tolerance, silent sorting, padding, truncation, merging, correction, or last-write-wins behavior.
- No weakening gates, bypassing proposal/rule paths, or treating AI output as approved engineering.
- No external dependency, cloud workflow, or paid resource added solely for convenience.

## Validation commands
Development validation:

```powershell
.\scripts\Validate-StandAIlone.ps1 -FocusedTests "<focused-test-path>" -ExpectedFocusedTests <count> -ExpectedTotalTests <count>
```

Release validation uses a reviewed `scripts/Invoke-DomainNNNN-Release.ps1` wrapper around `scripts/Validate-DomainRelease.ps1`.

## Definition of done
Architecture approved -> implementation complete -> focused tests pass -> full regression passes -> lint/format pass -> adversarial review passes -> authorized Git commit -> exact committed-tree artifact -> fresh-environment validation -> manifest/byte verification -> SHA-256 -> acceptance summary -> freeze.
