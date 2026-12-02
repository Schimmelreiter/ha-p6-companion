"""kaufmich.com – JSON API (search + profile)."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any
from urllib.parse import parse_qs, urlparse

from ..mapping import IGNORE, UNMAPPED, Mappings
from ..schema import COUNTRIES, ListingItem, Profile, norm_value
from ..textutil import clean, strip_tags

if TYPE_CHECKING:
    from ..fetch import Fetcher

_LOGGER = logging.getLogger(__name__)

SITE = "kaufmich"
HOSTS = ("kaufmich.com", "www.kaufmich.com")
SEARCH_URL = "https://api.kaufmich.com/api/v2/search"
PROFILE_URL = "https://www.kaufmich.com/node/profile/home"
PAGE_SIZE = 24
MAX_PAGES = 60
USER_TYPES = {"escort": 2, "client": 1, "company": 3}
GENDERS = {1: "Boy", 2: "Girl", 3: "Trans"}


GALLERY_URL = "https://api.kaufmich.com/api/v2/gallery/users/{username}/avatars"
GUEST_LIMIT = "VISIBILITY_GUEST_GALLERY_LIMIT"


def apply_gallery(prof: Profile, gallery: Any, fetcher: Any = None) -> None:
    """All photos of the gallery (the profile itself only has its first page); blurred ones are left out.

    Blurred because of the guest limit while login cookies are set: the login has expired.
    """
    items = (gallery or {}).get("data") if isinstance(gallery, dict) else None
    if not isinstance(items, list):
        return
    urls, guest = [], False
    for img in items:
        if not isinstance(img, dict) or (img.get("type") or "image") != "image":
            continue
        if img.get("is_blurred"):
            guest = guest or img.get("blur_reason") == GUEST_LIMIT
            continue
        if img.get("url") and img["url"] not in urls:
            urls.append(img["url"])
    if urls:
        avatar = prof.bilder[0] if prof.bilder and prof.bilder[0] not in urls else None
        prof.bilder = ([avatar] if avatar else []) + urls
    if fetcher is not None and getattr(fetcher, "jar", {}).get(SITE):
        fetcher.note_login(SITE, not guest)


def profile_url(username: str) -> str:
    return f"https://www.kaufmich.com/p/{username.lower()}"


GENDER_CODES = {v: k for k, v in GENDERS.items()}


def build_query(url: str, max_km: float | None, page: int, gender: str | None = None) -> dict[str, Any]:
    """Translate a kaufmich.com/escorts?... browser URL into an API search body."""
    q = {k: v for k, v in parse_qs(urlparse(url).query).items()}
    fq: dict[str, Any] = {}
    ut = (q.pop("user_type", ["escort"]) or ["escort"])[0]
    fq["user_type"] = [USER_TYPES.get(ut, 2) if not ut.isdigit() else int(ut)]
    lat, lon = q.pop("lat", [None])[0], q.pop("lon", [None])[0]
    radius = q.pop("radius", [None])[0]
    if lat and lon:
        r = int(max_km) if max_km else int(float(radius or 100))
        fq["location"] = {"lat": float(lat), "lon": float(lon), "radius": r}
    if "has_avatar" in q.pop("only_show_type", []):
        fq["has_avatar"] = True
    q.pop("sort", None)  # sorting is a paid feature
    q.pop("page", None)
    for key, values in q.items():
        vals = [v for raw in values for v in raw.split(",") if v]
        if vals and all(v.lstrip("-").isdigit() for v in vals):
            fq[key] = [int(v) for v in vals]
        elif vals and all(v in ("true", "false") for v in vals):
            fq[key] = vals[0] == "true"
        elif vals:
            fq[key] = vals
    if gender in GENDER_CODES and "gender" not in fq:
        fq["gender"] = [GENDER_CODES[gender]]
    return {"page_no": page, "page_size": PAGE_SIZE, "query": {}, "sort": "default", "filterquery": fq}


def kategorien(tags: Any, maps: Mappings | None) -> list[str]:
    if not maps:
        return []
    out = []
    for tag in tags or []:
        target = maps.km_tag(tag)
        if isinstance(target, str) and target not in out:
            out.append(target)
    return out


def parse_hit(hit: dict[str, Any], maps: Mappings | None = None) -> ListingItem:
    avatar = (hit.get("avatar") or {}).get("url")
    return ListingItem(
        site=SITE,
        site_id=str(hit["user_id"]),
        url=profile_url(hit.get("username") or str(hit["user_id"])),
        name=clean(hit.get("name") or hit.get("username") or ""),
        distanz=float(hit["distance"]) if hit.get("distance") is not None else None,
        bild=avatar,
        extra={
            "username": hit.get("username"),
            "alter": hit.get("age"),
            "groesse": hit.get("height"),
            "gewicht": hit.get("weight"),
            "online": hit.get("is_online"),
            "geschlecht": GENDERS.get(hit.get("gender")) if hit.get("gender") else None,
            "kategorie": kategorien(hit.get("escort_service_tags"), maps) or None,
        },
    )


def parse_profile(data: dict[str, Any], maps: Mappings) -> Profile:
    r = data.get("result") or {}
    prof = Profile()
    user = r.get("user") or {}
    if not r or user.get("isDeleted") or user.get("isDeactivated") or user.get("isBanned"):
        prof.gone = True
        return prof
    prof.name = clean(r.get("name") or user.get("username") or "") or None
    prof.titel = strip_tags(r.get("statusMessage") or "")[:200] or None
    prof.beschreibung = strip_tags(r.get("description") or "")[:3000] or None
    loc = r.get("location") or {}
    prof.ort = clean(loc.get("cityname") or "") or None
    prof.plz = loc.get("zip") or None
    s = prof.sedcard
    s["alter"] = r.get("age")
    s["geschlecht"] = GENDERS.get(r.get("gender"), "Paar") if r.get("gender") else None
    s["groesse"] = r.get("height") or None
    s["gewicht"] = r.get("weight") or None
    if r.get("isSmoker") is not None:
        s["raucher"] = "ja" if r.get("isSmoker") else "nein"
    if r.get("nationality"):
        s["herkunft"] = COUNTRIES.get(str(r["nationality"]).upper(), str(r["nationality"]).upper())
    s["sprachen"] = norm_value("sprachen", r.get("languages") or [])

    for group, keys in (r.get("groupedProfileTraits") or {}).items():
        rule = maps.km_traits.get(group)
        if not rule:
            continue
        for key in keys:
            label = maps.km_label(key)
            value = (rule.get("werte") or {}).get(key, label)
            if rule.get("kategorie"):
                prof.add(rule["kategorie"], str(value))
            elif rule.get("feld"):
                fkey = rule["feld"]
                if fkey == "koerbchen":
                    s["koerbchen_text"] = label
                if fkey in ("empfang", "sprachen", "temperament"):
                    s.setdefault(fkey, [])
                    s[fkey] = (s[fkey] or []) + [str(value)]
                else:
                    s[fkey] = value

    for tag in r.get("tags") or []:
        target = maps.km_tag(tag)
        if isinstance(target, str):
            s.setdefault("kategorie", [])
            if target not in s["kategorie"]:
                s["kategorie"].append(target)
        elif isinstance(target, list) and len(target) == 2:
            prof.add(str(target[0]), str(target[1]))
        else:
            prof.unmapped.append(f"taetigkeit:{tag}")

    for block in r.get("servicesTaboos") or []:
        group = block.get("name") or ""
        if group == "taboos" or block.get("accept") is False:
            group = "taboos"
        for key in block.get("items") or []:
            if group == "taboos":  # stored with the text of the site; the entry follows when viewed
                prof.add("Tabus", maps.km_label(key))
                continue
            target = maps.km_service(group, key)
            if target is IGNORE:
                continue
            if target is None:
                prof.add(UNMAPPED, maps.km_label(key))
                prof.unmapped.append(f"{group}:{key}")
                continue
            prof.add(*target)

    for k in list(s):
        nv = norm_value(k, s[k]) if k != "koerbchen_text" else s[k]
        if nv in (None, "", []):
            s.pop(k)
        else:
            s[k] = nv

    for minutes in (15, 30, 60, 120, 180, 240, 480, 720, 1440):
        price = r.get(f"price_{minutes}_mins")
        if price:
            label = f"{minutes} Min." if minutes < 60 else f"{minutes // 60} Std."
            prof.preise.append(f"{label}: {price} €")

    for img in ((r.get("gallery") or {}).get("data") or []):
        if img.get("isBlurred") or img.get("type", "image") != "image":
            continue
        if img.get("url") and img["url"] not in prof.bilder:
            prof.bilder.append(img["url"])
    avatar = (r.get("avatar") or {}).get("url")
    if avatar and not (r.get("avatar") or {}).get("isBlurred") and avatar not in prof.bilder:
        prof.bilder.insert(0, avatar)
    return prof


class Kaufmich:
    """Fetch side of kaufmich.com."""

    site = SITE

    def __init__(self, fetcher: Fetcher, maps: Mappings) -> None:
        self.fetcher = fetcher
        self.maps = maps

    async def listing(self, url: str, max_km: float | None) -> tuple[list[ListingItem], bool]:
        items: dict[str, ListingItem] = {}
        total = None
        for page in range(1, MAX_PAGES + 1):
            body = build_query(url, max_km, page, getattr(self, "gender", None))
            data = await self.fetcher.post_json(SITE, SEARCH_URL, body)
            if "errors" in data:
                raise RuntimeError(f"kaufmich: {data['errors'][0].get('title')}")
            hits = data.get("data") or []
            total = (data.get("meta") or {}).get("total", total)
            for hit in hits:
                it = parse_hit(hit, self.maps)
                items.setdefault(it.site_id, it)
            if not hits or (total is not None and len(items) >= total):
                break
        complete = total is None or len(items) >= total
        return list(items.values()), complete

    async def profile(self, item_url: str, site_key: str | None = None) -> Profile:
        username = site_key or item_url.rstrip("/").rsplit("/", 1)[-1]
        data = await self.fetcher.post_json(SITE, PROFILE_URL, {"username": username})
        if "result" not in data:
            return Profile(gone=True)
        prof = parse_profile(data, self.maps)
        try:
            gallery = await self.fetcher.get_json(SITE, GALLERY_URL.format(username=username))
        except Exception as err:  # noqa: BLE001 - the profile's own (first page of the) gallery stays
            _LOGGER.debug("kaufmich: Galerie von %s nicht geladen: %s", username, err)
        else:
            apply_gallery(prof, gallery, self.fetcher)
        return prof
