"""Filter numbers (0 = criterion off)."""

from __future__ import annotations

from homeassistant.components.number import NumberMode, RestoreNumber
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import P6CompanionCoordinator
from .entity import HubEntity, filter_device
from .filters import NUMBER_FILTERS


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    coordinator: P6CompanionCoordinator = entry.runtime_data
    add([FilterNumber(coordinator, key) for key in NUMBER_FILTERS])


class FilterNumber(HubEntity, RestoreNumber):
    _attr_mode = NumberMode.BOX
    _attr_icon = "p6:scan"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: P6CompanionCoordinator, key: str) -> None:
        super().__init__(coordinator, f"filter_{key}", filter_device(coordinator.config_entry))
        self.key = key
        lo, hi, step, unit, dflt = NUMBER_FILTERS[key]
        self._attr_native_min_value = lo
        self._attr_native_max_value = hi
        self._attr_native_step = step
        self._attr_native_unit_of_measurement = unit
        self._attr_native_value = dflt

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_number_data()
        if last and last.native_value is not None:
            self._attr_native_value = last.native_value
        self.coordinator.filters[self.key] = self._attr_native_value

    async def async_set_native_value(self, value: float) -> None:
        self._attr_native_value = value
        self.coordinator.set_filter(self.key, value)
