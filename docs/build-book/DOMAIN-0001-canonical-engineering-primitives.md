# DOMAIN-0001: Canonical Engineering Primitives

## Objective

Establish the immutable semantic kernel shared by all future
StandAIlone V2 engineering subsystems.

## Implemented Contracts

- EngineeringIdentifier
- ProvenanceKind
- ValidityState
- PhysicalDimension
- UnitDefinition
- UnitRegistry
- PressureReference
- QuantityValue
- QuantitySpecification
- EvidenceReference
- EvidenceType
- Confidence
- MeasurementUncertainty
- EngineeringResult
- domain-specific exception hierarchy

## Required Invariants

- unit-bearing values retain physical dimensions
- incompatible dimensions cannot convert or add
- missingness never becomes zero
- unavailable results cannot carry a normal value
- valid results require values
- verified results require evidence
- simulated results require model-run evidence
- calculated results require parents or evidence
- AI-proposed results cannot begin as valid
- uncertainty dimension matches result dimension
- timestamps are timezone-aware
- engineering value objects remain immutable

## Deferred Work

- serialization
- persistent storage
- quantity arrays
- uncertainty propagation
- pressure-reference transformations
- temperature-difference semantics
- complete production unit registry
- calibration-specific validation envelopes

## Verification Gate

DOMAIN-0001 passes only when:

1. Python source compiles.
2. pytest passes.
3. Ruff lint passes.
4. Ruff formatting verification passes.
5. all generated files are UTF-8 without BOM.
6. Git shows no virtual-environment or generated cache content.
