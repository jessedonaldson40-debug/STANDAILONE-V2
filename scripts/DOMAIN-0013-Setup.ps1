Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

trap {
    [Console]::Error.WriteLine($_.ToString())
    exit 1
}

$Repository = Split-Path -Parent $PSScriptRoot
$ExpectedBranch = "feature/domain-0013-versioned-durable-calibration-history-representation"
$ExpectedHead = "ae86a35b4d9e20963660c6c32a6eb7f6c4abcca4"
$ExpectedParent = "e32da71a039b91eda87ed236abd9c5e2cf41bf19"
$ExpectedSubject = "DOMAIN-0012: define durable calibration history repository contract"
$Python = Join-Path $Repository ".venv\Scripts\python.exe"

Set-Location -LiteralPath $Repository
if ((Get-Location).Path -ne $Repository) {
    throw "Unable to set the required repository location: $Repository."
}

$Root = (git rev-parse --show-toplevel).Trim().Replace("/", "\")
$RootExit = $LASTEXITCODE
if ($RootExit -ne 0 -or $Root -ne $Repository) {
    throw "Repository root verification failed: $Root."
}

$Branch = (git branch --show-current).Trim()
$BranchExit = $LASTEXITCODE
if ($BranchExit -ne 0 -or $Branch -ne $ExpectedBranch) {
    throw "Expected branch $ExpectedBranch but found $Branch."
}

$Head = (git rev-parse HEAD).Trim()
$HeadExit = $LASTEXITCODE
if ($HeadExit -ne 0 -or $Head -ne $ExpectedHead) {
    throw "Expected frozen HEAD $ExpectedHead but found $Head."
}

$Parent = (git rev-parse "HEAD^").Trim()
$ParentExit = $LASTEXITCODE
if ($ParentExit -ne 0 -or $Parent -ne $ExpectedParent) {
    throw "Expected frozen parent $ExpectedParent but found $Parent."
}

$Subject = (git show -s --format=%s HEAD).Trim()
$SubjectExit = $LASTEXITCODE
if ($SubjectExit -ne 0 -or $Subject -ne $ExpectedSubject) {
    throw "Unexpected frozen baseline subject: $Subject."
}

git diff --cached --quiet
$InitialStagedExit = $LASTEXITCODE

if ($InitialStagedExit -eq 1) {
    throw 'Unexpected staged changes exist before DOMAIN-0013 validation.'
}

if ($InitialStagedExit -gt 1) {
    throw "Initial staged-state Git query failed with exit code $InitialStagedExit."
}
Write-Output 'INITIAL_STAGED_CHANGES=NONE'

git diff --quiet HEAD -- pyproject.toml
$PyprojectWorktreeExit = $LASTEXITCODE

if ($PyprojectWorktreeExit -eq 1) {
    throw 'pyproject.toml differs from HEAD; DOMAIN-0013 may not add runtime dependencies or alter project configuration.'
}

if ($PyprojectWorktreeExit -gt 1) {
    throw "pyproject.toml worktree query failed with exit code $PyprojectWorktreeExit."
}

git diff --cached --quiet -- pyproject.toml
$PyprojectStagedExit = $LASTEXITCODE

if ($PyprojectStagedExit -eq 1) {
    throw 'pyproject.toml has staged changes.'
}

if ($PyprojectStagedExit -gt 1) {
    throw "pyproject.toml staged-state query failed with exit code $PyprojectStagedExit."
}

Write-Output 'PYPROJECT_UNCHANGED=PASS'

$Domain0013Files = @(
    'src\standailone\calibration\__init__.py',
    'src\standailone\calibration\history_representation.py',
    'src\standailone\calibration\history_representation_errors.py',
    'tests\unit\calibration\test_history_representation.py'
)

foreach ($FocusedPath in $Domain0013Files) {
    if (-not (Test-Path -LiteralPath $FocusedPath -PathType Leaf)) {
        throw "DOMAIN-0013 focused path is missing: $FocusedPath."
    }
}

$AllowedPaths = @(
    "docs/adr/ADR-0015-versioned-durable-calibration-history-representation.md",
    "docs/build-book/DOMAIN-0013-versioned-durable-calibration-history-representation.md",
    "scripts/DOMAIN-0013-Setup.ps1",
    "src/standailone/calibration/__init__.py",
    "src/standailone/calibration/history_representation.py",
    "src/standailone/calibration/history_representation_errors.py",
    "tests/unit/calibration/test_history_representation.py"
)

$ChangedPaths = @(git diff --name-only HEAD)
$ChangedExit = $LASTEXITCODE
if ($ChangedExit -ne 0) {
    throw "Unable to inspect modified paths; git exit code: $ChangedExit."
}

$ChangedPaths += @(git ls-files --others --exclude-standard)
$UntrackedExit = $LASTEXITCODE
if ($UntrackedExit -ne 0) {
    throw "Unable to inspect non-ignored untracked paths; git exit code: $UntrackedExit."
}

$ActualPaths = @(
    $ChangedPaths |
        ForEach-Object { $_.Replace("\", "/") } |
        Sort-Object -Unique
)
$ExpectedPaths = @($AllowedPaths | Sort-Object -Unique)
$PathDifferences = @(Compare-Object $ExpectedPaths $ActualPaths)
if ($PathDifferences.Count -gt 0) {
    $PathDifferences | ForEach-Object {
        Write-Output "$($_.SideIndicator) $($_.InputObject)"
    }
    throw "DOMAIN-0013 candidate path inventory differs from the authorized scope."
}

$FrozenPaths = @(
    "docs/adr/ADR-0008-authoritative-calibration-data-model.md",
    "docs/build-book/DOMAIN-0006-authoritative-calibration-data-model.md",
    "scripts/DOMAIN-0006-Setup.ps1",
    "src/standailone/calibration/errors.py",
    "src/standailone/calibration/model.py",
    "tests/unit/calibration/test_authoritative_calibration.py",
    "docs/adr/ADR-0009-governed-calibration-change-proposals.md",
    "docs/build-book/DOMAIN-0007-governed-calibration-change-proposals.md",
    "scripts/DOMAIN-0007-Setup.ps1",
    "src/standailone/calibration/proposal_errors.py",
    "src/standailone/calibration/proposals.py",
    "tests/unit/calibration/test_proposals.py",
    "docs/adr/ADR-0010-governed-calibration-rule-evaluation.md",
    "docs/build-book/DOMAIN-0008-governed-calibration-rule-evaluation.md",
    "scripts/DOMAIN-0008-Setup.ps1",
    "src/standailone/calibration/rule_errors.py",
    "src/standailone/calibration/rules.py",
    "tests/unit/calibration/test_rules.py",
    "docs/adr/ADR-0011-governed-calibration-authority-decisions.md",
    "docs/build-book/DOMAIN-0009-governed-calibration-authority-decisions.md",
    "scripts/DOMAIN-0009-Setup.ps1",
    "src/standailone/calibration/authority.py",
    "src/standailone/calibration/authority_errors.py",
    "tests/unit/calibration/test_authority.py",
    "docs/adr/ADR-0012-controlled-calibration-application.md",
    "docs/build-book/DOMAIN-0010-controlled-calibration-application.md",
    "scripts/DOMAIN-0010-Setup.ps1",
    "src/standailone/calibration/application.py",
    "src/standailone/calibration/application_errors.py",
    "tests/unit/calibration/test_application.py",
    "docs/adr/ADR-0013-authoritative-calibration-revision-history-and-lineage-governance.md",
    "docs/build-book/DOMAIN-0011-authoritative-calibration-revision-history-and-lineage-governance.md",
    "scripts/DOMAIN-0011-Setup.ps1",
    "src/standailone/calibration/revision_history.py",
    "src/standailone/calibration/revision_history_errors.py",
    "tests/unit/calibration/test_revision_history.py",
    "docs/adr/ADR-0014-durable-calibration-revision-history-repository-contract.md",
    "docs/build-book/DOMAIN-0012-durable-calibration-revision-history-repository-contract.md",
    "scripts/DOMAIN-0012-Setup.ps1",
    "src/standailone/calibration/revision_history_repository.py",
    "src/standailone/calibration/revision_history_repository_errors.py",
    "tests/unit/calibration/test_revision_history_repository.py"
)

git diff --quiet HEAD -- $FrozenPaths
$FrozenExit = $LASTEXITCODE
if ($FrozenExit -ne 0) {
    throw "A frozen DOMAIN-0006 through DOMAIN-0012 artifact has changed."
}

if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
    throw "Expected repository Python environment at $Python."
}

$PythonVersion = (& $Python --version).Trim()
$PythonExit = $LASTEXITCODE
if ($PythonExit -ne 0 -or $PythonVersion -notmatch "^Python 3\.14\.\d+") {
    throw "Expected repository Python 3.14.x; found $PythonVersion."
}

Write-Output "BASELINE_BRANCH=$Branch"
Write-Output "BASELINE_HEAD=$Head"
Write-Output "FROZEN_DOMAIN_0006_0012=UNCHANGED"
Write-Output "PYTHON=$PythonVersion"

$PublicApiCommand = @"
from standailone.calibration import (
    CalibrationHistoryRepresentation,
    CalibrationHistorySnapshot,
    CalibrationHistoryCompatibilityReport,
    CalibrationHistoryCatalogCompatibilityError,
    CalibrationHistoryDomainConstructionError,
    CalibrationHistoryReconstructionError,
    CalibrationHistorySemanticDefinitionConflictError,
    UnsupportedCalibrationHistoryRepresentationTypeError,
    UnsupportedCalibrationHistoryRepresentationVersionError,
    assess_calibration_history_compatibility,
    calibration_history_from_representation,
    calibration_history_to_representation,
    reconstruct_calibration_revision_history,
)
assert CalibrationHistoryRepresentation
assert CalibrationHistorySnapshot
print("DOMAIN-0013 PUBLIC API: PASS")
"@
$PublicApiOutput = $PublicApiCommand | & $Python -B -
$PublicApiExit = $LASTEXITCODE
$PublicApiOutput | Write-Output
if ($PublicApiExit -ne 0 -or ($PublicApiOutput -join "`n") -notmatch "DOMAIN-0013 PUBLIC API: PASS") {
    throw "DOMAIN-0013 public API smoke validation failed."
}

& $Python -m ruff check @Domain0013Files
$FocusedRuffExit = $LASTEXITCODE
if ($FocusedRuffExit -ne 0) {
    throw "DOMAIN-0013 focused Ruff check failed with exit code $FocusedRuffExit."
}
Write-Output 'DOMAIN0013_FOCUSED_RUFF=PASS'

& $Python -m ruff format --check @Domain0013Files
$FocusedFormatExit = $LASTEXITCODE
if ($FocusedFormatExit -ne 0) {
    throw "DOMAIN-0013 focused Ruff format check failed with exit code $FocusedFormatExit."
}
Write-Output 'DOMAIN0013_FOCUSED_FORMAT_CHECK=PASS'

& $Python -m ruff check .
$RuffExit = $LASTEXITCODE
if ($RuffExit -ne 0) {
    throw "Repository Ruff lint failed with exit code $RuffExit."
}
Write-Output "RUFF_CHECK=PASS"

& $Python -m ruff format --check .
$FormatExit = $LASTEXITCODE
if ($FormatExit -ne 0) {
    throw "Repository Ruff format check failed with exit code $FormatExit."
}
Write-Output "RUFF_FORMAT_CHECK=PASS"

$FocusedOutput = & $Python -m pytest tests/unit/calibration/test_history_representation.py -q
$FocusedExit = $LASTEXITCODE
$FocusedOutput | Write-Output
if ($FocusedExit -ne 0) {
    throw "DOMAIN-0013 focused tests failed with exit code $FocusedExit."
}
$FocusedText = $FocusedOutput -join "`n"
$FocusedSummary = [regex]::Match($FocusedText, "(\d+) passed")
if (-not $FocusedSummary.Success) {
    throw "Unable to determine the DOMAIN-0013 focused test count."
}
$FocusedCount = $FocusedSummary.Groups[1].Value
Write-Output "DOMAIN0013_FOCUSED_TEST_COUNT=$FocusedCount"

$FullOutput = & $Python -m pytest -q
$FullExit = $LASTEXITCODE
$FullOutput | Write-Output
if ($FullExit -ne 0) {
    throw "Complete regression failed with exit code $FullExit."
}
$FullText = $FullOutput -join "`n"
$FullSummary = [regex]::Match($FullText, "(\d+) passed")
if (-not $FullSummary.Success) {
    throw "Unable to determine the complete regression test count."
}
$FullCount = $FullSummary.Groups[1].Value
Write-Output "FULL_REGRESSION_TEST_COUNT=$FullCount"

git diff --check
$DiffCheckExit = $LASTEXITCODE
if ($DiffCheckExit -ne 0) {
    throw "Git whitespace check failed with exit code $DiffCheckExit."
}

git diff --cached --check
$CachedCheckExit = $LASTEXITCODE
if ($CachedCheckExit -ne 0) {
    throw "Staged Git whitespace check failed with exit code $CachedCheckExit."
}

$FinalBranch = (git branch --show-current).Trim()
$FinalBranchExit = $LASTEXITCODE
$FinalHead = (git rev-parse HEAD).Trim()
$FinalHeadExit = $LASTEXITCODE
$FinalStatus = @(git status --porcelain=v1 --untracked-files=all)
$FinalStatusExit = $LASTEXITCODE
if ($FinalBranchExit -ne 0 -or $FinalHeadExit -ne 0 -or $FinalStatusExit -ne 0) {
    throw "Unable to verify final repository state."
}
if ($FinalBranch -ne $ExpectedBranch -or $FinalHead -ne $ExpectedHead) {
    throw "Validation changed the expected branch or frozen HEAD."
}

$FinalPaths = @(
    $FinalStatus |
        ForEach-Object { $_.Substring(3).Replace("\", "/") } |
        Sort-Object -Unique
)
$FinalPathDifferences = @(Compare-Object $ExpectedPaths $FinalPaths)
if ($FinalPathDifferences.Count -gt 0) {
    $FinalPathDifferences | ForEach-Object {
        Write-Output "$($_.SideIndicator) $($_.InputObject)"
    }
    throw "Final changed/untracked path inventory differs from the authorized scope."
}

Write-Output "FINAL_CANDIDATE_INVENTORY_BEGIN"
$FinalPaths | Write-Output
Write-Output "FINAL_CANDIDATE_INVENTORY_END"

Write-Output "GIT_DIFF_CHECK=PASS"
Write-Output "FINAL_BRANCH=$FinalBranch"
Write-Output "FINAL_HEAD=$FinalHead"
Write-Output "FINAL_CHANGED_AND_UNTRACKED_PATH_COUNT=$($FinalPaths.Count)"

git diff --cached --quiet
$FinalStagedExit = $LASTEXITCODE
if ($FinalStagedExit -eq 1) {
    throw "Staged changes exist at final validation; git diff --cached exit code $FinalStagedExit."
}
if ($FinalStagedExit -gt 1) {
    throw "Final staged-state check failed with Git exit code $FinalStagedExit."
}

Write-Output "FINAL_STAGED_CHANGES=NONE"
Write-Output "DETERMINISTIC_DOMAIN0013_VALIDATION=PASS"
exit 0
