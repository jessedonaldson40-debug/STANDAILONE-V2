# DOMAIN-0003A: Governed Engine and Vehicle Configuration Contracts

## Status

Implementation candidate.

## Objective

Establish immutable, typed, provenance-aware configuration contracts for engine
geometry, architecture, operating limits, engine configurations, and the first
vehicle configuration shell.

## Contracts

- ConfigurationFact[T]
- EngineCycle
- IgnitionType
- CylinderArrangement
- InductionType
- ChargeCoolingType
- FuelInjectionType
- LimitKind
- LimitDirection
- EngineGeometry
- CombustionArchitecture
- InductionConfiguration
- FuelSystemConfiguration
- OperatingLimit
- EngineConfiguration
- VehicleConfiguration

## Core Rules

- VERIFIED facts require evidence.
- Duplicate evidence identifiers are rejected.
- Boolean cylinder counts are rejected.
- Bore and stroke require positive LENGTH quantities.
- Geometric compression ratio requires DIMENSIONLESS magnitude > 1.
- Displacement is not stored in DOMAIN-0003A.
- Duplicate operating-limit identities are rejected using quantity, kind, and direction.
- Structural validity does not establish real-world correctness.
- Provenance does not imply validity or metrological traceability.

## Deferred

- displacement calculation and CALCULATED EngineeringResult
- physical engine asset identity
- detailed forced-induction topology
- valvetrain geometry
- drivetrain and vehicle dynamics configuration
- serialization schema
