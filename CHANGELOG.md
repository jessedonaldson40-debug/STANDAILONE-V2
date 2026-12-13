# Changelog

Notable changes to StandAIlone are recorded in this file.

## Unreleased

### DOMAIN-0014 M2.2: Engineering Inspector

The Calibration Workspace Engineering Inspector now provides clear, traceable context for selected calibration cells, including operating point, engineering units, authoritative and proposed values, engineering deltas, revision and proposal information, and validation freshness.

#### Added

- Active-cell and multi-selection inspection.
- X/Y operating-point values and engineering units.
- Authoritative versus proposed calibration value comparison.
- Absolute and relative engineering delta reporting.
- Explicit handling for undefined relative delta when the authoritative value is zero.
- Revision, proposal, evaluation, and validation-version context.
- Clear stale-validation indication when a proposal changes after validation.
- Regression coverage distinguishing non-symmetric and transposed coordinates.

#### Fixed

- Corrected non-symmetric calibration-table projection so workspace coordinates, proposed values, and engineering operating points remain aligned through the established workspace/domain coordinate adapter.

#### Validation

- Workspace: 40/40 passed.
- Calibration: 342/342 passed.
- Full repository: 505/505 passed.
- Ruff: clean.
- `git diff --check`: clean.

The Engineering Inspector remains a presentation of governed calibration state and does not independently determine calibration or engine safety.
