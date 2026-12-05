"""HTTP access: browser-like headers, per-site throttling, FlareSolverr fallback."""

from __future__ import annotations

import asyncio
import json
import logging
import re
import random
import time
from typing import Any
from urllib.parse import urlencode, urlparse

import aiohttp
from multidict import CIMultiDict, CIMultiDictProxy
from yarl import URL

from . import cookies as ck

_LOGGER = logging.getLogger(__name__)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
)
REFERERS = {
    "6profis": "https://www.6profis.de/",
    "kaufmich": "https://www.kaufmich.com/",
    "kinky": "https://www.kinky.nl/",
    "ladies": "https://www.ladies.de/",
    "erobella": "https://erobella.com/",
    "eronity": "https://www.eronity.com/",
    "geo": "",
}
TIMEOUT = aiohttp.ClientTimeout(total=45)
FS_SESSION = "p6_companion"
# FlareSolverr keeps the last page open in its browser; its scripts keep running and cost CPU.
# Close the session once it has not been needed for this long (it is created again on demand).
FS_IDLE_CLOSE = 300


def _is_profile(url: str) -> bool:
    path = urlparse(url).path
    return "/advertenties/" in path or path.endswith(".html") or bool(re.search(r"/sex-anzeigen/[^/]+/[^/]+-\d{5,}/?$", path))



def _status_error(url: str, method: str, status: int, message: str) -> aiohttp.ClientResponseError:
    """ClientResponseError with request info, so that str(err) works (logging, state)."""
    u = URL(url)
    info = aiohttp.RequestInfo(u, method, CIMultiDictProxy(CIMultiDict()), u)
    return aiohttp.ClientResponseError(info, (), status=status, message=message)

class ChallengeError(Exception):
    """Cloudflare browser check and no FlareSolverr available."""


def is_challenge(status: int, text: str) -> bool:
    head = text[:6000]
    return ("Just a moment" in head or "cf-chl" in head or "challenge-platform" in head) and (
        status in (403, 429, 503) or "<title>Just a moment" in head
    )


class Fetcher:
    def __init__(
        self,
        session: aiohttp.ClientSession,
        delays: dict[str, float],
        flaresolverr: str | None = None,
        user_agent: str | None = None,
    ) -> None:
        self.session = session
        self.delays = delays
        self.flaresolverr = (flaresolverr or "").rstrip("/") or None
        self.user_agent = (user_agent or "").strip() or USER_AGENT
        # login cookies per site (list of dicts, see cookies.py); kept by the coordinator in its database
        self.jar: dict[str, list[dict[str, Any]]] = {}
        self.on_cookies: Any = None  # callback(site, changed names) when the sites renew cookies
        self.login: dict[str, dict[str, Any]] = {}  # site -> {"ok": bool, "at": time}: did the site treat us as logged in
        self._locks: dict[str, asyncio.Lock] = {}
        self._last: dict[str, float] = {}
        self._fs_ready = False
        self._fs_busy = 0
        self._fs_idle: asyncio.TimerHandle | None = None
        self.requests = 0

    def note_login(self, site: str, ok: bool) -> None:
        self.login[site] = {"ok": ok, "at": time.time()}

    # ------------------------------------------------------------ throttling
    async def _throttle(self, site: str) -> asyncio.Lock:
        lock = self._locks.setdefault(site, asyncio.Lock())
        await lock.acquire()
        delay = self.delays.get(site, 2.0)
        wait = self._last.get(site, 0) + delay + random.uniform(0, delay / 3) - time.monotonic()
        if wait > 0:
            await asyncio.sleep(wait)
        return lock

    def _done(self, site: str, lock: asyncio.Lock) -> None:
        self._last[site] = time.monotonic()
        self.requests += 1
        lock.release()

    def _headers(self, site: str, xhr: bool, referer: str | None, accept: str | None = None) -> dict[str, str]:
        h = {
            "User-Agent": self.user_agent,
            "Accept-Language": "de-DE,de;q=0.9,nl;q=0.7,en;q=0.6",
            "Accept": accept
            or ("*/*" if xhr else "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"),
            "sec-ch-ua": '"Chromium";v="130", "Google Chrome";v="130", "Not?A_Brand";v="99"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
        }
        ref = referer or REFERERS.get(site)
        if ref:
            h["Referer"] = ref
        if xhr:
            h["X-Requested-With"] = "XMLHttpRequest"
            h["Sec-Fetch-Mode"] = "cors"
            h["Sec-Fetch-Dest"] = "empty"
        else:
            h["Sec-Fetch-Mode"] = "navigate"
            h["Sec-Fetch-Dest"] = "document"
            h["Upgrade-Insecure-Requests"] = "1"
        h["Sec-Fetch-Site"] = "same-origin"
        return h

    # -------------------------------------------------------------- cookies
    def _with_cookies(self, site: str, url: str, headers: dict[str, str]) -> dict[str, str]:
        value = ck.header(self.jar.get(site) or [], url)
        if value:
            headers["Cookie"] = value
        return headers

    def _take_cookies(self, site: str, url: str, resp: aiohttp.ClientResponse) -> None:
        """Renewed login cookies from an answer (only for sites with cookies of their own)."""
        jar = self.jar.get(site)
        if not jar:
            return
        changed = ck.update(jar, resp.headers.getall("Set-Cookie", []), url)
        if changed and self.on_cookies:
            self.on_cookies(site, changed)

    # ---------------------------------------------------------- FlareSolverr
    async def _fs(self, payload: dict[str, Any]) -> tuple[int, str]:
        if not self.flaresolverr:
            raise ChallengeError("Cloudflare-Prüfung und kein FlareSolverr eingerichtet")
        self._fs_busy += 1
        if self._fs_idle:
            self._fs_idle.cancel()
            self._fs_idle = None
        try:
            return await self._fs_request(payload)
        finally:
            self._fs_busy -= 1
            if not self._fs_busy and self._fs_ready:
                loop = asyncio.get_running_loop()
                self._fs_idle = loop.call_later(FS_IDLE_CLOSE, lambda: loop.create_task(self.close_fs()))

    async def close_fs(self) -> None:
        """Close the FlareSolverr session (idle or on unload); a failure only costs a log line."""
        if self._fs_idle:
            self._fs_idle.cancel()
            self._fs_idle = None
        if self._fs_busy or not self._fs_ready or not self.flaresolverr:
            return
        self._fs_ready = False
        try:
            async with self.session.post(
                f"{self.flaresolverr}/v1", json={"cmd": "sessions.destroy", "session": FS_SESSION},
                timeout=aiohttp.ClientTimeout(total=30),
            ) as resp:
                await resp.read()
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            _LOGGER.debug("FlareSolverr-Sitzung nicht geschlossen: %s", err)

    async def _fs_request(self, payload: dict[str, Any]) -> tuple[int, str]:
        if not self._fs_ready:
            try:
                async with self.session.post(
                    f"{self.flaresolverr}/v1", json={"cmd": "sessions.create", "session": FS_SESSION},
                    timeout=aiohttp.ClientTimeout(total=90),
                ) as resp:
                    await resp.read()
            except aiohttp.ClientError as err:
                raise ChallengeError(f"FlareSolverr nicht erreichbar: {err}") from err
            self._fs_ready = True
        body = {"maxTimeout": 60000, "session": FS_SESSION, **payload}
        try:
            async with self.session.post(
                f"{self.flaresolverr}/v1", json=body, timeout=aiohttp.ClientTimeout(total=120)
            ) as resp:
                data = await resp.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
            self._fs_ready = False
            raise ChallengeError(f"FlareSolverr-Fehler: {err}") from err
        if data.get("status") != "ok":
            self._fs_ready = False
            raise ChallengeError(f"FlareSolverr: {data.get('message')}")
        sol = data.get("solution") or {}
        return int(sol.get("status") or 200), sol.get("response") or ""

    # ------------------------------------------------------------- requests
    async def get_page(
        self, site: str, url: str, params: list[tuple[str, str]] | None = None,
        xhr: bool = False, referer: str | None = None,
    ) -> tuple[int, str]:
        lock = await self._throttle(site)
        try:
            async with self.session.get(
                url, params=params, headers=self._with_cookies(site, url, self._headers(site, xhr, referer)),
                timeout=TIMEOUT, allow_redirects=True,
            ) as resp:
                status, text = resp.status, await resp.text(errors="replace")
                final = str(resp.url)
                self._take_cookies(site, url, resp)
        finally:
            self._done(site, lock)
        if is_challenge(status, text):
            _LOGGER.debug("%s: Cloudflare-Prüfung bei %s, nutze FlareSolverr", site, url)
            full = url + ("?" + urlencode(params) if params else "")
            lock = await self._throttle(site)
            try:
                status, text = await self._fs({"cmd": "request.get", "url": full})
            finally:
                self._done(site, lock)
            if is_challenge(status, text):
                raise ChallengeError(f"{site}: Cloudflare-Prüfung nicht gelöst")
            final = full
        if status == 200 and _is_profile(url) and urlparse(final).path.rstrip("/") != urlparse(url).path.rstrip("/"):
            return 404, text  # profile removed -> redirected elsewhere
        return status, text

    async def get_text(self, site: str, url: str, **kwargs: Any) -> str:
        status, text = await self.get_page(site, url, **kwargs)
        if status >= 400:
            raise _status_error(url, "GET", status, f"HTTP {status} {url}")
        return text

    async def post_form(self, site: str, url: str, form: list[tuple[str, str]], referer: str | None = None) -> str:
        lock = await self._throttle(site)
        headers = self._headers(site, True, referer)
        headers["Content-Type"] = "application/x-www-form-urlencoded; charset=UTF-8"
        try:
            async with self.session.post(url, data=urlencode(form), headers=self._with_cookies(site, url, headers),
                                         timeout=TIMEOUT) as resp:
                status, text = resp.status, await resp.text(errors="replace")
                self._take_cookies(site, url, resp)
        finally:
            self._done(site, lock)
        if is_challenge(status, text):
            lock = await self._throttle(site)
            try:
                status, text = await self._fs({"cmd": "request.post", "url": url, "postData": urlencode(form)})
            finally:
                self._done(site, lock)
        if status >= 400:
            raise _status_error(url, "POST", status, f"HTTP {status} {url}")
        return text

    async def post_json(self, site: str, url: str, body: dict[str, Any]) -> dict[str, Any]:
        lock = await self._throttle(site)
        headers = self._headers(site, True, None, accept="application/json")
        headers["Content-Type"] = "application/json;charset=UTF-8"
        headers["Origin"] = REFERERS.get(site, "").rstrip("/")
        try:
            async with self.session.post(url, data=json.dumps(body), headers=self._with_cookies(site, url, headers),
                                         timeout=TIMEOUT) as resp:
                status, text = resp.status, await resp.text(errors="replace")
                self._take_cookies(site, url, resp)
        finally:
            self._done(site, lock)
        try:
            data = json.loads(text)
        except ValueError as err:
            raise _status_error(url, "POST", status, f"keine JSON-Antwort ({status})") from err
        if status >= 500:
            raise _status_error(url, "POST", status, f"HTTP {status}")
        return data if isinstance(data, dict) else {"data": data}

    async def get_bytes(self, site: str, url: str) -> tuple[int, bytes, str]:
        headers = self._headers(site, False, None, accept="image/avif,image/webp,image/*,*/*;q=0.8")
        headers["Sec-Fetch-Dest"] = "image"
        async with self.session.get(url, headers=self._with_cookies(site, url, headers), timeout=TIMEOUT) as resp:
            return resp.status, await resp.read(), resp.headers.get("Content-Type", "image/jpeg")

    async def get_json(self, site: str, url: str, params: list[tuple[str, str]] | None = None) -> Any:
        """GET returning JSON (APIs); throttled, with the site's cookies."""
        lock = await self._throttle(site)
        headers = self._headers(site, True, None, accept="application/json")
        headers["Origin"] = REFERERS.get(site, "").rstrip("/")
        try:
            async with self.session.get(url, params=params, headers=self._with_cookies(site, url, headers),
                                        timeout=TIMEOUT) as resp:
                status, text = resp.status, await resp.text(errors="replace")
                self._take_cookies(site, url, resp)
        finally:
            self._done(site, lock)
        if status >= 400:
            raise _status_error(url, "GET", status, f"HTTP {status} {url}")
        try:
            return json.loads(text)
        except ValueError as err:
            raise _status_error(url, "GET", status, f"keine JSON-Antwort ({status})") from err

    async def geocode(self, query: str) -> tuple[float, float] | None:
        """City -> coordinates via OpenStreetMap Nominatim (max. 1 request/s)."""
        lock = await self._throttle("geo")
        try:
            async with self.session.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": query, "format": "json", "limit": "1"},
                headers={"User-Agent": "p6-companion-home-assistant/1.0", "Accept-Language": "de"},
                timeout=TIMEOUT,
            ) as resp:
                data = await resp.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
            _LOGGER.debug("Geocoding %s fehlgeschlagen: %s", query, err)
            return None
        finally:
            self._done("geo", lock)
        if data:
            return float(data[0]["lat"]), float(data[0]["lon"])
        return None
