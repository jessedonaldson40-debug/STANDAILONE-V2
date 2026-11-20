Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

Set-Location C:\StandAIlone\repositories\standailone-v2

$FrozenPaths = @(
    "docs/adr/ADR-0008-authoritative-calibration-data-model.md"
    "docs/build-book/DOMAIN-0006-authoritative-calibration-data-model.md"
    "scripts/DOMAIN-0006-Setup.ps1"
    "src/standailone/calibration/errors.py"
    "src/standailone/calibration/model.py"
    "tests/unit/calibration/test_authoritative_calibration.py"
    "docs/adr/ADR-0009-governed-calibration-change-proposals.md"
    "docs/build-book/DOMAIN-0007-governed-calibration-change-proposals.md"
    "scripts/DOMAIN-0007-Setup.ps1"
    "src/standailone/calibration/proposal_errors.py"
    "src/standailone/calibration/proposals.py"
    "tests/unit/calibration/test_proposals.py"
)

$Contracts = @(
    "RuleSeverity"
    "RuleFindingDisposition"
    "RuleEvaluationValueRole"
    "MinimumCalibrationRule"
    "MaximumCalibrationRule"
    "BoundedCalibrationRule"
    "ExactCalibrationRule"
    "CalibrationRuleSet"
    "CalibrationRuleFinding"
    "CalibrationRuleEvaluation"
    "CalibrationRuleError"
    "InvalidCalibrationRuleError"
    "CalibrationRuleEvaluationError"
)

$Boundaries = @(
    "Rules inspect and report; they do not mutate calibrations or proposals."
    "Rule violations are findings rather than exceptions."
    "Severity expresses engineering significance and does not confer authority."
    "Proposal evaluation validates DOMAIN-0007 proposals before evaluating proposed values."
    "No candidate revision, proposal application, interpolation, autotuning, optimization, telemetry execution, AI recommendation, ECU transport, binary layout, flashing, or deployment behavior is included."
    "The future Basemap Constructor must use governed proposals and rule findings rather than modifying authoritative calibration directly."
)

$FollowUps = @(
    "Persistent rule identity and content enforcement remains deferred."
    "Canonical rule serialization and content hashing remain deferred."
    "An authoritative rule repository and evaluator-version identity remain future concerns."
    "Advanced gradient, regional, cross-table, telemetry-aware, model-derived, statistical, and learned rules remain deferred."
)

.\scripts\Validate-DomainRelease.ps1 `
    -Domain "0008" `
    -Title "Governed Calibration Rule Evaluation" `
    -ExpectedBranch "feature/domain-0008-governed-calibration-rule-evaluation" `
    -ExpectedCommit "2e06bbfb2504c6614b3b0e22444f1e2b34d4c81f" `
    -ParentCommit "ba4af569c17b21513df302bc600f5c000bb5690c" `
    -FrozenPaths $FrozenPaths `
    -FocusedTests "tests/unit/calibration/test_rules.py" `
    -ExpectedFocusedTests 63 `
    -ExpectedTotalTests 349 `
    -ImplementedContracts $Contracts `
    -PreservedBoundaries $Boundaries `
    -UnresolvedFollowUps $FollowUps `
    -AllowedWorkingTreePaths @(
        "scripts/Validate-StandAIlone.ps1"
        "scripts/Validate-DomainRelease.ps1"
        "scripts/Invoke-Domain0008-Release.ps1"
    )