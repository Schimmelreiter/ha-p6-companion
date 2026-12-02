"""2.11: the same model under a new ad: data of the newest ad, marks/comment/own pictures of the kept one,
every different picture; joined by hand; eroNity profile photo from the script (invented data)."""

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.p6_companion import dedupe
from tests.test_skript import _ask, _setup

OLD = "https://www.kinky.nl/sexdate/111111"
NEW = "https://www.kinky.nl/sexdate/222222"
ERN = "https://www.eronity.com/profil.php?n=Testfee"
A = "https://www.kinky.nl/i/111111/profile/66b70382-8556-4b00-bae4-fcd994e3994e_profile.webp"
B = "https://www.kinky.nl/i/111111/profile/77c81493-9667-5c11-cbf5-0ea0a4f4aa5f_profile.webp"
C = "https://www.kinky.nl/i/222222/profile/88d925a4-a778-6d22-dc06-1fb1b5050b60_profile.webp"


async def test_gleiches_model(hass: HomeAssistant, hass_client_no_auth) -> None:
    entry = await _setup(hass)
    client = await hass_client_no_auth()
    c = entry.runtime_data
    await _ask(client, entry, {"kind": "set", "url": OLD, "name": "Maja", "besucht": True, "besucht_am": "2025-05-13", "kommentar": "gut"})
    await _ask(client, entry, {"kind": "set", "url": NEW, "name": "Maja", "interessant": True})
    old = next(r for r in c.models.values() if r["site_id"] == "111111")
    new = next(r for r in c.models.values() if r["site_id"] == "222222")
    new["interessant"] = False  # only listed, not marked
    old["profile"] = {"name": "Maja", "bilder": [A, B], "ort": "Alt", "beschreibung": "alt"}
    new["profile"] = {"name": "Maja", "bilder": [A.replace("/111111/", "/222222/"), C], "ort": "Neu", "beschreibung": "neu",
                      "kontakt": [{"art": "telefon", "nummer": "+31 6 12345678"}]}
    new["listed"], new["last_seen"] = True, "2026-12-02T10:00:00+00:00"
    c._refresh_selection()
    assert new.get("dublette_von") == old["uid"]
    v = c.view(old)
    assert v["ort"] == "Neu" and v["beschreibung"] == "neu"          # data of the newest ad
    assert v["besucht"] and v["kommentar"] == "gut" and v["status"] == "gelistet"
    assert len(v["bilder"]) == 3                                       # A once, B and C
    assert [e[0] for e in c.image_entries(old)] == [A.replace("/111111/", "/222222/"), C, B]
    assert v["kontakt"] and set(v["anzeigen"]) == {old["uid"], new["uid"]}
    # visited list shows her once
    await hass.async_block_till_done()
    c._lifecycle(dt_util.utcnow())
    assert new["uid"] in c.models  # another ad of a kept model is not removed
    # kept apart by hand, then joined by hand again
    await c.async_set_same(new["uid"], "eigenstaendig")
    assert not new.get("dublette_von")
    await c.async_set_same(new["uid"], old["uid"])
    assert new.get("dublette_von") == old["uid"] and new.get("gleich_wie") == old["uid"]
    await c.async_set_same(new["uid"], "")
    assert new.get("dublette_von") == old["uid"] and "gleich_wie" not in new  # automatic again (same picture)
    # select entity of the new ad
    await hass.async_block_till_done()
    st = next(s for s in hass.states.async_all("select") if s.entity_id.endswith(("gleiches_model_wie", "same_model_as")) and s.attributes.get("gezeigt_als") == old["uid"])
    assert st.state == "automatisch" and any(o.startswith(old["uid"]) for o in st.attributes["options"])
    # eroNity: profile photo from the script, only eroNity addresses
    await _ask(client, entry, {"kind": "set", "url": ERN, "name": "Testfee", "interessant": True,
                               "bild": "https://www.eronity.com/content/amateur/nity/abc123.jpg"})
    ern = next(r for r in c.models.values() if r["site"] == "eronity")
    assert c.image_sources(ern) == ["https://www.eronity.com/content/amateur/nity/abc123.jpg"]
    html = c._md(ern["uid"], "card_html")  # 2.11.1: name links to the profile, site shown although not listed
    assert f'<a href="{ERN}"' in html and "eroNity" in html
    await _ask(client, entry, {"kind": "set", "url": ERN, "bild": "https://evil.example/x.jpg"})
    assert c.image_sources(ern) == ["https://www.eronity.com/content/amateur/nity/abc123.jpg"]
    # pictures that drop out of an ad are kept (never deleted)
    old_imgs = dedupe.site_images(old)
    old["profile"] = {**old["profile"], "bilder": [B]}
    c._keep_old_images(old, old_imgs)
    assert dedupe.site_images(old) == [B, A]
    old["profile"] = {**old["profile"], "bilder": [A, B]}
    c._keep_old_images(old, [B, A])
    assert dedupe.site_images(old) == [A, B] and "bilder_alt" not in old
    await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
