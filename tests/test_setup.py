"""Set up the integration: names and texts from texte.yaml, services."""

from pathlib import Path
import shutil

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.p6_companion.const import DEFAULTS, DOMAIN


async def _setup(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title="P6 Companion", data={}, options=dict(DEFAULTS))
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_neutral_setup(hass: HomeAssistant) -> None:
    entry = await _setup(hass)
    reg = er.async_get(hass)
    ids = {e.entity_id for e in reg.entities.values() if e.config_entry_id == entry.entry_id}
    assert "sensor.p6_companion_visited_models" in ids
    st = hass.states.get("sensor.p6_companion_visited_models")
    assert st.attributes["texte"] == {"status.besucht": "Besucht", "status.besucht_am": "Besucht am"}
    assert hass.services.has_service(DOMAIN, "haus_besuch")
    assert not hass.services.has_service(DOMAIN, "puff_besuch")
    assert entry.runtime_data.menue is None or entry.runtime_data.menue.command == "/p6"


async def test_own_texts(hass: HomeAssistant) -> None:
    folder = Path(hass.config.path(DOMAIN))
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "texte.yaml").write_text(
        "name: Mein Scan\nstatus:\n  besucht: Erledigt\nentitaet:\n  besuchte_models: Erledigte\n"
        "telegram:\n  befehl: meins\n", encoding="utf-8")
    try:
        entry = await _setup(hass)
        st = hass.states.get("sensor.mein_scan_erledigte")
        assert st is not None, [s.entity_id for s in hass.states.async_all("sensor")]
        assert st.attributes["texte"]["status.besucht"] == "Erledigt"
        assert entry.runtime_data.maps.texte("telegram.befehl") == "meins"
    finally:
        shutil.rmtree(folder, ignore_errors=True)
