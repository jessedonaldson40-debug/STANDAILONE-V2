# ADR-0001: StandAIlone V2 Architectural Independence

## Status

Accepted

## Context

An existing StandAIlone implementation already exists.

V2 is being developed as an independent architectural variation
informed by lessons from the existing implementation, rather than
as a direct recreation of it.

## Decision

StandAIlone V2 will initially maintain architectural and repository
independence from the existing implementation.

V1 source will not be copied wholesale into V2.

Concepts may be reconsidered independently.

Specific components may later be migrated or adapted only after
their suitability for the V2 architecture has been deliberately
evaluated.

## Rationale

This preserves the ability to challenge assumptions embedded in
the original implementation while retaining the original system
as a working reference.

## Consequences

Positive:

- Cleaner architectural experimentation.
- Reduced accidental coupling to V1.
- Easier identification of hidden dependencies.
- Better reproducibility testing.
- Objective comparison between approaches.

Costs:

- Some functionality may initially be duplicated.
- Initial development may be slower.
- Migration decisions require explicit engineering review.

## Governing Rule

Reuse must be justified.

Previous existence alone is not sufficient justification for
incorporating a V1 component into V2.
