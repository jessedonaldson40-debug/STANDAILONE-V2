Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$Repository = Split-Path -Parent $PSScriptRoot
Set-Location $Repository

$ExpectedBranch = "feature/domain-0009-governed-calibration-authority-decisions"
$ExpectedBaseline = "2e06bbfb2504c6614b3b0e22444f1e2b34d4c81f"

Write-Host ""
Write-Host "=== DOMAIN-0009 Governed Calibration Authority Decisions ===" -ForegroundColor Cyan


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

if ($Head -ne $ExpectedBaseline) {
    throw "Expected frozen DOMAIN-0008 predecessor $ExpectedBaseline but found $Head."
}

Write-Host "Branch       : $Branch"
Write-Host "Predecessor  : $Head"


# ---------------------------------------------------------------------------
# Approved DOMAIN-0009 change boundary
# ---------------------------------------------------------------------------

$AllowedPaths = @(
    "docs/adr/ADR-0011-governed-calibration-authority-decisions.md",
    "docs/build-book/DOMAIN-0009-governed-calibration-authority-decisions.md",
    "scripts/DOMAIN-0009-Setup.ps1",
    "src/standailone/calibration/__init__.py",
    "src/standailone/calibration/authority.py",
    "src/standailone/calibration/authority_errors.py",
    "tests/unit/calibration/test_authority.py"
)

$ChangedPaths = @()

$ChangedPaths += @(git diff --name-only)

if ($LASTEXITCODE -ne 0) {
    throw "Unable to inspect modified repository paths."
}

$ChangedPaths += @(git ls-files --others --exclude-standard)

if ($LASTEXITCODE -ne 0) {
    throw "Unable to inspect untracked repository paths."
}

$UnexpectedPaths = $ChangedPaths |
    Sort-Object -Unique |
    Where-Object {
        $NormalizedPath = $_.Replace("\", "/")
        $AllowedPaths -notcontains $NormalizedPath
    }

if ($UnexpectedPaths) {
    Write-Host ""
    Write-Host "Unexpected repository changes:" -ForegroundColor Red
    $UnexpectedPaths | ForEach-Object {
        Write-Host "  $_"
    }

    throw "Unexpected repository changes exist. Refusing DOMAIN-0009 validation."
}


# ---------------------------------------------------------------------------
# Required DOMAIN-0009 artifacts
# ---------------------------------------------------------------------------

$MissingArtifacts = $AllowedPaths |
    Where-Object {
        $NativePath = $_.Replace("/", "\")
        -not (Test-Path -LiteralPath (Join-Path $Repository $NativePath))
    }

if ($MissingArtifacts) {
    Write-Host ""
    Write-Host "Missing DOMAIN-0009 artifacts:" -ForegroundColor Red
    $MissingArtifacts | ForEach-Object {
        Write-Host "  $_"
    }

    throw "A required DOMAIN-0009 artifact is missing."
}

Write-Host "Artifacts     : complete"


# ---------------------------------------------------------------------------
# No staged changes during development validation
# ---------------------------------------------------------------------------

git diff --cached --quiet

if ($LASTEXITCODE -ne 0) {
    throw "Staged changes are not allowed during DOMAIN-0009 development validation."
}

Write-Host "Staging       : clean"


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
    "tests/unit/calibration/test_rules.py"
)

git diff --quiet HEAD -- $FrozenPaths

if ($LASTEXITCODE -ne 0) {
    throw "A frozen DOMAIN-0006, DOMAIN-0007, or DOMAIN-0008 artifact has changed."
}

Write-Host "Frozen domains : unchanged"


# ---------------------------------------------------------------------------
# Repository Python environment
# ---------------------------------------------------------------------------

$Python = Join-Path $Repository ".venv\Scripts\python.exe"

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

Write-Host "Python        : $PythonVersion"
Write-Host "Interpreter   : $Python"


# ---------------------------------------------------------------------------
# Public API smoke test
# ---------------------------------------------------------------------------

Write-Host ""
Write-Host "==> DOMAIN-0009 public API smoke test" -ForegroundColor Cyan

$PublicApiCommand = "from standailone.calibration import CalibrationAuthorityDecision, CalibrationDecisionDisposition, CalibrationAuthorityError, CalibrationAuthorityConflictError, InvalidCalibrationAuthorityError, validate_calibration_authority_decision; print('DOMAIN-0009 PUBLIC API: PASS')"

$PublicApiOutput = & $Python -c $PublicApiCommand
$PublicApiExitCode = $LASTEXITCODE

$PublicApiOutput | Write-Host

if ($PublicApiExitCode -ne 0) {
    throw "DOMAIN-0009 public API smoke test failed."
}

if (($PublicApiOutput -join "`n") -notmatch "DOMAIN-0009 PUBLIC API: PASS") {
    throw "DOMAIN-0009 public API smoke test did not report PASS."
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
# Focused DOMAIN-0009 tests
# ---------------------------------------------------------------------------

Write-Host ""
Write-Host "==> DOMAIN-0009 focused tests" -ForegroundColor Cyan

$FocusedOutput = & $Python -m pytest tests/unit/calibration/test_authority.py -q

$FocusedExitCode = $LASTEXITCODE

$FocusedOutput | Write-Host

if ($FocusedExitCode -ne 0) {
    throw "DOMAIN-0009 focused tests failed."
}

$FocusedText = $FocusedOutput -join "`n"

if ($FocusedText -notmatch "20 passed") {
    throw "Expected 20 focused DOMAIN-0009 tests to pass."
}


# ---------------------------------------------------------------------------
# Full regression suite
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

if ($FullText -notmatch "369 passed") {
    throw "Expected 369 total tests to pass."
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
# Final report
# ---------------------------------------------------------------------------

Write-Host ""
Write-Host "DOMAIN-0009 DEVELOPMENT VALIDATION PASSED" -ForegroundColor Green
Write-Host ""
Write-Host "Branch         : $Branch"
Write-Host "Predecessor    : $ExpectedBaseline"
Write-Host "Focused tests  : 20 passed"
Write-Host "Total tests    : 369 passed"
Write-Host "Ruff lint      : passed"
Write-Host "Ruff format    : passed"
Write-Host "Git diff check : passed"
Write-Host "Frozen domains : unchanged"
Write-Host "Staged changes : none"
Write-Host ""
Write-Host "Working tree:" -ForegroundColor Cyan

git status --short --branch