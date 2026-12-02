"""Switches: model flags (Interessant, Besucht) and filter switches."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .coordinator import P6CompanionCoordinator
from .entity import HubEntity, ModelEntity, filter_device, setup_model_platform
from .filters import SWITCH_FILTERS, enabled
from .ranking import CRITERIA


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    coordinator: P6CompanionCoordinator = entry.runtime_data
    add([FilterSwitch(coordinator, key) for key in SWITCH_FILTERS if enabled(key, coordinator.vorlieben_count)])
    setup_model_platform(
        hass, entry, add,
        lambda c, uid: [FlagSwitch(c, uid, "interessant", "p6:nutte"), FlagSwitch(c, uid, "besucht", "p6:penis_geld"),
                        FlagSwitch(c, uid, "uninteressant", "mdi:thumb-down-outline")],
    )


class FlagSwitch(ModelEntity, SwitchEntity):
    def __init__(self, coordinator: P6CompanionCoordinator, uid: str, flag: str, icon: str) -> None:
        super().__init__(coordinator, uid, flag)
        self.flag = flag
        self._attr_icon = icon

    def fingerprint(self):
        return bool(self.rec.get(self.flag))

    @property
    def is_on(self) -> bool:
        return bool(self.rec.get(self.flag))

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_flag(self.uid, self.flag, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_flag(self.uid, self.flag, False)


class FilterSwitch(HubEntity, SwitchEntity, RestoreEntity):
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: P6CompanionCoordinator, key: str) -> None:
        tkey = "filter_pflicht" if key.startswith("pflicht_") else f"filter_{key}"
        super().__init__(coordinator, tkey, filter_device(coordinator.config_entry))
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_filter_{key}"
        self.key = key
        self._on = False
        self.is_lock = key.startswith("pflicht_")
        if self.is_lock:
            self._attr_translation_placeholders = {"kriterium": CRITERIA[key[8:]][0]}
        else:
            self._attr_icon = "mdi:map-marker-check-outline" if key == "nur_anwesend" else "mdi:thumb-down-outline"

    @property
    def icon(self) -> str | None:
        if self.is_lock:
            return "mdi:lock" if self._on else "mdi:lock-open-variant-outline"
        return self._attr_icon

    @property
    def is_on(self) -> bool:
        return self._on

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._on = True
        self.coordinator.set_filter(self.key, True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._on = False
        self.coordinator.set_filter(self.key, False)
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        self._on = bool(last and last.state == "on")
        self.coordinator.filters[self.key] = self._on
