"""2.12.1: deleted registry entries of removed models are dropped (invented data)."""

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

from custom_components.p6_companion.const import DOMAIN
from tests.test_skript import _ask, _setup

A = "https://www.kinky.nl/sexdate/111111"
B = "https://www.kinky.nl/sexdate/222222"


async def test_tombstones_of_removed_models(hass: HomeAssistant, hass_client_no_auth) -> None:
    entry = await _setup(hass)
    client = await hass_client_no_auth()
    c = entry.runtime_data
    await _ask(client, entry, {"kind": "set", "url": A, "name": "Anna", "interessant": True})
    await _ask(client, entry, {"kind": "set", "url": B, "name": "Berta", "interessant": True})
    await hass.async_block_till_done()
    a = next(r["uid"] for r in c.models.values() if r["site_id"] == "111111")
    b = next(r["uid"] for r in c.models.values() if r["site_id"] == "222222")
    ent_reg, dev_reg = er.async_get(hass), dr.async_get(hass)
    # a removed entity of another integration and one of a model that still exists stay
    other = ent_reg.async_get_or_create("sensor", "andere", "x1")
    ent_reg.async_remove(other.entity_id)
    keep = next(e for e in er.async_entries_for_config_entry(ent_reg, entry.entry_id) if f"_{b}_" in e.unique_id)
    ent_reg.async_remove(keep.entity_id)
    c._remove_model(a)
    await hass.async_block_till_done()

    def tomb(uid: str) -> int:
        return sum(1 for e in ent_reg.deleted_entities.values() if f"_{uid}_" in str(e.unique_id))

    assert tomb(a) > 0 and any((DOMAIN, a) in d.identifiers for d in dev_reg._deleted_devices.values())
    c._purge_tombstones()
    assert tomb(a) == 0 and not any((DOMAIN, a) in d.identifiers for d in dev_reg._deleted_devices.values())
    assert tomb(b) == 1
    assert ("sensor", "andere", "x1") in ent_reg.deleted_entities
    await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
