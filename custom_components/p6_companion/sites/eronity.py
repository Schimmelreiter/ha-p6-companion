"""eroNity – member search, profiles of commercial members and their galleries.

eroNity shows every profile visit to the visited member. With commercial members (the ones the search keeps)
that does not matter, so their profile page and galleries are loaded (2.12). Private members are never loaded
(unless the search asks for it: profile=1). A model kept in the lists without a search result is loaded by its
address.

Search address (P6 notation, the search itself is a form POST):
    https://www.eronity.com/search.php?plz=52062&umkreis=50
optional: geld=1 (only members looking for "Geld verdienen"), alle=1 (also non-commercial members),
profile=1 (load the profiles of non-commercial members too - every load shows up as a visit!), any field of the search form by its own
name (search_s_age_min=25, search_bodytype=3, ...).
"""

from __future__ import annotations

import html as _html
import logging
import re
from typing import TYPE_CHECKING
from urllib.parse import parse_qsl, quote, urljoin, urlparse

from ..mapping import add_offer
from ..schema import ListingItem, Profile, norm_value
from ..textutil import clean, to_int

if TYPE_CHECKING:
    from ..fetch import Fetcher
    from ..mapping import Mappings

UNMAPPED = "Sonstiges (nicht zugeordnet)"
MAX_GALLERIES = 40
RETRIES = 2  # eroNity shows a survey page now and then instead of the page asked for
MAX_LIST_PAGES = 10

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
    return clean_image(url.replace("/content/amateur/tn240/", "/content/amateur/nity/"))


def clean_image(url: str) -> str:
    """Picture addresses carry a changing "?valid=..." – the picture loads without it (one address per picture)."""
    return re.sub(r"\?.*$", "", url) if "/content/" in url else url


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


# headings of the interest lists: offers (mapped by "optionen"), reception (mapped by "empfang")
OFFER_LISTS = ("Ich mag", "Ich biete an")
EMPFANG_LISTS = ("Ich bin hier für", "Ich biete an")


def parse_profile(html: str, maps: Mappings | None = None) -> Profile:
    """An eroNity profile page.

    "Ich mag ..." and "Ich biete an ..." become offers (zuordnung_eronity.yaml, optionen), "Ich bin hier für ..."
    and "Ich biete an ..." the reception (empfang). Other lists ("EroMatch ...") are left out.
    """
    name = re.search(r"<h3[^>]*>\s*(.*?)\s*</h3>", html, re.S)
    if 'class="col-xs-4 labelfont"' not in html:
        if "job=logout" in html:  # logged in, but no profile: deleted or blocked
            return Profile(gone=True)
        raise RuntimeError("eroNity: keine Profilseite (nicht angemeldet?)")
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
    empfang: list[str] = []
    for anchor in ("aninterests", "ancommercials"):
        part = _section(html, anchor)
        for title, table in re.findall(r'<div class="labelfonttitle">(.*?)</div>\s*<div class="container-fluid container_table">(.*?)</div>\s*</div>',
                                       part + "</div>", re.S):
            cat = _text(re.sub(r'<div class="requirement.*?</div>', "", title, flags=re.S)).rstrip(".")
            if cat not in OFFER_LISTS and cat not in EMPFANG_LISTS:
                continue
            for item in re.findall(r'<div class="col-[^"]*">(.*?)</div>', table + "</div>", re.S):
                if not (t := _text(item)):
                    continue
                if cat in OFFER_LISTS:
                    add_offer(prof, maps, SITE, t, cat)
                if cat in EMPFANG_LISTS:
                    _add_empfang(prof, maps, t, cat, empfang)
    if empfang:
        prof.sedcard["empfang"] = empfang
    if desc := _text(_section(html, "andescription")):
        prof.beschreibung = desc[:3000]
    if "ancommercials" in html:
        prof.typ = "kommerziell"
    big = re.search(r'<img class="modalbox_trigger"[^>]*href="(/content/amateur/[^"]+)"', html)
    if big:
        prof.bilder = [clean_image(urljoin(BASE, _html.unescape(big.group(1))))]
    for m in PHONE_RE.finditer(prof.beschreibung or ""):
        digits = re.sub(r"[^\d+]", "", m.group(1))
        prof.kontakt.append({"art": "telefon", "nummer": m.group(1), "url": "tel:" + digits})
    return prof


def _add_empfang(prof: Profile, maps: Mappings | None, text: str, cat: str, out: list[str]) -> None:
    """Reception (empfang) from an entry of "Ich bin hier für" / "Ich biete an" (unknown: reported)."""
    if maps is None:
        return
    values = maps.site_empfang(SITE, text)
    if values is None:
        if cat == "Ich bin hier für" or maps.site_targets(SITE, text) is None:  # "Ich biete an": reported once
            if text not in prof.unmapped:
                prof.unmapped.append(text)
                prof.add(UNMAPPED, text)
        return
    for v in values:
        if v not in out:
            out.append(v)


def is_start_page(html: str) -> bool:
    """2.12.5: eroNity sometimes answers a link with the start page of the members' area (canonical
    start.php?tar=<target>) instead of the page asked for."""
    return bool(re.search(r'<link[^>]*rel="canonical"[^>]*href="[^"]*/start\.php\?tar=', html))


def gallery_ids(html: str) -> list[str]:
    """Own galleries: on the profile page the section "angalleries", on amateurpics.php the gallery boxes."""
    i = html.find('id="angalleries"')
    if i >= 0:
        j = html.find("<h5 ", i + 10)
        part = html[i:j if j > 0 else len(html)]
    else:
        part = "".join(re.findall(r'<div class="gallery_box">.*?gallery\.php\?id=\d+', html, re.S))
    return list(dict.fromkeys(re.findall(r"gallery\.php\?id=(\d+)", part)))


def gallery_count(html: str) -> int:
    for label, value in re.findall(r'<div class="col-xs-4 labelfont">(.*?)</div>\s*<div class="c?col-xs-\d+"[^>]*>(.*?)</div>', html, re.S):
        if _text(label) == "Galerien":
            return to_int(_text(value)) or 0
    return 0


def gallery_owner(html: str) -> str | None:
    m = re.search(r'<h1>[^<]*<a href="profil\.php\?n=([^"&]+)"', html)
    return _html.unescape(m.group(1)) if m else None


def gallery_thumbs(html: str) -> list[str]:
    return [_html.unescape(u) for u in re.findall(
        r'<img src="(/content/galleries/[^"]+)"[^>]*class="[^"]*thumbnailingallery', html)]


def gallery_viewer(html: str) -> str | None:
    """Address of the viewer page of the first picture (shows the big picture)."""
    m = re.search(r'href="(image\.php\?crygid=[^"]+)"', html)
    return _html.unescape(m.group(1)) if m else None


def viewer_folders(html: str) -> tuple[str, str] | None:
    """(thumbnail folder, picture folder) from a viewer page: /content/galleries/<folder>/..."""
    thumb = re.search(r'class="thumbnail_mini[^"]*" src="/content/galleries/([^/]+)/', html)
    big = re.search(r'<img src="/content/galleries/([^/]+)/[^"]*"[^>]*class="pic"', html)
    return (thumb.group(1), big.group(1)) if thumb and big else None


class Eronity:
    """Fetch side of eroNity."""

    site = SITE

    def __init__(self, fetcher: Fetcher, maps: Mappings | None = None) -> None:
        self.fetcher = fetcher
        self.maps = maps
        self._seen: dict[str, ListingItem] = {}
        self._galleries: dict[str, list[str]] = {}  # gallery id -> big pictures (galleries do not change)
        self._folders: dict[str, str] = {}  # thumbnail folder -> picture folder

    async def listing(self, url: str, max_km: float | None) -> tuple[list[ListingItem], bool]:
        html = await self.fetcher.post_form(SITE, SEARCH, search_form(url), referer=SEARCH)
        if self.fetcher.jar.get(SITE):
            self.fetcher.note_login(SITE, "job=logout" in html)
        items = parse_search(html, only_commercial(url))
        for it in items:
            it.extra["profile"] = load_profiles(url)
            self._seen[it.url] = it
        return items, True

    async def _page(self, url: str) -> tuple[int, str]:
        return await self.fetcher.get_page(SITE, urljoin(BASE, url))

    async def profile(self, item_url: str, site_key: str | None = None) -> Profile | None:
        """Commercial members (and models kept without a search result) are loaded with their galleries;
        private members only with profile=1 in the search (else the last search result is used)."""
        item = self._seen.get(item_url)
        if item is not None and not item.extra.get("kommerziell") and not item.extra.get("profile"):
            return profile_from(item)
        status, html = await self._page(item_url)
        if status in (404, 410):
            _LOGGER.warning("eroNity %s: HTTP %s – Profil weg", item_url, status)
            return Profile(gone=True)
        if status >= 400:
            raise RuntimeError(f"eroNity: HTTP {status}")
        prof = parse_profile(html, self.maps)
        for _ in range(RETRIES):
            if not prof.gone:
                break
            # 2.12.3: eroNity zeigt ab und zu statt des Profils eine Befragungsseite – der Link noch einmal hilft
            status, html = await self._page(item_url)
            if status in (404, 410):
                break
            if status >= 400:
                raise RuntimeError(f"eroNity: HTTP {status}")
            prof = parse_profile(html, self.maps)
        if prof.gone and is_start_page(html):
            # immer noch die Startseite: kein Hinweis auf ein gelöschtes Profil – beim nächsten Abruf wieder
            raise RuntimeError("eroNity: Startseite statt Profil (nach mehreren Versuchen)")
        if prof.gone:
            _LOGGER.warning("eroNity %s: Seite ohne Profilangaben (%s Zeichen) – Profil weg", item_url, len(html))
            return prof
        if not prof.bilder and item and item.bild:
            prof.bilder = [item.bild]
        nick = dict(parse_qsl(urlparse(item_url).query)).get("n") or prof.name or ""
        try:
            for pic in await self._gallery_pictures(html, nick):
                if pic not in prof.bilder:
                    prof.bilder.append(pic)
        except Exception as err:  # noqa: BLE001 - the profile counts even without the galleries
            _LOGGER.debug("eroNity %s: Galerien nicht geladen: %s", nick, err)
        return prof

    async def _gallery_pictures(self, html: str, nick: str) -> list[str]:
        ids = gallery_ids(html)
        if gallery_count(html) > len(ids) and nick:  # the profile shows only some: the gallery list
            ids = []
            nxt = [f"amateurpics.php?n={quote(nick)}"]
            seen: set[str] = set()
            while nxt and len(seen) < MAX_LIST_PAGES:
                page = nxt.pop(0)
                seen.add(page)
                status, part = await self._page(page)
                if status >= 400:
                    break
                ids += [g for g in gallery_ids(part) if g not in ids]
                nxt += [p for p in dict.fromkeys(_html.unescape(x) for x in re.findall(r'href="(amateurpics\.php\?[^"]*start=\d+[^"]*)"', part))
                        if p not in seen and p not in nxt]
        out: list[str] = []
        for gid in ids[:MAX_GALLERIES]:
            if gid not in self._galleries:
                status, page = await self._page(f"gallery.php?id={gid}")
                for _ in range(RETRIES):  # 2.12.3: Befragungsseite statt Galerie → noch einmal
                    if status >= 400 or gallery_owner(page) is not None:
                        break
                    status, page = await self._page(f"gallery.php?id={gid}")
                if status >= 400:
                    continue
                owner = gallery_owner(page)
                thumbs = gallery_thumbs(page)
                if owner is None:
                    continue  # keine Galerieseite bekommen: beim nächsten Abruf wieder
                if owner.lower() != nick.lower() or not thumbs:
                    self._galleries[gid] = []  # not hers (or empty): not asked again
                    continue
                folder = re.match(r"/content/galleries/([^/]+)/", thumbs[0])
                if folder and folder.group(1) not in self._folders and (viewer := gallery_viewer(page)):
                    for _ in range(RETRIES + 1):  # Befragungsseite statt Bildanzeige → noch einmal
                        st, vhtml = await self._page(viewer)
                        if st < 400 and (pair := viewer_folders(vhtml)):
                            self._folders[pair[0]] = pair[1]
                            break
                if folder and folder.group(1) not in self._folders:
                    continue  # nur Vorschaubilder bekannt: nicht merken, beim nächsten Abruf wieder
                self._galleries[gid] = [urljoin(BASE, self._big(t)) for t in thumbs]
            out += self._galleries[gid]
        return out

    def _big(self, thumb: str) -> str:
        m = re.match(r"/content/galleries/([^/]+)/", thumb)
        if m and m.group(1) in self._folders:
            return thumb.replace(f"/{m.group(1)}/", f"/{self._folders[m.group(1)]}/", 1)
        return thumb
