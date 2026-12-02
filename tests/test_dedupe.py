"""Same model on several sites (invented data)."""

from custom_components.p6_companion import dedupe


def _m(uid, site, name, nummer, **kw):
    return {"uid": uid, "site": site, "name": name, "first_seen": kw.pop("first", "2026-01-01"),
            "profile": {"kontakt": [{"art": "telefon", "nummer": nummer}]}, **kw}


def test_phone_key() -> None:
    assert dedupe.phone_key("+49 151 12345678") == dedupe.phone_key("0049 15112345678") == dedupe.phone_key("015112345678")
    assert dedupe.phone_key("123") is None


def test_find() -> None:
    models = {m["uid"]: m for m in [
        _m("M1", "6profis", "Marlene", "0151 11111111", first="2026-02-01"),
        _m("M2", "ladies", "Marlene bei Erotica", "+49 151 11111111", first="2026-01-01"),
        # house number: two models of one site share it -> no match
        _m("M3", "6profis", "Anna", "0241 2222222"),
        _m("M4", "6profis", "Berta", "0241 2222222"),
        _m("M5", "ladies", "Anna", "0241 2222222"),
        # same number, other first name -> no match
        _m("M6", "kaufmich", "Clara", "0160 33333333"),
        _m("M7", "ladies", "Doris", "0160 33333333"),
        # marked "Interessant" wins over the older one
        _m("M8", "kinky", "Eva", "+31 6 44444444", first="2026-01-01"),
        _m("M9", "ladies", "Eva", "0031 6 44444444", first="2026-03-01", interessant=True),
    ]}
    assert dedupe.find(models) == {"M1": "M2", "M8": "M9"}
