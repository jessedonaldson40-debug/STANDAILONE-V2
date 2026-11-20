[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$ScriptDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepositoryRoot = Split-Path -Parent $ScriptDirectory
$Failures = [System.Collections.Generic.List[string]]::new()

function Add-Failure {
    param([Parameter(Mandatory)][string]$Message)
    $Failures.Add($Message)
}

$RequiredFiles = @(
    "AGENTS.md"
    "docs/engineering/ENFORCEABLE-RULES.md"
    ".github/skills/standailone-domain-reconnaissance/SKILL.md"
    ".github/skills/standailone-domain-implementation/SKILL.md"
    ".github/skills/standailone-adversarial-review/SKILL.md"
    ".github/skills/standailone-domain-release/SKILL.md"
    "scripts/Validate-StandAIlone.ps1"
    "scripts/Validate-DomainRelease.ps1"
)

foreach ($RelativePath in $RequiredFiles) {
    $FullPath = Join-Path $RepositoryRoot $RelativePath
    if (-not (Test-Path -LiteralPath $FullPath -PathType Leaf)) {
        Add-Failure "Required governance file is missing: $RelativePath"
    }
}

$SkillRoot = Join-Path $RepositoryRoot ".github/skills"
if (Test-Path -LiteralPath $SkillRoot -PathType Container) {
    $SkillDirectories = Get-ChildItem -LiteralPath $SkillRoot -Directory
    foreach ($SkillDirectory in $SkillDirectories) {
        $SkillFile = Join-Path $SkillDirectory.FullName "SKILL.md"
        if (-not (Test-Path -LiteralPath $SkillFile -PathType Leaf)) {
            Add-Failure "Skill is missing SKILL.md: $($SkillDirectory.Name)"
            continue
        }

        $Content = Get-Content -LiteralPath $SkillFile -Raw
        $ExpectedName = $SkillDirectory.Name
        if ($Content -notmatch "(?m)^name:\s+$([regex]::Escape($ExpectedName))\s*$") {
            Add-Failure "Skill frontmatter name does not match directory: $ExpectedName"
        }
        if ($Content -notmatch "(?m)^description:\s+\S") {
            Add-Failure "Skill description is missing: $ExpectedName"
        }
    }
}

$WorkflowRoot = Join-Path $RepositoryRoot ".github/workflows"
if (Test-Path -LiteralPath $WorkflowRoot -PathType Container) {
    $WorkflowFiles = @(Get-ChildItem -LiteralPath $WorkflowRoot -File -Recurse)
    if ($WorkflowFiles.Count -gt 0) {
        Add-Failure "GitHub Actions workflows exist. Local-first policy requires explicit approval before hosted workflows are added."
    }
}

if ($Failures.Count -gt 0) {
    Write-Host "STANDAILONE AGENT GOVERNANCE: FAIL" -ForegroundColor Red
    $Failures | ForEach-Object { Write-Host "- $_" }
    exit 1
}

Write-Host "STANDAILONE AGENT GOVERNANCE: PASS" -ForegroundColor Green
Write-Host "Required constitution, enforcement map, skills, and validators are present."
Write-Host "No GitHub Actions workflow files were detected."
