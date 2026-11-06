$ErrorActionPreference = "Stop"

$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)

$Repo = "C:\StandAIlone\repositories\standailone-v2"

Set-Location -LiteralPath $Repo

Write-Host ""
Write-Host "==================================================" -ForegroundColor Cyan
Write-Host " STANDAILONE V2 - PYTHON PROJECT FOUNDATION" -ForegroundColor Cyan
Write-Host " ENV-0002" -ForegroundColor Cyan
Write-Host "==================================================" -ForegroundColor Cyan
Write-Host ""


# ------------------------------------------------------------
# Verify V2 virtual environment
# ------------------------------------------------------------

Write-Host "[1/7] Verifying V2 Python environment..." -ForegroundColor Yellow

$VenvPython = "$Repo\.venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $VenvPython -PathType Leaf)) {
    throw "V2 virtual environment Python interpreter not found."
}

$PythonVersion = & $VenvPython --version

Write-Host "Interpreter: $VenvPython"
Write-Host "Version:     $PythonVersion"

if ($PythonVersion -notmatch "Python 3\.14\.") {
    throw "ENV-0002 requires the controlled Python 3.14 environment."
}

Write-Host "Python runtime verification PASS." -ForegroundColor Green


# ------------------------------------------------------------
# pyproject.toml
# ------------------------------------------------------------

Write-Host ""
Write-Host "[2/7] Creating pyproject.toml..." -ForegroundColor Yellow

$PyProject = @'
[build-system]
requires = ["setuptools>=77"]
build-backend = "setuptools.build_meta"


[project]
name = "standailone-v2"
version = "0.1.0"
description = "StandAIlone V2 governed automotive engineering and calibration platform."
readme = "README.md"
requires-python = ">=3.14,<3.15"

authors = [
    { name = "Jesse" }
]

dependencies = []


[project.optional-dependencies]
dev = [
    "pytest>=9,<10",
    "ruff",
]


[tool.setuptools.packages.find]
where = ["src"]


[tool.pytest]
minversion = "9.0"
testpaths = ["tests"]
addopts = [
    "-ra",
    "--strict-config",
    "--strict-markers",
]


[tool.ruff]
target-version = "py314"
line-length = 100
extend-exclude = [
    ".venv",
]


[tool.ruff.lint]
select = [
    "E",
    "F",
    "W",
    "I",
    "UP",
    "B",
    "RUF",
]


[tool.ruff.format]
quote-style = "double"
indent-style = "space"
line-ending = "auto"
'@

[System.IO.File]::WriteAllText("$Repo\pyproject.toml", $PyProject, $Utf8NoBom)


# ------------------------------------------------------------
# Package initialization
# ------------------------------------------------------------

Write-Host "[3/7] Initializing StandAIlone Python package..." -ForegroundColor Yellow

$PackageInit = @'
"""StandAIlone V2 engineering platform.

StandAIlone V2 provides governed automotive engineering,
simulation, calibration, diagnostics, analysis, and validation
capabilities.

Engineering results produced by the platform must preserve
their provenance, assumptions, validity limits, and validation
state where applicable.
"""

__version__ = "0.1.0"
'@

[System.IO.File]::WriteAllText("$Repo\src\standailone\__init__.py", $PackageInit + [Environment]::NewLine, $Utf8NoBom)


# ------------------------------------------------------------
# Environment test
# ------------------------------------------------------------

Write-Host "[4/7] Creating environment test..." -ForegroundColor Yellow

$EnvironmentTest = @'
"""Tests for the controlled StandAIlone V2 runtime environment."""

import sys

import standailone


def test_python_runtime_is_314() -> None:
    """Verify the controlled runtime uses Python 3.14."""
    assert sys.version_info.major == 3
    assert sys.version_info.minor == 14


def test_package_identity() -> None:
    """Verify the StandAIlone package can be imported."""
    assert standailone.__version__ == "0.1.0"
'@

[System.IO.File]::WriteAllText("$Repo\tests\unit\test_environment.py", $EnvironmentTest + [Environment]::NewLine, $Utf8NoBom)


# ------------------------------------------------------------
# ADR-0002
# ------------------------------------------------------------

Write-Host "[5/7] Creating ADR-0002..." -ForegroundColor Yellow

$ADR = @'
# ADR-0002: Python Runtime Policy

## Status

Accepted

## Context

StandAIlone V2 requires a controlled Python runtime for engineering
models, calibration analysis, simulation, diagnostics, validation,
automation, and supporting application services.

Python 3.15 is installed on the V2 development machine.

Python 3.14 is also installed and provides the controlled V2
development environment.

## Decision

The initial StandAIlone V2 runtime policy is:

Primary controlled runtime:

Python >=3.14,<3.15

Current development baseline:

Python 3.14.10

Forward compatibility interpreter:

Python 3.15.x

Python 3.15 is not currently part of the supported V2 production
runtime contract.

## Rationale

The project favors ecosystem compatibility, reproducibility,
dependency availability, and engineering stability over adopting
the newest interpreter solely because it is available.

## Virtual Environment Policy

The repository-local environment is:

.venv

The environment is disposable and excluded from source control.

It must be reconstructable from repository-controlled project
metadata and dependency declarations.

## Dependency Policy

A package must not become a core StandAIlone dependency merely
because it is convenient.

Dependencies should be introduced only when their architectural
purpose is understood.

Engineering-critical dependencies require particular scrutiny
regarding:

- maintenance status
- runtime compatibility
- numerical behavior
- licensing
- native binary requirements
- deterministic behavior
- safety implications
- long-term replacement cost

## Upgrade Policy

Changing the supported Python runtime requires deliberate review,
testing, documentation, and an architecture decision update or
replacement.

The existence of a newer Python release is not sufficient reason
to change the controlled runtime.
'@

[System.IO.File]::WriteAllText("$Repo\docs\adr\ADR-0002-python-runtime-policy.md", $ADR, $Utf8NoBom)


# ------------------------------------------------------------
# Build Book ENV-0002 record
# ------------------------------------------------------------

Write-Host "[6/7] Creating Build Book record..." -ForegroundColor Yellow

$BuildBook = @'
# ENV-0002: Python Project Foundation

## Objective

Establish the reproducible Python project foundation for
StandAIlone V2.

## Controlled Runtime

Python 3.14.x

Baseline verified during environment construction:

Python 3.14.10

## Virtual Environment

Repository-local:

.venv

The environment is excluded from source control and treated as
reconstructable infrastructure.

## Initial Development Tooling

- pytest
- Ruff

## Core Runtime Dependencies

None declared at this checkpoint.

This is intentional.

Engineering and application dependencies will be introduced only
when their architectural purpose has been established.

## Verification Requirements

ENV-0002 passes only when:

1. Python runtime is 3.14.x.
2. Project installs successfully in editable mode.
3. StandAIlone package imports successfully.
4. pytest passes.
5. Ruff lint checks pass.
6. Ruff formatting verification passes.
7. Git excludes the virtual environment.

## Development Control Loop

Create -> Verify -> Test -> Commit -> Continue
'@

[System.IO.File]::WriteAllText("$Repo\docs\build-book\ENV-0002-python-foundation.md", $BuildBook, $Utf8NoBom)


# ------------------------------------------------------------
# Verify files
# ------------------------------------------------------------

Write-Host "[7/7] Verifying generated files..." -ForegroundColor Yellow

$RequiredFiles = @(
    "$Repo\pyproject.toml",
    "$Repo\src\standailone\__init__.py",
    "$Repo\tests\unit\test_environment.py",
    "$Repo\docs\adr\ADR-0002-python-runtime-policy.md",
    "$Repo\docs\build-book\ENV-0002-python-foundation.md"
)

$Missing = @(
    $RequiredFiles | Where-Object {
        -not (Test-Path -LiteralPath $_ -PathType Leaf)
    }
)

Write-Host ""
Write-Host "Required file count: $($RequiredFiles.Count)"
Write-Host "Missing file count:  $($Missing.Count)"

if ($Missing.Count -eq 0) {
    Write-Host ""
    Write-Host "ENV-0002 FOUNDATION FILE CREATION: PASS" -ForegroundColor Green
}

if ($Missing.Count -ne 0) {
    Write-Host ""
    Write-Host "ENV-0002 FOUNDATION FILE CREATION: FAIL" -ForegroundColor Red
    $Missing | ForEach-Object {
        Write-Host $_ -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "Git status:" -ForegroundColor Cyan
git status --short

Write-Host ""
Write-Host "==================================================" -ForegroundColor Cyan