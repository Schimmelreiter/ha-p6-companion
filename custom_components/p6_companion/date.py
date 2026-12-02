"""Visit date per model."""

from __future__ import annotations

from datetime import date

from homeassistant.components.date import DateEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import P6CompanionCoordinator
from .entity import ModelEntity, setup_model_platform


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    setup_model_platform(hass, entry, add, lambda c, uid: [VisitDate(c, uid)])


class VisitDate(ModelEntity, DateEntity):
    _attr_icon = "mdi:calendar-check"

    def __init__(self, coordinator: P6CompanionCoordinator, uid: str) -> None:
        super().__init__(coordinator, uid, "besucht_am")

    def fingerprint(self):
        return self.rec.get("besucht_am") or ""

    @property
    def native_value(self) -> date | None:
        value = self.rec.get("besucht_am")
        return date.fromisoformat(value) if value else None

    async def async_set_value(self, value: date) -> None:
        await self.coordinator.async_set_visit_date(self.uid, value.isoformat())
