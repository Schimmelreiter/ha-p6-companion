"""2.12.8: the Telegram lists show the same model on several sites once, like the dashboard (invented data)."""

from homeassistant.core import HomeAssistant

from custom_components.p6_companion.telegram import Menue
from tests.test_skript import _ask, _setup

OLD = "https://www.kinky.nl/sexdate/111111"
NEW = "https://www.kinky.nl/sexdate/222222"
A = "https://www.kinky.nl/i/111111/profile/66b70382-8556-4b00-bae4-fcd994e3994e_profile.webp"


async def test_merkliste_and_auswahl_without_duplicates(hass: HomeAssistant, hass_client_no_auth) -> None:
    entry = await _setup(hass)
    client = await hass_client_no_auth()
    c = entry.runtime_data
    await _ask(client, entry, {"kind": "set", "url": OLD, "name": "Maja", "interessant": True})
    await _ask(client, entry, {"kind": "set", "url": NEW, "name": "Maja", "interessant": True})
    old = next(r for r in c.models.values() if r["site_id"] == "111111")
    new = next(r for r in c.models.values() if r["site_id"] == "222222")
    old["profile"] = {"name": "Maja", "bilder": [A]}
    new["profile"] = {"name": "Maja", "bilder": [A.replace("/111111/", "/222222/")]}
    old["listed"] = new["listed"] = True
    c._refresh_selection()
    assert new.get("dublette_von") == old["uid"]
    m = Menue(hass, c)
    assert [v["uid"] for v in m.merkliste()] == [old["uid"]]
    assert m._counts()["auswahl"] == 1 and m._counts()["merk"] == 1
    old["besucht"] = new["besucht"] = True
    assert [v["uid"] for v in m.besucht()] == [old["uid"]]
