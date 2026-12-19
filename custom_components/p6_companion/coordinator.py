"""P6 Companion coordinator: searches, model lifecycle, profile schedule, selection."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
import hashlib
import hmac
import logging
import math
import re
from pathlib import Path
import secrets
import shutil
import sqlite3
from typing import Any
from urllib.parse import parse_qsl, urlparse

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr, entity_registry as er, issue_registry as ir
import aiohttp

from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from . import dedupe, figur, ranking, render
from .ablage import Ablage, rows_of
from .const import (
    OPT_USER_AGENT,
    CONF_LAT,
    CONF_LON,
    CONF_MAX_KM,
    CONF_SITE,
    CONF_URL,
    DEFAULTS,
    DOMAIN,
    EVENT_NEW,
    IMAGE_URL,
    OWN_IMAGES,
    OWN_PREFIX,
    DEFAULT_KATEGORIE,
    EXPORT_FILE,
    OPT_FIGUR,
    OPT_GEWICHTUNG,
    OPT_FLARESOLVERR,
    OPT_GENDER,
    OPT_VORLIEBEN,
    OPT_HIDDEN_CATS,
    OPT_HIDDEN_FIELDS,
    OPT_HIDDEN_ITEMS,
    OPT_REFRESH,
    OPT_GRACE,
    OPT_SCAN_INTERVAL,
    REQUEST_DELAY,
    SIGNAL_NEW_MODEL,
    SITE_NAMES,
    STATUS_KEPT,
    STATUS_LISTED,
    STATUS_PERMANENT,
    SUBENTRY_SEARCH,
)
from .fetch import ChallengeError, Fetcher
from .mapping import Mappings, outdated_user_files
from .render import TABUS
from .schema import CATEGORY_ORDER, FIELDS, SIXPROFIS_CATALOG, ListingItem, Profile, category_rank, norm_value
from .sites.kaufmich import Kaufmich
from .sites.erobella import Erobella
from .sites.eronity import Eronity
from .sites.kinky import Kinky
from .sites.ladies import Ladies
from .sites.sixprofis import SixProfis
from .textutil import LAENDER, kontakt_international, period_end

_LOGGER = logging.getLogger(__name__)
STORAGE_VERSION = 1
PROFIL_STAND = 2  # raise when the profile parsers learn something that all stored profiles should get
PROFILE_TICK = timedelta(seconds=60)
PROFILES_PER_TICK = 12


def _haversine(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def _ts(value: str | None) -> datetime | None:
    return dt_util.parse_datetime(value) if value else None


def _slot(now: datetime, interval: timedelta, uid: str) -> datetime:
    """Next fixed per-model time slot at least half an interval away (spreads load)."""
    secs = int(interval.total_seconds())
    offset = int(hashlib.sha1(uid.encode()).hexdigest(), 16) % secs
    base = datetime.fromtimestamp((int(now.timestamp()) // secs) * secs + offset, tz=now.tzinfo)
    while base <= now + interval / 2:
        base += interval
    return base


def cache_key(url: str) -> str:
    """Stable key for an image URL (kaufmich signatures stripped)."""
    if "kaufmich.com" in url:
        parts = url.split("/", 4)  # https: '' host sig rest
        url = parts[2] + "/" + (parts[4] if len(parts) > 4 else "")
    return hashlib.sha1(url.encode()).hexdigest()[:20]



def _beschreibung(err: BaseException) -> str:
    """Text of an error; never raises (str() of some aiohttp errors can)."""
    try:
        return str(err) or type(err).__name__
    except Exception:  # noqa: BLE001
        status = getattr(err, "status", None)
        return f"{type(err).__name__}" + (f" (HTTP {status})" if status else "")

class P6CompanionCoordinator(DataUpdateCoordinator[None]):
    """Owns all state of one P6 Companion hub entry."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        opts = {**DEFAULTS, **entry.options}
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=DOMAIN,
            update_interval=timedelta(minutes=int(opts[OPT_SCAN_INTERVAL])),
        )
        self.opts = opts
        self.user_dir = Path(hass.config.path(DOMAIN))
        self.image_dir = self.user_dir / "bilder"
        self.own_dir = self.user_dir / OWN_IMAGES  # own photos per model: eigene_bilder/<uid>/*.jpg
        self._own: dict[str, list[str]] = {}
        self.maps = Mappings(self.user_dir, load=False)
        # own session (its cookie jar is not shared with other integrations); login cookies come on top, per site
        # from the database (cookies.py), and are renewed there from the answers
        self.fetcher = Fetcher(async_create_clientsession(hass, cookie_jar=aiohttp.CookieJar()), REQUEST_DELAY,
                               opts[OPT_FLARESOLVERR] or None, opts.get(OPT_USER_AGENT) or None)
        self.sites = {
            "6profis": SixProfis(self.fetcher),
            "kaufmich": Kaufmich(self.fetcher, self.maps),
            "kinky": Kinky(self.fetcher, self.maps),
            "ladies": Ladies(self.fetcher, self.maps),
            "erobella": Erobella(self.fetcher, self.maps),
            "eronity": Eronity(self.fetcher, self.maps),
        }
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
        # 2.13: SQLite instead of rewriting the whole JSON file (only changed models/keys are written)
        self._ablage = Ablage(hass.config.path(DOMAIN, f"{entry.entry_id}.db"))
        self._save_unsub = None
        self._save_lock = asyncio.Lock()
        self.db: dict[str, Any] = {}
        self.filters: dict[str, Any] = {}
        self.selection: list[ranking.Match] = []
        self.hidden_fields = set(opts[OPT_HIDDEN_FIELDS])
        self.hidden_cats = set(opts[OPT_HIDDEN_CATS])
        self.hidden_items = set(opts[OPT_HIDDEN_ITEMS]) - {i for i in opts[OPT_HIDDEN_ITEMS] if i.split("|")[0] in self.hidden_cats}
        self.gender = opts[OPT_GENDER] or None
        self.vorlieben_count = max(0, min(20, int(opts.get(OPT_VORLIEBEN) or 0)))
        self.figur_ranges = {**figur.DEFAULT_RANGES, **(opts.get(OPT_FIGUR) or {})}
        self.gewichte = ranking.weights(opts.get(OPT_GEWICHTUNG))  # 2.14: features that count double/triple
        self.sites["kaufmich"].gender = self.gender
        self._profile_task: asyncio.Task | None = None
        self._hash_task: asyncio.Task | None = None
        self._unsub_tick = None
        self._dirty = False
        self.search_state: dict[str, dict[str, Any]] = {}
        self.hub_device_id: str | None = None
        self._cache: dict[str, dict[str, Any]] = {}
        self._dubletten: dict[str, list[str]] = {}
        self._by_first: dict[str, list[str]] = {}  # first name -> uids (choices for "Gleiches Model wie")
        self._vorlieben_cache: list[tuple[str, str]] | None = None

    # ----------------------------------------------------------------- setup
    async def async_load(self) -> None:
        outdated = await self.hass.async_add_executor_job(outdated_user_files, self.user_dir)
        for name in outdated:
            _LOGGER.warning("Die eigene %s ist älter als die mitgelieferte Fassung; Neuerungen dort übernehmen", name)
        await self.hass.async_add_executor_job(self.maps.reload)
        self.hidden_items = {self.norm_item(i) for i in self.hidden_items}
        self._own = await self.hass.async_add_executor_job(scan_own_images, self.own_dir)
        if await self.hass.async_add_executor_job(self._ablage.exists):
            self.db = await self.hass.async_add_executor_job(self._ablage.load)
        else:
            self.db = await self._store.async_load() or {}
            n = await self.hass.async_add_executor_job(self._ablage.save, rows_of(self.db), True)
            await self.hass.async_add_executor_job(self._ablage.checkpoint)
            _LOGGER.info("Datenbank nach SQLite umgezogen (%d Zeilen); die bisherige Datei bleibt als Sicherung", n)
        self.db.setdefault("next_uid", 1)
        self.db.setdefault("models", {})
        self.db.setdefault("index", {})
        self.db.setdefault("searches", {})
        self.db.setdefault("geo", {})
        self.db.setdefault("excluded", {})  # "site:id" -> time (other gender)
        self.db.setdefault("katalog", {"felder": {}, "vorlieben": {}})
        self.db.setdefault("secret", secrets.token_hex(16))
        self.db.setdefault("cookies", {})  # site -> login cookies (values never logged or shown)
        if not self.opts.get(OPT_USER_AGENT) and self.db.get("user_agent_skript"):
            self.fetcher.user_agent = self.db["user_agent_skript"]  # reported by the userscript's browser
        self.db.setdefault("cookie_status", {})  # site -> {"erneuert": iso, "namen": [...]}
        self.fetcher.jar = self.db["cookies"]
        if int(self.db.get("profil_stand") or 0) < PROFIL_STAND:
            # new profile data (phone numbers, kinky house, complete kaufmich gallery): load every listed profile
            # once more, spread over the next hours by the normal throttling
            now = dt_util.utcnow()
            for i, rec in enumerate(r for r in self.models.values() if r.get("listed") and r.get("site") in self.sites):
                rec["next_profile_at"] = (now + timedelta(seconds=30 + i)).isoformat()
            self.db["profil_stand"] = PROFIL_STAND
        self.fetcher.on_cookies = self._cookies_renewed
        self.search_state = self.db["searches"]
        self._remap_unmapped()  # stored profiles follow the current mapping files
        self._relink_manual()
        self._unsub_tick = async_track_time_interval(self.hass, self._profile_tick, PROFILE_TICK)
        self._schedule_purge(60)

    @callback
    def _cookies_renewed(self, site: str, names: list[str]) -> None:
        self.db["cookie_status"][site] = {"erneuert": dt_util.utcnow().isoformat(), "namen": sorted(names)}
        _LOGGER.debug("%s: Cookies erneuert (%s)", site, ", ".join(sorted(names)))
        self._schedule_save()

    def note_user_agent(self, ua: str | None) -> None:
        """The userscript reports its browser's User-Agent; used unless one is set in the options
        (Cloudflare binds its clearance cookie to the browser it was issued to)."""
        ua = (ua or "").strip()[:400]
        if not ua or self.opts.get(OPT_USER_AGENT) or ua == self.db.get("user_agent_skript"):
            return
        self.db["user_agent_skript"] = ua
        self.fetcher.user_agent = ua
        self._schedule_save()

    def set_cookies(self, site: str, cookies: list[dict[str, Any]]) -> None:
        """Cookies entered in the options (replace those of the site)."""
        self.db["cookies"][site] = cookies
        self.db["cookie_status"][site] = {"erneuert": dt_util.utcnow().isoformat(), "namen": [], "eingetragen": True}
        self.fetcher.login.pop(site, None)
        self._schedule_save()

    async def async_shutdown(self) -> None:
        if getattr(self, "_purge_unsub", None):
            self._purge_unsub()
            self._purge_unsub = None
        if self._unsub_tick:
            self._unsub_tick()
        if self._profile_task and not self._profile_task.done():
            self._profile_task.cancel()
        await self.fetcher.close_fs()
        await self._save()
        await self.hass.async_add_executor_job(self._ablage.close)
        await super().async_shutdown()

    async def _save(self) -> None:
        if self._save_unsub:
            self._save_unsub()
            self._save_unsub = None
        async with self._save_lock:
            rows = rows_of(self.db)   # in the event loop: the database is changed there
            self._dirty = False
            try:
                await self.hass.async_add_executor_job(self._ablage.save, rows)
            except (sqlite3.Error, OSError) as err:
                _LOGGER.error("P6-Datenbank: Speichern fehlgeschlagen (%s) – neuer Versuch", err)
                self._schedule_save()

    @callback
    def _schedule_save(self) -> None:
        """2.13: two seconds after a change (a save writes only the changed rows, in one transaction)."""
        self._dirty = True
        if self._save_unsub is None:
            self._save_unsub = async_call_later(self.hass, 2, self._save_later)

    async def _save_later(self, _now: Any) -> None:
        self._save_unsub = None
        await self._save()

    async def async_reload_mappings(self) -> None:
        await self.hass.async_add_executor_job(self.maps.reload)
        self._remap_unmapped()
        self._own = await self.hass.async_add_executor_job(scan_own_images, self.own_dir)
        self.invalidate()
        self._refresh_selection()

    # --------------------------------------------------------------- access
    @property
    def models(self) -> dict[str, dict[str, Any]]:
        return self.db["models"]

    def searches(self) -> dict[str, Any]:
        return {sid: sub for sid, sub in self.config_entry.subentries.items() if sub.subentry_type == SUBENTRY_SEARCH}

    def home(self) -> tuple[float, float]:
        return (self.hass.config.latitude, self.hass.config.longitude)

    def image_sig(self, uid: str, idx: int) -> str:
        return hmac.new(self.db["secret"].encode(), f"{uid}/{idx}".encode(), hashlib.sha256).hexdigest()[:16]

    def image_url(self, uid: str, idx: int) -> str:
        url = IMAGE_URL.format(uid=uid, idx=idx) + f"?s={self.image_sig(uid, idx)}"
        own = self._own.get(uid)
        if own and idx < len(own):  # own photo: new address when the file changes (browser cache)
            url += f"&e={cache_key(own[idx])[:8]}"
        return url

    def image_sources(self, rec: dict[str, Any]) -> list[str]:
        return [e[0] for e in self.image_entries(rec)]

    def image_entries(self, rec: dict[str, Any]) -> list[tuple[str, str, str]]:
        """[(picture source, uid of the model it belongs to, site)]. Own photos replace those of the site;
        the same model found more than once (dedupe): own photos of all ads first, then every different
        picture of all ads, newest ad first (same file name or nearly the same picture only once)."""
        others = self._others(rec)
        if not others:
            if own := self._own.get(rec["uid"]):
                return [(u, rec["uid"], rec["site"]) for u in own]
            return [(u, rec["uid"], rec["site"]) for u in dedupe.site_images(rec)]
        members = [rec, *others]
        out = [(u, m["uid"], m["site"]) for m in members for u in self._own.get(m["uid"], [])]
        files: set[str] = set()
        hashes: list[str] = []
        for m in sorted(members, key=self._freshness, reverse=True):
            mh = m.get("bild_hash") or {}
            for u in dedupe.site_images(m):
                fk = dedupe.file_key(u)
                h = mh.get(fk or u)
                if (fk and fk in files) or (h and any(dedupe.hash_dist(h, x) < dedupe.HASH_DIST for x in hashes)):
                    continue
                if fk:
                    files.add(fk)
                if h:
                    hashes.append(h)
                out.append((u, m["uid"], m["site"]))
        return out

    @staticmethod
    def _keep_old_images(rec: dict[str, Any], old: list[str]) -> None:
        """2.11: pictures that drop out of an ad are never forgotten (shown after the current ones)."""
        def key(u: str) -> str:
            return dedupe.file_key(u) or cache_key(u)
        now_keys = {key(u) for u in dedupe.site_images(rec)}
        alt = list(rec.get("bilder_alt") or [])
        have = {key(u) for u in alt} | now_keys
        for u in old:
            if key(u) not in have:
                alt.append(u)
                have.add(key(u))
        alt = [u for u in alt if key(u) not in now_keys]  # back in the ad: no longer "old"
        if alt:
            rec["bilder_alt"] = alt[-MAX_OLD_PICTURES:]
        else:
            rec.pop("bilder_alt", None)

    @staticmethod
    def _freshness(rec: dict[str, Any]) -> tuple:
        return (bool(rec.get("listed")), rec.get("last_seen") or rec.get("profile_at") or rec.get("first_seen") or "")

    def _freshest(self, rec: dict[str, Any]) -> dict[str, Any]:
        """The newest ad of a model found more than once (its data are shown), else the model itself."""
        others = self._others(rec)
        return max([rec, *others], key=self._freshness) if others else rec

    # ------------------------------------------------------------ main loop
    async def _async_update_data(self) -> None:
        searches = self.searches()
        now = dt_util.utcnow()
        failed: set[str] = set()
        seen_by: dict[str, set[str]] = {}
        for sub_id, sub in searches.items():
            state = self.search_state.setdefault(sub_id, {})
            site_name = sub.data[CONF_SITE]
            try:
                items, complete = await self._run_search(sub.data)
            except Exception as err:  # noqa: BLE001 - one failing site must not stop the others
                text = _beschreibung(err)
                _LOGGER.warning("Suche '%s' fehlgeschlagen: %s", sub.title, text)
                state.update(error=text[:300], last_try=now.isoformat())
                failed.add(sub_id)
                continue
            previous = state.get("count") or 0
            suspicious = previous >= 10 and len(items) < previous * 0.5
            if suspicious:
                _LOGGER.warning(
                    "Suche '%s' liefert nur %s statt zuvor %s Treffer – in diesem Lauf wird niemand entfernt",
                    sub.title, len(items), previous,
                )
            if not complete or suspicious:
                failed.add(sub_id)
            baseline = not state.get("baseline_done")
            ids = await self._merge_items(sub_id, site_name, sub.data, items, announce=not baseline, now=now)
            seen_by[sub_id] = ids
            new_count = sum(1 for u in ids if self.models[u].get("first_seen") == now.isoformat())
            state.update(
                count=len(items), new=new_count, error=None, last_ok=now.isoformat(),
                last_try=now.isoformat(), complete=complete, baseline_done=True,
            )

        self._apply_listing_changes(searches, seen_by, failed, now)
        self._lifecycle(now)
        self._refresh_selection()
        self._schedule_save()
        self._kick_profiles()
        self._kick_hashes()

    async def _run_search(self, data: dict[str, Any]) -> tuple[list[ListingItem], bool]:
        site = self.sites[data[CONF_SITE]]
        max_km = float(data.get(CONF_MAX_KM) or 0) or None
        if data[CONF_SITE] in ("kinky", "erobella"):
            lat = data.get(CONF_LAT) or self.home()[0]
            lon = data.get(CONF_LON) or self.home()[1]
            return await site.listing(data[CONF_URL], max_km, lat, lon)
        return await site.listing(data[CONF_URL], max_km)

    async def _merge_items(
        self, sub_id: str, site: str, data: dict[str, Any], items: list[ListingItem], announce: bool, now: datetime
    ) -> set[str]:
        ids: set[str] = set()
        center = (data.get(CONF_LAT), data.get(CONF_LON)) if data.get(CONF_LAT) else self.home()
        for it in items:
            key = f"{site}:{it.site_id}"
            uid = self.db["index"].get(key)
            if uid is None and (key in self.db["excluded"] or not self._gender_ok(it.extra.get("geschlecht"))):
                self.db["excluded"].setdefault(key, now.isoformat())
                continue
            if it.distanz is None and it.ort and site == "kinky":
                it.distanz = await self._distance(f"{it.ort}, Niederlande", center)
            info = {
                "distanz": it.distanz, "ort": it.ort, "zeitraum": it.zeitraum, "haus": it.haus,
                "anwesend": it.extra.get("anwesend"),
            }
            if uid is None or uid not in self.models:
                uid = f"M{self.db['next_uid']:04d}"
                self.db["next_uid"] += 1
                self.db["index"][key] = uid
                self.models[uid] = {
                    "uid": uid, "site": site, "site_id": it.site_id, "site_key": it.extra.get("username"),
                    "url": it.url, "name": it.name, "first_seen": now.isoformat(),
                    "listed": True, "unlisted_since": None, "searches": {},
                    "listing": {}, "profile": None, "profile_at": None, "profile_count": 0,
                    "next_profile_at": now.isoformat(), "announce": announce,
                    "interessant": False, "besucht": False, "besucht_am": None,
                }
                async_dispatcher_send(self.hass, SIGNAL_NEW_MODEL.format(self.config_entry.entry_id), uid)
            rec = self.models[uid]
            rec["searches"][sub_id] = info
            old_imgs = dedupe.site_images(rec)
            rec["listing"] = {
                "name": it.name, "ort": it.ort, "bild": it.bild, "zeitraum": it.zeitraum,
                "haus": it.haus,
                **{k: v for k, v in it.extra.items() if v not in (None, "", []) and k != "anwesend"},
            }
            self._keep_old_images(rec, old_imgs)
            rec["url"] = it.url
            rec["last_seen"] = now.isoformat()
            rec["listed"] = True
            rec["unlisted_since"] = None
            ids.add(uid)
        return ids

    @callback
    def _apply_listing_changes(
        self, searches: dict[str, Any], seen_by: dict[str, set[str]], failed: set[str], now: datetime
    ) -> None:
        for uid, rec in list(self.models.items()):
            if not rec.get("listed"):
                continue
            for sub_id in list(rec["searches"]):
                if sub_id not in searches:
                    rec["searches"].pop(sub_id)  # search was deleted
                elif sub_id in seen_by and sub_id not in failed and uid not in seen_by[sub_id]:
                    rec["searches"].pop(sub_id)
            if not rec["searches"]:
                self._unlist(rec, now)

    @callback
    def _unlist(self, rec: dict[str, Any], now: datetime) -> None:
        self.invalidate(rec["uid"])
        rec["listed"] = False
        rec["unlisted_since"] = now.isoformat()
        rec["announce"] = False
        rec["next_profile_at"] = None
        key = f"{rec['site']}:{rec.get('site_id')}"
        if self.db["index"].get(key) == rec["uid"]:
            self.db["index"].pop(key)
        rec["site_id"] = None  # numbers may be re-used by the site

    def _gender_ok(self, value: Any) -> bool:
        """Unknown gender is accepted (checked again after the profile fetch)."""
        if not self.gender or not value:
            return True
        return norm_value("geschlecht", value) == self.gender

    @callback
    def _collect_values(self, prof: Profile) -> None:
        """Remember every value that occurs (for the export)."""
        kat = self.db["katalog"]
        for key, val in prof.sedcard.items():
            if key == "koerbchen_text":
                continue
            bucket = kat["felder"].setdefault(key, [])
            for v in val if isinstance(val, list) else [val]:
                if v not in (None, "") and str(v) not in bucket:
                    bucket.append(str(v))
        for cat, items in prof.vorlieben.items():
            bucket = kat["vorlieben"].setdefault(cat, [])
            bucket.extend(i for i in items if i not in bucket)

    def export_values(self) -> dict[str, Any]:
        kat = self.db.get("katalog") or {}
        vor: dict[str, set[str]] = {c: set(i) for c, i in SIXPROFIS_CATALOG.items()}
        for cat, items in self.maps.mapped_items().items():
            vor.setdefault(cat, set()).update(items)
        seen = kat.get("vorlieben") or {}
        for cat, items in seen.items():
            vor.setdefault(cat, set()).update(items)
        repl = self.maps.replace
        return {
            "erstellt": dt_util.now().isoformat(timespec="seconds"),
            "felder": {
                FIELDS.get(k, (k, ""))[0]: sorted(v, key=str.lower)
                for k, v in sorted((kat.get("felder") or {}).items())
            },
            "vorlieben": {
                cat: [
                    {"eintrag": i, "anzeige": repl.item(i), "gesehen": i in (seen.get(cat) or [])}
                    for i in sorted(vor[cat], key=str.lower)
                ]
                for cat in sorted(vor, key=category_rank)
            },
            "kategorien_anzeige": {c: repl.category(c) for c in sorted(vor, key=category_rank)},
        }

    async def async_export_values(self) -> str:
        data = self.export_values()
        path = self.user_dir / EXPORT_FILE

        def _write() -> None:
            import json

            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

        await self.hass.async_add_executor_job(_write)
        return str(path)

    @callback
    def _lifecycle(self, now: datetime) -> None:
        old = (now - timedelta(days=30)).isoformat()
        for key in [k for k, t in self.db["excluded"].items() if t < old]:
            self.db["excluded"].pop(key)
        for uid, rec in list(self.models.items()):
            if dauerhaft(rec) or rec.get("gleich_wie"):
                continue  # marked or commented models are kept permanently (and joined by hand)
            top = self.models.get(rec.get("dublette_von") or "")
            if top is not None and dauerhaft(top):
                continue  # another ad of a kept model: its pictures and data stay with it
            why = self.view(rec).get("ausgeschlossen") if rec.get("profile") else None
            if why:  # not wanted at all (gruppen.yaml "ausschliessen"): not kept, not created again
                _LOGGER.debug("Model %s (%s) nicht erfasst: %s", uid, rec.get("name"), why)
                self.db["excluded"][f"{rec['site']}:{rec.get('site_id')}"] = now.isoformat()
                self._remove_model(uid)
                continue
            if rec.get("listed"):
                continue
            until = self._grace_until(rec)
            if until and now < until:
                continue  # mark switched off a short while ago
            self._remove_model(uid)

    def _grace_until(self, rec: dict[str, Any]) -> datetime | None:
        off = _ts(rec.get("abgewaehlt_am"))
        return off + timedelta(days=int(self.opts[OPT_GRACE])) if off else None

    def _device(self, reg: dr.DeviceRegistry, uid: str):
        getter = getattr(reg, "async_get_device_by_identifier", None)
        if getter is not None:  # HA 2026.8+
            return getter((DOMAIN, uid), self.config_entry.entry_id)
        return reg.async_get_device(identifiers={(DOMAIN, uid)})

    @callback
    def _remove_model(self, uid: str) -> None:
        rec = self.models.pop(uid, None)
        self._cache.pop(uid, None)
        if rec is None:
            return
        reg = dr.async_get(self.hass)
        device = self._device(reg, uid)
        if device:
            reg.async_remove_device(device.id)
            self._schedule_purge(30)  # the entities go with the device (event): their tombstones afterwards
        folder = self.image_dir / uid
        self.hass.async_add_executor_job(shutil.rmtree, folder, True)
        _LOGGER.debug("Model %s (%s) entfernt", uid, rec.get("name"))

    def _relink_manual(self) -> None:
        """2.12.2: von Hand angelegte Models, die eine falsche „Profil weg“-Meldung von ihrer Adresse gelöst hat
        (Kennung und Index leer): wieder verbinden und das Profil erneut laden."""
        now = dt_util.utcnow()
        for rec in self.models.values():
            if not rec.get("manual") or rec.get("listed") or rec.get("site_id") or not rec.get("url"):
                continue
            site, sid, _ = site_of(rec["url"])
            key = f"{site}:{sid}"
            if site != rec.get("site") or not sid or self.db["index"].get(key) not in (None, rec["uid"]):
                continue
            rec["site_id"] = sid
            self.db["index"][key] = rec["uid"]
            if not rec.get("profile_count"):
                rec["next_profile_at"] = (now + timedelta(seconds=30)).isoformat()
            _LOGGER.info("Model %s wieder mit %s verbunden", rec["uid"], rec["url"])

    @callback
    def _schedule_purge(self, delay: float) -> None:
        if getattr(self, "_purge_unsub", None):
            return
        self._purge_unsub = async_call_later(self.hass, delay, self._purge_tombstones)

    @callback
    def _purge_tombstones(self, _now: datetime | None = None) -> None:
        """2.12.1: Home Assistant keeps every removed entity and device as a "deleted" entry, and never drops
        them while the integration is set up – with models coming and going the registries grow without
        end. Deleted entries of models that are gone are dropped. There is no public API for this: on any
        surprise nothing is changed."""
        unsub, self._purge_unsub = getattr(self, "_purge_unsub", None), None
        if unsub and _now is None:  # called directly: the planned run is not needed any more
            unsub()
        entry_id = self.config_entry.entry_id
        prefix = f"{entry_id}_"

        def gone(uid: str | None) -> bool:
            return bool(uid and re.fullmatch(r"M\d+", uid)) and uid not in self.models

        ents = devs = 0
        try:
            ent_reg = er.async_get(self.hass)
            for key, e in list(ent_reg.deleted_entities.items()):
                if (e.platform == DOMAIN and e.config_entry_id == entry_id and str(e.unique_id).startswith(prefix)
                        and gone(str(e.unique_id)[len(prefix):].split("_", 1)[0])):
                    ent_reg.deleted_entities.pop(key)
                    ents += 1
            if ents:
                ent_reg.async_schedule_save()
            dev_reg = dr.async_get(self.hass)
            deleted = getattr(dev_reg, "_deleted_devices", None)
            if deleted is not None:
                for did, d in list(deleted.items()):
                    uids = [i[1] for i in d.identifiers if i[0] == DOMAIN]
                    # newer HA: config_entry_id (one entry per device), older: config_entries
                    mine = (d.config_entry_id == entry_id if hasattr(d, "config_entry_id")
                            else entry_id in (d.config_entries or ()))
                    if uids and mine and all(gone(u) for u in uids):
                        del deleted[did]
                        devs += 1
                if devs:
                    dev_reg.async_schedule_save()
        except Exception as err:  # noqa: BLE001 - internals of Home Assistant changed: leave them alone
            _LOGGER.debug("Gelöschte Registereinträge nicht aufgeräumt: %s", err)
            return
        if ents or devs:
            _LOGGER.debug("Gelöschte Registereinträge entfernt: %s Entitäten, %s Geräte", ents, devs)

    # --------------------------------------------------------------- profiles
    @callback
    def _profile_tick(self, _now: datetime | None = None) -> None:
        self._kick_profiles()

    @callback
    def _kick_profiles(self) -> None:
        if self._profile_task and not self._profile_task.done():
            return
        self._profile_task = self.config_entry.async_create_background_task(
            self.hass, self._process_profiles(), f"{DOMAIN}_profiles"
        )

    async def _process_profiles(self) -> None:
        now = dt_util.utcnow()
        due = [
            rec for rec in self.models.values()
            if (rec.get("listed") or rec.get("manual")) and rec["site"] in self.sites
            and rec.get("next_profile_at") and _ts(rec["next_profile_at"]) <= now
        ]
        due.sort(key=lambda r: (r["profile_count"] > 0, r["next_profile_at"]))
        changed = False
        for rec in due[:PROFILES_PER_TICK]:
            try:
                await self._fetch_profile(rec)
                changed = True
            except ChallengeError as err:
                _LOGGER.info("%s: %s – neuer Versuch in einer Stunde", rec["uid"], err)
                rec["next_profile_at"] = (dt_util.utcnow() + timedelta(hours=1)).isoformat()
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Profil %s (%s) nicht abrufbar: %s", rec["uid"], rec.get("url"), err)
                # von Hand angelegt: einmal versucht, dann nicht mehr (die Angaben von Hand gelten)
                rec["next_profile_at"] = None if rec.get("manual") else (dt_util.utcnow() + timedelta(minutes=30)).isoformat()
        if changed:
            self._lifecycle(dt_util.utcnow())
            self._refresh_selection(data_changed=False)  # fetched models were invalidated one by one
            self._schedule_save()
            self._report_unmapped()

    async def _fetch_profile(self, rec: dict[str, Any]) -> None:
        site = self.sites[rec["site"]]
        prof: Profile | None = await site.profile(rec["url"], rec.get("site_key"))
        now = dt_util.utcnow()
        if prof is None:  # nothing to load -> again with the next search
            rec["next_profile_at"] = (now + timedelta(hours=1)).isoformat()
            return
        if prof.gone:
            if rec.get("manual") and not rec.get("listed"):
                # 2.12.2: von Hand angelegt – bleibt mit ihrer Adresse verbunden (sonst ging die Zuordnung verloren)
                _LOGGER.warning("Profil %s (%s) laut Seite nicht (mehr) vorhanden – nächster Versuch in einem Tag",
                                rec["uid"], rec.get("url"))
                rec["next_profile_at"] = (now + timedelta(days=1)).isoformat()
                return
            _LOGGER.debug("Profil %s nicht mehr vorhanden", rec["uid"])
            self._unlist(rec, now)
            return
        if not self._gender_ok(prof.sedcard.get("geschlecht")):
            _LOGGER.debug("Model %s hat Geschlecht %s – verworfen", rec["uid"], prof.sedcard.get("geschlecht"))
            self.db["excluded"][f"{rec['site']}:{rec.get('site_id')}"] = now.isoformat()
            self._remove_model(rec["uid"])
            return
        self._collect_values(prof)
        self.invalidate(rec["uid"])
        old_imgs = dedupe.site_images(rec)
        rec["profile"] = prof.to_dict()
        self._keep_old_images(rec, old_imgs)
        rec["profile_at"] = now.isoformat()
        rec["profile_count"] = rec.get("profile_count", 0) + 1
        if prof.name and rec["profile_count"] == 1:
            rec["name"] = prof.name
            self._rename_device(rec)
        hours = int(self.opts[OPT_REFRESH[rec["site"]]])
        if rec.get("manual") and not rec.get("listed"):
            rec["next_profile_at"] = None  # von Hand angelegt: Profil einmal geladen
        elif rec["site"] == "6profis":
            first = _ts(rec["first_seen"]) or now
            nxt = first + timedelta(hours=hours) if rec["profile_count"] == 1 else None
            rec["next_profile_at"] = max(nxt, now + timedelta(minutes=5)).isoformat() if nxt else None
        else:
            rec["next_profile_at"] = _slot(now, timedelta(hours=hours), rec["uid"]).isoformat()
        if not self._distance_of(rec) and (prof.plz or prof.ort):
            country = {"kinky": "Niederlande"}.get(rec["site"], "Deutschland")
            centers = [self.searches()[s].data for s in rec["searches"] if s in self.searches()]
            center = (centers[0].get(CONF_LAT), centers[0].get(CONF_LON)) if centers and centers[0].get(CONF_LAT) else self.home()
            rec["distanz_profil"] = await self._distance(" ".join(x for x in (prof.plz, prof.ort, country) if x), center)
        if dauerhaft(rec):
            self.hass.async_create_task(self.async_cache_images(rec["uid"]))
        if rec.get("announce"):
            rec["announce"] = False
            view = self.view(rec)
            self.hass.bus.async_fire(
                EVENT_NEW,
                {
                    "uid": rec["uid"], "name": view["name"], "seite": SITE_NAMES[rec["site"]],
                    "haus": view.get("haus"), "ort": view.get("ort"), "distanz": view.get("distanz"),
                    "zeitraum": view.get("zeitraum"), "alter": view["sedcard"].get("alter"),
                    "url": rec["url"], "bild": view.get("bild"),
                    "suchen": [self.config_entry.subentries[s].title for s in rec["searches"] if s in self.config_entry.subentries],
                },
            )

    @callback
    def _rename_device(self, rec: dict[str, Any]) -> None:
        reg = dr.async_get(self.hass)
        device = self._device(reg, rec["uid"])
        if device and not device.name_by_user:
            reg.async_update_device(device.id, name=f"{rec['uid']} {rec['name']}")

    async def _distance(self, query: str, center: tuple[float, float]) -> float | None:
        geo = self.db["geo"]
        if query not in geo:
            geo[query] = await self.fetcher.geocode(query)
        coords = geo.get(query)
        if not coords:
            return None
        return round(_haversine(tuple(coords), center), 1)

    @staticmethod
    def _distance_of(rec: dict[str, Any]) -> float | None:
        dists = [s.get("distanz") for s in rec.get("searches", {}).values() if s.get("distanz") is not None]
        if dists:
            return min(dists)
        return rec.get("distanz_profil")

    def _remap_unmapped(self) -> None:
        """After new mappings: move options that are mapped now out of "not assigned" in stored profiles.

        kinky: by its own table. erobella, ladies: by their "optionen" tables; profiles stored before these
        tables existed (offers under the site's own headings such as "Service") are converted as well.
        """
        from .mapping import IGNORE, OPTION_SITES, UNMAPPED

        changed = False
        for rec in self.models.values():
            site = rec.get("site")
            prof = rec.get("profile") or {}
            vor = prof.get("vorlieben")
            if not vor or site not in ("kinky", *OPTION_SITES):
                continue
            if site == "kinky":
                fallback, lookup = self.maps.kk_fallback, self.maps.kk_option
                raw = [(fallback, label) for label in prof.get("unmapped") or []]
            else:
                fallback = UNMAPPED
                lookup = lambda text, site=site: self.maps.site_targets(site, text)  # noqa: E731
                raw = [(cat, item) for cat, items in vor.items()
                       if cat not in CATEGORY_ORDER and cat != "Kurzprofil" or cat == UNMAPPED for item in items]
            for cat, label in raw:
                target = lookup(label)
                if target is None and cat == fallback:
                    continue  # still unknown
                vor[cat].remove(label)
                if not vor[cat]:
                    vor.pop(cat)
                if label in (prof.get("unmapped") or []):
                    prof["unmapped"].remove(label)
                extra = (prof.get("aufpreise") or {}).pop(f"{cat}|{label}", None)
                if target is None:  # an old raw heading, unknown: not assigned
                    target = (fallback, label)
                    prof.setdefault("unmapped", []).append(label)
                if target is not IGNORE:
                    for tcat, item in (target if isinstance(target, list) else [target]):
                        if item not in vor.setdefault(tcat, []):
                            vor[tcat].append(item)
                        if extra:
                            prof["aufpreise"][f"{tcat}|{item}"] = extra
                changed = True
        if changed:
            self.invalidate()
            self._schedule_save()
            self._report_unmapped()

    @callback
    def _report_unmapped(self) -> None:
        for site in ("kaufmich", "kinky", "erobella", "ladies", "eronity"):
            values = sorted({
                v for rec in self.models.values() if rec["site"] == site
                for v in ((rec.get("profile") or {}).get("unmapped") or [])
            })
            issue = f"unmapped_{site}"
            if values:
                ir.async_create_issue(
                    self.hass, DOMAIN, issue, is_fixable=False, severity=ir.IssueSeverity.WARNING,
                    translation_key="unmapped",
                    translation_placeholders={
                        "site": SITE_NAMES[site], "file": f"zuordnung_{site}.yaml",
                        "count": str(len(values)), "values": ", ".join(values[:40]),
                    },
                )
            else:
                ir.async_delete_issue(self.hass, DOMAIN, issue)

    # ----------------------------------------------------------------- images
    async def async_image(self, uid: str, idx: int) -> tuple[bytes, str] | None:
        rec = self.models.get(uid)
        if rec is None:
            return None
        entries = self.image_entries(rec)
        if idx >= len(entries):
            return None
        url, owner, site = entries[idx]
        if url.startswith(OWN_PREFIX):
            return await self.hass.async_add_executor_job(read_own_image, self.own_dir / owner, url)
        if owner != uid:  # picture of another ad of the same model: kept with that ad
            rec, uid = self.models.get(owner, rec), owner
        folder = self.image_dir / uid
        path = folder / cache_key(url)
        cached = await self.hass.async_add_executor_job(_read_cached, path)
        if cached:
            return cached
        status, data, ctype = await self.fetcher.get_bytes(site, url)
        if status in (401, 403, 410) and rec["site"] == "kaufmich" and rec.get("listed"):
            await self._fetch_profile(rec)  # signed URL expired -> fresh signature
            sources = dedupe.site_images(rec)
            if url not in sources and sources:
                url = sources[min(idx, len(sources) - 1)]
                status, data, ctype = await self.fetcher.get_bytes(rec["site"], url)
        if status != 200 or not data:
            return None
        await self.hass.async_add_executor_job(_write_cached, folder / cache_key(url), data, ctype)
        return data, ctype

    async def async_cache_images(self, uid: str) -> None:
        rec = self.models.get(uid)
        if not rec:
            return
        for idx in range(len(self.image_sources(rec))):
            try:
                await self.async_image(uid, idx)
            except Exception as err:  # noqa: BLE001
                _LOGGER.debug("Bild %s/%s nicht gespeichert: %s", uid, idx, err)

    # -------------------------------------------------------------- switches
    async def async_set_flag(self, uid: str, flag: str, value: bool) -> None:
        rec = self.models.get(uid)
        if rec is None:
            return
        rec[flag] = value
        if value:
            rec["abgewaehlt_am"] = None
        elif not rec.get("listed") and not dauerhaft(rec):
            rec["abgewaehlt_am"] = dt_util.utcnow().isoformat()  # grace period before deletion
        if flag == "besucht" and value and not rec.get("besucht_am"):
            rec["besucht_am"] = dt_util.now().date().isoformat()
        if flag == "besucht" and not value:
            rec["besucht_am"] = None  # switched off: the date goes too
        if value:
            self.hass.async_create_task(self.async_cache_images(uid))
        self.invalidate(uid)
        self._lifecycle(dt_util.utcnow())
        self._refresh_selection(data_changed=False)
        self._schedule_save()

    async def async_set_comment(self, uid: str, text: str) -> bool:
        rec = self.models.get(uid)
        if rec is None:
            return False
        rec["kommentar"] = text.strip() or None
        if rec["kommentar"]:
            rec["abgewaehlt_am"] = None
            self.hass.async_create_task(self.async_cache_images(uid))
        elif not rec.get("listed") and not dauerhaft(rec):
            rec["abgewaehlt_am"] = dt_util.utcnow().isoformat()  # grace period before deletion
        self.invalidate(uid)
        self._refresh_selection(data_changed=False)
        self._schedule_save()
        return True

    async def async_add_model(self, name: str, url: str | None = None, haus: str | None = None, status: str = "interessant",
                              datum: str | None = None, kommentar: str | None = None, bilder: str | None = None) -> str:
        """Ein Model von Hand anlegen (oder ein vorhandenes mit derselben Profil-Adresse markieren).

        url: Profil auf 6profis, kinky oder kaufmich (das Profil wird dann einmal geladen) oder eine andere Seite;
        status: "interessant" oder "besucht" (mit datum); bilder: Ordner unter <config>/p6_companion, dessen Bilder
        zu den eigenen Fotos des Models kopiert werden (z. B. "anhaenge/Anna").
        """
        if status not in ("interessant", "besucht"):
            raise ValueError("status muss interessant oder besucht sein")
        site, site_id, site_key = site_of(url)
        key = f"{site}:{site_id}" if site_id else None
        uid = self.db["index"].get(key) if key else None
        now = dt_util.utcnow()
        new = uid is None or uid not in self.models
        if new:
            uid = f"M{self.db['next_uid']:04d}"
            self.db["next_uid"] += 1
            if key:
                self.db["index"][key] = uid
                self.db["excluded"].pop(key, None)
            self.models[uid] = {
                "uid": uid, "site": site, "site_id": site_id, "site_key": site_key, "url": url or None, "name": name,
                "first_seen": now.isoformat(), "listed": False, "unlisted_since": now.isoformat(), "searches": {},
                "listing": {"name": name, "haus": haus or None}, "profile": None, "profile_at": None, "profile_count": 0,
                "next_profile_at": now.isoformat() if site in self.sites else None, "announce": False,
                "interessant": False, "besucht": False, "besucht_am": None, "manual": True,
            }
        rec = self.models[uid]
        if haus:
            rec.setdefault("listing", {})["haus"] = haus
        if status == "besucht":
            rec["besucht"] = True
            rec["besucht_am"] = datum or rec.get("besucht_am") or dt_util.now().date().isoformat()
        else:
            rec["interessant"] = True
        rec["abgewaehlt_am"] = None
        if kommentar:
            rec["kommentar"] = kommentar.strip() or rec.get("kommentar")
        if bilder:
            base = self.own_dir.parent
            src = (base / bilder).resolve()
            if base.resolve() not in src.parents or not src.is_dir():
                raise ValueError(f"Kein Bilderordner unter {base}: {bilder}")
            await self.hass.async_add_executor_job(copy_own_images, src, self.own_dir / uid)
        self._own = await self.hass.async_add_executor_job(scan_own_images, self.own_dir)
        if new:
            async_dispatcher_send(self.hass, SIGNAL_NEW_MODEL.format(self.config_entry.entry_id), uid)
        self.invalidate(uid)
        self._refresh_selection(data_changed=False)
        self._schedule_save()
        if site in self.sites and new:
            self._kick_profiles()
        return uid

    async def async_set_visit_date(self, uid: str, value: str | None) -> None:
        rec = self.models.get(uid)
        if rec is None:
            return
        rec["besucht_am"] = value
        self.invalidate(uid)
        self._refresh_selection(data_changed=False)
        self._schedule_save()

    # ------------------------------------------------------------------ views
    def view(self, rec: dict[str, Any]) -> dict[str, Any]:
        """View of one model; cached until the data changes (see _refresh_selection)."""
        cache = self._cache.setdefault(rec["uid"], {})
        if "view" not in cache:
            cache["view"] = self._build_view(rec)
        return cache["view"]

    def _build_view(self, rec: dict[str, Any]) -> dict[str, Any]:
        """Found more than once: the data of the newest ad, but marks, comment, links, contacts and pictures of
        the whole group under the shown model."""
        src = self._freshest(rec)
        view = self._build_view_data(src)
        if src is rec and not self._others(rec):
            return view
        n_img = len(self.image_entries(rec))
        listed = any(r.get("listed") for r in [rec, *self._others(rec)])
        now = dt_util.utcnow()
        if listed:
            status, days = STATUS_LISTED, None
        elif dauerhaft(rec):
            status, days = STATUS_PERMANENT, None
        else:
            left = (self._grace_until(rec) or now) - now
            status, days = STATUS_KEPT, max(0, math.ceil(left.total_seconds() / 86400))
        first = _ts(rec.get("first_seen"))
        view.update({
            "uid": rec["uid"], "status": status, "tage_verbleibend": days,
            "kontakt": self._kontakt(rec), "links": self._links(rec),
            "bild": self.image_url(rec["uid"], 0) if n_img else None,
            "bilder": [self.image_url(rec["uid"], i) for i in range(n_img)],
            "interessant": rec.get("interessant", False), "uninteressant": rec.get("uninteressant", False),
            "besucht": rec.get("besucht", False), "besucht_am": rec.get("besucht_am"),
            "text_besucht_am": self.maps.texte("status.besucht_am_datum", datum=rec["besucht_am"]) if rec.get("besucht_am") else "",
            "kommentar": rec.get("kommentar"), "first_seen_ts": first.timestamp() if first else 0,
            "anzeigen": [r["uid"] for r in [rec, *self._others(rec)]],
        })
        if not listed:
            view["anwesend"] = None
        return view

    def _build_view_data(self, rec: dict[str, Any]) -> dict[str, Any]:
        prof = rec.get("profile") or {}
        lst = rec.get("listing") or {}
        sedcard = dict(prof.get("sedcard") or {})
        for key in FIELDS:
            if key not in sedcard and lst.get(key) not in (None, "", []):
                sedcard[key] = lst[key]
        sedcard.pop("geschlecht", None)  # fixed by the main setting, never shown
        if rec["site"] == "kinky" and isinstance(sedcard.get("empfang"), list):  # listing texts are Dutch
            sedcard["empfang"] = list(dict.fromkeys(self.maps.kk_value(x) for x in sedcard["empfang"]))
        if not sedcard.get("kategorie") and rec["site"] in DEFAULT_KATEGORIE:
            sedcard["kategorie"] = list(DEFAULT_KATEGORIE[rec["site"]])
        level, source = figur.derive(sedcard, self.figur_ranges)
        maybe_skinny = rec["site"] == "kinky" and source == "angabe" and level == "Schlank"
        said = figur.original_text(sedcard.pop("figur", None), level)
        if level:
            sedcard["figur"] = level
            if said:
                sedcard["figur_original"] = said
            if maybe_skinny:
                sedcard["figur_hinweis"] = "evtl. Skinny"
        vorlieben = dict(prof.get("vorlieben") or {})
        tabu_texte: dict[str, str] = {}
        tabu_kat: dict[str, str] = {}
        if rec["site"] == "kaufmich" and vorlieben.get(TABUS):
            tabus = []
            for text in vorlieben[TABUS]:
                target = self.maps.km_taboo_text_target(text)
                if not target or target[1] in tabus:
                    continue
                cat, entry = target
                tabus.append(entry)
                if cat:
                    tabu_kat[entry] = cat
                if entry != text:
                    tabu_texte[entry] = text
            vorlieben[TABUS] = tabus
        grp = self.maps.gruppen.anwenden(rec["site"], sedcard, vorlieben, self.maps.replace, tabu_kat)
        if tabu_texte:
            grp.vorlieben_original[TABUS] = tabu_texte
        sedcard = grp.sedcard
        flags = [i.get("anwesend") for i in rec.get("searches", {}).values() if i.get("anwesend") is not None]
        anwesend = True if any(flags) else (False if flags else None)
        infos = list(rec.get("searches", {}).values())
        haus = prof.get("haus") or next((i["haus"] for i in infos if i.get("haus")), None) or lst.get("haus")
        zeitraum = prof.get("zeitraum") or next((i["zeitraum"] for i in infos if i.get("zeitraum")), None)
        now = dt_util.utcnow()
        if rec.get("listed"):
            status, days = STATUS_LISTED, None
        elif dauerhaft(rec):
            status, days = STATUS_PERMANENT, None
        else:
            left = (self._grace_until(rec) or now) - now
            status, days = STATUS_KEPT, max(0, math.ceil(left.total_seconds() / 86400))
        n_img = len(self.image_sources(rec))
        first = _ts(rec.get("first_seen"))
        return {
            "uid": rec["uid"],
            "site": rec["site"],
            "name": rec.get("name") or lst.get("name") or rec["uid"],
            "titel": prof.get("titel") or lst.get("titel"),
            "url": rec.get("url"),
            "haus": haus,
            "typ": prof.get("typ"),
            "ort": prof.get("ort") or lst.get("ort") or next((i["ort"] for i in infos if i.get("ort")), None),
            "plz": prof.get("plz"),
            "distanz": self._distance_of(rec),
            "zeitraum": zeitraum,
            "anwesend": anwesend if rec.get("listed") else None,
            "figur": level,
            "figur_quelle": source,
            "figur_vielleicht_skinny": maybe_skinny,
            "ende": period_end(zeitraum, dt_util.now().date()),
            "sedcard": sedcard,
            "anzeige": grp.anzeige,
            "treffer": grp.treffer,
            "vorlieben": grp.vorlieben,
            "vorlieben_treffer": grp.vorlieben_treffer,
            "vorlieben_original": grp.vorlieben_original,
            "tabu_treffer": grp.tabu_treffer,
            "tabu_kategorien": grp.tabu_kategorien,
            "vorlieben_blank": grp.vorlieben_blank,
            "stufen": grp.stufen,
            "quellen": grp.quellen,
            "tabu_quellen": grp.tabu_quellen,
            "ausgeschlossen": (self.maps.gruppen.ausgeschlossen(sedcard, self._angebote(grp.vorlieben))
                               if prof else None),
            "aufpreise": prof.get("aufpreise") or {},
            "preise": prof.get("preise") or [],
            "kontakt": self._kontakt(rec),
            "links": self._links(rec),
            "beschreibung": prof.get("beschreibung"),
            "bild": self.image_url(rec["uid"], 0) if n_img else None,
            "bilder": [self.image_url(rec["uid"], i) for i in range(n_img)],
            "status": status,
            "tage_verbleibend": days,
            "interessant": rec.get("interessant", False),
            "uninteressant": rec.get("uninteressant", False),
            "besucht": rec.get("besucht", False),
            "besucht_am": rec.get("besucht_am"),
            "text_besucht_am": self.maps.texte("status.besucht_am_datum", datum=rec["besucht_am"]) if rec.get("besucht_am") else "",
            "text_dauerhaft": self.maps.texte("status.dauerhaft"),
            "kommentar": rec.get("kommentar"),
            "first_seen_ts": first.timestamp() if first else 0,
            "details_geladen": bool(prof),
        }

    def _md(self, uid: str, kind: str) -> str:
        view = self.view(self.models[uid])
        cache = self._cache[uid]
        if kind not in cache:
            view = {**view, "marken": ranking.marks(view, self.filters)}  # underline the wanted criteria
            args = (view, self.maps.replace, self.hidden_fields, self.hidden_vorlieben)
            if kind == "card":
                cache[kind] = render.card_markdown(*args)
            elif kind == "card_text":
                cache[kind] = render.card_markdown(*args, image=False)
            elif kind == "details":
                cache[kind] = render.details_markdown(*args)
            elif kind == "card_html":
                cache[kind] = render.card_html(*args)
            elif kind == "head_html":
                cache[kind] = render.details_head_html(view)
            elif kind == "body_html":
                cache[kind] = render.details_body_html(*args)
            else:  # details_head / details_body
                cache[kind] = render.details_markdown(*args, part=kind.split("_", 1)[1])
        return cache[kind]

    def card(self, uid: str) -> str:
        return self._md(uid, "card")

    def details(self, uid: str) -> str:
        return self._md(uid, "details")

    @callback
    def invalidate(self, uid: str | None = None) -> None:
        """Forget cached views (one model or all)."""
        if uid is None:
            self._cache.clear()
            self._vorlieben_cache = None
        else:
            self._cache.pop(uid, None)
            self._vorlieben_cache = None

    @property
    def hidden_vorlieben(self) -> set[str]:
        return self.hidden_cats | self.hidden_items

    def relevant_vorlieben(self, vorlieben: dict[str, list[str]]) -> dict[str, list[str]]:
        out = {}
        for cat in sorted(vorlieben, key=category_rank):
            if cat in self.hidden_cats:
                continue
            items = [i for i in vorlieben[cat] if f"{cat}|{i}" not in self.hidden_items]
            if items:
                out[cat] = items
        return out

    @callback
    def _dedupe(self) -> None:
        """Mark the same model on other sites (dedupe.py); only the best ranked one is shown."""
        found = dedupe.find(self.models)
        self._by_first = {}
        for u, r in self.models.items():
            if n := dedupe.first_name(dedupe.model_name(r)):
                self._by_first.setdefault(n, []).append(u)
        self._dubletten = {}
        for uid, top in sorted(found.items()):
            self._dubletten.setdefault(top, []).append(uid)
        for rec in self.models.values():
            if found.get(rec["uid"]):
                if rec.get("dublette_von") != found[rec["uid"]] and dauerhaft(self.models[found[rec["uid"]]]):
                    self.hass.async_create_task(self.async_cache_images(found[rec["uid"]]))  # keep its pictures
                rec["dublette_von"] = found[rec["uid"]]
            else:
                rec.pop("dublette_von", None)

    def _others(self, rec: dict[str, Any]) -> list[dict[str, Any]]:
        return [self.models[u] for u in self._dubletten.get(rec["uid"], []) if u in self.models]

    def group_of(self, uid: str) -> str:
        """The shown model of the group (itself if not found more than once)."""
        return (self.models.get(uid) or {}).get("dublette_von") or uid

    # ------------------------------------------------------------ same model, by hand and by picture
    async def async_set_same(self, uid: str, value: str | None) -> None:
        """value: uid of the same model, "" = automatic, "eigenstaendig" = never joined automatically."""
        rec = self.models.get(uid)
        if rec is None:
            return
        rec.pop("gleich_wie", None)
        rec.pop("eigenstaendig", None)
        if value == "eigenstaendig":
            rec["eigenstaendig"] = True
        elif value and value in self.models and value != uid:
            rec["gleich_wie"] = value
            self.hass.async_create_task(self.async_cache_images(self.group_of(value)))
        self._refresh_selection()
        self._schedule_save()
        self.async_update_listeners()

    def same_candidates(self, uid: str) -> list[str]:
        """Models with the same first name (choices for "Gleiches Model wie")."""
        rec = self.models.get(uid) or {}
        n = dedupe.first_name(dedupe.model_name(rec))
        return sorted((u for u in self._by_first.get(n, []) if u != uid and u in self.models),
                      key=lambda u: (not dauerhaft(self.models[u]), u))

    @callback
    def _kick_hashes(self) -> None:
        if self._hash_task and not self._hash_task.done():
            return
        self._hash_task = self.config_entry.async_create_background_task(
            self.hass, self._hash_pictures(), f"{DOMAIN}_bildvergleich")

    async def _hash_pictures(self, limit: int = 60) -> None:
        """Fingerprints (dhash) of the first pictures of models whose first name occurs more than once, so the
        same woman is found again under a new ad or on another site (pictures with a faint watermark)."""
        names: dict[str, list[str]] = {}
        for u, r in self.models.items():
            if n := dedupe.first_name(dedupe.model_name(r)):
                names.setdefault(n, []).append(u)
        todo = []
        for uids in names.values():
            if len(uids) < 2:
                continue
            for u in uids:
                r = self.models[u]
                have = r.get("bild_hash") or {}
                todo += [(u, url) for url in dedupe.site_images(r)[:HASH_PICTURES] if (dedupe.file_key(url) or url) not in have]
        done = 0
        for u, url in todo[:limit]:
            rec = self.models.get(u)
            if rec is None:
                continue
            try:
                path = self.image_dir / u / cache_key(url)
                cached = await self.hass.async_add_executor_job(_read_cached, path)
                if cached:
                    data = cached[0]
                else:
                    await asyncio.sleep(REQUEST_DELAY.get(rec["site"], 5.0))
                    status, data, _ = await self.fetcher.get_bytes(rec["site"], url)
                    if status != 200 or not data:
                        continue
                h = await self.hass.async_add_executor_job(dhash, data)
            except Exception as err:  # noqa: BLE001
                _LOGGER.debug("Bildvergleich %s: %s", u, err)
                continue
            if h:
                rec.setdefault("bild_hash", {})[dedupe.file_key(url) or url] = h
                done += 1
        if done:
            _LOGGER.debug("Bildvergleich: %s neue Fingerabdrücke", done)
            self._refresh_selection()
            self._schedule_save()
            self.async_update_listeners()
        if len(todo) > limit:  # the rest with the next run (search interval)
            _LOGGER.debug("Bildvergleich: noch %s Bilder offen", len(todo) - limit)

    async def async_set_listing_image(self, uid: str, url: str) -> bool:
        """Picture sent by the userscript (eroNity profile photo): used while the model has no other picture."""
        rec = self.models.get(uid)
        if rec is None or not url or (rec.get("listing") or {}).get("bild") == url:
            return False
        old = dedupe.site_images(rec)
        rec.setdefault("listing", {})["bild"] = url
        self._keep_old_images(rec, old)
        self.invalidate(uid)
        self.hass.async_create_task(self.async_cache_images(uid))
        self._refresh_selection(data_changed=False)
        self._schedule_save()
        self.async_update_listeners()
        return True

    def _links(self, rec: dict[str, Any]) -> list[dict[str, str]]:
        """Profile links of the model and of the same model on other sites."""
        out = []
        for r in [rec, *self._others(rec)]:
            # eroNity profiles stay reachable even when no search lists them (2.11.1)
            if r.get("url") and (r.get("listed", True) or r.get("site") == "eronity"):
                out.append({"seite": SITE_NAMES.get(r["site"], r["site"]), "url": r["url"]})
        return out

    def _kontakt(self, rec: dict[str, Any]) -> list[dict[str, str]]:
        out, seen = [], set()
        for r in [rec, *self._others(rec)]:
            for k in (r.get("profile") or {}).get("kontakt") or []:
                messenger = k.get("art") in ("whatsapp", "telegram")
                key = f"{k.get('art') if messenger else 'tel'}:{dedupe.phone_key(k.get('nummer', '')) or k.get('url')}"
                if key not in seen:
                    seen.add(key)
                    out.append(kontakt_international(k, LAENDER.get(r.get("site"), "49")))
        return out

    def _refresh_selection(self, data_changed: bool = True) -> None:
        if data_changed:
            self.invalidate()
            self._dedupe()
        views = [self.view(r) for r in self.models.values()
                 if (r.get("listed") or r.get("interessant") or r.get("besucht")) and not r.get("dublette_von")]
        wanted = [v for v in views if not v.get("ausgeschlossen") or v.get("interessant") or v.get("besucht")]
        self.selection = ranking.select(wanted, self.filters, dt_util.now().date(), self.gewichte)
        values: dict[str, set[str]] = {}
        for v in views:
            for key, val in v["sedcard"].items():
                bucket = values.setdefault(key, set())
                if isinstance(val, list):
                    bucket.update(str(x) for x in val)
                elif val not in (None, ""):
                    bucket.add(str(val))
        gruppen = self.maps.gruppen
        self._option_cache = {k: gruppen.filter_werte(k, sorted(v, key=str.lower)) for k, v in values.items()}
        self.async_update_listeners()

    @callback
    def set_filter(self, key: str, value: Any) -> None:
        self.filters[key] = value
        for cache in self._cache.values():  # cards underline the wanted criteria: render again, keep the views
            for kind in [k for k in cache if k != "view"]:
                cache.pop(kind)
        self._refresh_selection(data_changed=False)

    def _angebote(self, vorlieben: dict[str, list[str]]) -> set[str]:
        """Visible offers (not taboos or target groups, not struck or deselected)."""
        repl = self.maps.replace
        out: set[str] = set()
        for cat, items in vorlieben.items():
            if cat in (TABUS, "Zielgruppe") or cat in self.hidden_cats or cat in repl.kategorien_ausblenden:
                continue
            out |= {i for i in items if not repl.is_struck(i) and f"{cat}|{i}" not in self.hidden_items}
        return out

    # ----------------------------------------------------------- filter data
    def option_values(self, key: str) -> list[str]:
        """Canonical values present in current data for a sedcard key."""
        return list(getattr(self, "_option_cache", {}).get(key, []))

    def vorlieben_values(self) -> list[tuple[str, str]]:
        """[(canonical 'Kat|Eintrag', 'Eintrag (Kategorie)')] present in data, not hidden.

        Grouped by category in profile order, alphabetical within a category.
        """
        if self._vorlieben_cache is not None:
            return self._vorlieben_cache
        repl = self.maps.replace
        found: dict[str, set[str]] = {}
        for rec in self.models.values():
            for cat, items in self.view(rec)["vorlieben"].items():
                if cat in self.hidden_cats or cat == TABUS:  # a taboo only says what she does not offer
                    continue
                keep = {i for i in items if not repl.is_struck(i) and f"{cat}|{i}" not in self.hidden_items}
                found.setdefault(cat, set()).update(keep | self.maps.gruppen.vorlieben_koepfe(cat, keep))
        out = []
        for cat in sorted(found, key=category_rank):
            for item in sorted(found[cat], key=lambda i: repl.item(i).lower()):
                out.append((f"{cat}|{item}", f"{repl.item(item)} ({repl.category(cat)})"))
        self._vorlieben_cache = out
        return out

    def categories_seen(self) -> list[str]:
        cats: set[str] = set()
        for rec in self.models.values():
            cats.update(((rec.get("profile") or {}).get("vorlieben") or {}).keys())
        return sorted(cats, key=category_rank)

    def norm_item(self, key: str) -> str:
        """"Tabus|<text of the site>" -> "Tabus|<entry>" (older settings stored the text)."""
        cat, _, item = key.partition("|")
        if cat == TABUS:
            item = self.maps.km_taboo_text(item) or item
        return f"{cat}|{item}"

    def feature_label(self, feat: str) -> str:
        """Display text of a weighted feature ("Kategorie|Eintrag" or "feld=Wert")."""
        repl = self.maps.replace
        if "|" in feat:
            cat, item = feat.split("|", 1)
            return f"{repl.item(item)} ({repl.category(cat)})"
        key, _, value = feat.partition("=")
        return f"{repl.field_label(key)}: {repl.value(value)}"

    def weight_options(self) -> list[tuple[str, str]]:
        """2.14: choices of the weighting lists – offers and profile values present in the data."""
        out = list(self.vorlieben_values())
        out += [(f"figur={lv}", self.feature_label(f"figur={lv}")) for lv in figur.LEVELS]  # 2.14.1
        for key, (_, typ) in FIELDS.items():
            if typ not in ("str", "list") or key in ("geschlecht", "figur") or key in self.hidden_fields:
                continue
            out += [(f"{key}={v}", self.feature_label(f"{key}={v}")) for v in self.option_values(key)]
        return out

    def item_universe(self) -> dict[str, list[str]]:
        """All known entries per category (6profis catalog + mappings + seen)."""
        vor: dict[str, set[str]] = {c: set(i) for c, i in SIXPROFIS_CATALOG.items()}
        for cat, items in self.maps.mapped_items().items():
            vor.setdefault(cat, set()).update(items)
        for cat, items in ((self.db.get("katalog") or {}).get("vorlieben") or {}).items():
            vor.setdefault(cat, set()).update(items)
        for rec in self.models.values():
            for cat, items in ((rec.get("profile") or {}).get("vorlieben") or {}).items():
                vor.setdefault(cat, set()).update(items)
        if TABUS in vor:  # kaufmich taboos are stored with the text of the site: offer the entry it stands for
            vor[TABUS] = {e for e in (self.maps.km_taboo_text(t) for t in vor[TABUS]) if e}
        return {c: sorted(vor[c], key=str.lower) for c in sorted(vor, key=category_rank)}


def _read_cached(path: Path) -> tuple[bytes, str] | None:
    for candidate in path.parent.glob(path.name + ".*") if path.parent.exists() else []:
        ext = candidate.suffix.lstrip(".")
        return candidate.read_bytes(), {"jpg": "image/jpeg", "webp": "image/webp", "png": "image/png", "gif": "image/gif"}.get(ext, "image/jpeg")
    return None


HASH_PICTURES = 4  # pictures per model that get a fingerprint
MAX_OLD_PICTURES = 200  # pictures no longer in the ad that are still shown


def dhash(data: bytes) -> str | None:
    """64-bit difference hash: survives scaling, recompression and a faint watermark."""
    from io import BytesIO

    from PIL import Image

    try:
        with Image.open(BytesIO(data)) as im:
            px = list(im.convert("L").resize((9, 8)).tobytes())
    except Exception:  # noqa: BLE001 - not a picture
        return None
    bits = 0
    for y in range(8):
        for x in range(8):
            bits = (bits << 1) | (px[y * 9 + x] > px[y * 9 + x + 1])
    return f"{bits:016x}"


def dauerhaft(rec: dict[str, Any]) -> bool:
    """Kept permanently: marked "Interessant", "Besucht" or "Uninteressant" (so it does not come back as new),
    or with an own comment."""
    return bool(rec.get("besucht") or rec.get("interessant") or rec.get("uninteressant") or rec.get("kommentar"))


IMAGE_TYPES = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp", "gif": "image/gif"}


def site_of(url: str | None) -> tuple[str, str | None, str | None]:
    """Profil-Adresse → (Seite, Kennung auf der Seite, Benutzername) für ein von Hand angelegtes Model."""
    u = urlparse(url or "")
    host = (u.hostname or "").lower()
    if host.endswith("6profis.de"):
        m = re.search(r"-(\d+)(?:\.html|\.6profis\.de)", (url or "").lower())
        return "6profis", (m.group(1) if m else None), None
    if host.endswith("kinky.nl"):
        m = re.search(r"/(\d{4,})", u.path)
        return "kinky", (m.group(1) if m else None), None
    if host.endswith("eronity.com"):
        q = dict(parse_qsl(u.query))
        return "eronity", q.get("n"), q.get("n")
    if host.endswith("erobella.com"):
        return "erobella", None, None
    if host.endswith("ladies.de"):
        m = re.search(r"-(\d{5,})(?:[/?#]|$)", u.path)
        return "ladies", (m.group(1) if m else None), None
    if host.endswith("kaufmich.com"):
        m = re.search(r"/p/([^/?#]+)", u.path)
        return "kaufmich", None, (m.group(1).lower() if m else None)
    return "eigen", None, None


def copy_own_images(src: Path, dst: Path) -> int:
    """Bilder aus src nach dst kopieren (vorhandene gleichen Namens bleiben)."""
    dst.mkdir(parents=True, exist_ok=True)
    n = 0
    for f in sorted(src.iterdir()):
        if f.is_file() and f.suffix.lower().lstrip(".") in IMAGE_TYPES and not (dst / f.name).exists():
            shutil.copy2(f, dst / f.name)
            n += 1
    return n


def scan_own_images(folder: Path) -> dict[str, list[str]]:
    """uid -> own photos (sorted by name), each as "eigen:<file>:<mtime>" so a changed file gets a new key."""
    out: dict[str, list[str]] = {}
    if not folder.is_dir():
        return out
    for sub in folder.iterdir():
        if not sub.is_dir():
            continue
        files = sorted((f for f in sub.iterdir() if f.is_file() and f.suffix.lower().lstrip(".") in IMAGE_TYPES),
                       key=lambda f: f.name.lower())
        if files:
            out[sub.name] = [f"{OWN_PREFIX}{f.name}:{f.stat().st_mtime_ns}" for f in files]
    return out


def read_own_image(folder: Path, source: str) -> tuple[bytes, str] | None:
    name = source[len(OWN_PREFIX):].rsplit(":", 1)[0]
    path = folder / name
    if path.parent != folder or not path.is_file():
        return None
    return path.read_bytes(), IMAGE_TYPES.get(path.suffix.lower().lstrip("."), "image/jpeg")


def _write_cached(path: Path, data: bytes, ctype: str) -> None:
    ext = {"image/webp": "webp", "image/png": "png", "image/gif": "gif"}.get(ctype.split(";")[0], "jpg")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.with_name(f"{path.name}.{ext}").write_bytes(data)
