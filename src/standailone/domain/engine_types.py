"""Engine and vehicle configuration semantic enumerations."""

from enum import StrEnum


class EngineCycle(StrEnum):
    FOUR_STROKE = "four_stroke"
    TWO_STROKE = "two_stroke"


class IgnitionType(StrEnum):
    SPARK_IGNITION = "spark_ignition"
    COMPRESSION_IGNITION = "compression_ignition"


class CylinderArrangement(StrEnum):
    INLINE = "inline"
    V = "v"
    FLAT = "flat"


class InductionType(StrEnum):
    NATURALLY_ASPIRATED = "naturally_aspirated"
    TURBOCHARGED = "turbocharged"
    SUPERCHARGED = "supercharged"


class ChargeCoolingType(StrEnum):
    NONE = "none"
    AIR_TO_AIR = "air_to_air"
    AIR_TO_LIQUID = "air_to_liquid"


class FuelInjectionType(StrEnum):
    PORT = "port"
    DIRECT = "direct"
    DUAL = "dual"


class LimitKind(StrEnum):
    MECHANICAL = "mechanical"
    CALIBRATION = "calibration"
    CONTINUOUS = "continuous"
    MODEL_VALIDITY = "model_validity"


class LimitDirection(StrEnum):
    MINIMUM = "minimum"
    MAXIMUM = "maximum"
