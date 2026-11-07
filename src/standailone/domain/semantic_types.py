"""Automotive semantic qualifiers not represented by physical units."""

from enum import StrEnum


class TemperatureSemantic(StrEnum):
    """Distinguish absolute temperature from temperature difference."""

    ABSOLUTE = "absolute"
    DIFFERENCE = "difference"


class QuantitySemanticStatus(StrEnum):
    """Completeness state of an automotive quantity definition."""

    COMPLETE = "complete"
    REQUIRES_REFERENCE = "requires_reference"
