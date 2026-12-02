"""erobella.com – the page data is embedded as JSON (context.searchResponse / context.preFetchedUser).

List: any search address, e.g. https://erobella.com/sex/aachen/ (page 1 from the HTML, further pages from
POST /api/v1/search/escorts with the page's own search request). A house ("/bordell/<land>/<name>/") as a
search lists the models working there. Advert: https://erobella.com/<category>/<land>/<name>/.
"""

from __future__ import annotations

import json
import logging
import math
import re
from typing import TYPE_CHECKING, Any
from urllib.parse import urljoin, urlparse

from ..schema import ListingItem, Profile, norm_value
from ..mapping import add_offer
from ..textutil import clean, to_int

if TYPE_CHECKING:
    from ..fetch import Fetcher
    from ..mapping import Mappings

_LOGGER = logging.getLogger(__name__)

SITE = "erobella"
HOSTS = ("erobella.com", "www.erobella.com")
BASE = "https://erobella.com"
CDN = "https://cdn.erobella.com/erobella-images/images/photos"
SEARCH_API = "https://erobella.com/api/v1/search/escorts"
MAX_PAGES = 15
LANG = {"german": "Deutsch", "english": "Englisch", "french": "Französisch", "spanish": "Spanisch",
        "italian": "Italienisch", "polish": "Polnisch", "romanian": "Rumänisch", "russian": "Russisch",
        "hungarian": "Ungarisch", "bulgarian": "Bulgarisch", "czech": "Tschechisch", "portuguese": "Portugiesisch",
        "dutch": "Niederländisch", "turkish": "Türkisch", "thai": "Thailändisch", "ukrainian": "Ukrainisch",
        "slovak": "Slowakisch", "chinese": "Chinesisch", "arabic": "Arabisch", "greek": "Griechisch"}
GENDER = {"weiblich": "Girl", "männlich": "Boy", "trans": "Trans", "transsexuell": "Trans", "paar": "Paar"}
# erobella feature -> sedcard field (texts as on the German site)
FEATURES = {"age": "alter", "height": "groesse", "weight": "gewicht", "bra size": "koerbchen",
            "dress size": "konfektion", "body type": "figur", "hair color": "haarfarbe", "hair length": "haarlaenge",
            "tattoos": "tattoos", "piercing": "piercings", "pubic hair": "intimrasur", "breast type": "brueste",
            "ethnicity": "hauttyp", "orientation": "orientierung", "smoker": "raucher"}
EMPFANG = {"incall": ["bei der escort"], "outcall": ["hausbesuch", "im hotel"],
           "incall_and_outcall": ["bei der escort", "hausbesuch", "im hotel"]}


def context_value(html: str, name: str) -> Any:
    """context.<name> = JSON.parse(JSON.stringify(<json>)) (or a plain JSON value)."""
    m = re.search(rf"context\.{name}\s*=\s*", html)
    if not m:
        return None
    rest = html[m.end():m.end() + 2_000_000]
    for prefix in ("JSON.parse(JSON.stringify(", "JSON.parse("):
        if rest.startswith(prefix):
            rest = rest[len(prefix):]
            break
    try:
        value, _ = json.JSONDecoder().raw_decode(rest.lstrip())
    except ValueError:
        return None
    if isinstance(value, str) and value[:1] in "{[":
        try:
            return json.loads(value)
        except ValueError:
            return value
    return value


def _km(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return round(6371 * 2 * math.asin(math.sqrt(h)), 1)


def photo_url(user_id: Any, name: str) -> str:
    return f"{CDN}/{user_id}/{name}.jpg"


def _item(src: dict[str, Any], center: tuple[float, float] | None, haus: str | None = None) -> ListingItem | None:
    path = src.get("profile_path")
    if not path or not src.get("id") or src.get("is_venue"):
        return None  # adverts and houses
    dist = None
    if center and src.get("lat") is not None and src.get("lon") is not None:
        dist = _km(center, (float(src["lat"]), float(src["lon"])))
    photos = src.get("photos_data") or src.get("photos") or []
    bild = photo_url(src["id"], photos[0]["name"]) if photos and photos[0].get("name") else None
    ort = ", ".join(x for x in (src.get("suburb"), src.get("city")) if x) or None
    return ListingItem(site=SITE, site_id=str(src["id"]), url=urljoin(BASE, path), name=clean(src.get("username") or ""),
                       ort=ort, distanz=dist, bild=bild, haus=haus,
                       extra={"alter": (src.get("features") or {}).get("age")})


def parse_listing(html: str, center: tuple[float, float] | None = None) -> tuple[list[ListingItem], int, dict | None]:
    """Items of a search page, the number of pages and the search request (for the next pages)."""
    resp = context_value(html, "searchResponse") or {}
    items = [it for it in (_item(h.get("_source") or {}, center) for h in resp.get("hits") or []) if it]
    return items, int(resp.get("last_page") or 1), context_value(html, "searchRequest")


def parse_venue(html: str, center: tuple[float, float] | None = None) -> list[ListingItem]:
    """The models of a house's page."""
    user = context_value(html, "preFetchedUser") or {}
    haus = clean(user.get("username") or "") or None
    return [it for it in (_item(u, center, haus) for u in user.get("venue_users") or []) if it]


def _set(prof: Profile, key: str, value: Any) -> None:
    if value in (None, "", []):
        return
    if key in ("groesse", "gewicht", "alter", "konfektion"):
        value = to_int(value)
    elif key == "koerbchen":
        m = re.search(r"([A-Ha-h]{1,3})\s*$", str(value))
        value = m.group(1).upper() if m else None
    elif key == "hauttyp" and str(value).lower() in ("andere", "other"):
        return
    elif key == "piercings":
        if str(value).lower() in ("keine", "nein", "none"):
            return
        value = [x.strip() for x in str(value).split(",")]
    value = norm_value(key, value)
    if value not in (None, "", []):
        prof.sedcard[key] = value


def parse_profile(html: str, maps: Mappings | None = None) -> Profile:
    user = context_value(html, "preFetchedUser")
    if not isinstance(user, dict) or not user.get("id"):
        return Profile(gone=True)
    prof = Profile()
    prof.name = clean(user.get("username") or "") or None
    prof.ort = clean(user.get("city") or "") or None
    feats = user.get("features") or {}
    top, more = feats.get("top") or {}, feats.get("additional") or {}
    for src in (more, top):
        for fkey, key in FEATURES.items():
            if key not in prof.sedcard:
                _set(prof, key, src.get(fkey))
    gender = str(top.get("gender") or "").lower()
    if gender:
        prof.sedcard["geschlecht"] = GENDER.get(gender, gender)
    langs = [LANG.get(str(x).lower(), str(x)) for x in more.get("languages") or []]
    if langs:
        prof.sedcard["sprachen"] = norm_value("sprachen", langs)
    if emp := EMPFANG.get(str(top.get("meeting location") or "")):
        prof.sedcard["empfang"] = emp
    for s in user.get("services") or []:
        if title := clean(s.get("title") or ""):
            add_offer(prof, maps, SITE, title, "Service")
    if about := clean(feats.get("about_me") or ""):
        prof.beschreibung = about[:3000]
    if any(r.get("title") == "venue" for r in user.get("roles") or []):
        prof.typ = "Haus"
    prof.bilder = [photo_url(user["id"], p["name"]) for p in sorted(user.get("photos") or [], key=lambda p: (
        -int(p.get("default") or 0), int(p.get("sort") or 0))) if p.get("name")]
    phone = clean(user.get("phone") or "")
    if phone and not user.get("phone_private"):
        digits = re.sub(r"[^\d+]", "", phone)
        prof.kontakt.append({"art": "telefon", "nummer": phone, "url": "tel:" + digits})
        if user.get("phone_on_whatsapp"):
            prof.kontakt.append({"art": "whatsapp", "nummer": phone, "url": "https://wa.me/" + digits.lstrip("+0")})
    if tg := clean(str(user.get("telegram") or "")):
        prof.kontakt.append({"art": "telegram", "nummer": tg, "url": "https://t.me/" + tg.lstrip("@")})
    return prof


def is_venue_url(url: str) -> bool:
    return bool(re.match(r"^/(?:[a-z]{2}/)?bordell/[^/]+/[^/]+/?$", urlparse(url).path))


class Erobella:
    """Fetch side of erobella.com."""

    site = SITE

    def __init__(self, fetcher: Fetcher, maps: Mappings | None = None) -> None:
        self.fetcher = fetcher
        self.maps = maps

    async def listing(self, url: str, max_km: float | None, lat: float | None = None,
                      lon: float | None = None) -> tuple[list[ListingItem], bool]:
        center = (float(lat), float(lon)) if lat is not None and lon is not None else None
        html = await self.fetcher.get_text(SITE, url)
        if is_venue_url(url):
            return parse_venue(html, center), True
        items, last, request = parse_listing(html, center)
        found = {it.site_id: it for it in items}
        complete = True
        for page in range(2, min(last, MAX_PAGES) + 1):
            if not isinstance(request, dict):
                complete = False
                break
            try:
                data = await self.fetcher.post_json(SITE, SEARCH_API, {**request, "page": page})
            except Exception as err:  # noqa: BLE001 - keep what page 1 gave
                _LOGGER.debug("erobella: Seite %s nicht geladen: %s", page, err)
                complete = False
                break
            hits = ((data.get("data") or {}).get("users") or {}).get("hits") or []
            new = [it for it in (_item(h.get("_source") or {}, center) for h in hits) if it and it.site_id not in found]
            if not new:
                break
            found.update((it.site_id, it) for it in new)
        if last > MAX_PAGES:
            complete = False
        out = list(found.values())
        if max_km:
            out = [it for it in out if it.distanz is None or it.distanz <= max_km]
        return out, complete

    async def profile(self, item_url: str, site_key: str | None = None) -> Profile:
        status, html = await self.fetcher.get_page(SITE, item_url)
        if status in (404, 410):
            return Profile(gone=True)
        if status >= 400:
            raise RuntimeError(f"erobella: HTTP {status}")
        return parse_profile(html, self.maps)
