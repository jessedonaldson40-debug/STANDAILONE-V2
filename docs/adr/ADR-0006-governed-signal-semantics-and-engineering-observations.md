# ADR-0006: Governed Signal Semantics and Engineering Observations

## Status
Accepted for DOMAIN-0004 implementation.

## Context
StandAIlone requires transport-independent identities for concrete observation channels while preserving existing canonical quantity, result, provenance, validity, evidence, confidence, uncertainty, timestamp, unit, and dimensional contracts.

The domain currently has both `QuantitySpecification` and `AutomotiveQuantityDefinition`. Both expose canonical `quantity_id` values but are not interchangeable. DOMAIN-0004 must not introduce a third quantity-definition abstraction.

## Decision
Introduce `SignalDefinition` with `signal_id`, `quantity_id`, and optional descriptive metadata. A signal identifies a concrete channel, location, role, or instance; the referenced quantity identifies the canonical engineering concept.

Introduce `SignalObservation` as immutable composition of a `SignalDefinition` and `EngineeringResult`. Association requires exact quantity-identity equality. Dimensional equality alone is insufficient.

Do not modify `EngineeringResult`. Not every engineering result is a signal observation.

Introduce mutable, snapshot, and frozen signal registries with deterministic ordering by identifier namespace and value. Initial registries support canonical IDs only; source-specific aliases are deferred.

## Reused contracts
- `EngineeringIdentifier` for signal and quantity identity.
- `EngineeringResult` for value, provenance, validity, timestamps, evidence, parent traceability, confidence, uncertainty, assumptions, and notes.
- Existing quantity definitions for engineering semantics.
- Existing unit and dimension contracts for physical behavior.

## Prohibited duplication
Signal contracts shall not redefine values, units, dimensions, bounds, pressure references, temperature semantics, provenance, validity, timestamps, evidence, confidence, uncertainty, or transport encoding.

## Transport boundary
CAN IDs, OBD PIDs, UDS DIDs, ECU addresses, byte order, bit layout, scale, offset, acquisition hardware, storage columns, and logging aliases belong to adapter or integration layers.

## Consequences
Multiple concrete signals may reference one quantity identity. A result may exist without a signal association. Signal observations remain self-validating without global registry state. Quantity-catalog existence and value-to-quantity validation remain separate concerns.

## Deferred
- Unified quantity-definition protocol or registry.
- Source-qualified aliases.
- High-rate sample containers.
- Clock-domain and sequence semantics.
- Staleness policy.
- Transport mappings.
