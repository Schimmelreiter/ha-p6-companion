"""6profis.de – HTML parsing (pure functions) and fetch logic."""

from __future__ import annotations

import logging
import re
from typing import TYPE_CHECKING
from urllib.parse import parse_qsl, urlencode, urljoin, urlparse, urlunparse

from ..schema import CATEGORY_ORDER, SIXPROFIS_CATALOG, SIXPROFIS_LABELS, ListingItem, Profile, canonical_category, norm_value
from ..textutil import clean, period_from_title, section, strip_tags, to_km, kontakte

if TYPE_CHECKING:
    from ..fetch import Fetcher

_LOGGER = logging.getLogger(__name__)

SITE = "6profis"
HOSTS = ("6profis.de", "www.6profis.de")
BASE = "https://www.6profis.de"
MORE_URL = BASE + "/includes/webservices/__suche_get.php"
PAGE_SIZE = 42
MAX_PAGES = 40

_BOILERPLATE = (
    "Deine Servicewünsche sowie deren Bezahlung musst Du mit mir persönlich besprechen.",
    "Ich entscheide alleine darüber, wem ich welche Dienstleistungen anbiete.",
    "Alle Vereinbarungen über meine Leistungen, die Höhe der Vergütung sowie deren "
    "Bezahlung erfolgen ausschließlich mit mir, in meinem Namen und auf meine Rechnung.",
)
PROFILE_RE = re.compile(r"-(\d+)\.html$")
_TILE_RE = re.compile(
    r'<a\s+href="(https://www\.6profis\.de/[^"]+-\d+\.html)"\s+[^>]*?'
    r"style=\"background-image:\s*url\('([^']+)'\);?\"[^>]*>(.*?)</a>",
    re.S,
)


def site_id(url: str) -> str | None:
    m = PROFILE_RE.search(urlparse(url).path)
    return m.group(1) if m else None


def _parse_tile(href: str, img: str, inner: str) -> ListingItem | None:
    if "/jobs-immobilien/" in href:
        return None
    sid = site_id(href)
    if not sid:
        return None
    div = re.search(r"<div>(.*?)</div>", inner, re.S)
    body = div.group(1) if div else inner
    name_part = re.split(r"<small>|<img", body, maxsplit=1)[0]
    name = clean(strip_tags(name_part))
    small = re.search(r"<small>(.*?)</small>", body, re.S)
    ort = zeitraum = None
    distanz = None
    if small:
        lines = re.split(r"<br\s*/?>", small.group(1))
        last = lines[-1]
        km = re.search(r'dist_chip">([^<]+)<', last)
        distanz = to_km(km.group(1)) if km else None
        ort = clean(strip_tags(re.split(r"<img", last, maxsplit=1)[0])) or None
        extra = clean(" ".join(strip_tags(x) for x in lines[:-1]))
        if extra and re.search(r"\d{1,2}\.\d{1,2}", extra):
            zeitraum = extra
    return ListingItem(
        site=SITE, site_id=sid, url=href, name=name or sid, ort=ort,
        distanz=distanz, zeitraum=zeitraum, bild=img,
    )


def parse_tiles(html: str) -> list[ListingItem]:
    items: dict[str, ListingItem] = {}
    for href, img, inner in _TILE_RE.findall(html):
        tile = _parse_tile(href, img, inner)
        if tile and tile.site_id not in items:
            items[tile.site_id] = tile
    return list(items.values())


def parse_counters(html: str) -> dict[str, str]:
    found = dict(re.findall(r'id="treffer_counter_([a-z_]+)">([^<]*)<', html))
    return {k: v.strip() for k, v in found.items()}


def parse_form(html: str) -> list[tuple[str, str]]:
    form = section(html, 'id="form1"', ("</form>",))
    pairs = []
    for tag in re.findall(r"<input\b[^>]*>", form):
        name = re.search(r'\bname="([^"]+)"', tag)
        if not name:
            continue
        value = re.search(r'\bvalue="([^"]*)"', tag)
        pairs.append((name.group(1), clean(value.group(1)) if value else ""))
    return pairs


def parse_profile(html: str, url: str) -> Profile:
    prof = Profile()
    if "sedcard_eckdaten" not in html and "<h1" not in html:
        prof.gone = True
        return prof
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
    if h1:
        prof.name, prof.zeitraum = period_from_title(strip_tags(h1.group(1)))
    og = re.search(r'og:description" content="([^"]*)"', html)
    if og:
        # "Anna , Haus Beispiel (Bordell) aus 12345 Musterstadt. Alle Infos ..."
        m = re.match(r"\s*(.*?)\s*,\s*(.*?)\s*\(([^)]*)\)\s*aus\s+(\d{4,5})?\s*([^.]+)\.", clean(og.group(1)))
        if m:
            prof.haus = clean(m.group(2)) or None
            prof.typ = clean(m.group(3)) or None
            prof.plz = m.group(4)
            prof.ort = clean(m.group(5))
    h2 = re.search(r"<h2[^>]*>(.*?)</h2>", html, re.S)
    if h2 and not prof.typ:
        prof.typ = strip_tags(h2.group(1))
    if h2 and "privates model" in strip_tags(h2.group(1)).lower():
        prof.typ = "Privates Model"
    here = section(html, "Du findest mich derzeit", ("</a>",), 3000)
    m = re.search(r'href="([^"]+)"', here)
    if m:
        prof.haus_url = m.group(1)

    eck = section(html, 'class="sedcard_eckdaten"', ("</section>",))
    for label, value in re.findall(r"<tr>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*</tr>", eck, re.S):
        key = SIXPROFIS_LABELS.get(strip_tags(label).rstrip(":").strip().lower())
        raw = [strip_tags(x) for x in re.split(r"<br\s*/?>", value) if strip_tags(x)]
        if key is None:
            key = "x_" + re.sub(r"\W+", "_", strip_tags(label).rstrip(":").lower()).strip("_")
        val = raw if len(raw) > 1 or key in ("sprachen", "temperament") else (raw[0] if raw else None)
        if key == "koerbchen" and val:
            prof.sedcard["koerbchen_text"] = clean(str(val))
        nv = norm_value(key, val) if not key.startswith("x_") else val
        if nv not in (None, [], ""):
            prof.sedcard[key] = nv
    if "koerbchen" not in prof.sedcard:
        kf = re.search(r"<div>([^<]+)<small>BH</small>", html)
        if kf and norm_value("koerbchen", kf.group(1)):
            prof.sedcard["koerbchen"] = norm_value("koerbchen", kf.group(1))
            prof.sedcard["koerbchen_text"] = clean(kf.group(1)).lstrip("-")

    vor = section(html, 'class="sedcard_vorlieben"', ("</section>",))
    for block in re.findall(r"<div>\s*<b>(.*?)</b>(.*?)</div>", vor, re.S):
        cat = strip_tags(block[0])
        for item in re.findall(r"<span>(.*?)</span>", block[1], re.S):
            text = strip_tags(item)
            if cat and text:
                prof.add(cat, text)

    seen: list[str] = []
    for img in re.findall(r'class="sedcard_bild[^"]*"[^>]*?data-bg="([^"]+)"', html):
        if img not in seen:
            seen.append(img)
    prof.bilder = seen
    about = section(html, 'class="sedcard_uebermich"', ("</section>",), 20000)
    if about:
        text = strip_tags(about.split(">", 1)[-1])
        for phrase in _BOILERPLATE:
            text = text.replace(phrase, " ")
        text = clean(re.sub(r"^Lieber Gast,?|Deine?\s+\S+\s*$", "", clean(text)))
        prof.beschreibung = text[:3000] if len(text) > 20 else None
    prof.kontakt = kontakte(html)
    return prof


# ------------------------------------------------------------- house sites
# Own domains / subdomains of houses running on 6profis (ac-erotica.de, beisara.de,
# ac-girls.6profis.de, model-xyz-123.6profis.de). Same model numbers as 6profis.
HOUSE_ID_RE = re.compile(r"-(\d+)(?:\.html|\.6profis\.de)")
_KNOWN_CATS = {c.lower() for c in CATEGORY_ORDER} | {c.lower() for c in SIXPROFIS_CATALOG}


def is_house_url(url: str) -> bool:
    host = urlparse(url).hostname or ""
    return host not in HOSTS


def canonical_url(html: str) -> str | None:
    m = re.search(r'<link rel="canonical" href="([^"]+)"', html)
    return m.group(1) if m else None


def is_house_page(html: str) -> bool:
    """Runs on 6profis: canonical address points there (or the page uses its homepage system)."""
    canon = canonical_url(html) or ""
    if (urlparse(canon).hostname or "") in HOSTS:
        return True
    return "6profis.de/lp/prostschg/" in html or "www.6profis.de/images/member/" in html


def _label_key(label: str) -> str | None:
    label = strip_tags(label).rstrip(":").strip().lower()
    return SIXPROFIS_LABELS.get(label)


def _put(fields: dict, label: str, value: str) -> None:
    """Store one 'label: value' pair (house sites) as canonical sedcard values."""
    value = strip_tags(value)
    lab = strip_tags(label).rstrip(":").strip()
    if "/" in lab and "haar" in lab.lower():  # "Haarfarbe / Haarlänge": "schwarz / lang"
        parts = [p.strip() for p in value.split("/")]
        if parts and parts[0]:
            fields["haarfarbe"] = norm_value("haarfarbe", parts[0])
        if len(parts) > 1 and parts[1]:
            fields["haarlaenge"] = norm_value("haarlaenge", parts[1])
        return
    key = _label_key(lab)
    if not key or not value:
        return
    if key in ("sprachen", "temperament"):
        val = [v.strip() for v in re.split(r",|<br>", value) if v.strip()]
    else:
        val = value
    if key == "koerbchen":
        fields["koerbchen_text"] = value
    nv = norm_value(key, val)
    if nv not in (None, "", []):
        fields[key] = nv


def _origin(fields: dict, text: str) -> None:
    """'Girl, 36 Jahre, Rumänien' -> geschlecht, alter, herkunft"""
    for part in [p.strip() for p in strip_tags(text).split(",") if p.strip()]:
        if re.search(r"\d+\s*Jahre", part):
            fields["alter"] = norm_value("alter", part)
        elif part.lower() in ("girl", "boy", "trans", "paar", "ts", "frau", "mann"):
            fields["geschlecht"] = norm_value("geschlecht", part)
        else:
            fields["herkunft"] = norm_value("herkunft", part)


def parse_house_tiles(html: str, base_url: str) -> list[ListingItem]:
    items: dict[str, ListingItem] = {}
    page_has_badges = "available_badge" in html
    for block in re.split(r"<article\b", html)[1:]:
        head = block[:200]
        if "girl" not in head:
            continue
        block = block.split("</article>", 1)[0]
        href = next((h for h in re.findall(r'href="([^"]+)"', block) if HOUSE_ID_RE.search(h)), None)
        if not href:
            continue
        sid = HOUSE_ID_RE.search(href).group(1)
        if sid in items:
            continue
        h3 = re.search(r"<h3[^>]*>(.*?)</h3>", block, re.S)
        name = strip_tags(re.split(r"<img", h3.group(1))[0]) if h3 else sid
        h4 = re.search(r"<h4[^>]*>(.*?)</h4>", block, re.S)
        period = strip_tags(h4.group(1)) if h4 else ""
        img = re.search(r"background-image:\s*url\(['\"]?([^'\")]+)", block)
        fields: dict = {}
        origin = re.search(r'class="origin">(.*?)</div>', block, re.S)
        if origin:
            _origin(fields, origin.group(1))
        for label, value in re.findall(r"<p><span>(.*?)</span><span>(.*?)</span></p>", block, re.S):
            _put(fields, label, value)
        extra = {k: v for k, v in fields.items() if k != "koerbchen_text"}
        extra["anwesend"] = ("available_badge" in block) if page_has_badges else None
        items[sid] = ListingItem(
            site=SITE, site_id=sid, url=urljoin(base_url, href), name=name or sid,
            zeitraum=period if re.search(r"\d", period) else None,
            bild=img.group(1) if img else None, extra=extra,
        )
    return list(items.values())


def parse_house_profile(html: str) -> Profile:
    prof = Profile()
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
    title = re.search(r"<title[^>]*>([^<|]*)\|([^<]*)</title>", html)
    if h1 and "Hinweis" not in h1.group(1):
        prof.name = strip_tags(h1.group(1))
    elif title:
        prof.name = clean(title.group(2))
    if title:
        prof.haus = clean(title.group(1)) or None
    club = re.search(r'class="club-name"[^>]*>(.*?)</h4>', html, re.S)
    if club:
        prof.haus = strip_tags(club.group(1)) or prof.haus
    period = re.search(r"</h1>.{0,6000}?<h3>([^<]*\d[^<]*)</h3>", html, re.S)
    if period and not re.search(r"Bericht|Sterne", period.group(1)):
        prof.zeitraum = clean(period.group(1))
    addr = re.search(r"(\d{5})\s+([A-ZÄÖÜ][^<\n]{1,40}?)\s*<", html)
    if addr:
        prof.plz, prof.ort = addr.group(1), clean(addr.group(2))
    for label, value in re.findall(
        r'class="[^"]*\binfo\b[^"]*">\s*<div class="inside">\s*<span>(.*?)</span>\s*<span>(.*?)</span>', html, re.S
    ):
        _put(prof.sedcard, label, value)
    for cat, items in re.findall(r"<h4[^>]*>(.*?)</h4>\s*<ul>(.*?)</ul>", html, re.S):
        category = canonical_category(strip_tags(cat))
        if category.lower() not in _KNOWN_CATS:
            continue
        for item in re.findall(r"<li[^>]*>(.*?)</li>", items, re.S):
            text = strip_tags(item)
            if text:
                prof.add(category, text)
    imgs: list[str] = []
    for url in re.findall(r'(?:data-link|data-src|href)="(https://www\.6profis\.de/images/member/[^"]+)"', html):
        if url not in imgs:
            imgs.append(url)
    prof.bilder = imgs
    prof.kontakt = kontakte(html)
    if not prof.sedcard and not prof.vorlieben:
        prof.gone = True
    return prof


def is_club_url(url: str) -> bool:
    path = urlparse(url).path
    return not PROFILE_RE.search(path) and not path.startswith("/__")



RANGES = ("alter", "groesse", "koerbchen", "konfektion")


def auswahl_url(url: str) -> str:
    """Add <name>_auswahl=1 for each range in a search address; 6profis ignores a range without it
    (addresses saved from the old detail search lack it)."""
    parts = urlparse(url)
    if not parts.path.endswith("__dein-suchergebnis.php"):
        return url
    query = parse_qsl(parts.query, keep_blank_values=True)
    have = {k: v for k, v in query}
    extra = [(f"{n}_auswahl", "1") for n in RANGES
             if (have.get(f"{n}_von") or have.get(f"{n}_bis")) and have.get(f"{n}_auswahl") != "1"]
    if not extra:
        return url
    query = [(k, v) for k, v in query if k not in {e[0] for e in extra}] + extra
    return urlunparse(parts._replace(query=urlencode(query)))


class SixProfis:
    """Fetch side of 6profis.de."""

    site = SITE

    def __init__(self, fetcher: Fetcher) -> None:
        self.fetcher = fetcher

    async def listing(self, url: str, max_km: float | None) -> tuple[list[ListingItem], bool]:
        """Return (items, complete). complete=False if paging stopped early on errors."""
        if is_house_url(url):
            return await self._house_listing(url)
        url = auswahl_url(url)
        html = await self.fetcher.get_text(SITE, url)
        items = parse_tiles(html)
        if is_club_url(url):
            title = re.search(r"<title>([^<,]+)", html)
            haus = clean(title.group(1)) if title else None
            for it in items:
                it.haus = haus
            return items, True
        form = parse_form(html)
        counters = parse_counters(html)
        complete = True
        for _ in range(MAX_PAGES):
            if not items or not counters:
                break
            last_km = items[-1].distanz
            if max_km and last_km is not None and last_km > max_km:
                break
            total = int(counters.get("lmt_gesamt") or 0)
            done = int(counters.get("lmt") or 0)
            if not done or done >= total:
                break
            params = form + [
                ("lmt_gesamt", counters.get("lmt_gesamt", "")),
                ("lmt", counters.get("lmt", "")),
                ("wia", counters.get("wia", "")),
                ("bas", counters.get("basis", "")),
                ("suche2", counters.get("suche2", "")),
                ("ausschl", counters.get("ausschluss", "")),
            ]
            try:
                more = await self.fetcher.get_text(SITE, MORE_URL, params=params, xhr=True, referer=url)
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("6profis: Nachladen abgebrochen: %s", err)
                complete = False
                break
            new = parse_tiles(more)
            known = {i.site_id for i in items}
            items.extend(i for i in new if i.site_id not in known)
            counters = parse_counters(more)
            if not new:
                break
        if max_km:
            items = [i for i in items if i.distanz is None or i.distanz <= max_km]
        return items, complete

    async def _house_listing(self, url: str) -> tuple[list[ListingItem], bool]:
        """House site: tiles from the house page, profile URLs from the 6profis club page."""
        html = await self.fetcher.get_text(SITE, url)
        items = parse_house_tiles(html, url)
        canon = canonical_url(html)
        haus = None
        if canon and (urlparse(canon).hostname or "") in HOSTS and is_club_url(canon):
            try:
                club_html = await self.fetcher.get_text(SITE, canon.split("#", 1)[0])
                www = {t.site_id: t.url for t in parse_tiles(club_html)}
                title = re.search(r"<title>([^<,]+)", club_html)
                haus = clean(title.group(1)) if title else None
                for it in items:
                    it.url = www.get(it.site_id, it.url)
            except Exception as err:  # noqa: BLE001 - house tiles are still usable
                _LOGGER.debug("6profis-Club-Seite %s nicht abrufbar: %s", canon, err)
        for it in items:
            it.haus = haus
        return items, True

    async def profile(self, item_url: str, site_key: str | None = None) -> Profile:
        status, html = await self.fetcher.get_page(SITE, item_url)
        if status in (404, 410):
            return Profile(gone=True)
        if is_house_url(item_url):
            canon = canonical_url(html)
            if canon and (urlparse(canon).hostname or "") in HOSTS and PROFILE_RE.search(urlparse(canon).path):
                status, www_html = await self.fetcher.get_page(SITE, canon)
                if status == 200:
                    return parse_profile(www_html, canon)
            return parse_house_profile(html)
        return parse_profile(html, item_url)

    def absolute(self, url: str) -> str:
        return urljoin(BASE, url)
