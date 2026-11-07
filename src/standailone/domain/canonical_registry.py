"""Read-only registry interfaces for canonical StandAIlone units."""

from __future__ import annotations

from collections.abc import Iterable
from types import MappingProxyType

from standailone.domain.errors import InvalidUnitError
from standailone.domain.primitives import EngineeringIdentifier
from standailone.domain.units import UnitDefinition, UnitRegistry


class FrozenUnitRegistry:
    """Read-only snapshot of a validated mutable UnitRegistry."""

    __slots__ = ("_aliases", "_units")

    def __init__(
        self,
        units: dict[EngineeringIdentifier, UnitDefinition],
        aliases: dict[str, EngineeringIdentifier],
    ) -> None:
        self._units = MappingProxyType(dict(units))
        self._aliases = MappingProxyType(dict(aliases))

    @classmethod
    def from_registry(cls, registry: UnitRegistry) -> FrozenUnitRegistry:
        """Create a read-only registry from the public snapshot contract."""

        snapshot = registry.snapshot()

        return cls(
            units={unit.unit_id: unit for unit in snapshot.units},
            aliases=dict(snapshot.aliases),
        )

    def get(self, unit_id: EngineeringIdentifier) -> UnitDefinition:
        """Retrieve a unit using stable identity."""

        try:
            return self._units[unit_id]
        except KeyError as error:
            raise InvalidUnitError(f"Unknown unit ID: {unit_id}") from error

    def resolve(self, alias: str) -> UnitDefinition:
        """Resolve an explicitly registered unit alias."""

        try:
            unit_id = self._aliases[alias]
        except KeyError as error:
            raise InvalidUnitError(f"Unknown unit alias: {alias!r}") from error

        return self.get(unit_id)

    def contains(self, unit_id: EngineeringIdentifier) -> bool:
        """Return whether the given stable unit ID is registered."""

        return unit_id in self._units

    def units(self) -> tuple[UnitDefinition, ...]:
        """Return a deterministic immutable collection of registered units."""

        return tuple(
            self._units[key]
            for key in sorted(
                self._units,
                key=lambda item: (item.namespace, item.value),
            )
        )

    def ids(self) -> tuple[EngineeringIdentifier, ...]:
        """Return registered unit IDs in deterministic order."""

        return tuple(unit.unit_id for unit in self.units())

    def __contains__(self, unit_id: object) -> bool:
        return unit_id in self._units

    def __iter__(self) -> Iterable[UnitDefinition]:
        return iter(self.units())

    def __len__(self) -> int:
        return len(self._units)
