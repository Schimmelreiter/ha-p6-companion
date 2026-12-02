"""Login cookies: formats, matching, renewal; kaufmich gallery."""

import json

from custom_components.p6_companion import cookies as ck
from custom_components.p6_companion.schema import Profile
from custom_components.p6_companion.sites.kaufmich import apply_gallery

NOW = 1_800_000_000.0


def test_edit_cookies_json() -> None:
    raw = json.dumps([
        {"domain": ".kaufmich.com", "expirationDate": NOW + 1000, "hostOnly": False, "name": "a", "path": "/",
         "secure": True, "session": False, "value": "1", "partitionKey": {"x": 1}, "storeId": "0", "id": 1},
        {"domain": "[www.kaufmich.com](https://www.kaufmich.com)", "hostOnly": True, "name": "s", "path": "/",
         "secure": False, "session": True, "value": "2"},
        {"domain": ".other.com", "name": "x", "value": "3"},
    ])
    jar = ck.for_site(ck.parse(raw, "kaufmich.com"), "kaufmich")
    assert [c["name"] for c in jar] == ["a", "s"]
    assert jar[1]["domain"] == "www.kaufmich.com" and jar[1]["host_only"]
    assert ck.header(jar, "https://api.kaufmich.com/api/v2/x", NOW) == "a=1"
    assert ck.header(jar, "https://www.kaufmich.com/p/anna", NOW) == "a=1; s=2"
    assert ck.header(jar, "https://www.kaufmich.com/", NOW + 2000) == "s=2"  # a expired


def test_header_and_netscape() -> None:
    assert [c["name"] for c in ck.parse("Cookie: a=1; b=2", "kinky.nl")] == ["a", "b"]
    txt = "# Netscape HTTP Cookie File\n#HttpOnly_.ladies.de\tTRUE\t/\tTRUE\t0\tcf_clearance\tv\n"
    jar = ck.parse(txt, "ladies.de")
    assert jar[0]["name"] == "cf_clearance" and jar[0]["domain"] == "ladies.de" and jar[0]["expires"] is None


def test_renewal_from_set_cookie() -> None:
    jar = ck.parse("a=1; b=2", "kaufmich.com")
    changed = ck.update(jar, ["a=9; Path=/; Max-Age=3600; Secure; HttpOnly", "b=; Max-Age=0", "c=3; Domain=.kaufmich.com"],
                        "https://www.kaufmich.com/p/x", NOW)
    assert sorted(changed) == ["a", "b", "c"]
    names = {c["name"]: c for c in jar}
    assert names["a"]["value"] == "9" and names["a"]["expires"] == NOW + 3600
    assert "b" not in names
    assert ck.summary(jar, NOW)["namen"] == ["a", "c"]


class _F:
    def __init__(self) -> None:
        self.jar = {"kaufmich": [{"name": "x"}]}
        self.login = {}

    def note_login(self, site, ok) -> None:
        self.login[site] = ok


def test_kaufmich_gallery() -> None:
    prof = Profile()
    prof.bilder = ["https://img/avatar.jpg"]
    f = _F()
    gallery = {"data": [{"url": "https://img/1.jpg", "type": "image", "is_blurred": False},
                        {"url": "https://img/2.jpg", "type": "image", "is_blurred": True,
                         "blur_reason": "VISIBILITY_GUEST_GALLERY_LIMIT"},
                        {"url": "https://img/3.jpg", "type": "image", "is_blurred": False}]}
    apply_gallery(prof, gallery, f)
    assert prof.bilder == ["https://img/avatar.jpg", "https://img/1.jpg", "https://img/3.jpg"]
    assert f.login == {"kaufmich": False}
    apply_gallery(prof, {"data": [{"url": "https://img/1.jpg", "is_blurred": False}]}, f)
    assert f.login == {"kaufmich": True}
