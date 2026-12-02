"""Entity base classes and device descriptions."""

from __future__ import annotations

from collections.abc import Callable, Hashable, Iterable
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, NAME, SIGNAL_NEW_MODEL, SITE_NAMES, VERSION
from .coordinator import P6CompanionCoordinator


_HAS_VIA_ID = "via_device_id" in getattr(DeviceInfo, "__annotations__", {})


def via(entry: ConfigEntry) -> dict[str, Any]:
    """Link to the hub device: via_device_id (HA 2026.8+) or the old via_device."""
    hub_id = getattr(getattr(entry, "runtime_data", None), "hub_device_id", None)
    if _HAS_VIA_ID and hub_id:
        return {"via_device_id": hub_id}
    return {"via_device": (DOMAIN, entry.entry_id)}


# entity translation keys whose name may be overridden in texte.yaml
NAME_TEXTS = {"gleich_wie": "entitaet.gleich_wie", "besucht_liste": "entitaet.besuchte_models", "besucht": "status.besucht", "besucht_am": "status.besucht_am"}


def display_name(entry: ConfigEntry) -> str:
    """Name of the integration as configured in texte.yaml ("name")."""
    maps = getattr(getattr(entry, "runtime_data", None), "maps", None)
    return maps.texte("name") if maps is not None else NAME


def _own_name(coordinator: P6CompanionCoordinator, key: str) -> str | None:
    text_key = NAME_TEXTS.get(key)
    texte = coordinator.maps.texte
    return texte(text_key) if text_key and texte.overridden(text_key) else None


def hub_device(entry: ConfigEntry) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)}, name=display_name(entry), manufacturer=NAME,
        model="Hub", entry_type=DeviceEntryType.SERVICE, sw_version=VERSION,
    )


def filter_device(entry: ConfigEntry) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, f"{entry.entry_id}_filter")}, name=f"{display_name(entry)} Filter",
        manufacturer=NAME, model="Filter", entry_type=DeviceEntryType.SERVICE,
        **via(entry),
    )


def search_device(entry: ConfigEntry, sub_id: str) -> DeviceInfo:
    sub = entry.subentries[sub_id]
    return DeviceInfo(
        identifiers={(DOMAIN, sub_id)}, name=sub.title,
        manufacturer=SITE_NAMES.get(sub.data.get("site"), NAME), model="Suche",
        entry_type=DeviceEntryType.SERVICE, configuration_url=sub.data.get("url"),
        **via(entry),
    )


class HubEntity(CoordinatorEntity[P6CompanionCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: P6CompanionCoordinator, key: str, device: DeviceInfo) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = device
        if (name := _own_name(coordinator, key)) is not None:
            self._attr_name = name


class ModelEntity(CoordinatorEntity[P6CompanionCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: P6CompanionCoordinator, uid: str, key: str) -> None:
        super().__init__(coordinator)
        self.uid = uid
        rec = coordinator.models[uid]
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{uid}_{key}"
        self._attr_translation_key = key
        if (name := _own_name(coordinator, key)) is not None:
            self._attr_name = name
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, uid)},
            name=f"{uid} {rec.get('name') or ''}".strip(),
            manufacturer=SITE_NAMES.get(rec["site"], rec["site"]),
            model="Model",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=rec.get("url"),
            **via(coordinator.config_entry),
        )

    _last_fingerprint: Any = object()

    def fingerprint(self) -> Hashable | None:
        """Everything the state depends on; None = always write."""
        return None

    @callback
    def _handle_coordinator_update(self) -> None:
        # thousands of model entities: only write a state when it really changed
        fp = (self.available, self.fingerprint()) if self.available else (False, None)
        if fp[1] is not None and fp == self._last_fingerprint:
            return
        self._last_fingerprint = fp
        self.async_write_ha_state()

    @property
    def rec(self) -> dict:
        return self.coordinator.models.get(self.uid) or {}

    @property
    def available(self) -> bool:
        return self.uid in self.coordinator.models


def setup_model_platform(
    hass: HomeAssistant,
    entry: ConfigEntry,
    add: Callable[[Iterable[Entity]], None],
    factory: Callable[[P6CompanionCoordinator, str], list[Entity]],
) -> None:
    """Add entities for existing models and for every model created later."""
    coordinator: P6CompanionCoordinator = entry.runtime_data
    known: set[str] = set()

    @callback
    def add_models(uids: Iterable[str]) -> None:
        new = [u for u in uids if u not in known and u in coordinator.models]
        known.update(new)
        entities = [e for u in new for e in factory(coordinator, u)]
        if entities:
            add(entities)

    @callback
    def on_new(uid: str) -> None:
        add_models([uid])

    add_models(list(coordinator.models))
    entry.async_on_unload(async_dispatcher_connect(hass, SIGNAL_NEW_MODEL.format(entry.entry_id), on_new))
