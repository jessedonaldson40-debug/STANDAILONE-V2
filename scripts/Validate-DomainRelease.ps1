[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [ValidatePattern("^\d{4}$")]
    [string]$Domain,

    [Parameter(Mandatory)]
    [string]$Title,

    [Parameter(Mandatory)]
    [string]$ExpectedBranch,

    [Parameter(Mandatory)]
    [ValidatePattern("^[0-9a-fA-F]{40}$")]
    [string]$ExpectedCommit,

    [ValidatePattern("^$|^[0-9a-fA-F]{40}$")]
    [string]$ParentCommit = "",

    [string[]]$FrozenPaths = @(),

    [Parameter(Mandatory)]
    [string]$FocusedTests,

    [Parameter(Mandatory)]
    [ValidateRange(0, 1000000)]
    [int]$ExpectedFocusedTests,

    [Parameter(Mandatory)]
    [ValidateRange(0, 1000000)]
    [int]$ExpectedTotalTests,

    [string[]]$ImplementedContracts = @(),

    [string[]]$PreservedBoundaries = @(),

    [string[]]$UnresolvedFollowUps = @(),

    [string[]]$AllowedWorkingTreePaths = @()
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Write-Step {
    param(
        [Parameter(Mandatory)]
        [string]$Message
    )

    Write-Host ""
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Assert-ValidationFailure {
    param(
        [Parameter(Mandatory)]
        [string]$Message
    )

    throw "RELEASE VALIDATION FAILED: $Message"
}

function Invoke-NativeChecked {
    param(
        [Parameter(Mandatory)]
        [string]$Description,

        [Parameter(Mandatory)]
        [scriptblock]$Command
    )

    Write-Step $Description

    & $Command
    $ExitCode = $LASTEXITCODE

    if ($null -ne $ExitCode -and $ExitCode -ne 0) {
        Assert-ValidationFailure "$Description exited with code $ExitCode."
    }
}

function Invoke-PytestChecked {
    param(
        [Parameter(Mandatory)][string]$Description,
        [Parameter(Mandatory)][string]$Python,
        [Parameter(Mandatory)][string[]]$Arguments,
        [Parameter(Mandatory)][int]$ExpectedCount
    )

    Write-Step $Description

    $Output = @(
        & $Python -m pytest @Arguments 2>&1 |
            ForEach-Object {
                $_
                Write-Host $_
            }
    )

    $ExitCode = $LASTEXITCODE

    if ($ExitCode -ne 0) {
        Assert-ValidationFailure "$Description exited with code $ExitCode."
    }

    $Text = $Output -join "`n"
    $Pattern = "(?m)\b$ExpectedCount passed\b"

    if ($Text -notmatch $Pattern) {
        Assert-ValidationFailure "$Description did not report exactly $ExpectedCount passing tests."
    }
}

function ConvertTo-NormalizedRelativePath {
    param([Parameter(Mandatory)][string]$Path)

    return $Path.Replace("\", "/").Trim()
}

function Assert-PathCanBeRebuilt {
    param(
        [Parameter(Mandatory)][string]$Path,
        [Parameter(Mandatory)][bool]$ExpectedDirectory
    )

    if (-not (Test-Path -LiteralPath $Path)) {
        return
    }

    $Item = Get-Item -LiteralPath $Path -Force

    if ($ExpectedDirectory -and -not $Item.PSIsContainer) {
        Assert-ValidationFailure "Expected directory path is occupied by a file: $Path"
    }

    if (-not $ExpectedDirectory -and $Item.PSIsContainer) {
        Assert-ValidationFailure "Expected file path is occupied by a directory: $Path"
    }

    if ($Item.PSIsContainer) {
        Remove-Item -LiteralPath $Path -Recurse -Force
    }
    else {
        Remove-Item -LiteralPath $Path -Force
    }
}

function Test-AllowedWorkingTree {
    param(
        [Parameter(Mandatory)][string]$Repository,
        [string[]]$AllowedPaths = @()
    )

    $StatusLines = @(
        git -C $Repository status --porcelain=v1 --untracked-files=all
    )

    if ($LASTEXITCODE -ne 0) {
        Assert-ValidationFailure "Unable to inspect repository working tree."
    }

    $Allowed = @(
        $AllowedPaths |
            ForEach-Object { ConvertTo-NormalizedRelativePath $_ }
    )

    $Unexpected = @()

    foreach ($Line in $StatusLines) {
        if (-not $Line) {
            continue
        }

        if ($Line.Length -lt 4) {
            $Unexpected += $Line
            continue
        }

        $Path = ConvertTo-NormalizedRelativePath $Line.Substring(3)

        if ($Allowed -notcontains $Path) {
            $Unexpected += $Line
        }
    }

    if ($Unexpected.Count -gt 0) {
        Write-Host "Unexpected working-tree paths:" -ForegroundColor Red
        $Unexpected | ForEach-Object { Write-Host $_ }
        Assert-ValidationFailure "Working tree contains paths not explicitly allowed for release validation."
    }

    return $StatusLines
}

function Test-FrozenPath {
    param(
        [Parameter(Mandatory)][string]$Repository,
        [Parameter(Mandatory)][string]$Parent,
        [string[]]$Paths = @()
    )

    if (-not $Parent -or $Paths.Count -eq 0) {
        return
    }

    $Changed = @(
        git -C $Repository diff --name-only $Parent HEAD -- @Paths
    )

    if ($LASTEXITCODE -ne 0) {
        Assert-ValidationFailure "Unable to compare frozen predecessor paths."
    }

    if ($Changed.Count -gt 0) {
        Write-Host "Frozen predecessor paths changed:" -ForegroundColor Red
        $Changed | ForEach-Object { Write-Host $_ }
        Assert-ValidationFailure "Frozen predecessor files differ from their accepted parent baseline."
    }
}

function Clear-ReleaseEnvironment {
    $Names = @(
        "STANDAILONE_RELEASE_REPOSITORY",
        "STANDAILONE_RELEASE_COMMIT",
        "STANDAILONE_RELEASE_STAGE",
        "STANDAILONE_RELEASE_TAR",
        "STANDAILONE_RELEASE_ZIP",
        "STANDAILONE_RELEASE_VERIFY"
    )

    foreach ($Name in $Names) {
        Remove-Item "Env:\$Name" -ErrorAction SilentlyContinue
    }
}

$ScriptDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepositoryRoot = Split-Path -Parent $ScriptDirectory
$RepositoryRoot = [System.IO.Path]::GetFullPath($RepositoryRoot)

if (-not (Test-Path -LiteralPath (Join-Path $RepositoryRoot "pyproject.toml") -PathType Leaf)) {
    Assert-ValidationFailure "Unable to establish repository root from script location."
}

$SourcePython = Join-Path $RepositoryRoot ".venv\Scripts\python.exe"
$SourceRuff = Join-Path $RepositoryRoot ".venv\Scripts\ruff.exe"

if (-not (Test-Path -LiteralPath $SourcePython -PathType Leaf)) {
    Assert-ValidationFailure "Repository Python environment not found: $SourcePython"
}

if (-not (Test-Path -LiteralPath $SourceRuff -PathType Leaf)) {
    Assert-ValidationFailure "Repository Ruff executable not found: $SourceRuff"
}

$DomainLabel = "DOMAIN-$Domain"
$StagingPath = "C:\StandAIlone\standailone-v2-domain$Domain-final"
$ArtifactPath = "C:\StandAIlone\standailone-v2-domain$Domain-validated.zip"
$VerifyPath = "C:\StandAIlone\standailone-v2-domain$Domain-verify"
$SummaryPath = "C:\StandAIlone\domain$Domain-final-validation-summary.txt"
$TemporaryTar = Join-Path $env:TEMP "standailone-domain$Domain-$ExpectedCommit.tar"

Write-Host ""
Write-Host "StandAIlone $DomainLabel Release Validation" -ForegroundColor Green
Write-Host "===================================================="

Set-Location -LiteralPath $RepositoryRoot

Write-Step "Verify repository checkpoint"

$GitRoot = (& git rev-parse --show-toplevel).Trim()

if ($LASTEXITCODE -ne 0 -or -not $GitRoot) {
    Assert-ValidationFailure "Repository is not a valid Git worktree."
}

$Branch = (& git branch --show-current).Trim()
$Head = (& git rev-parse HEAD).Trim()

Write-Host "Repository : $GitRoot"
Write-Host "Branch     : $Branch"
Write-Host "HEAD       : $Head"

if ($Branch -ne $ExpectedBranch) {
    Assert-ValidationFailure "Expected branch '$ExpectedBranch' but found '$Branch'."
}

if ($Head -ne $ExpectedCommit) {
    Assert-ValidationFailure "Expected HEAD '$ExpectedCommit' but found '$Head'."
}

$OriginalStatus = @(
    Test-AllowedWorkingTree `
        -Repository $RepositoryRoot `
        -AllowedPaths $AllowedWorkingTreePaths
)

if ($OriginalStatus.Count -eq 0) {
    Write-Host "Working tree: clean" -ForegroundColor Green
}
else {
    Write-Host "Allowed local working-tree paths:" -ForegroundColor Yellow
    $OriginalStatus | ForEach-Object { Write-Host $_ }
}

if ($ParentCommit) {
    Test-FrozenPath `
        -Repository $RepositoryRoot `
        -Parent $ParentCommit `
        -Paths $FrozenPaths

    if ($FrozenPaths.Count -gt 0) {
        Write-Host "Frozen predecessor paths: unchanged" -ForegroundColor Green
    }
}

$FocusedTestPath = Join-Path $RepositoryRoot $FocusedTests

if (-not (Test-Path -LiteralPath $FocusedTestPath -PathType Leaf)) {
    Assert-ValidationFailure "Focused test target not found: $FocusedTests"
}

Write-Step "Verify source Python version"

$SourcePythonVersionOutput = @(
    & $SourcePython -c "import sys; print('.'.join(map(str, sys.version_info[:3])))" 2>&1
)

if ($LASTEXITCODE -ne 0) {
    $SourcePythonVersionOutput | ForEach-Object { Write-Host $_ }
    Assert-ValidationFailure "Source Python version inspection failed."
}

$SourcePythonVersion = ($SourcePythonVersionOutput -join "").Trim()

if (-not $SourcePythonVersion) {
    Assert-ValidationFailure "Source Python returned an empty version string."
}

Write-Host "Python     : $SourcePythonVersion"

Invoke-NativeChecked "Source Ruff lint" {
    & $SourceRuff check .
}

Invoke-NativeChecked "Source Ruff format verification" {
    & $SourceRuff format --check .
}

Invoke-PytestChecked `
    -Description "Source focused tests" `
    -Python $SourcePython `
    -Arguments @($FocusedTests, "-q") `
    -ExpectedCount $ExpectedFocusedTests

Invoke-PytestChecked `
    -Description "Source complete regression suite" `
    -Python $SourcePython `
    -Arguments @("-q") `
    -ExpectedCount $ExpectedTotalTests

Invoke-NativeChecked "Source Git diff whitespace verification" {
    & git diff --check
}

Invoke-NativeChecked "Source staged Git diff whitespace verification" {
    & git diff --cached --check
}

Write-Step "Prepare release output paths"

Assert-PathCanBeRebuilt -Path $StagingPath -ExpectedDirectory $true
Assert-PathCanBeRebuilt -Path $ArtifactPath -ExpectedDirectory $false
Assert-PathCanBeRebuilt -Path $VerifyPath -ExpectedDirectory $true
Assert-PathCanBeRebuilt -Path $SummaryPath -ExpectedDirectory $false

if (Test-Path -LiteralPath $TemporaryTar) {
    Remove-Item -LiteralPath $TemporaryTar -Force
}

New-Item -ItemType Directory -Path $StagingPath | Out-Null

Write-Step "Export exact committed Git tree"

& git archive --format=tar --output=$TemporaryTar $ExpectedCommit

if ($LASTEXITCODE -ne 0) {
    Assert-ValidationFailure "git archive failed."
}

$env:STANDAILONE_RELEASE_REPOSITORY = $RepositoryRoot
$env:STANDAILONE_RELEASE_COMMIT = $ExpectedCommit
$env:STANDAILONE_RELEASE_STAGE = $StagingPath
$env:STANDAILONE_RELEASE_TAR = $TemporaryTar
$env:STANDAILONE_RELEASE_ZIP = $ArtifactPath

$ArtifactBuilder = @'
import hashlib
import os
import subprocess
import tarfile
import zipfile
from pathlib import Path, PurePosixPath

repo = Path(os.environ["STANDAILONE_RELEASE_REPOSITORY"])
commit = os.environ["STANDAILONE_RELEASE_COMMIT"]
stage = Path(os.environ["STANDAILONE_RELEASE_STAGE"])
tar_path = Path(os.environ["STANDAILONE_RELEASE_TAR"])
zip_path = Path(os.environ["STANDAILONE_RELEASE_ZIP"])

tree_lines = subprocess.run(
    ["git", "-C", str(repo), "ls-tree", "-r", "--full-tree", commit],
    check=True,
    capture_output=True,
    text=True,
    encoding="utf-8",
).stdout.splitlines()

records = {}

for line in tree_lines:
    metadata, name = line.split("\t", 1)
    mode, object_type, oid = metadata.split()

    if object_type != "blob" or mode not in {"100644", "100755"}:
        raise SystemExit(
            f"Unsupported committed entry: mode={mode} type={object_type} path={name}"
        )

    records[name] = (mode, oid)

expected = set(records)

for existing in sorted(stage.rglob("*"), reverse=True):
    if existing.is_file() or existing.is_symlink():
        existing.unlink()
    elif existing.is_dir():
        try:
            existing.rmdir()
        except OSError:
            pass

with tarfile.open(tar_path, "r:") as archive:
    seen = set()

    for member in archive.getmembers():
        raw_name = member.name.rstrip("/")

        if not raw_name:
            continue

        if raw_name in seen:
            raise SystemExit(f"Duplicate archive path: {raw_name}")

        seen.add(raw_name)
        pure = PurePosixPath(raw_name)

        if pure.is_absolute() or ".." in pure.parts:
            raise SystemExit(f"Unsafe archive path: {raw_name}")

        target = stage / Path(*pure.parts)

        if member.isdir():
            target.mkdir(parents=True, exist_ok=True)
            continue

        if not member.isfile():
            raise SystemExit(f"Unexpected non-file archive member: {raw_name}")

        source = archive.extractfile(member)

        if source is None:
            raise SystemExit(f"Unable to read archive member: {raw_name}")

        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read())

actual_files = {
    path.relative_to(stage).as_posix()
    for path in stage.rglob("*")
    if path.is_file()
}

if actual_files != expected:
    raise SystemExit(
        "Staging manifest mismatch: "
        f"missing={sorted(expected - actual_files)}, "
        f"extra={sorted(actual_files - expected)}"
    )

forbidden_dirs = {
    ".git",
    ".venv",
    ".venv-validation",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    "htmlcov",
    ".vscode",
    ".idea",
    ".vs",
}

forbidden_files = {
    ".coverage",
    "coverage.xml",
    "thumbs.db",
    ".ds_store",
}

contamination = []

for name in sorted(actual_files):
    pure = PurePosixPath(name)
    lowered_parts = [part.lower() for part in pure.parts]
    filename = pure.name.lower()

    if any(part in forbidden_dirs for part in lowered_parts):
        contamination.append(name)

    if any(part.endswith(".egg-info") for part in lowered_parts):
        contamination.append(name)

    if filename.endswith((".pyc", ".pyo", ".log", ".swp", ".swo")):
        contamination.append(name)

    if filename in forbidden_files:
        contamination.append(name)

if contamination:
    raise SystemExit(
        f"Generated/local contamination detected: {sorted(set(contamination))}"
    )

for name in sorted(expected):
    staged_path = stage / Path(*PurePosixPath(name).parts)
    staged_bytes = staged_path.read_bytes()

    committed_bytes = subprocess.run(
        ["git", "-C", str(repo), "show", f"{commit}:{name}"],
        check=True,
        capture_output=True,
    ).stdout

    if staged_bytes != committed_bytes:
        raise SystemExit(f"Staged bytes differ from committed Git blob: {name}")

if zip_path.exists():
    if zip_path.is_dir():
        raise SystemExit(f"ZIP path unexpectedly contains a directory: {zip_path}")

    zip_path.unlink()

with zipfile.ZipFile(
    zip_path,
    "w",
    compression=zipfile.ZIP_DEFLATED,
    compresslevel=9,
) as archive:
    for name in sorted(actual_files):
        source = stage / Path(*PurePosixPath(name).parts)
        archive.write(source, arcname=name)

with zipfile.ZipFile(zip_path, "r") as archive:
    archive_names = archive.namelist()

    if len(archive_names) != len(set(archive_names)):
        raise SystemExit("ZIP contains duplicate paths.")

    zip_manifest = set(archive_names)

    if zip_manifest != expected:
        raise SystemExit(
            "ZIP manifest mismatch: "
            f"missing={sorted(expected - zip_manifest)}, "
            f"extra={sorted(zip_manifest - expected)}"
        )

    for name in sorted(expected):
        staged_path = stage / Path(*PurePosixPath(name).parts)

        if archive.read(name) != staged_path.read_bytes():
            raise SystemExit(f"ZIP bytes differ from staging: {name}")

hash_value = hashlib.sha256(zip_path.read_bytes()).hexdigest().upper()

print(f"COMMITTED_FILE_COUNT={len(expected)}")
print("STAGING_MANIFEST=EXACT")
print("STAGING_BYTES=IDENTICAL_TO_GIT")
print("CONTAMINATION=PASS")
print("ZIP_MANIFEST=EXACT")
print("ZIP_BYTES=IDENTICAL_TO_STAGING")
print(f"ZIP_SIZE_BYTES={zip_path.stat().st_size}")
print(f"ZIP_SHA256={hash_value}")
'@

$PreviousErrorActionPreference = $ErrorActionPreference
$ErrorActionPreference = "Continue"

try {
    $ArtifactBuildOutput = @(
        $ArtifactBuilder | & $SourcePython - 2>&1 |
            ForEach-Object {
                $_
                Write-Host $_
            }
    )

    $ArtifactBuildExitCode = $LASTEXITCODE
}
finally {
    $ErrorActionPreference = $PreviousErrorActionPreference
}

if ($ArtifactBuildExitCode -ne 0) {
    Remove-Item -LiteralPath $TemporaryTar -Force -ErrorAction SilentlyContinue
    Clear-ReleaseEnvironment

    Assert-ValidationFailure (
        "Artifact construction or committed-tree verification failed " +
        "with exit code $ArtifactBuildExitCode."
    )
}

Remove-Item -LiteralPath $TemporaryTar -Force -ErrorAction SilentlyContinue
Clear-ReleaseEnvironment

$ArtifactBuildText = $ArtifactBuildOutput -join "`n"

if ($ArtifactBuildText -notmatch "COMMITTED_FILE_COUNT=(\d+)") {
    Assert-ValidationFailure "Artifact builder did not report committed file count."
}

$CommittedFileCount = [int]$Matches[1]

if ($ArtifactBuildText -notmatch "ZIP_SIZE_BYTES=(\d+)") {
    Assert-ValidationFailure "Artifact builder did not report ZIP size."
}

$ArtifactSize = [int64]$Matches[1]

if ($ArtifactBuildText -notmatch "ZIP_SHA256=([0-9A-F]{64})") {
    Assert-ValidationFailure "Artifact builder did not report SHA-256."
}

$ArtifactHash = $Matches[1]

Write-Step "Fresh extraction and pre-environment contamination verification"

New-Item -ItemType Directory -Path $VerifyPath | Out-Null

$env:STANDAILONE_RELEASE_VERIFY = $VerifyPath
$env:STANDAILONE_RELEASE_ZIP = $ArtifactPath

$ExtractionVerifier = @'
import os
import zipfile
from pathlib import Path, PurePosixPath

verify = Path(os.environ["STANDAILONE_RELEASE_VERIFY"]).resolve()
zip_path = Path(os.environ["STANDAILONE_RELEASE_ZIP"])

forbidden_dirs = {
    ".git",
    ".venv",
    ".venv-validation",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    "htmlcov",
    ".vscode",
    ".idea",
    ".vs",
}

forbidden_files = {
    ".coverage",
    "coverage.xml",
    "thumbs.db",
    ".ds_store",
}

with zipfile.ZipFile(zip_path, "r") as archive:
    archive_names = archive.namelist()

    if len(archive_names) != len(set(archive_names)):
        raise SystemExit("ZIP contains duplicate paths.")

    expected = set(archive_names)

    for name in archive_names:
        pure = PurePosixPath(name)

        if pure.is_absolute() or ".." in pure.parts:
            raise SystemExit(f"Unsafe ZIP path: {name}")

        target = (verify / Path(*pure.parts)).resolve()

        if target != verify and verify not in target.parents:
            raise SystemExit(f"ZIP member escapes verification directory: {name}")

        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(archive.read(name))

actual = {
    path.relative_to(verify).as_posix()
    for path in verify.rglob("*")
    if path.is_file()
}

if actual != expected:
    raise SystemExit(
        "Extracted manifest mismatch: "
        f"missing={sorted(expected - actual)}, extra={sorted(actual - expected)}"
    )

contamination = []

for name in sorted(actual):
    pure = PurePosixPath(name)
    lowered_parts = [part.lower() for part in pure.parts]
    filename = pure.name.lower()

    if any(part in forbidden_dirs for part in lowered_parts):
        contamination.append(name)

    if any(part.endswith(".egg-info") for part in lowered_parts):
        contamination.append(name)

    if filename.endswith((".pyc", ".pyo", ".log", ".swp", ".swo")):
        contamination.append(name)

    if filename in forbidden_files:
        contamination.append(name)

if contamination:
    raise SystemExit(
        f"Pre-environment contamination found: {sorted(set(contamination))}"
    )

print(f"EXTRACTED_FILE_COUNT={len(actual)}")
print("EXTRACTED_MANIFEST=EXACT")
print("PRE_ENVIRONMENT_CONTAMINATION=PASS")
'@

$ExtractionVerifier | & $SourcePython - 2>&1 |
    ForEach-Object {
        Write-Host $_
    }

$ExtractionExitCode = $LASTEXITCODE

if ($ExtractionExitCode -ne 0) {
    Clear-ReleaseEnvironment
    Assert-ValidationFailure "Fresh extraction verification failed with exit code $ExtractionExitCode."
}

Clear-ReleaseEnvironment

Write-Step "Create fresh Python 3.14 validation environment"

$VerifyVenv = Join-Path $VerifyPath ".venv"
$VerifyPython = Join-Path $VerifyVenv "Scripts\python.exe"
$VerifyRuff = Join-Path $VerifyVenv "Scripts\ruff.exe"

& $SourcePython -m venv $VerifyVenv

if ($LASTEXITCODE -ne 0) {
    Assert-ValidationFailure "Fresh Python environment creation failed."
}

$FreshVersionOutput = @(
    & $VerifyPython -c "import sys; print('.'.join(map(str, sys.version_info[:3])))" 2>&1
)

if ($LASTEXITCODE -ne 0) {
    $FreshVersionOutput | ForEach-Object { Write-Host $_ }
    Assert-ValidationFailure "Fresh Python version inspection failed."
}

$FreshPythonVersion = ($FreshVersionOutput -join "").Trim()

if (-not $FreshPythonVersion.StartsWith("3.14.")) {
    Assert-ValidationFailure "Fresh environment must use Python 3.14.x; found $FreshPythonVersion."
}

Write-Host "Fresh Python: $FreshPythonVersion"

Write-Step "Install extracted artifact editable with development dependencies"

Push-Location -LiteralPath $VerifyPath

try {
    & $VerifyPython -m pip install -e ".[dev]"

    if ($LASTEXITCODE -ne 0) {
        Assert-ValidationFailure "Fresh editable installation failed."
    }

    $PipShow = @(
        & $VerifyPython -m pip show standailone-v2
    )

    if ($LASTEXITCODE -ne 0) {
        Assert-ValidationFailure "Unable to inspect fresh editable installation."
    }

    $EditableLine = @(
        $PipShow |
            Where-Object { $_ -like "Editable project location:*" }
    )

    if ($EditableLine.Count -ne 1) {
        Assert-ValidationFailure "Fresh installation did not expose one editable project location."
    }

    $EditableLocation = (
        $EditableLine[0] -replace "^Editable project location:\s*", ""
    ).Trim()

    $ExpectedEditable = [System.IO.Path]::GetFullPath($VerifyPath).TrimEnd("\")
    $ActualEditable = [System.IO.Path]::GetFullPath($EditableLocation).TrimEnd("\")

    if ($ExpectedEditable -ne $ActualEditable) {
        Assert-ValidationFailure "Editable install points to '$ActualEditable' instead of '$ExpectedEditable'."
    }

    Write-Host "Editable location: $ActualEditable"

    Invoke-NativeChecked "Fresh Ruff lint" {
        & $VerifyRuff check .
    }

    Invoke-NativeChecked "Fresh Ruff format verification" {
        & $VerifyRuff format --check .
    }

    Invoke-PytestChecked `
        -Description "Fresh focused tests" `
        -Python $VerifyPython `
        -Arguments @($FocusedTests, "-q") `
        -ExpectedCount $ExpectedFocusedTests

    Invoke-PytestChecked `
        -Description "Fresh complete regression suite" `
        -Python $VerifyPython `
        -Arguments @("-q") `
        -ExpectedCount $ExpectedTotalTests
}
finally {
    Pop-Location
}

Write-Step "Verify original repository remains unchanged"

$FinalBranch = (& git -C $RepositoryRoot branch --show-current).Trim()
$FinalHead = (& git -C $RepositoryRoot rev-parse HEAD).Trim()

if ($FinalBranch -ne $ExpectedBranch) {
    Assert-ValidationFailure "Repository branch changed during release validation."
}

if ($FinalHead -ne $ExpectedCommit) {
    Assert-ValidationFailure "Repository HEAD changed during release validation."
}

$FinalStatus = @(
    Test-AllowedWorkingTree `
        -Repository $RepositoryRoot `
        -AllowedPaths $AllowedWorkingTreePaths
)

$OriginalNormalized = @($OriginalStatus | Sort-Object)
$FinalNormalized = @($FinalStatus | Sort-Object)

if (($OriginalNormalized -join "`n") -ne ($FinalNormalized -join "`n")) {
    Write-Host "Original status:" -ForegroundColor Yellow
    $OriginalNormalized | ForEach-Object { Write-Host $_ }

    Write-Host "Final status:" -ForegroundColor Yellow
    $FinalNormalized | ForEach-Object { Write-Host $_ }

    Assert-ValidationFailure "Original repository working-tree state changed during release validation."
}

if ($ParentCommit) {
    Test-FrozenPath `
        -Repository $RepositoryRoot `
        -Parent $ParentCommit `
        -Paths $FrozenPaths
}

Write-Step "Verify final artifact metadata"

$FinalArtifact = Get-Item -LiteralPath $ArtifactPath
$FinalHash = (Get-FileHash -LiteralPath $ArtifactPath -Algorithm SHA256).Hash.ToUpperInvariant()

if ($FinalArtifact.Length -ne $ArtifactSize) {
    Assert-ValidationFailure "Artifact size changed after construction."
}

if ($FinalHash -ne $ArtifactHash) {
    Assert-ValidationFailure "Artifact SHA-256 changed after construction."
}

Write-Host "Artifact : $ArtifactPath"
Write-Host "Size     : $($FinalArtifact.Length) bytes"
Write-Host "SHA-256  : $FinalHash"

Write-Step "Write final validation summary"

$SummaryLines = @(
    "$DomainLabel FINAL VALIDATION SUMMARY"
    ""
    "Disposition: ACCEPTED"
    "Domain: $DomainLabel - $Title"
    "Source branch: $ExpectedBranch"
    "Exact source commit: $ExpectedCommit"
)

if ($ParentCommit) {
    $SummaryLines += "Frozen predecessor commit: $ParentCommit"
}

$SummaryLines += @(
    "Source working tree: unchanged"
    "Python source environment: $SourcePythonVersion"
    "Python fresh environment: $FreshPythonVersion"
    ""
    "SOURCE VALIDATION"
    "- Ruff lint: PASS"
    "- Ruff format verification: PASS"
    "- Focused tests: PASS ($ExpectedFocusedTests passed)"
    "- Complete pytest suite: PASS ($ExpectedTotalTests passed)"
    "- git diff --check: PASS"
    "- git diff --cached --check: PASS"
    ""
    "FRESH ARTIFACT VALIDATION"
    '- Editable installation: PASS (python -m pip install -e ".[dev]")'
    "- Editable project location: $VerifyPath"
    "- Fresh Ruff lint: PASS"
    "- Fresh Ruff format verification: PASS"
    "- Fresh focused tests: PASS ($ExpectedFocusedTests passed)"
    "- Fresh complete pytest suite: PASS ($ExpectedTotalTests passed)"
    "- Artifact file manifest: exact committed Git tree ($CommittedFileCount files)"
    "- Staging bytes: byte-identical to committed Git blobs"
    "- ZIP contents: byte-identical to clean staging"
    "- Pre-environment contamination scan: PASS"
    "- Discrepancy between committed source and packaged artifact: none"
    ""
    "CANONICAL ARTIFACT"
    "- Path: $ArtifactPath"
    "- Size: $ArtifactSize bytes"
    "- SHA-256: $ArtifactHash"
    "- Staging path: $StagingPath"
    "- Verification path: $VerifyPath"
)

if ($ImplementedContracts.Count -gt 0) {
    $SummaryLines += ""
    $SummaryLines += "IMPLEMENTED PUBLIC CONTRACTS"

    foreach ($Contract in $ImplementedContracts) {
        $SummaryLines += "- $Contract"
    }
}

if ($PreservedBoundaries.Count -gt 0) {
    $SummaryLines += ""
    $SummaryLines += "PRESERVED ARCHITECTURAL BOUNDARIES"

    foreach ($Boundary in $PreservedBoundaries) {
        $SummaryLines += "- $Boundary"
    }
}

if ($UnresolvedFollowUps.Count -gt 0) {
    $SummaryLines += ""
    $SummaryLines += "UNRESOLVED ENGINEERING FOLLOW-UPS"

    foreach ($FollowUp in $UnresolvedFollowUps) {
        $SummaryLines += "- $FollowUp"
    }
}

$SummaryLines += ""
$SummaryLines += "No push, merge, tag, publication, or main-branch modification was performed by this validator."

[System.IO.File]::WriteAllLines(
    $SummaryPath,
    $SummaryLines,
    [System.Text.UTF8Encoding]::new($false)
)

if (-not (Test-Path -LiteralPath $SummaryPath -PathType Leaf)) {
    Assert-ValidationFailure "Validation summary was not created."
}

Write-Host "Summary  : $SummaryPath"

Write-Host ""
Write-Host "====================================================" -ForegroundColor Green
Write-Host "$DomainLabel RELEASE VALIDATION: ACCEPTED" -ForegroundColor Green
Write-Host "===================================================="
Write-Host "Branch        : $ExpectedBranch"
Write-Host "Commit        : $ExpectedCommit"
Write-Host "Focused tests : $ExpectedFocusedTests passed"
Write-Host "Full suite    : $ExpectedTotalTests passed"
Write-Host "Files         : $CommittedFileCount committed files"
Write-Host "Artifact      : $ArtifactPath"
Write-Host "Size          : $ArtifactSize bytes"
Write-Host "SHA-256       : $ArtifactHash"
Write-Host "Summary       : $SummaryPath"
Write-Host ""