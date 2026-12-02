"""6profis search addresses: ranges only count with <name>_auswahl=1."""

from urllib.parse import parse_qs, urlparse

from custom_components.p6_companion.sites.sixprofis import auswahl_url

BASE = "https://www.6profis.de/__dein-suchergebnis.php?suche=Musterstadt&pelo=pe_0"


def test_auswahl_added() -> None:
    q = parse_qs(urlparse(auswahl_url(BASE + "&alter_von=18&alter_bis=36&konfektion_auswahl=1&konfektion_von=2")).query)
    assert q["alter_auswahl"] == ["1"] and q["konfektion_auswahl"] == ["1"]
    assert "groesse_auswahl" not in q and q["suche"] == ["Musterstadt"]


def test_unchanged() -> None:
    assert auswahl_url(BASE) == BASE
    house = "https://model-x-123.6profis.de/?alter_von=18"
    assert auswahl_url(house) == house
