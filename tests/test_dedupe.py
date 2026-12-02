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


def _p(uid, site, name, bilder, **kw):
    return {"uid": uid, "site": site, "name": name, "first_seen": kw.pop("first", "2026-01-01"),
            "profile": {"bilder": bilder, **kw.pop("profile", {})}, **kw}


def test_same_picture_rules() -> None:
    """2.11: a re-posted ad (same picture file), a picture with a watermark (hash), by hand, kept apart."""
    a = "https://www.kinky.nl/i/111/profile/66b70382-8556-4b00-bae4-fcd994e3994e_profile.webp"
    models = {m["uid"]: m for m in [
        # re-posted on the same site: same file name in another folder -> same woman; the visited one is shown
        _p("M1", "kinky", "Maja", [a], first="2026-01-01", besucht=True),
        _p("M2", "kinky", "Maja", [a.replace("/i/111/", "/i/999/")], first="2026-11-29", listed=True),
        # same house phone number, other pictures -> NOT the same (house number is shared)
        _p("M3", "6profis", "Maja", ["https://x.6profis.de/bilder_1111_b1.jpg"],
           profile={"kontakt": [{"nummer": "0241 1234567"}]}),
        _p("M4", "6profis", "Maja", ["https://x.6profis.de/bilder_2222_b1.jpg"],
           profile={"kontakt": [{"nummer": "0241 1234567"}]}),
        # other site, picture with a faint watermark: nearly the same hash
        _p("M5", "6profis", "Daria bei Sara", ["https://x.6profis.de/bilder_5555_b1.jpg"], interessant=True,
           bild_hash={"bilder_5555_b1.jpg": "f0f0f0f0f0f0f0f0"}),
        _p("M6", "kinky", "Daria", ["https://www.kinky.nl/i/7/profile/aaaaaaaa-bbbb-cccc-dddd_profile.webp"],
           bild_hash={"aaaaaaaa-bbbb-cccc-dddd_profile.webp": "f0f0f0f0f0f0f0f3"}),
        # same name, unrelated pictures -> not joined
        _p("M7", "kinky", "Lisa", ["https://www.kinky.nl/i/1/profile/11111111-2222-3333-4444_profile.webp"]),
        _p("M8", "kinky", "Lisa", ["https://www.kinky.nl/i/2/profile/55555555-6666-7777-8888_profile.webp"]),
        # by hand (other name) and kept apart by hand
        _p("M9", "ladies", "Jenny", [], gleich_wie="M7"),
        _p("M10", "kinky", "Maja", [a.replace("/i/111/", "/i/555/")], eigenstaendig=True),
    ]}
    assert dedupe.find(models) == {"M2": "M1", "M6": "M5", "M9": "M7"}


def test_short_file_names_do_not_count() -> None:
    models = {"M1": _p("M1", "6profis", "Anna", ["https://a.de/1.jpg"]), "M2": _p("M2", "6profis", "Anna", ["https://b.de/1.jpg"])}
    assert dedupe.find(models) == {}
