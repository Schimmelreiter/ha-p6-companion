"""ladies.de – HTML lists and adverts (pages are behind Cloudflare: login cookies or FlareSolverr).

List: any ladies.de list address (e.g. /aachen/sex-anzeigen/huren-hostessen), pages ?page=2, 3, ...
Advert: /sex-anzeigen/<category>/<city>-<name>-<id>. The advert carries schema.org data (address, telephone,
photos, languages), a short profile ("75C | KF 34 | 165 cm | total rasiert | ..."), the services in groups,
the house ("Du findest mich aktuell bei") and the description.
"""

from __future__ import annotations

import html as _html
import json
import logging
import re
from typing import TYPE_CHECKING, Any
from urllib.parse import urljoin, urlparse

from ..schema import ListingItem, Profile, norm_value
from ..mapping import add_offer
from ..textutil import clean, kontakte, section, strip_tags

if TYPE_CHECKING:
    from ..fetch import Fetcher
    from ..mapping import Mappings

_LOGGER = logging.getLogger(__name__)

SITE = "ladies"
HOSTS = ("www.ladies.de", "ladies.de")
BASE = "https://www.ladies.de"
MAX_PAGES = 20
AD_RE = re.compile(r"/sex-anzeigen/[a-z0-9-]+/[a-z0-9-]+-(\d{5,})(?:[/?#]|$)")
LANGUAGES = {"de": "Deutsch", "en": "Englisch", "fr": "Französisch", "es": "Spanisch", "it": "Italienisch",
             "pl": "Polnisch", "ro": "Rumänisch", "ru": "Russisch", "hu": "Ungarisch", "bg": "Bulgarisch",
             "cs": "Tschechisch", "pt": "Portugiesisch", "nl": "Niederländisch", "tr": "Türkisch", "th": "Thailändisch",
             "uk": "Ukrainisch", "sk": "Slowakisch", "lt": "Litauisch", "lv": "Lettisch", "ar": "Arabisch"}
HAUTTYP = {"europäisch": "europäisch", "osteuropäisch": "osteuropäisch", "asiatisch": "asiatisch",
           "afrikanisch": "afrikanisch", "lateinamerikanisch": "lateinamerikanisch", "arabisch": "arabisch",
           "südeuropäisch": "südeuropäisch", "mulatte": "afrikanisch", "latina": "lateinamerikanisch"}


def site_id(url: str) -> str | None:
    m = AD_RE.search(urlparse(url).path + "/")
    return m.group(1) if m else None


# ------------------------------------------------------------------ list
def parse_listing(html: str) -> list[ListingItem]:
    """Cards of a list page (id="card-gallery-<id>"); top teasers of other regions are left out."""
    items: dict[str, ListingItem] = {}
    starts = [m for m in re.finditer(r'<div class="([^"]*\bladies-card\b[^"]*)"[^>]*\bid="card-gallery-(\d+)"', html)]
    for n, m in enumerate(starts):
        classes, sid = m.group(1), m.group(2)
        if "top-teaser" in classes or "card-top-advert" in classes:
            continue
        block = html[m.end():starts[n + 1].start() if n + 1 < len(starts) else m.end() + 6000]
        link = re.search(r'<a class="card-link"[^>]*href="([^"]+)"', block)
        if not link or not AD_RE.search(link.group(1) + "/"):
            continue
        tag = re.search(r'<img\b[^>]*\bclass="card-thumb-image"[^>]*>', block)
        img = re.search(r'\bsrc="([^"]+)"', tag.group(0)) if tag else None
        city = re.search(r'class="card-city[^"]*">([^<]*)<', block)
        name = re.search(r'class="card-name[^"]*">\s*<span>([^<]*)</span>', block)
        house = re.search(r'<a class="card-advert-link[^"]*" href="([^"]+)">([^<]*)</a>', block)
        items.setdefault(sid, ListingItem(
            site=SITE, site_id=sid, url=urljoin(BASE, _html.unescape(link.group(1))),
            name=clean(_html.unescape(name.group(1))) if name else sid,
            ort=clean(_html.unescape(city.group(1))) if city else None,
            bild=_html.unescape(img.group(1)) if img else None,
            haus=clean(_html.unescape(house.group(2))) if house else None,
            extra={"haus_url": urljoin(BASE, house.group(1))} if house else {},
        ))
    return list(items.values())


def has_next(html: str, page: int) -> bool:
    return f"?page={page + 1}" in html or f"&amp;page={page + 1}" in html or f"&page={page + 1}" in html


# --------------------------------------------------------------- advert
def _ld_person(html: str) -> dict[str, Any]:
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        try:
            data = json.loads(m.group(1))
        except ValueError:
            continue
        graph = data.get("@graph") if isinstance(data, dict) else None
        for obj in graph if isinstance(graph, list) else [graph or data]:
            if isinstance(obj, dict) and obj.get("@type") == "Person":
                return obj
    return {}


def _kurzprofil(prof: Profile, text: list[str], maps: Mappings | None = None) -> None:
    """ "75C", "KF 34", "165 cm", "total rasiert", "osteuropäisch", then offers ("69", "GF6", ...)."""
    s = prof.sedcard
    for raw in text:
        t = clean(raw)
        low = t.lower()
        if m := re.fullmatch(r"(\d{2,3})\s*([a-h]{1,3})", low):
            s["koerbchen"] = norm_value("koerbchen", m.group(2).upper())
        elif m := re.fullmatch(r"kf\s*(\d{2})", low):
            s["konfektion"] = int(m.group(1))
        elif m := re.fullmatch(r"(\d{3})\s*cm", low):
            s["groesse"] = int(m.group(1))
        elif m := re.fullmatch(r"(\d{2,3})\s*kg", low):
            s["gewicht"] = int(m.group(1))
        elif m := re.fullmatch(r"(\d{2})\s*jahre?", low):
            s["alter"] = int(m.group(1))
        elif "rasiert" in low or low in ("behaart", "natur"):
            s["intimrasur"] = "komplett rasiert" if low.startswith(("total", "komplett", "voll")) else low
        elif low in HAUTTYP:
            s["hauttyp"] = HAUTTYP[low]
        elif t:
            add_offer(prof, maps, SITE, t, "Kurzprofil", report=False)


def parse_profile(html: str, url: str = "", maps: Mappings | None = None) -> Profile:
    prof = Profile()
    person = _ld_person(html)
    if not person and "einzelansicht" not in html:
        prof.gone = True
        return prof
    prof.name = clean(person.get("alternateName") or person.get("name") or "") or None
    if prof.name in ("null", ""):
        prof.name = None
    addr = person.get("address") or {}
    prof.ort = clean(addr.get("addressLocality") or "") or None
    prof.plz = addr.get("postalCode") or None
    langs = [LANGUAGES.get(str(x).lower(), str(x)) for x in person.get("knowsLanguage") or []]
    if langs:
        prof.sedcard["sprachen"] = norm_value("sprachen", langs)
    if str(person.get("gender") or "").lower() == "female":
        prof.sedcard["geschlecht"] = "Girl"
    kp = section(html, 'class="kurzprofil"', ("</div>",), 4000)
    _kurzprofil(prof, maps=maps, text=[strip_tags(x) for x in re.findall(r'<span class="profile-element">(.*?)</span>\s*</span>', kp + "</span>", re.S)]
                or [strip_tags(x) for x in re.findall(r"<span>([^<]+)</span>", kp)])
    # services: groups with a heading and items
    attrs = section(html, 'class="row-anzeige-profil', ('class="row-anzeige-location', '<div class="row-anzeige-'), 60000)
    heading = "Service"
    for tag, content in re.findall(r'<p class="attribute-(heading|item)">\s*(.*?)\s*</p>', attrs, re.S):
        text = clean(_html.unescape(strip_tags(content)))
        if not text:
            continue
        if tag == "heading":
            heading = text
        else:
            add_offer(prof, maps, SITE, text, heading)
    # house
    loc = section(html, 'class="row-anzeige-location', ('<div class="row-anzeige-', "</section>"), 20000)
    if m := re.search(r'<a class="card-link"[^>]*href="([^"]+)"[^>]*aria-label="([^"]*)"', loc):
        prof.haus = clean(_html.unescape(m.group(2))) or None
        prof.haus_url = urljoin(BASE, m.group(1))
    # description
    text = section(html, "einzelansicht-text", ("PS: Bitte", "</section>"), 20000)
    if text:
        desc = clean(strip_tags(text.split(">", 1)[-1].replace("<br />", "\n")))
        prof.beschreibung = desc[:3000] or None
    # opening hours
    hours = section(html, "MEINE ZEITEN", ("</table>",), 6000)
    zeiten = [" ".join(strip_tags(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S))
              for row in re.findall(r"<tr[^>]*>(.*?)</tr>", hours, re.S)]
    if zeiten:
        prof.zeitraum = "; ".join(z for z in (clean(x) for x in zeiten) if z)[:300] or None
    # photos (bilder-ab18: only with login cookies)
    photos = []
    for href in re.findall(r'class="gallery_item" href="([^"]+)"', html):
        href = _html.unescape(href)
        if href not in photos:
            photos.append(href)
    if not photos:
        photos = [i for i in person.get("image") or [] if isinstance(i, str)]
    prof.bilder = photos
    # phone: schema.org telephone, else the links on the page
    tel = clean(str(person.get("telephone") or ""))
    prof.kontakt = kontakte(html)
    if tel and not any(re.sub(r"\D", "", k["nummer"]).endswith(re.sub(r"\D", "", tel)[-8:]) for k in prof.kontakt):
        prof.kontakt.insert(0, {"art": "telefon", "nummer": tel, "url": "tel:" + re.sub(r"[^\d+]", "", tel)})
    prof.typ = clean(person.get("jobTitle") or "") or None
    return prof


class Ladies:
    """Fetch side of ladies.de."""

    site = SITE

    def __init__(self, fetcher: Fetcher, maps: Mappings | None = None) -> None:
        self.fetcher = fetcher
        self.maps = maps

    async def listing(self, url: str, max_km: float | None) -> tuple[list[ListingItem], bool]:
        if site_id(url):  # a single advert (e.g. a house): its own card
            prof = await self.profile(url)
            if prof.gone:
                return [], True
            return [ListingItem(site=SITE, site_id=site_id(url) or "", url=url, name=prof.name or "", ort=prof.ort,
                                haus=prof.haus, bild=prof.bilder[0] if prof.bilder else None)], True
        items: dict[str, ListingItem] = {}
        complete = True
        base = url.split("#")[0]
        for page in range(1, MAX_PAGES + 1):
            page_url = base if page == 1 else f"{base}{'&' if '?' in base else '?'}page={page}"
            try:
                html = await self.fetcher.get_text(SITE, page_url)
            except Exception:
                if page == 1:
                    raise
                complete = False
                break
            new = [i for i in parse_listing(html) if i.site_id not in items]
            for it in new:
                items[it.site_id] = it
            if not new or not has_next(html, page):
                break
        return list(items.values()), complete

    async def profile(self, item_url: str, site_key: str | None = None) -> Profile:
        status, html = await self.fetcher.get_page(SITE, item_url)
        if status in (404, 410):
            return Profile(gone=True)
        if status >= 400:
            raise RuntimeError(f"ladies: HTTP {status}")
        prof = parse_profile(html, item_url, self.maps)
        if self.fetcher.jar.get(SITE):
            self.fetcher.note_login(SITE, "bilder-ab18." in html)
        return prof
