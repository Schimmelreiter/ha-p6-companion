"""Small HTML/text helpers (no Home Assistant imports, unit-testable)."""

from __future__ import annotations

from datetime import date
import html as _html
import re

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")
_SCRIPT_RE = re.compile(r"<(script|style|svg)\b.*?</\1>", re.S | re.I)


def clean(text: str | None) -> str:
    """Unescape entities and collapse whitespace."""
    if not text:
        return ""
    return _WS_RE.sub(" ", _html.unescape(text)).strip()


def strip_tags(fragment: str | None, sep: str = " ") -> str:
    """Remove tags and scripts, keep text."""
    if not fragment:
        return ""
    fragment = _SCRIPT_RE.sub("", fragment)
    fragment = re.sub(r"<br\s*/?>", sep, fragment, flags=re.I)
    return clean(_TAG_RE.sub(sep, fragment))


def text_lines(fragment: str) -> list[str]:
    """Split a fragment at tags into non-empty text lines."""
    fragment = _SCRIPT_RE.sub("", fragment)
    parts = (_html.unescape(p).strip() for p in _TAG_RE.split(fragment))
    return [_WS_RE.sub(" ", p) for p in parts if p.strip()]


def section(html: str, start: str, ends: tuple[str, ...], limit: int = 200_000) -> str:
    """Return html between the first `start` marker and the nearest end marker."""
    i = html.find(start)
    if i < 0:
        return ""
    stop = i + limit
    for end in ends:
        j = html.find(end, i + len(start))
        if 0 <= j < stop:
            stop = j
    return html[i:stop]


def to_int(value) -> int | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return int(value)
    m = re.search(r"\d+", str(value))
    return int(m.group(0)) if m else None


def to_km(value) -> float | None:
    """'4,3 km' -> 4.3"""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    m = re.search(r"(\d+(?:[.,]\d+)?)", str(value))
    return float(m.group(1).replace(",", ".")) if m else None


_CUP_RE = re.compile(r"(?:^|[\s\d(\-])([A-K]{1,3})(?![A-Z])")


def cup_letter(value: str | None) -> str | None:
    """'85 D' / '85D' / 'E (dd)' / 'b' / 'F+' / '-C' / '75 DD' / 'AA' -> single letter.

    Doubled letters count up: DD -> E, DDD -> F (AA stays A).
    """
    if not value:
        return None
    m = _CUP_RE.search(str(value).upper())
    if not m:
        return None
    letters = m.group(1)
    if len(set(letters)) != 1:
        letters = letters[0]
    base = letters[0]
    if base == "A":
        return "A"
    return chr(min(ord(base) + len(letters) - 1, ord("K")))


def slug(text: str) -> str:
    text = text.lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        text = text.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_")


_DM_RE = re.compile(r"(\d{1,2})\.(\d{1,2})\.?(\d{2,4})?")


def period_end(text: str | None, today: date) -> date | None:
    """Last day mentioned in '... vom 01.11. bis 08.11.' style text."""
    if not text:
        return None
    found = _DM_RE.findall(text)
    if not found:
        return None
    d, m, y = found[-1]
    try:
        day, month = int(d), int(m)
        year = int(y) if y else today.year
        if year < 100:
            year += 2000
        end = date(year, month, day)
    except ValueError:
        return None
    if not y and (today - end).days > 180:  # "bis 05.01." read in December
        end = date(end.year + 1, end.month, end.day)
    return end


def period_from_title(title: str) -> tuple[str, str | None]:
    """Split 'Candy  vom 01.11. bis 08.11. im Haus' into name and period."""
    title = clean(title)
    m = re.search(
        r"\s(?:(?:vom|von|ab|bis|im haus|nur|ab dem|am)\b.*\d{1,2}\.\d{1,2}.*)$",
        title,
        re.I,
    )
    if m:
        return title[: m.start()].strip(" ,-"), title[m.start():].strip()
    return title, None


LAENDER = {"kinky": "31"}  # country code per site for national numbers (0...); default Germany


def international(nummer: str, land: str = "49") -> str:
    """Phone number in international form without spaces: "0179 1234567" -> "+491791234567".

    "00..." becomes "+...", a leading 0 gets the country code; anything else stays as it was
    (no way to tell a national number without 0 from a foreign one).
    """
    raw = (nummer or "").strip()
    if raw.startswith(("+", "00")):
        raw = re.sub(r"\(\s*0\s*\)", "", raw)  # "+49 (0)2133 ..." -> "+49 2133 ..."
    digits = re.sub(r"\D", "", raw)
    if len(digits) < 6:
        return raw
    if raw.startswith("+"):
        return "+" + digits
    if digits.startswith("00"):
        return "+" + digits[2:]
    if digits.startswith("0"):
        return f"+{land}{digits[1:]}"
    return raw


def kontakt_international(kontakt: dict[str, str], land: str = "49") -> dict[str, str]:
    """A contact with its number (and tel:/wa.me link) in international form."""
    art = kontakt.get("art")
    if art == "telegram":
        return kontakt
    nummer = international(kontakt.get("nummer") or "", land)
    if not nummer.startswith("+"):
        return kontakt
    url = f"https://wa.me/{nummer[1:]}" if art == "whatsapp" else f"tel:{nummer}"
    return {**kontakt, "nummer": nummer, "url": url}


def kontakte(html: str) -> list[dict[str, str]]:
    """Phone numbers and messengers linked on a page: [{"art", "nummer", "url"}], without duplicates.

    art: "festnetz" / "mobil" (when the link says so), "telefon", "whatsapp", "telegram".
    """
    import html as _html
    from urllib.parse import unquote

    out: list[dict[str, str]] = []
    seen: set[str] = set()

    def add(art: str, nummer: str, url: str) -> None:
        digits = re.sub(r"\D", "", nummer)
        if len(digits) < 6:
            return
        key = f"{art if art in ('whatsapp', 'telegram') else 'tel'}:{digits[-9:]}"
        if key in seen:
            return
        seen.add(key)
        out.append({"art": art, "nummer": nummer.strip(), "url": url})

    for m in re.finditer(r'<a\b([^>]*)href="tel:([^"]+)"([^>]*)>(.*?)</a>', html, re.S | re.I):
        attrs = (m.group(1) + m.group(3) + strip_tags(m.group(4))).lower()
        nummer = _html.unescape(unquote(m.group(2)))
        art = "festnetz" if "festnetz" in attrs else "mobil" if ("mobil" in attrs or "mobile" in attrs) else "telefon"
        add(art, nummer, "tel:" + re.sub(r"[^\d+]", "", nummer))
    for m in re.finditer(r'href="(https?://(?:wa\.me|api\.whatsapp\.com/send)[^"]*)"', html, re.I):
        url = _html.unescape(m.group(1))
        num = re.search(r"wa\.me/(\+?\d+)|phone=(\+?\d+)", url)
        if num:
            n = num.group(1) or num.group(2)
            add("whatsapp", "+" + n.lstrip("+"), f"https://wa.me/{n.lstrip('+')}")
    for m in re.finditer(r'href="(https?://t\.me/[A-Za-z0-9_+]+)"', html, re.I):
        url = m.group(1)
        if url.lower() not in seen:
            seen.add(url.lower())
            out.append({"art": "telegram", "nummer": url.rsplit("/", 1)[-1], "url": url})
    return out
