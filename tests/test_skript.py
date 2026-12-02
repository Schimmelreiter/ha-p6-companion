"""Webhook for the userscript: encryption, status, marking, searches, texts."""

from pathlib import Path
import shutil

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.p6_companion import skript
from custom_components.p6_companion.const import DEFAULTS, DOMAIN

URL = "https://www.ladies.de/sex-anzeigen/huren-hostessen/musterstadt-bella-22222222"
HOUSE = "https://erobella.com/bordell/deutschland/haus-am-see/"


async def _setup(hass: HomeAssistant) -> MockConfigEntry:
    assert await async_setup_component(hass, "webhook", {})
    entry = MockConfigEntry(domain=DOMAIN, title="P6 Companion", data={}, options=dict(DEFAULTS))
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _ask(client, entry, obj, status=200):
    key = entry.data[skript.CONF_KEY]
    body = skript.encrypt(key, {"format": skript.FORMAT, "v": 1, **obj})
    resp = await client.post(f"/api/webhook/{entry.data[skript.CONF_WEBHOOK_ID]}", json=body)
    assert resp.status == status, await resp.text()
    return skript.decrypt(key, await resp.json())


def test_crypto_and_urls() -> None:
    key = skript.new_key()
    assert skript.decrypt(key, skript.encrypt(key, {"a": "ä"})) == {"a": "ä"}
    assert skript.norm_url("http://WWW.Ladies.de/x/") == skript.norm_url("https://ladies.de/x")


async def test_webhook(hass: HomeAssistant, hass_client_no_auth) -> None:
    entry = await _setup(hass)
    assert entry.data[skript.CONF_WEBHOOK_ID] and len(entry.data[skript.CONF_KEY]) == 43
    client = await hass_client_no_auth()
    # wrong key
    bad = skript.encrypt(skript.new_key(), {"format": skript.FORMAT, "v": 1, "kind": "status"})
    resp = await client.post(f"/api/webhook/{entry.data[skript.CONF_WEBHOOK_ID]}", json=bad)
    assert resp.status == 403
    # unknown profile; the browser's User-Agent is taken over (no fixed one in the options)
    ans = await _ask(client, entry, {"kind": "status", "urls": [URL], "ua": "Mozilla/5.0 Test"})
    assert entry.runtime_data.fetcher.user_agent == "Mozilla/5.0 Test"
    assert ans["results"][URL] == {"known": False, "search": None}
    # mark as visited with a date and a note
    ans = await _ask(client, entry, {"kind": "set", "url": URL, "name": "Bella", "besucht": True,
                                     "besucht_am": "2026-11-30", "kommentar": "nett"})
    r = ans["result"]
    assert (r["known"], r["besucht"], r["interessant"], r["besucht_am"], r["kommentar"]) == (True, True, False, "2026-11-30", "nett")
    ans = await _ask(client, entry, {"kind": "set", "url": URL.replace("https://www.", "http://"), "interessant": True})
    assert ans["result"]["interessant"] and ans["result"]["besucht"]
    ans = await _ask(client, entry, {"kind": "set", "url": URL, "uninteressant": True})
    assert ans["result"]["uninteressant"] and ans["result"]["interessant"]
    await hass.async_block_till_done()
    lists = [st.attributes["models"] for st in hass.states.async_all("sensor") if "models" in st.attributes]
    assert lists == [[]] and not entry.runtime_data.selection  # shown nowhere
    ans = await _ask(client, entry, {"kind": "set", "url": URL, "uninteressant": False})
    assert not ans["result"]["uninteressant"]
    # a house as a search
    ans = await _ask(client, entry, {"kind": "search", "url": HOUSE, "name": "Haus am See", "action": "add"})
    await hass.async_block_till_done()
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    assert [s.title for s in entry.subentries.values()] == ["Haus am See"]
    ans = await _ask(client, entry, {"kind": "status", "urls": [HOUSE]})
    assert ans["results"][HOUSE]["search"] == "Haus am See"
    await _ask(client, entry, {"kind": "search", "url": HOUSE, "action": "remove"})
    await hass.async_block_till_done()
    entry = hass.config_entries.async_get_entry(entry.entry_id)
    assert not entry.subentries
    await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_texts(hass: HomeAssistant, hass_client_no_auth) -> None:
    folder = Path(hass.config.path(DOMAIN))
    shutil.rmtree(folder, ignore_errors=True)
    try:
        entry = await _setup(hass)
        client = await hass_client_no_auth()
        ans = await _ask(client, entry, {"kind": "texts_get"})
        assert (ans["texte"], ans["ersetzungen"], ans["stand"]) == (None, None, 0)
        assert "AV" in ans["schema"]["kategorien"] and "Körbchengröße" in ans["schema"]["felder"]
        assert ans["schema"]["kinky"]["anal"] == ["AV", "AV bei mir"]
        await _ask(client, entry, {"kind": "texts_put", "texte": "status:\n  besucht: Erledigt\n"})
        assert entry.runtime_data.maps.texte("status.besucht") == "Erledigt"
        ans = await _ask(client, entry, {"kind": "texts_get"})
        assert "Erledigt" in ans["texte"] and ans["stand"] > 0
        # replacing keeps the old file
        await _ask(client, entry, {"kind": "texts_put", "texte": "status:\n  besucht: Durch\n"})
        assert len(list(folder.glob("texte.yaml.*.sik"))) == 1
        ans = await _ask(client, entry, {"kind": "texts_put", "texte": "status: [kaputt"}, status=400)
        assert "error" in ans
        assert entry.runtime_data.maps.texte("status.besucht") == "Durch"
        await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()
    finally:
        shutil.rmtree(folder, ignore_errors=True)
