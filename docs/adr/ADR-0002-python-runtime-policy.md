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