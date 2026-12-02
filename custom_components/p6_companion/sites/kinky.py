"""kinky.nl – classic and "Kinky 2.0" (beta) HTML parsing and fetch logic."""

from __future__ import annotations

import json
import logging
import re
from typing import TYPE_CHECKING
from urllib.parse import parse_qsl, urljoin, urlparse

from ..mapping import IGNORE, Mappings
from ..schema import ListingItem, Profile, norm_value
from ..textutil import clean, section, strip_tags, text_lines, kontakte

if TYPE_CHECKING:
    from ..fetch import Fetcher

_LOGGER = logging.getLogger(__name__)

SITE = "kinky"
HOSTS = ("kinky.nl", "www.kinky.nl", "beta.kinky.nl")
BASE = "https://www.kinky.nl"
MAX_PAGES = 30

AD_RE = re.compile(r"/advertenties/(\d+)-([a-z0-9-]+)")
_IMG_RE = re.compile(r"(/i/\d+/profile/([0-9a-f-]{36}))(?:_[a-z0-9_]+)?\.webp")
_EXTRA_RE = re.compile(r"(?:\+\s*)?€\s*([\d.,]+)\s*(?:Extra)?", re.I)

# listing path segment -> form values
GENDER_PATH = {"vrouwen": "female", "mannen": "male", "transgenders": "shemale", "stellen": "couple"}
CATEGORY_PATH = {
    "prive-ontvangst": ["escort inbound"],
    "escort": ["escort outbound"],
    "raamprostitutie": ["red lights"],
}
GENDER_MAP = {"woman": "Girl", "man": "Boy", "shemale": "Trans", "couple": "Paar"}
BETA_ICONS_HEAD = {"icon-female": "geschlecht", "icon-male": "geschlecht", "icon-transgender": "geschlecht"}


def site_id(url: str) -> str | None:
    m = AD_RE.search(urlparse(url).path)
    return m.group(1) if m else None


def _abs(url: str) -> str:
    return urljoin(BASE, url)


def _name_from_slug(slug: str) -> str:
    return " ".join(p.capitalize() for p in slug.split("-") if p)


def images(html: str, scope: str | None = None) -> list[str]:
    """Unique profile photos as full-size URLs, in page order."""
    seen: dict[str, str] = {}
    for base, uuid in _IMG_RE.findall(scope or html):
        seen.setdefault(uuid, _abs(base + "_profile.webp"))
    return list(seen.values())


# ------------------------------------------------------------------ listing
def build_form(url: str, max_km: float | None, lat: float | None, lon: float | None) -> tuple[str, list[tuple[str, str]]]:
    """Classic listing endpoint + form fields for a (classic or beta) listing URL."""
    parsed = urlparse(url)
    parts = [p for p in parsed.path.split("/") if p]
    query = parse_qsl(parsed.query, keep_blank_values=False)
    form: list[tuple[str, str]] = []
    qkeys = {k for k, _ in query}
    if "lat" not in qkeys and lat is not None and lon is not None:
        form += [("lng", str(lon)), ("lat", str(lat))]
    form.append(("country_codes", "nl"))
    form.append(("distance", str(int(max_km)) if max_km else ""))
    for p in parts:
        if p in GENDER_PATH and "categories" not in qkeys:
            form.append(("categories", GENDER_PATH[p]))
        if p in CATEGORY_PATH and "sub_categories" not in qkeys:
            form += [("sub_categories", v) for v in CATEGORY_PATH[p]]
    form += [(k, v) for k, v in query if k not in ("page", "st", "distance")]
    return f"{BASE}/{'/'.join(parts)}", form


# distances the site offers (km); the search uses the next larger one
DISTANCES = (1, 3, 5, 10, 15, 25, 50, 75, 150)
DROP_PARAMS = ("page", "st", "distance", "lat", "lng", "my_location")


def build_query(url: str, max_km: float | None) -> tuple[str, list[tuple[str, str]]]:
    """Listing page and query of the current site (since 11/2026: GET, centre is the city of the path)."""
    parsed = urlparse(url)
    parts = [p for p in parsed.path.split("/") if p]
    params = [(k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=False) if k not in DROP_PARAMS]
    if max_km:
        params.append(("distance", str(next((d for d in DISTANCES if d >= max_km), DISTANCES[-1]))))
    return f"{BASE}/{'/'.join(parts)}", params


GENDER_ICONS = {"icon-female": "Girl", "icon-male": "Boy", "icon-transgender": "Trans"}
GENDER_WORDS = {"vrouw": "Girl", "man": "Boy", "transgender": "Trans", "shemale": "Trans", "stel": "Paar"}
# listing icons of the reception kind -> the Dutch texts of the old listing (mapped later)
EMPFANG_ICONS = {"icon-home": "Prive Ontvangst", "icon-drive_eta": "Escort"}
# the server writes attributes on their own lines, a browser DOM on one line: allow both
_TILE_SPLIT = re.compile(r'(?=<article\s+class="tile-wrapper)')
_TILE_LINE = re.compile(r'<p\s+class="text-with-icon"[^>]*>(.*?)</p>', re.S)


def parse_tiles(html: str) -> list[ListingItem]:
    """Listing tiles of the current site (article.tile-wrapper)."""
    items: dict[str, ListingItem] = {}
    for block in _TILE_SPLIT.split(html)[1:]:
        block = block[: block.find("</article>")] if "</article>" in block else block
        ad = AD_RE.search(block)
        if not ad or ad.group(1) in items:
            continue
        sid, slug = ad.group(1), ad.group(2)
        info = section(block, 'class="tile-info"', (), 6000) or block
        name = re.search(r"<h2[^>]*>([^<]*)</h2>", info)
        title = re.search(r'<p[^>]*class="title[^"]*"[^>]*>([^<]*)</p>', info)
        gender = age = ort = None
        empfang: list[str] = []
        for line in _TILE_LINE.findall(info):
            icons = re.findall(r'class="icon (icon-[a-z_-]+)', line)
            text = clean(strip_tags(line))
            if "icon-location_on" in icons:
                ort = text or None
            elif any(i in GENDER_ICONS for i in icons) or re.search(r"\(\d{2}\)", text):
                m = re.match(r"(.*?)\s*\((\d{2})\)", text)
                word = (m.group(1) if m else text).strip().lower()
                gender = next((GENDER_ICONS[i] for i in icons if i in GENDER_ICONS), None) or GENDER_WORDS.get(word)
                age = int(m.group(2)) if m else None
            else:
                empfang += [EMPFANG_ICONS[i] for i in icons if i in EMPFANG_ICONS]
        img = re.search(r'src="(/i/[^"]+?\.webp)', block)
        items[sid] = ListingItem(
            site=SITE,
            site_id=sid,
            url=f"{BASE}/advertenties/{sid}-{slug}",
            name=clean(name.group(1)) if name and clean(name.group(1)) else _name_from_slug(slug),
            ort=ort,
            bild=_abs(img.group(1)) if img else None,
            extra={
                "alter": age,
                "geschlecht": gender,
                "titel": clean(title.group(1)) if title else "",
                "anzeige_seit": None,
                "empfang": empfang,
            },
        )
    return list(items.values())


def parse_listing(html: str) -> list[ListingItem]:
    """Listing cards: the current tiles, else the classic cards (with a JSON data-item block)."""
    if 'class="tile-wrapper' in html:
        return parse_tiles(html)
    items: dict[str, ListingItem] = {}
    blocks = re.split(r'<div class="grid-item', html)
    for block in blocks[1:] if len(blocks) > 1 else blocks:
        m = re.search(r"data-item='(\{.*?\})'", block)
        if not m:
            continue
        try:
            data = json.loads(m.group(1))
        except ValueError:
            continue
        sid = str(data.get("advertisement_id") or site_id(data.get("url", "")) or "")
        if not sid or sid in items:
            continue
        img = re.search(r'src="(/i/[^"]+\.webp)', block)
        slug = AD_RE.search(data.get("url", ""))
        cats = [clean(x) for x in re.findall(r'listing-categories">\s*<i[^>]*></i>([^<]+)<', block)]
        items[sid] = ListingItem(
            site=SITE,
            site_id=sid,
            url=_abs(data.get("url", "")),
            name=_name_from_slug(slug.group(2)) if slug else clean(data.get("title", "")),
            ort=clean(data.get("location") or "") or None,
            bild=_abs(img.group(1)) if img else None,
            extra={
                "alter": data.get("age"),
                "geschlecht": GENDER_MAP.get(str(data.get("gender", "")).lower()),
                "titel": clean(data.get("title") or ""),
                "anzeige_seit": data.get("date"),
                "empfang": cats,
            },
        )
    return list(items.values())


def parse_team(html: str, own_url: str) -> tuple[list[ListingItem], str | None, str | None]:
    """Members of a club page ('Team' section). Returns items, club name, city."""
    own = site_id(own_url)
    team = section(html, 'id="team"', ("<section",), 60000)
    if not team:
        m = re.search(r">\s*(?:Team|Ons team|Unser Team|Onze dames|Unsere Damen)\s*<", html)
        team = html[m.start(): m.start() + 40000] if m else ""
    name = re.search(r'name-row[^>]*>\s*<h2[^>]*>([^<]+)</h2>', html) or re.search(r"<h4>([^<]+)</h4>", html)
    club = clean(name.group(1)) if name else None
    city = re.search(r'location-info[^>]*>.*?<span>([^<]+)</span>', html, re.S)
    ort = clean(city.group(1)) if city else None
    items: dict[str, ListingItem] = {}
    for sid, slug in AD_RE.findall(team):
        if sid == own or sid in items:
            continue
        items[sid] = ListingItem(
            site=SITE, site_id=sid, url=f"{BASE}/advertenties/{sid}-{slug}",
            name=_name_from_slug(slug), ort=ort, haus=club,
        )
    return list(items.values()), club, ort


# ------------------------------------------------------------------ profile
def _add_option(prof: Profile, maps: Mappings, label: str, extra: str | None) -> None:
    label = clean(label)
    if not label:
        return
    target = maps.kk_option(label)
    if target is IGNORE:
        return
    surcharge = None
    if extra:
        m = _EXTRA_RE.search(extra)
        if m:
            surcharge = f"+{m.group(1)} €"
    if target is None:
        prof.add(maps.kk_fallback, label, surcharge)
        prof.unmapped.append(label)
    else:
        prof.add(target[0], target[1], surcharge)


def _set_field(prof: Profile, maps: Mappings, key: str | None, value) -> None:
    if not key:
        return
    if isinstance(value, list):
        value = [maps.kk_value(v) for v in value]
    else:
        value = maps.kk_value(str(value))
        if key == "koerbchen":
            prof.sedcard["koerbchen_text"] = value
    nv = norm_value(key, value) if key != "koerbchen_text" else value
    if nv not in (None, "", []):
        if key in ("empfang", "sprachen") and prof.sedcard.get(key):
            nv = list(dict.fromkeys(prof.sedcard[key] + nv))
        prof.sedcard[key] = nv


def parse_profile_classic(html: str, maps: Mappings) -> Profile:
    prof = Profile()
    m = re.search(r"data-item='(\{[^']*advertisement_page[^']*\})'", html, re.I)
    data = json.loads(m.group(1)) if m else {}
    name = re.search(r'<div class="main-info">\s*<h4>([^<]+)</h4>', html)
    prof.name = clean(name.group(1)) if name else None
    prof.titel = clean(data.get("title") or "") or None
    prof.ort = clean(data.get("location") or "") or None
    if data.get("age"):
        prof.sedcard["alter"] = int(data["age"])
    if data.get("gender"):
        prof.sedcard["geschlecht"] = GENDER_MAP.get(str(data["gender"]).lower(), data["gender"])
    desc = section(html, '<div class="description">', ('<div class="about-info">',), 5000)
    empfang = []
    for icon, text in re.findall(r'<i class="fas ([a-z-]+)"></i\s*>\s*<span>([^<]+)</span>', desc):
        if icon == "fa-check":
            empfang.append(clean(text))
    if empfang:
        _set_field(prof, maps, "empfang", empfang)
    about = section(html, '<div class="about-info">', ("</div>",), 20000)
    prof.beschreibung = strip_tags(about.split(">", 1)[-1])[:3000] or None

    props = section(html, "<h4>Eigenschap", ('<div class="prices"', '<div class="mogelijkheden"', '<div class="working-hours"'))
    if not props:
        props = section(html, "<h4>Eigenschaften", ('<div class="prices"', '<div class="mogelijkheden"', '<div class="working-hours"'))
    pairs = re.findall(r"<p><b>(.*?)</b></p>\s*<p[^>]*>(.*?)</p>", props, re.S)
    for label, value in pairs:
        key = maps.kk_field(strip_tags(label))
        if key == "sprachen":
            langs = re.findall(r'alt="([^"]+)"', value)
            _set_field(prof, maps, key, langs or [strip_tags(value)])
        else:
            _set_field(prof, maps, key, strip_tags(value))

    for block in re.findall(r'<div class="prices">\s*<h4>(.*?)</h4>(.*?)</div>\s*</div>', html, re.S):
        head = strip_tags(block[0])
        cells = text_lines(block[1])
        for i in range(0, len(cells) - 1, 2):
            prof.preise.append(f"{head}: {cells[i]} {cells[i + 1]}")

    opts = section(html, '<div class="mogelijkheden">', ('<div class="working-hours"',), 60000)
    for chunk in re.findall(r'<div style="display: flex;">(.*?)</div>', opts, re.S):
        label = re.search(r'class="service_value">(.*?)</b>', chunk, re.S)
        if label:
            rest = chunk[label.end():]
            _add_option(prof, maps, strip_tags(label.group(1)), strip_tags(rest))
    prof.bilder = images(html)
    return prof


def parse_profile_beta(html: str, maps: Mappings) -> Profile:
    prof = Profile()
    name = re.search(r'name-row[^>]*>\s*<h2[^>]*>([^<]+)</h2>', html)
    if name:
        text = clean(name.group(1))
        m = re.match(r"(.*?),\s*(\d{2})$", text)
        prof.name = m.group(1) if m else text
        if m:
            prof.sedcard["alter"] = int(m.group(2))
    title = re.search(r"<title>([^<]*)</title>", html)
    prof.titel = clean(title.group(1)) if title else None
    details = section(html, 'class="profile-details"', ('<section',), 8000)
    empfang = []
    for icon, text in re.findall(r'class="icon (icon-[a-z_-]+)[^"]*"></i>\s*<span>([^<]+)</span>', details):
        text = clean(text)
        if icon in BETA_ICONS_HEAD:
            prof.sedcard["geschlecht"] = norm_value("geschlecht", text)
        elif icon == "icon-essentials":
            _set_field(prof, maps, "hauttyp", text)
        elif icon == "icon-location_on":
            prof.ort = text
        elif icon in ("icon-home", "icon-drive_eta", "icon-hotel", "icon-apartment"):
            empfang.append(text)
    loc = re.search(r'location-info[^>]*>.*?<span>([^<]+)</span>', details, re.S)
    if loc:
        prof.ort = clean(loc.group(1))
    if empfang:
        _set_field(prof, maps, "empfang", empfang)
    # "Privates Haus <a href="/advertenties/123-x"><strong>( Club Privé 68 )</strong></a>": kind and name of the house
    comp = re.search(r'company-category[^>]*>(.*?)</p>', html, re.S)
    if comp:
        block = comp.group(1)
        link = re.search(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', block, re.S)
        if link:
            prof.haus = clean(strip_tags(link.group(2)).strip(" ()")) or None
            href = link.group(1)
            prof.haus_url = href if href.startswith("http") else f"{BASE}/{href.lstrip('/')}"
            block = block[: link.start()]
        prof.typ = clean(strip_tags(block)) or None

    about = section(html, 'id="about-me"', ("<section",), 30000)
    txt = section(about, "data-about-text", ("</div>",), 30000)
    prof.beschreibung = strip_tags(txt.split(">", 1)[-1])[:3000] or None

    ess = section(html, 'id="essentials"', ('id="pricing"', "<section"), 20000)
    langs = []
    for icon, value in re.findall(r'class="icon (icon-[a-z_-]+)[^"]*"[^>]*></i>\s*<span[^>]*>([^<]+)</span>', ess):
        key = maps.kk_icons.get(icon)
        if key == "sprachen":
            langs.append(clean(value))
        else:
            _set_field(prof, maps, key, clean(value))
    if langs:
        _set_field(prof, maps, "sprachen", langs)

    pricing = section(html, 'id="pricing"', ("<section",), 20000)
    head = ""
    for tag, content in re.findall(r"<(h5|p)[^>]*>(.*?)</\1>", pricing, re.S):
        content = strip_tags(content)
        if tag == "h5":
            head = content
        elif content.startswith("€") and prof.preise and not prof.preise[-1].endswith("€" + content[1:]):
            prof.preise[-1] += f" {content}"
        elif content and not content.startswith("€"):
            prof.preise.append(f"{head}: {content}" if head else content)

    opts = section(html, 'id="sex-options"', ("<section",), 60000)
    for chunk in re.findall(r"<div[^>]*>\s*<p>(.*?)</p>\s*(?:<b>(.*?)</b>)?", opts, re.S):
        _add_option(prof, maps, strip_tags(chunk[0]), strip_tags(chunk[1]) if chunk[1] else None)
    hero = section(html, "data-hero-track", ("</section>",), 200000)
    prof.bilder = images(html, hero) or images(html)
    prof.kontakt = kontakte(section(html, 'class="contact-options', ("</section>", 'class="footer'), 20000))
    return prof


def parse_profile(html: str, maps: Mappings) -> Profile:
    if 'id="essentials"' in html or 'id="sex-options"' in html or "name-row" in html:
        return parse_profile_beta(html, maps)
    if 'class="main-info"' in html or "mogelijkheden" in html:
        return parse_profile_classic(html, maps)
    return Profile(gone=True)


class Kinky:
    """Fetch side of kinky.nl."""

    site = SITE

    def __init__(self, fetcher: Fetcher, maps: Mappings) -> None:
        self.fetcher = fetcher
        self.maps = maps

    async def listing(
        self, url: str, max_km: float | None, lat: float | None = None, lon: float | None = None
    ) -> tuple[list[ListingItem], bool]:
        if site_id(url):  # club page
            status, html = await self.fetcher.get_page(SITE, url, xhr=True)
            if status >= 400:
                raise RuntimeError(f"kinky: HTTP {status}")
            items, _, _ = parse_team(html, url)
            return items, True
        # Since 11/2026 the listing is a plain GET (?distance=..&page=..); POSTing the old
        # form answers 404. lat/lon are ignored by the site, the centre is the city of the URL.
        endpoint, params = build_query(url, max_km)
        items: dict[str, ListingItem] = {}
        complete = True
        for page in range(1, MAX_PAGES + 1):
            query = params + ([("page", str(page))] if page > 1 else [])
            try:
                status, html = await self.fetcher.get_page(SITE, endpoint, params=query or None, referer=endpoint)
                if status >= 400:
                    raise RuntimeError(f"kinky: HTTP {status} {endpoint}")
            except Exception:
                if page == 1:
                    raise
                complete = False
                break
            new = [i for i in parse_listing(html) if i.site_id not in items]
            for it in new:
                items[it.site_id] = it
            if not new:
                break
        return list(items.values()), complete

    async def profile(self, item_url: str, site_key: str | None = None) -> Profile:
        status, html = await self.fetcher.get_page(SITE, item_url, xhr=True)
        if status in (404, 410):
            return Profile(gone=True)
        return parse_profile(html, self.maps)
