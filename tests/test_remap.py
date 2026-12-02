"""Reloading the mappings moves kinky options that are mapped now out of "not assigned"."""

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.p6_companion.const import DEFAULTS, DOMAIN


async def test_remap_unmapped(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, title="P6 Companion", data={}, options=dict(DEFAULTS))
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    c = entry.runtime_data
    fb = c.maps.kk_fallback
    c.models["M9001"] = {"uid": "M9001", "site": "kinky", "profile": {
        "vorlieben": {fb: ["Ficken mit kondom", "Unbekannt X"]}, "aufpreise": {f"{fb}|Ficken mit kondom": "+20 €"},
        "unmapped": ["Ficken mit kondom", "Unbekannt X"]}}
    await c.async_reload_mappings()
    prof = c.models["M9001"]["profile"]
    assert prof["unmapped"] == ["Unbekannt X"]
    assert prof["vorlieben"] == {fb: ["Unbekannt X"], "Sonstiges": ["GV"]}
    assert prof["aufpreise"] == {"Sonstiges|GV": "+20 €"}
    # erobella profile stored before its mapping existed: offers under "Service"
    c.models["M9002"] = {"uid": "M9002", "site": "erobella", "profile": {
        "vorlieben": {"Service": ["Blowjob", "Hostess", "Neu XY"]}}}
    await c.async_reload_mappings()
    prof = c.models["M9002"]["profile"]
    assert prof["vorlieben"] == {"Französisch": ["Französisch"], fb: ["Neu XY"]}
    assert prof["unmapped"] == ["Neu XY"]
    del c.models["M9001"], c.models["M9002"]
    await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
