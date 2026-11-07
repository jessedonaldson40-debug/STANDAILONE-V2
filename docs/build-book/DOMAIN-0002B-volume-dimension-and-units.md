# DOMAIN-0002B: Volume Dimension and Units

## Status

Implementation candidate.

## Objective

Extend the canonical engineering vocabulary with volume as a derived
physical dimension and with exact metric volume-unit conversions needed
by engine geometry and displacement calculations.

## Definitions

- VOLUME = LENGTH ** 3
- cubic metre is canonical
- 1 L = 0.001 m^3
- 1 cm^3 = 0.000001 m^3
- 1000 cm^3 = 1 L
- 1000 L = 1 m^3

## Unit Identity

Stable unit IDs:

- unit:cubic_metre
- unit:litre
- unit:cubic_centimetre

The abbreviation cc is not a canonical unit identity. A future ingestion
adapter may treat cc as an alias of cubic centimetre when required by an
external automotive source.

## Verification Gate

DOMAIN-0002B passes only when volume dimensional algebra, exact
conversions, incompatible-dimension rejection, Python compilation,
pytest, Ruff lint, Ruff formatting, encoding, and Git hygiene all pass.
