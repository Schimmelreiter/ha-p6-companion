"""erobella parsers with invented page data (structure only)."""

import json

from custom_components.p6_companion.schema import FIELDS
from custom_components.p6_companion.sites import erobella


def _page(**ctx) -> str:
    js = "".join(f"context.{k} = JSON.parse(JSON.stringify({json.dumps(v)}));\n" for k, v in ctx.items())
    return f'<script>if (typeof context === "undefined") {{ var context = {{}}; }}\n{js}</script>'


HIT = {"id": 101, "username": "Bella", "profile_path": "/sex/deutschland/bella/", "is_venue": False,
       "city": "Musterstadt", "suburb": None, "lat": 50.78, "lon": 6.08, "features": {"age": 25},
       "photos_data": [{"name": "abc123", "explicit": False}]}
AD = {"id": 1, "type": "native"}
USER = {"id": 101, "username": "Bella", "roles": [{"title": "Offering services"}], "city": "Musterstadt",
        "phone": "+49 151 00000000", "phone_private": False, "phone_on_whatsapp": True, "telegram": None,
        "photos": [{"name": "p2", "default": 0, "sort": 2}, {"name": "p1", "default": 1, "sort": 5}],
        "features": {"top": {"age": 25, "height": "165cm", "gender": "Weiblich", "bra size": "75C",
                             "meeting location": "incall"},
                     "additional": {"weight": "55kg", "hair color": "Blond", "ethnicity": "Andere", "piercing": "Keine",
                                    "languages": ["German", "English"]},
                     "about_me": "Hallo, ich bin neu."},
        "services": [{"title": "Küssen"}, {"title": "Massage"}], "venue_users": []}


def test_listing() -> None:
    html = _page(searchResponse={"total": {"value": 2}, "last_page": 3, "hits": [{"_source": HIT}, {"_source": AD}]},
                 searchRequest={"location_id": 7, "search_radius": "20km"})
    items, last, req = erobella.parse_listing(html, (50.77, 6.08))
    assert last == 3 and req["location_id"] == 7
    assert len(items) == 1
    it = items[0]
    assert (it.site_id, it.name, it.ort, it.url) == ("101", "Bella", "Musterstadt", "https://erobella.com/sex/deutschland/bella/")
    assert it.bild == "https://cdn.erobella.com/erobella-images/images/photos/101/abc123.jpg"
    assert 0 < it.distanz < 3


def test_venue() -> None:
    house = {**USER, "id": 5, "username": "Haus am See", "roles": [{"title": "venue"}],
             "venue_users": [{**HIT, "photos": [{"name": "x"}]}]}
    items = erobella.parse_venue(_page(preFetchedUser=house))
    assert [(i.site_id, i.haus) for i in items] == [("101", "Haus am See")]
    assert erobella.is_venue_url("https://erobella.com/bordell/deutschland/haus-am-see/")
    assert not erobella.is_venue_url("https://erobella.com/sex/aachen/")


def test_profile() -> None:
    p = erobella.parse_profile(_page(preFetchedUser=USER))
    s = p.sedcard
    assert set(s) <= set(FIELDS)
    assert (s["alter"], s["groesse"], s["gewicht"], s["koerbchen"], s["geschlecht"]) == (25, 165, 55, "C", "Girl")
    assert s["haarfarbe"] == "blond" and "hauttyp" not in s and "piercings" not in s
    assert s["sprachen"] == ["Deutsch", "Englisch"] and s["empfang"] == ["bei der escort"]
    assert p.vorlieben["Service"] == ["Küssen", "Massage"]
    assert p.bilder[0].endswith("/101/p1.jpg")
    assert [k["art"] for k in p.kontakt] == ["telefon", "whatsapp"]
    assert p.kontakt[1]["url"] == "https://wa.me/4915100000000"
    assert p.beschreibung == "Hallo, ich bin neu."
    assert erobella.parse_profile("<html></html>").gone
