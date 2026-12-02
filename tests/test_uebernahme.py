"""Takeover of a predecessor installation with the same data layout."""

import json
from pathlib import Path
import shutil

from homeassistant import config_entries
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.p6_companion.const import DEFAULTS, DOMAIN

OLD = "vorgaenger"
SEARCH = {"site": "6profis", "url": "https://www.6profis.de/suche?x=1", "max_km": 30}


async def test_takeover(hass: HomeAssistant, hass_storage: dict) -> None:
    old = MockConfigEntry(domain=OLD, title="Alter Scan", data={}, options={**DEFAULTS, "telegram_chat_id": 0},
                          subentries_data=[ConfigSubentryData(data=SEARCH, subentry_type="search", title="Suche A",
                                                              unique_id=None)])
    old.add_to_hass(hass)
    old_sid = next(iter(old.subentries))
    hass_storage[f"{OLD}.{old.entry_id}"] = {"version": 1, "minor_version": 1, "key": f"{OLD}.{old.entry_id}", "data": {
        "next_uid": 2, "index": {"6profis:1": "M0001"}, "searches": {old_sid: {"last": 1}},
        "models": {"M0001": {"uid": "M0001", "site": "6profis", "site_id": "1", "name": "Anna", "listed": True,
                             "searches": {old_sid: {"name": "Anna"}}, "interessant": True, "besucht": True,
                             "besucht_am": "2026-11-30", "first_seen": "2026-11-01T00:00:00+00:00"}}}}
    folder = Path(hass.config.path(OLD))
    (folder / "eigene_bilder" / "M0001").mkdir(parents=True, exist_ok=True)
    (folder / "eigene_bilder" / "M0001" / "a.jpg").write_bytes(b"x")
    (folder / "gruppen.yaml").write_text("version: 1\n", encoding="utf-8")
    (folder / "menue.yaml.v1.bak").write_text("x", encoding="utf-8")
    dev_reg, ent_reg = dr.async_get(hass), er.async_get(hass)
    hub = dev_reg.async_get_or_create(config_entry_id=old.entry_id, identifiers={(OLD, old.entry_id)}, name="Alt")
    model = dev_reg.async_get_or_create(config_entry_id=old.entry_id, identifiers={(OLD, "M0001")}, name="M0001 Anna")
    ent_reg.async_get_or_create("sensor", OLD, f"{old.entry_id}_besucht_liste", config_entry=old, device_id=hub.id,
                                suggested_object_id=f"{OLD}_besuchte_models")
    ent_reg.async_get_or_create("switch", OLD, f"{old.entry_id}_M0001_besucht", config_entry=old,
                                device_id=model.id, suggested_object_id="m0001_anna_besucht")
    try:
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        assert result["step_id"] == "user"
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {"uebernahme": old.entry_id})
        await hass.async_block_till_done()
        entry = result["result"]
        assert hass.config_entries.async_get_entry(old.entry_id) is None
        new_sid = next(iter(entry.subentries))
        assert entry.subentries[new_sid].data == SEARCH
        rec = entry.runtime_data.models["M0001"]
        assert rec["besucht"] and rec["searches"] == {new_sid: {"name": "Anna"}}
        assert ent_reg.async_get("switch.m0001_anna_besucht").platform == DOMAIN
        assert ent_reg.async_get("switch.m0001_anna_besucht").unique_id == f"{entry.entry_id}_M0001_besucht"
        assert ent_reg.async_get("sensor.p6_companion_besuchte_models").config_entry_id == entry.entry_id
        assert ent_reg.async_get(f"sensor.{OLD}_besuchte_models") is None
        assert dev_reg.async_get(model.id).identifiers == {(DOMAIN, "M0001")}
        assert dev_reg.async_get(hub.id).identifiers == {(DOMAIN, entry.entry_id)}
        assert Path(hass.config.path(DOMAIN, "eigene_bilder", "M0001", "a.jpg")).exists()
        assert "uebernahme" not in entry.data
        assert not Path(hass.config.path(DOMAIN, "gruppen.yaml")).exists()
        assert not Path(hass.config.path(DOMAIN, "menue.yaml.v1.bak")).exists()
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        shutil.rmtree(hass.config.path(DOMAIN), ignore_errors=True)
