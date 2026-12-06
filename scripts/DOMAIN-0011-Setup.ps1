param(
    [switch]$CommittedTreeValidation
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

trap {
    [Console]::Error.WriteLine($_.ToString())
    exit 1
}

$Repository = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path -LiteralPath $Repository -PathType Container)) {
    throw "Repository directory does not exist: $Repository."
}

Set-Location -LiteralPath $Repository
if ((Get-Location).Path -ne $Repository) {
    throw "Unable to set the required repository location: $Repository."
}

$ExpectedBranch = "feature/domain-0011-authoritative-calibration-revision-history"
$ExpectedBaseline = "e065767dd6b55e2487a7cc9435e0264ab765026f"
$ExpectedCommitSubject = "DOMAIN-0011: govern authoritative calibration revision history"
$Python = Join-Path $Repository ".venv\Scripts\python.exe"

Write-Host ""
Write-Host "=== DOMAIN-0011 Calibration Revision History ===" -ForegroundColor Cyan


# ---------------------------------------------------------------------------
# Branch and frozen predecessor
# ---------------------------------------------------------------------------

$Branch = (git branch --show-current).Trim()

if ($LASTEXITCODE -ne 0) {
    throw "Unable to determine the active Git branch."
}

if ($Branch -ne $ExpectedBranch) {
    throw "Expected branch $ExpectedBranch but found $Branch."
}

$Head = (git rev-parse HEAD).Trim()

if ($LASTEXITCODE -ne 0) {
    throw "Unable to determine the current Git commit."
}

if ($CommittedTreeValidation) {
    $CommitParent = (git rev-parse "HEAD^").Trim()

    if ($LASTEXITCODE -ne 0) {
        throw "Unable to determine the candidate commit parent."
    }

    $CommitSubject = (git log -1 --format=%s).Trim()

    if ($LASTEXITCODE -ne 0) {
        throw "Unable to determine the candidate commit subject."
    }

    if ($CommitParent -ne $ExpectedBaseline) {
        throw "Expected commit parent $ExpectedBaseline but found $CommitParent."
    }

    if ($CommitSubject -ne $ExpectedCommitSubject) {
        throw "Expected commit subject '$ExpectedCommitSubject' but found '$CommitSubject'."
    }
}
elseif ($Head -ne $ExpectedBaseline) {
    throw "Expected frozen DOMAIN-0010 baseline $ExpectedBaseline but found $Head."
}

Write-Host "Branch        : $Branch"
if ($CommittedTreeValidation) {
    Write-Host "Candidate     : $Head"
    Write-Host "Commit parent : $CommitParent"
}
else {
    Write-Host "Predecessor   : $Head"
}


# ---------------------------------------------------------------------------
# Approved DOMAIN-0011 change boundary
# ---------------------------------------------------------------------------

$AllowedPaths = @(
    "docs/adr/ADR-0013-authoritative-calibration-revision-history-and-lineage-governance.md",
    "docs/build-book/DOMAIN-0011-authoritative-calibration-revision-history-and-lineage-governance.md",
    "scripts/DOMAIN-0011-Setup.ps1",
    "src/standailone/calibration/__init__.py",
    "src/standailone/calibration/revision_history.py",
    "src/standailone/calibration/revision_history_errors.py",
    "tests/unit/calibration/test_revision_history.py"
)

$ChangedPaths = @()
if ($CommittedTreeValidation) {
    $ChangedPaths = @(git diff-tree --no-commit-id --name-only -r HEAD)

    if ($LASTEXITCODE -ne 0) {
        throw "Unable to inspect committed DOMAIN-0011 paths."
    }

    $WorkingStatus = @(git status --porcelain=v1 --untracked-files=all)

    if ($LASTEXITCODE -ne 0) {
        throw "Unable to inspect committed-tree working status."
    }

    if ($WorkingStatus.Count -ne 0) {
        throw "Committed-tree validation requires a clean index and working tree."
    }
}
else {
    $ChangedPaths += @(git diff --name-only HEAD)

    if ($LASTEXITCODE -ne 0) {
        throw "Unable to inspect modified repository paths."
    }

    $ChangedPaths += @(git ls-files --others --exclude-standard)

    if ($LASTEXITCODE -ne 0) {
        throw "Unable to inspect untracked repository paths."
    }
}

$ActualPaths = @(
    $ChangedPaths |
        ForEach-Object { $_.Replace("\", "/") } |
        Sort-Object -Unique
)
$ExpectedPaths = @($AllowedPaths | Sort-Object -Unique)
$PathDifferences = @(Compare-Object $ExpectedPaths $ActualPaths)

if ($PathDifferences.Count -gt 0) {
    Write-Host ""
    Write-Host "DOMAIN-0011 path inventory mismatch:" -ForegroundColor Red

    $PathDifferences | ForEach-Object {
        Write-Host "  $($_.SideIndicator) $($_.InputObject)"
    }

    throw "Expected exactly the seven authorized DOMAIN-0011 paths."
}

Write-Host "Change scope   : exactly seven authorized DOMAIN-0011 paths"


# ---------------------------------------------------------------------------
# No staged changes
# ---------------------------------------------------------------------------

git diff --cached --quiet

if ($LASTEXITCODE -ne 0) {
    throw "Staged changes are not allowed during DOMAIN-0011 development validation."
}

Write-Host "Staging        : clean"


# ---------------------------------------------------------------------------
# Frozen predecessor protection
# ---------------------------------------------------------------------------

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
    "tests/unit/calibration/test_application.py"
)

if ($CommittedTreeValidation) {
    git diff --quiet $ExpectedBaseline $Head -- $FrozenPaths
}
else {
    git diff --quiet HEAD -- $FrozenPaths
}

if ($LASTEXITCODE -ne 0) {
    throw "A frozen DOMAIN-0006 through DOMAIN-0010 artifact has changed."
}

Write-Host "Frozen domains : unchanged"


# ---------------------------------------------------------------------------
# Repository Python environment
# ---------------------------------------------------------------------------

if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
    throw "Expected repository Python environment at $Python."
}

$PythonVersion = (& $Python --version).Trim()

if ($LASTEXITCODE -ne 0) {
    throw "Unable to execute repository Python."
}

if ($PythonVersion -notmatch "^Python 3\.14\.\d+") {
    throw "Expected Python 3.14.x but found $PythonVersion."
}

Write-Host "Python         : $PythonVersion"
Write-Host "Interpreter    : $Python"


# ---------------------------------------------------------------------------
# Public API smoke test
# ---------------------------------------------------------------------------

Write-Host ""
Write-Host "==> DOMAIN-0011 public API smoke test" -ForegroundColor Cyan

$PublicApiCommand = "from standailone.calibration import CalibrationRevisionHistory, CalibrationRevisionHistoryError, InvalidCalibrationRevisionHistoryError, CalibrationRevisionHistoryConflictError, DuplicateCalibrationRevisionIdentityError, UnknownCalibrationParentRevisionError, UnknownCalibrationRevisionError, InconsistentCalibrationApplicationEvidenceError, CalibrationRevisionLineageConflictError, CalibrationRevisionCycleError; print('DOMAIN-0011 PUBLIC API: PASS')"

$PublicApiOutput = & $Python -c $PublicApiCommand
$PublicApiExitCode = $LASTEXITCODE

$PublicApiOutput | Write-Host

if ($PublicApiExitCode -ne 0) {
    throw "DOMAIN-0011 public API smoke test failed."
}

if (($PublicApiOutput -join "`n") -notmatch "DOMAIN-0011 PUBLIC API: PASS") {
    throw "DOMAIN-0011 public API smoke test did not report PASS."
}


# ---------------------------------------------------------------------------
# Ruff
# ---------------------------------------------------------------------------

Write-Host ""
Write-Host "==> Ruff lint" -ForegroundColor Cyan

& $Python -m ruff check .

if ($LASTEXITCODE -ne 0) {
    throw "Ruff lint failed."
}

Write-Host ""
Write-Host "==> Ruff format verification" -ForegroundColor Cyan

& $Python -m ruff format --check .

if ($LASTEXITCODE -ne 0) {
    throw "Ruff format verification failed."
}


# ---------------------------------------------------------------------------
# Focused DOMAIN-0011 tests
# ---------------------------------------------------------------------------

Write-Host ""
Write-Host "==> DOMAIN-0011 focused tests" -ForegroundColor Cyan

$FocusedOutput = & $Python -m pytest tests/unit/calibration/test_revision_history.py -q
$FocusedExitCode = $LASTEXITCODE

$FocusedOutput | Write-Host

if ($FocusedExitCode -ne 0) {
    throw "DOMAIN-0011 focused tests failed."
}

$FocusedText = $FocusedOutput -join "`n"

if ($FocusedText -notmatch "26 passed") {
    throw "Expected 26 focused DOMAIN-0011 tests to pass."
}


# ---------------------------------------------------------------------------
# Complete regression suite
# ---------------------------------------------------------------------------

Write-Host ""
Write-Host "==> Complete regression suite" -ForegroundColor Cyan

$FullOutput = & $Python -m pytest -q
$FullExitCode = $LASTEXITCODE

$FullOutput | Write-Host

if ($FullExitCode -ne 0) {
    throw "Complete StandAIlone regression suite failed."
}

$FullText = $FullOutput -join "`n"

if ($FullText -notmatch "431 passed") {
    throw "Expected 431 total tests to pass."
}


# ---------------------------------------------------------------------------
# Git integrity checks
# ---------------------------------------------------------------------------

Write-Host ""
Write-Host "==> Git whitespace verification" -ForegroundColor Cyan

git diff --check

if ($LASTEXITCODE -ne 0) {
    throw "git diff --check failed."
}

git diff --cached --check

if ($LASTEXITCODE -ne 0) {
    throw "git diff --cached --check failed."
}


# ---------------------------------------------------------------------------
# Final repository-state verification
# ---------------------------------------------------------------------------

$FinalBranch = (git branch --show-current).Trim()
if ($LASTEXITCODE -ne 0) {
    throw "Unable to verify the final active Git branch."
}

$FinalHead = (git rev-parse HEAD).Trim()
if ($LASTEXITCODE -ne 0) {
    throw "Unable to verify the final Git commit."
}

if ($FinalBranch -ne $ExpectedBranch) {
    throw "Validation changed the active branch unexpectedly."
}

if ($CommittedTreeValidation) {
    $FinalParent = (git rev-parse "HEAD^").Trim()

    if ($LASTEXITCODE -ne 0) {
        throw "Unable to verify the final candidate commit parent."
    }

    $FinalSubject = (git log -1 --format=%s).Trim()

    if ($LASTEXITCODE -ne 0) {
        throw "Unable to verify the final candidate commit subject."
    }

    if ($FinalParent -ne $ExpectedBaseline) {
        throw "Final candidate parent differs from $ExpectedBaseline."
    }

    if ($FinalSubject -ne $ExpectedCommitSubject) {
        throw "Final candidate subject differs from '$ExpectedCommitSubject'."
    }
}
elseif ($FinalHead -ne $ExpectedBaseline) {
    throw "Validation changed repository HEAD unexpectedly."
}


# ---------------------------------------------------------------------------
# Final report
# ---------------------------------------------------------------------------

Write-Host ""
Write-Host "DOMAIN-0011 DETERMINISTIC VALIDATION PASSED" -ForegroundColor Green
Write-Host ""
Write-Host "Branch         : $FinalBranch"
if ($CommittedTreeValidation) {
    Write-Host "Candidate      : $FinalHead"
    Write-Host "Commit parent  : $FinalParent"
}
else {
    Write-Host "Predecessor    : $ExpectedBaseline"
}
Write-Host "Focused tests  : 26 passed"
Write-Host "Total tests    : 431 passed"
Write-Host "Public API     : passed"
Write-Host "Ruff lint      : passed"
Write-Host "Ruff format    : passed"
Write-Host "Git diff check : passed"
Write-Host "Frozen domains : unchanged"
Write-Host "Staged changes : none"
Write-Host ""
Write-Host "Working tree:" -ForegroundColor Cyan

$FinalStatus = @(git status --short --branch)
$FinalStatusExitCode = $LASTEXITCODE

if ($FinalStatusExitCode -ne 0) {
    throw "Unable to report final Git status."
}

if ($CommittedTreeValidation) {
    $FinalPorcelainStatus = @(git status --porcelain=v1 --untracked-files=all)
    $FinalPorcelainExitCode = $LASTEXITCODE

    if ($FinalPorcelainExitCode -ne 0) {
        throw "Unable to verify final committed-tree cleanliness."
    }

    if ($FinalPorcelainStatus.Count -ne 0) {
        throw "Committed-tree validation ended with a dirty index or working tree."
    }
}

$FinalStatus | Write-Host
exit 0
