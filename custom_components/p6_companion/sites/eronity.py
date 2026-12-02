"""eroNity – only the member search; profiles are never loaded.

eroNity shows every profile visit to the visited member. The integration works with the user's login cookies,
so loading a profile would leave a visit in the user's name. Everything shown therefore comes from the search
results (name, age, city, thumbnail, "kommerziell"); more details can come from the userscript while the user
looks at a profile himself.

Search address (P6 notation, the search itself is a form POST):
    https://www.eronity.com/search.php?plz=52062&umkreis=50
optional: geld=1 (only members looking for "Geld verdienen"), alle=1 (also non-commercial members),
profile=1 (do load the profiles - every load shows up as a visit!), any field of the search form by its own
name (search_s_age_min=25, search_bodytype=3, ...).
"""

from __future__ import annotations

import html as _html
import logging
import re
from typing import TYPE_CHECKING
from urllib.parse import parse_qsl, quote, urljoin, urlparse

from ..schema import ListingItem, Profile, norm_value
from ..textutil import clean, to_int

if TYPE_CHECKING:
    from ..fetch import Fetcher
    from ..mapping import Mappings

_LOGGER = logging.getLogger(__name__)

SITE = "eronity"
HOSTS = ("www.eronity.com", "eronity.com")
BASE = "https://www.eronity.com/"
SEARCH = "https://www.eronity.com/search.php"
GENDER = {"frau": "Girl", "mann": "Boy", "paar": "Paar", "transsexuell": "Trans", "transvestit": "Trans"}
ORIENTATION = {"heterosexuell": "hetero", "bisexuell": "bisexuell", "homosexuell": "homosexuell"}


def profile_url(name: str) -> str:
    return f"{BASE}profil.php?n={quote(name)}"


def search_form(url: str) -> list[tuple[str, str]]:
    """The search form for a P6 search address."""
    q = dict(parse_qsl(urlparse(url).query))
    form: dict[str, str] = {"job": "search", "country": "DE", "search_norip": "on", "search_orderby": "d"}
    if plz := q.pop("plz", None):
        form["search_postcode"] = plz
        form["usedistance"] = "1"
        form["geodistance"] = q.pop("umkreis", "50")
    if q.pop("geld", None) in ("1", "ja", "true"):
        form["search_lookingfor"] = "7"
    q.pop("alle", None)
    for k, v in q.items():
        if k.startswith("search_") or k in ("country", "cityname", "geodistance", "usedistance"):
            form[k] = v
    items = list(form.items())
    for sex in (q.get("geschlecht") or "Frau").split(","):
        items.append(("search_sex[]", sex.strip()))
    return items


def load_profiles(url: str) -> bool:
    return dict(parse_qsl(urlparse(url).query)).get("profile") in ("1", "ja", "true")


def full_image(url: str) -> str:
    """Thumbnail of the search (/content/amateur/tn240/<f>) -> the big picture (/content/amateur/nity/<f>)."""
    return url.replace("/content/amateur/tn240/", "/content/amateur/nity/")


def only_commercial(url: str) -> bool:
    return dict(parse_qsl(urlparse(url).query)).get("alle") not in ("1", "ja", "true")


def _fields(block: str) -> dict[str, str]:
    out = {}
    for label, value in re.findall(
        r'<div class="mod_userbox_label[^"]*">\s*(.*?)\s*</div>\s*<div class="mod_userbox_item">(.*?)</div>\s*<div',
        block, re.S,
    ):
        out[clean(_html.unescape(re.sub(r"<[^>]+>", " ", label)))] = clean(_html.unescape(re.sub(r"<[^>]+>", " ", value)))
    return out


def parse_search(html: str, commercial_only: bool = True) -> list[ListingItem]:
    """Member boxes of a search result page."""
    starts = list(re.finditer(r'<div class="UniversialBox UniversialBox_type_user">', html))
    items: dict[str, ListingItem] = {}
    for n, m in enumerate(starts):
        block = html[m.end():starts[n + 1].start() if n + 1 < len(starts) else m.end() + 8000]
        link = re.search(r'<div class="UniversialBox_title">.*?<a[^>]*href="profil\.php\?n=([^"&]+)"[^>]*>(.*?)</a>', block, re.S)
        if not link:
            continue
        name = clean(_html.unescape(re.sub(r"<[^>]+>", "", link.group(2)))) or _html.unescape(link.group(1))
        f = _fields(block)
        commercial = f.get("kommerziell", "").lower() == "ja" or bool(
            re.search(r'UniversialBox_title_label">\s*kommerziell', block))
        if commercial_only and not commercial:
            continue
        img = re.search(r'<img class="thumbnail" src="([^"]+)"', block)
        sid = _html.unescape(link.group(1))
        items.setdefault(sid, ListingItem(
            site=SITE, site_id=sid, url=f"{BASE}profil.php?n={link.group(1)}", name=name, ort=f.get("Stadt") or None,
            bild=full_image(urljoin(BASE, _html.unescape(img.group(1)))) if img else None,
            extra={"username": name, "alter": to_int(f.get("Alter")), "geschlecht": GENDER.get(f.get("Geschlecht", "").lower()),
                   "orientierung": ORIENTATION.get(f.get("Sexualität", "").lower()), "aktiv": f.get("aktiv"),
                   "region": f.get("Region"), "kommerziell": commercial},
        ))
    return list(items.values())


def profile_from(item: ListingItem) -> Profile:
    prof = Profile(name=item.name, ort=item.ort)
    for key in ("alter", "geschlecht", "orientierung"):
        if (v := norm_value(key, item.extra.get(key))) not in (None, ""):
            prof.sedcard[key] = v
    if item.bild:
        prof.bilder = [item.bild]
    if item.extra.get("kommerziell"):
        prof.typ = "kommerziell"
    return prof


FIELDS = {"Alter": "alter", "Körperbau": "figur", "Grösse": "groesse", "Größe": "groesse", "Gewicht": "gewicht"}
PHONE_RE = re.compile(r"(?<![\d+])((?:\+49|0049|0)\s?1[5-7]\d(?:[\s/-]?\d){6,9})(?!\d)")


def _text(fragment: str) -> str:
    fragment = re.sub(r"<br\s*/?>", "\n", fragment)
    return clean(_html.unescape(re.sub(r"<[^>]+>", " ", fragment)))


def _section(html: str, anchor: str) -> str:
    m = re.search(rf'<h5 id="{anchor}">.*?</h5>\s*<div class="h5box">(.*?)(?=(?:<div class="spacer"[^>]*>\s*</div>\s*)*<h5 |$)',
                  html, re.S)
    return m.group(1) if m else ""


def parse_profile(html: str) -> Profile:
    """An eroNity profile page (only loaded when the search asks for it: profile=1)."""
    name = re.search(r"<h3[^>]*>\s*(.*?)\s*</h3>", html, re.S)
    if 'class="col-xs-4 labelfont"' not in html:
        return Profile(gone=True)
    prof = Profile(name=_text(name.group(1)) if name else None)
    rows = re.findall(r'<div class="col-xs-4 labelfont">(.*?)</div>\s*<div class="c?col-xs-\d+"[^>]*>(.*?)</div>\s*</div>', html, re.S)
    rows = [(label, re.sub(r'<div class="requirement.*?</div>', "", value, flags=re.S)) for label, value in rows]
    for i, (label, value) in enumerate(rows):
        label, value = _text(label), _text(value)
        if label == "Geschlecht":
            if g := GENDER.get(value.lower()):
                prof.sedcard["geschlecht"] = g
        elif not label and i and _text(rows[i - 1][0]) == "Geschlecht":
            if o := ORIENTATION.get(value.lower()):
                prof.sedcard["orientierung"] = o
        elif label == "Stadt":
            prof.ort = value or None
        elif key := FIELDS.get(label):
            v = to_int(value) if key != "figur" else value
            if (v := norm_value(key, v)) not in (None, ""):
                prof.sedcard[key] = v
    for anchor, default in (("aninterests", "Interessen"), ("ancommercials", "Angebot")):
        part = _section(html, anchor)
        for title, table in re.findall(r'<div class="labelfonttitle">(.*?)</div>\s*<div class="container-fluid container_table">(.*?)</div>\s*</div>',
                                       part + "</div>", re.S):
            cat = _text(re.sub(r'<div class="requirement.*?</div>', "", title, flags=re.S)).rstrip(".") or default
            for item in re.findall(r'<div class="col-[^"]*">(.*?)</div>', table + "</div>", re.S):
                if t := _text(item):
                    prof.add(cat, t)
    if desc := _text(_section(html, "andescription")):
        prof.beschreibung = desc[:3000]
    if "ancommercials" in html:
        prof.typ = "kommerziell"
    big = re.search(r'<img class="modalbox_trigger"[^>]*href="(/content/amateur/[^"]+)"', html)
    if big:
        prof.bilder = [urljoin(BASE, _html.unescape(big.group(1)))]
    for m in PHONE_RE.finditer(prof.beschreibung or ""):
        digits = re.sub(r"[^\d+]", "", m.group(1))
        prof.kontakt.append({"art": "telefon", "nummer": m.group(1), "url": "tel:" + digits})
    return prof


class Eronity:
    """Fetch side of eroNity (search only)."""

    site = SITE

    def __init__(self, fetcher: Fetcher, maps: Mappings | None = None) -> None:
        self.fetcher = fetcher
        self.maps = maps
        self._seen: dict[str, ListingItem] = {}

    async def listing(self, url: str, max_km: float | None) -> tuple[list[ListingItem], bool]:
        html = await self.fetcher.post_form(SITE, SEARCH, search_form(url), referer=SEARCH)
        if self.fetcher.jar.get(SITE):
            self.fetcher.note_login(SITE, "job=logout" in html)
        items = parse_search(html, only_commercial(url))
        for it in items:
            it.extra["profile"] = load_profiles(url)
            self._seen[it.url] = it
        return items, True

    async def profile(self, item_url: str, site_key: str | None = None) -> Profile | None:
        """Without profile=1 in the search the page is never loaded (it would show a visit): the last search
        result is used (None: none yet)."""
        item = self._seen.get(item_url)
        if item is None or not item.extra.get("profile"):
            return profile_from(item) if item else None
        status, html = await self.fetcher.get_page(SITE, item_url)
        if status in (404, 410):
            return Profile(gone=True)
        if status >= 400:
            raise RuntimeError(f"eroNity: HTTP {status}")
        prof = parse_profile(html)
        if not prof.bilder and item.bild:
            prof.bilder = [item.bild]
        return prof

