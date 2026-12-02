"""Login cookies per site, entered in the options and renewed from the sites' answers.

Accepted formats (pasted as text):
  - JSON as exported by browser extensions like "Edit Cookies", "EditThisCookie" or "Cookie-Editor":
    a list of {"domain", "name", "value", "path", "expirationDate", "secure", "hostOnly", ...}
  - a request header: "Cookie: a=1; b=2" (also without "Cookie:")
  - a Netscape cookies.txt file
Values are never logged or shown; only names, counts and dates.
"""

from __future__ import annotations

from http.cookies import CookieError, SimpleCookie
import json
import time
from typing import Any
from urllib.parse import urlparse

# the sites' own domains: cookies of other domains are dropped when imported
SITE_DOMAINS = {
    "kaufmich": ("kaufmich.com",),
    "6profis": ("6profis.de",),
    "kinky": ("kinky.nl",),
    "ladies": ("ladies.de",),
    "eronity": ("eronity.com",),
    "erobella": ("erobella.com",),
}


def _cookie(name: str, value: str, domain: str, path: str = "/", expires: float | None = None,
            secure: bool = False, host_only: bool = False) -> dict[str, Any]:
    return {"name": name, "value": value, "domain": domain.lower().lstrip("."), "path": path or "/",
            "expires": float(expires) if expires else None, "secure": bool(secure), "host_only": bool(host_only)}


def parse(text: str, default_domain: str) -> list[dict[str, Any]]:
    """Cookies from any of the accepted formats; default_domain for the header format."""
    text = (text or "").strip()
    if not text:
        return []
    if text[0] in "[{":
        data = json.loads(text)
        items = data if isinstance(data, list) else data.get("cookies") or [data]
        out = []
        for c in items:
            if not isinstance(c, dict) or not c.get("name"):
                continue
            domain = str(c.get("domain") or default_domain)
            domain = urlparse(domain).netloc or domain if "://" in domain else domain
            domain = domain.strip("[]")  # "[www.x.com](https://www.x.com)" pasted through a chat
            if "](" in domain:
                domain = domain.split("](")[0]
            out.append(_cookie(str(c["name"]), str(c.get("value") or ""), domain, str(c.get("path") or "/"),
                               None if c.get("session") else c.get("expirationDate") or c.get("expires"),
                               bool(c.get("secure")), bool(c.get("hostOnly"))))
        return out
    lines = [x for x in text.splitlines() if x.strip()]
    if any(len(x.removeprefix("#HttpOnly_").split("\t")) >= 7 for x in lines):  # Netscape cookies.txt
        out = []
        for x in lines:
            if x.startswith("#HttpOnly_"):
                x = x[len("#HttpOnly_"):]
            elif x.startswith("#"):
                continue
            parts = x.split("\t")
            if len(parts) < 7:
                continue
            domain, flag, path, secure, expires, name, value = parts[:7]
            out.append(_cookie(name, value, domain, path, int(expires) or None, secure.upper() == "TRUE",
                               flag.upper() != "TRUE"))
        return out
    header = text.split(":", 1)[1] if text.lower().startswith("cookie:") else text
    out = []
    for part in header.split(";"):
        name, sep, value = part.strip().partition("=")
        if sep and name:
            out.append(_cookie(name.strip(), value.strip(), default_domain))
    return out


def for_site(cookies: list[dict[str, Any]], site: str) -> list[dict[str, Any]]:
    """Only cookies of the site's own domains."""
    domains = SITE_DOMAINS.get(site, ())
    return [c for c in cookies if any(c["domain"] == d or c["domain"].endswith("." + d) for d in domains)]


def _matches(c: dict[str, Any], host: str, path: str, secure: bool, now: float) -> bool:
    if c.get("expires") and c["expires"] < now:
        return False
    if c.get("secure") and not secure:
        return False
    d = c["domain"]
    if c.get("host_only"):
        if host != d:
            return False
    elif host != d and not host.endswith("." + d):
        return False
    p = c.get("path") or "/"
    return path == p or path.startswith(p.rstrip("/") + "/") or p == "/"


def header(cookies: list[dict[str, Any]], url: str, now: float | None = None) -> str:
    """Value of the Cookie header for this URL ("" if none)."""
    u = urlparse(url)
    now = time.time() if now is None else now
    hits = [c for c in cookies if _matches(c, (u.hostname or "").lower(), u.path or "/", u.scheme == "https", now)]
    hits.sort(key=lambda c: -len(c.get("path") or "/"))
    return "; ".join(f"{c['name']}={c['value']}" for c in hits)


def update(cookies: list[dict[str, Any]], set_cookie: list[str], url: str, now: float | None = None) -> list[str]:
    """Apply Set-Cookie headers of an answer; returns the names that changed (values are not returned)."""
    now = time.time() if now is None else now
    host = (urlparse(url).hostname or "").lower()
    changed: list[str] = []
    for raw in set_cookie:
        jar = SimpleCookie()
        try:
            jar.load(raw)
        except CookieError:
            continue
        for name, morsel in jar.items():
            domain = (morsel["domain"] or host).lower().lstrip(".")
            path = morsel["path"] or "/"
            expires: float | None = None
            if morsel["max-age"]:
                try:
                    expires = now + int(morsel["max-age"])
                except ValueError:
                    expires = None
            elif morsel["expires"]:
                try:
                    expires = time.mktime(time.strptime(morsel["expires"], "%a, %d %b %Y %H:%M:%S %Z")) - time.timezone
                except ValueError:
                    expires = None
            same = [c for c in cookies if c["name"] == name and c["path"] == path]
            old = next((c for c in same if c["domain"] == domain), None) or next(
                (c for c in same if host == c["domain"] or host.endswith("." + c["domain"])), None)
            if expires is not None and expires <= now:  # deleted by the site
                if old is not None:
                    cookies.remove(old)
                    changed.append(name)
                continue
            if old is None:
                cookies.append(_cookie(name, morsel.value, domain, path, expires, bool(morsel["secure"]),
                                       not morsel["domain"]))
                changed.append(name)
            elif old["value"] != morsel.value or (expires and old.get("expires") != expires):
                old["value"] = morsel.value
                old["expires"] = expires or old.get("expires")
                changed.append(name)
    return changed


def summary(cookies: list[dict[str, Any]], now: float | None = None) -> dict[str, Any]:
    """For a sensor: count, names, earliest expiry of the persistent ones (no values)."""
    now = time.time() if now is None else now
    valid = [c for c in cookies if not c.get("expires") or c["expires"] > now]
    expiring = [c["expires"] for c in valid if c.get("expires")]
    return {"anzahl": len(valid), "namen": sorted({c["name"] for c in valid}),
            "laeuft_ab": min(expiring) if expiring else None}
