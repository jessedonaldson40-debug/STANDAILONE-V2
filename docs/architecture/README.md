# StandAIlone V2 Architecture

## Intended Dependency Direction

Applications / Interfaces
          |
          v
Services / Workflows
          |
          v
Engineering Domain
          |
          v
Mathematical / Physical Models

Infrastructure supports these layers but must not redefine
engineering truth.

## Major Domains

- Core software infrastructure
- Automotive engineering domain
- Mathematical and physical models
- Calibration
- Simulation
- Diagnostics
- Communications
- Analysis
- Validation
- Intelligence
- Persistence
- Application services
- APIs

## Intelligence Policy

AI is an analysis and recommendation capability.

AI-generated output must not silently become verified engineering
data or an approved calibration change.

Engineering information should distinguish provenance such as:

- VERIFIED
- MEASURED
- CALCULATED
- SIMULATED
- INFERRED
- AI_PROPOSED
- UNKNOWN

This classification will be formalized in the canonical engineering
data model.
