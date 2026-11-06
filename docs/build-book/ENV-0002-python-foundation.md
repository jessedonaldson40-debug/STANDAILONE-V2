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