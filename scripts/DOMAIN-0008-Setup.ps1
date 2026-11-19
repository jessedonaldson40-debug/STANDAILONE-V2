Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$Repository = Split-Path -Parent $PSScriptRoot
Set-Location $Repository

$ExpectedBranch = "feature/domain-0008-governed-calibration-rule-evaluation"
$Branch = (git branch --show-current).Trim()
if ($Branch -ne $ExpectedBranch) {
    throw "Expected branch $ExpectedBranch but found $Branch."
}

$ExpectedBaseline = "ba4af569c17b21513df302bc600f5c000bb5690c"
$Baseline = (git rev-parse HEAD).Trim()
if ($Baseline -ne $ExpectedBaseline) {
    throw "Expected frozen DOMAIN-0007 parent $ExpectedBaseline but found $Baseline."
}

$AllowedPaths = @(
    "docs/adr/ADR-0010-governed-calibration-rule-evaluation.md",
    "docs/build-book/DOMAIN-0008-governed-calibration-rule-evaluation.md",
    "scripts/DOMAIN-0008-Setup.ps1",
    "src/standailone/calibration/__init__.py",
    "src/standailone/calibration/rule_errors.py",
    "src/standailone/calibration/rules.py",
    "tests/unit/calibration/test_rules.py"
)
$ChangedPaths = @()
$ChangedPaths += @(git diff --name-only)
$ChangedPaths += @(git ls-files --others --exclude-standard)
$Unexpected = $ChangedPaths | Where-Object {
    $AllowedPaths -notcontains $_.Replace("\", "/")
}
if ($Unexpected) {
    $Unexpected | Write-Host
    throw "Unexpected repository changes exist. Refusing DOMAIN-0008 validation."
}

$Missing = $AllowedPaths | Where-Object {
    -not (Test-Path (Join-Path $Repository $_.Replace("/", "\")))
}
if ($Missing) {
    $Missing | Write-Host
    throw "A required DOMAIN-0008 artifact is missing."
}

git diff --cached --quiet
if ($LASTEXITCODE -ne 0) {
    throw "Staged changes are not allowed during DOMAIN-0008 validation."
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
    "tests/unit/calibration/test_proposals.py"
)
git diff --quiet HEAD -- $FrozenPaths
if ($LASTEXITCODE -ne 0) {
    throw "A frozen DOMAIN-0006 or DOMAIN-0007 file has changed."
}

$Python = Join-Path $Repository ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    throw "Expected the repository validation environment at $Python."
}

$PythonVersion = (& $Python --version).Trim()
if ($LASTEXITCODE -ne 0 -or $PythonVersion -notmatch "^Python 3\.14\.\d+") {
    throw "Expected Python 3.14.x but found $PythonVersion."
}
Write-Host "Using $PythonVersion"

function Invoke-Python {
    param([Parameter(Mandatory)] [string[]] $Arguments)

    & $Python @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Python validation command failed: $($Arguments -join ' ')"
    }
}

Write-Host "`n===== DOMAIN-0008: GOVERNED CALIBRATION RULE EVALUATION =====" -ForegroundColor Cyan

Invoke-Python @("-m", "ruff", "check", ".")
Invoke-Python @("-m", "ruff", "format", "--check", ".")

$FocusedOutput = & $Python -m pytest tests/unit/calibration/test_rules.py -q
$FocusedExitCode = $LASTEXITCODE
$FocusedOutput | Write-Host
if ($FocusedExitCode -ne 0 -or ($FocusedOutput -join "`n") -notmatch "\b63 passed\b") {
    throw "Focused DOMAIN-0008 tests must report 63 passed."
}

$FullOutput = & $Python -m pytest -q
$FullExitCode = $LASTEXITCODE
$FullOutput | Write-Host
if ($FullExitCode -ne 0 -or ($FullOutput -join "`n") -notmatch "\b349 passed\b") {
    throw "The complete test suite must report 349 passed."
}

git diff --check
if ($LASTEXITCODE -ne 0) {
    throw "git diff --check failed."
}

Write-Host "`nDOMAIN-0008 validation passed." -ForegroundColor Green
git status --short
