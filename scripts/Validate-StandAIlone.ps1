[CmdletBinding()]
param(
    [string]$FocusedTests = "",
    [int]$ExpectedFocusedTests = -1,
    [int]$ExpectedTotalTests = -1,
    [switch]$SkipFullSuite
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)
    Write-Host ""
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Fail {
    param([string]$Message)
    Write-Host ""
    Write-Host "VALIDATION FAILED: $Message" -ForegroundColor Red
    exit 1
}

function Invoke-Checked {
    param(
        [string]$Description,
        [scriptblock]$Command
    )

    Write-Step $Description

    & $Command
    $exitCode = $LASTEXITCODE

    if ($null -ne $exitCode -and $exitCode -ne 0) {
        Fail "$Description exited with code $exitCode."
    }
}

function Invoke-PytestChecked {
    param(
        [string]$Description,
        [string[]]$Arguments,
        [int]$ExpectedCount = -1
    )

    Write-Step $Description

    $output = @(
        & $script:Python -m pytest @Arguments 2>&1 |
            ForEach-Object {
                $_
                Write-Host $_
            }
    )

    $exitCode = $LASTEXITCODE

    if ($exitCode -ne 0) {
        Fail "$Description exited with code $exitCode."
    }

    $text = $output -join "`n"

    if ($ExpectedCount -ge 0) {
        $pattern = "(?m)\b$ExpectedCount passed\b"

        if ($text -notmatch $pattern) {
            Fail "$Description did not report exactly $ExpectedCount passing tests."
        }
    }

    return $text
}

Write-Host ""
Write-Host "StandAIlone Local Validation" -ForegroundColor Green
Write-Host "============================"

# Resolve repository root from this script's location.
$ScriptDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepositoryRoot = Split-Path -Parent $ScriptDirectory

if (-not (Test-Path -LiteralPath (Join-Path $RepositoryRoot "pyproject.toml"))) {
    Fail "Repository root could not be established from $RepositoryRoot."
}

Set-Location -LiteralPath $RepositoryRoot

Write-Step "Repository identity"

$GitRoot = (& git rev-parse --show-toplevel 2>$null).Trim()

if ($LASTEXITCODE -ne 0 -or -not $GitRoot) {
    Fail "Current project is not a Git repository."
}

if (
    [System.IO.Path]::GetFullPath($GitRoot).TrimEnd("\") -ne
    [System.IO.Path]::GetFullPath($RepositoryRoot).TrimEnd("\")
) {
    Fail "Resolved Git root does not match script repository root."
}

$Branch = (& git branch --show-current).Trim()
$Head = (& git rev-parse HEAD).Trim()

Write-Host "Repository : $GitRoot"
Write-Host "Branch     : $Branch"
Write-Host "HEAD       : $Head"

# Use the repository virtual environment only.
$script:Python = Join-Path $RepositoryRoot ".venv\Scripts\python.exe"
$Ruff = Join-Path $RepositoryRoot ".venv\Scripts\ruff.exe"

if (-not (Test-Path -LiteralPath $script:Python -PathType Leaf)) {
    Fail "Repository Python environment was not found at $script:Python."
}

if (-not (Test-Path -LiteralPath $Ruff -PathType Leaf)) {
    Fail "Repository Ruff executable was not found at $Ruff."
}

Write-Step "Python environment"

& $script:Python --version

if ($LASTEXITCODE -ne 0) {
    Fail "Repository Python interpreter failed to start."
}

Write-Host "Python path: $script:Python"

Invoke-Checked "Ruff lint" {
    & $Ruff check .
}

Invoke-Checked "Ruff format verification" {
    & $Ruff format --check .
}

if ($FocusedTests) {
    $FocusedPath = Join-Path $RepositoryRoot $FocusedTests

    if (-not (Test-Path -LiteralPath $FocusedPath -PathType Leaf)) {
        Fail "Focused test target was not found: $FocusedTests"
    }

    [void](Invoke-PytestChecked `
        -Description "Focused pytest: $FocusedTests" `
        -Arguments @($FocusedTests, "-q") `
        -ExpectedCount $ExpectedFocusedTests)
}

if (-not $SkipFullSuite) {
    [void](Invoke-PytestChecked `
        -Description "Complete pytest regression suite" `
        -Arguments @("-q") `
        -ExpectedCount $ExpectedTotalTests)
}

Invoke-Checked "Git diff whitespace verification" {
    & git diff --check
}

Invoke-Checked "Staged Git diff whitespace verification" {
    & git diff --cached --check
}

Write-Step "Working-tree state"

$Status = @(git status --short --untracked-files=all)

if ($LASTEXITCODE -ne 0) {
    Fail "Unable to inspect Git working-tree state."
}

if ($Status.Count -eq 0) {
    Write-Host "Working tree: clean" -ForegroundColor Green
}
else {
    Write-Host "Working tree contains changes:" -ForegroundColor Yellow
    $Status | ForEach-Object { Write-Host $_ }
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "STANDAILONE VALIDATION: PASS" -ForegroundColor Green
Write-Host "========================================"
Write-Host "Branch        : $Branch"
Write-Host "HEAD          : $Head"
Write-Host "Ruff lint     : PASS"
Write-Host "Ruff format   : PASS"

if ($FocusedTests) {
    if ($ExpectedFocusedTests -ge 0) {
        Write-Host "Focused tests : PASS ($ExpectedFocusedTests expected)"
    }
    else {
        Write-Host "Focused tests : PASS"
    }
}

if (-not $SkipFullSuite) {
    if ($ExpectedTotalTests -ge 0) {
        Write-Host "Full suite    : PASS ($ExpectedTotalTests expected)"
    }
    else {
        Write-Host "Full suite    : PASS"
    }
}

Write-Host "Diff check    : PASS"
Write-Host ""