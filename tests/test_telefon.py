"""Phone numbers in international form (Telegram only links those)."""

from custom_components.p6_companion.textutil import international, kontakt_international


def test_international() -> None:
    assert international("0179 1234567") == "+491791234567"
    assert international("0179/123 45 67", "31") == "+311791234567"
    assert international("0049 (0)2133 1234") == "+4921331234"
    assert international("+49 2133 1234") == "+4921331234"
    assert international("1791234567") == "1791234567"  # unknown country: unchanged
    assert international("112") == "112"


def test_kontakt_links() -> None:
    assert kontakt_international({"art": "mobil", "nummer": "0179 1234567", "url": "tel:01791234567"}) == {
        "art": "mobil", "nummer": "+491791234567", "url": "tel:+491791234567"}
    wa = kontakt_international({"art": "whatsapp", "nummer": "0179 1234567", "url": "https://wa.me/1791234567"})
    assert wa["url"] == "https://wa.me/491791234567"
    tg = {"art": "telegram", "nummer": "name", "url": "https://t.me/name"}
    assert kontakt_international(tg) is tg
