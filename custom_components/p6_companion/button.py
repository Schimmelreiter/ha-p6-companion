"""Buttons: check now, reload mapping files."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import P6CompanionCoordinator
from .entity import HubEntity, hub_device, search_device


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    coordinator: P6CompanionCoordinator = entry.runtime_data
    add([CheckButton(coordinator, None), ReloadButton(coordinator), ExportButton(coordinator)])
    for sub_id in coordinator.searches():
        add([CheckButton(coordinator, sub_id)], config_subentry_id=sub_id)


class CheckButton(HubEntity, ButtonEntity):
    _attr_icon = "mdi:refresh"

    def __init__(self, coordinator: P6CompanionCoordinator, sub_id: str | None) -> None:
        device = search_device(coordinator.config_entry, sub_id) if sub_id else hub_device(coordinator.config_entry)
        super().__init__(coordinator, "jetzt_pruefen", device)
        if sub_id:
            self._attr_unique_id = f"{sub_id}_jetzt_pruefen"

    async def async_press(self) -> None:
        await self.coordinator.async_request_refresh()


class ReloadButton(HubEntity, ButtonEntity):
    _attr_icon = "mdi:file-replace-outline"

    def __init__(self, coordinator: P6CompanionCoordinator) -> None:
        super().__init__(coordinator, "zuordnung_neu_laden", hub_device(coordinator.config_entry))

    async def async_press(self) -> None:
        await self.coordinator.async_reload_mappings()


class ExportButton(HubEntity, ButtonEntity):
    """Writes all values that occurred (plus the known catalog) to /config/p6_companion/."""

    _attr_icon = "mdi:database-export-outline"

    def __init__(self, coordinator: P6CompanionCoordinator) -> None:
        super().__init__(coordinator, "werte_exportieren", hub_device(coordinator.config_entry))

    async def async_press(self) -> None:
        await self.coordinator.async_export_values()
