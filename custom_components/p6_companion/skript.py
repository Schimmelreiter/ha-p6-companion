"""Webhook for the P6 Companion userscript.

The script knows the address "https://<ha>/api/webhook/<id>#<key>" (shown in the options). Every request and
answer is AES-256-GCM encrypted with the key from the fragment ({v: 1, iv, data}, base64), like the Swinger
Companion. Requests (field "kind"):

  status       {urls: [...]}                         -> {results: {url: state}}
  set          {url, name?, haus?, interessant?, besucht?, uninteressant?, besucht_am?, kommentar?, bild?}  -> {result: state}
               (bild: eroNity profile photo, used while the model has no other picture)
  search       {url, name?, action: "add"|"remove"}  -> {result: state}
  texts_get    {}                                    -> {stand, texte, ersetzungen} (YAML text or null)
  texts_put    {texte?, ersetzungen?}                -> {stand}   (replaces the files, the old ones are kept)

state = {known, uid, name, interessant, besucht, uninteressant, besucht_am, kommentar, search} (search: title of the search
whose address this is, or null).
"""

from __future__ import annotations

import base64
from datetime import datetime
from http import HTTPStatus
import json
import logging
import os
from pathlib import Path
import re
from typing import TYPE_CHECKING, Any
from urllib.parse import urlparse

from aiohttp import web
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import yaml

from homeassistant.components import webhook
from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.util import dt as dt_util

from .const import CONF_MAX_KM, CONF_SITE, CONF_URL, DEFAULT_MAX_KM, DOMAIN, SUBENTRY_SEARCH

if TYPE_CHECKING:
    from . import P6CompanionConfigEntry
    from .coordinator import P6CompanionCoordinator

_LOGGER = logging.getLogger(__name__)

CONF_WEBHOOK_ID = "webhook_id"
CONF_KEY = "key"
FORMAT = "p6-companion"
MAX_BODY = 2 * 1024 * 1024
TEXT_FILES = {"texte": "texte.yaml", "ersetzungen": "ersetzungen.yaml"}


# ------------------------------------------------------------------ crypto
def b64u(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def unb64(text: str) -> bytes:
    text = str(text).strip().replace("-", "+").replace("_", "/")
    return base64.b64decode(text + "=" * (-len(text) % 4))


def new_key() -> str:
    return b64u(os.urandom(32))


def encrypt(key: str, obj: Any) -> dict[str, Any]:
    iv = os.urandom(12)
    data = AESGCM(unb64(key)).encrypt(iv, json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode(), None)
    return {"v": 1, "iv": base64.b64encode(iv).decode(), "data": base64.b64encode(data).decode()}


def decrypt(key: str, body: Any) -> dict[str, Any]:
    if not isinstance(body, dict) or body.get("v") != 1:
        raise ValueError("unknown envelope")
    try:
        out = json.loads(AESGCM(unb64(key)).decrypt(unb64(body["iv"]), unb64(body["data"]), None).decode())
    except Exception as err:  # noqa: BLE001 - any failure: not for us
        raise ValueError("cannot decrypt") from err
    if not isinstance(out, dict):
        raise ValueError("not an object")
    return out


# ------------------------------------------------------------------ addresses
def norm_url(url: str | None) -> str:
    """Comparable form of a page address: https, no www., lower-case host, no trailing slash or fragment."""
    u = urlparse((url or "").strip())
    if not u.hostname:
        return ""
    host = u.hostname.lower().removeprefix("www.")
    path = re.sub(r"/+$", "", u.path) or "/"
    query = f"?{u.query}" if u.query else ""
    return f"https://{host}{path}{query}"


def script_address(hass: HomeAssistant, entry: P6CompanionConfigEntry) -> str:
    try:
        base = get_url(hass, prefer_external=True)
    except NoURLAvailableError:
        base = "https://<home-assistant>"
    return f"{base}{webhook.async_generate_path(entry.data[CONF_WEBHOOK_ID])}#{entry.data[CONF_KEY]}"


def ensure_secret(hass: HomeAssistant, entry: P6CompanionConfigEntry) -> None:
    """Webhook id and key are created once (before the update listener exists, so no reload)."""
    if entry.data.get(CONF_WEBHOOK_ID) and entry.data.get(CONF_KEY):
        return
    hass.config_entries.async_update_entry(
        entry, data={**entry.data, CONF_WEBHOOK_ID: webhook.async_generate_id(), CONF_KEY: new_key()})


# ------------------------------------------------------------------ state
def _state(coordinator: P6CompanionCoordinator, url: str) -> dict[str, Any]:
    from .coordinator import site_of

    key = norm_url(url)
    rec = None
    site, site_id, _ = site_of(url)
    if site_id:
        uid = coordinator.db["index"].get(f"{site}:{site_id}")
        rec = coordinator.models.get(uid) if uid else None
    if rec is None:
        rec = next((r for r in coordinator.models.values() if norm_url(r.get("url")) == key), None)
    if rec is not None and rec.get("dublette_von") in coordinator.models:
        rec = coordinator.models[rec["dublette_von"]]
    search = next((s.title for s in coordinator.searches().values() if norm_url(s.data.get(CONF_URL)) == key), None)
    out: dict[str, Any] = {"known": rec is not None, "search": search}
    if rec is not None:
        out.update(uid=rec["uid"], name=rec.get("name"), interessant=bool(rec.get("interessant")),
                   besucht=bool(rec.get("besucht")), uninteressant=bool(rec.get("uninteressant")), besucht_am=rec.get("besucht_am"), kommentar=rec.get("kommentar"),
                   listed=bool(rec.get("listed")))
    return out


def _own_uid(coordinator: P6CompanionCoordinator, url: str) -> str | None:
    """uid of the ad itself (not the shown model of its group)."""
    from .coordinator import site_of

    site, site_id, _ = site_of(url)
    return coordinator.db["index"].get(f"{site}:{site_id}") if site_id else None


def _site_for(url: str) -> str | None:
    from .config_flow import HOSTS

    host = (urlparse(url).hostname or "").lower()
    for site, hosts in HOSTS.items():
        if host in hosts:
            return site
    return "6profis" if host.endswith(".6profis.de") else None


def _date(value: Any) -> str | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value)[:10]).date().isoformat()
    except ValueError:
        return None


def _bild(url: str, p: dict[str, Any]) -> str | None:
    """Profile photo sent by the script (eroNity only: the integration never loads those profiles itself)."""
    b = str(p.get("bild") or "")
    host = (urlparse(b).hostname or "").lower()
    if _site_for(url) == "eronity" and host in ("www.eronity.com", "eronity.com") and "/content/amateur/" in b:
        return b
    return None


async def _set(coordinator: P6CompanionCoordinator, p: dict[str, Any]) -> dict[str, Any]:
    url = str(p.get("url") or "")
    state = _state(coordinator, url)
    bild = _bild(url, p)
    want_i, want_b, want_u = p.get("interessant"), p.get("besucht"), p.get("uninteressant")
    if not state["known"]:
        if not (want_i or want_b or want_u or p.get("kommentar")):
            return state
        await coordinator.async_add_model(
            str(p.get("name") or "").strip() or url, url, (p.get("haus") or None),
            "besucht" if want_b else "interessant", _date(p.get("besucht_am")), p.get("kommentar") or None)
        state = _state(coordinator, url)
        uid = state["uid"]
        if not want_i and (want_b or want_u):
            await coordinator.async_set_flag(uid, "interessant", False)
        if want_u:
            await coordinator.async_set_flag(uid, "uninteressant", True)
        if bild:
            await coordinator.async_set_listing_image(uid, bild)
        return _state(coordinator, url)
    uid = state["uid"]
    if bild:
        await coordinator.async_set_listing_image(_own_uid(coordinator, url) or uid, bild)
    if want_i is not None:
        await coordinator.async_set_flag(uid, "interessant", bool(want_i))
    if want_b is not None:
        await coordinator.async_set_flag(uid, "besucht", bool(want_b))
    if want_u is not None:
        await coordinator.async_set_flag(uid, "uninteressant", bool(want_u))
    if want_b and p.get("besucht_am"):
        await coordinator.async_set_visit_date(uid, _date(p["besucht_am"]))
    if "kommentar" in p and p["kommentar"] is not None:
        await coordinator.async_set_comment(uid, str(p["kommentar"]))
    return _state(coordinator, url)


def _search(hass: HomeAssistant, entry: P6CompanionConfigEntry, p: dict[str, Any]) -> dict[str, Any]:
    url = str(p.get("url") or "").strip()
    coordinator = entry.runtime_data
    if p.get("action") == "remove":
        for sub_id, sub in list(entry.subentries.items()):
            if sub.subentry_type == SUBENTRY_SEARCH and norm_url(sub.data.get(CONF_URL)) == norm_url(url):
                hass.config_entries.async_remove_subentry(entry, sub_id)
        return {"known": False, "search": None}
    site = _site_for(url)
    if site is None:
        raise ValueError("site")
    if not _state(coordinator, url)["search"]:
        title = str(p.get("name") or "").strip() or (urlparse(url).hostname or url)
        hass.config_entries.async_add_subentry(entry, ConfigSubentry(
            data={CONF_SITE: site, CONF_URL: url, CONF_MAX_KM: float(DEFAULT_MAX_KM)},
            subentry_type=SUBENTRY_SEARCH, title=title, unique_id=None))
    return {"known": False, "search": str(p.get("name") or url)}


# ------------------------------------------------------------------ texts
def _texts_get(base: Path) -> dict[str, Any]:
    out: dict[str, Any] = {"stand": 0}
    for key, name in TEXT_FILES.items():
        f = base / name
        if f.is_file():
            out[key] = f.read_text(encoding="utf-8")
            out["stand"] = max(out["stand"], int(f.stat().st_mtime))
        else:
            out[key] = None
    return out


def _texts_put(base: Path, p: dict[str, Any]) -> int:
    """Replace the user's files with the script's (the old ones are kept as <name>.<time>.sik)."""
    stamp = dt_util.now().strftime("%Y%m%d-%H%M%S")
    base.mkdir(parents=True, exist_ok=True)
    for key, name in TEXT_FILES.items():
        text = p.get(key)
        if not isinstance(text, str) or not text.strip():
            continue
        data = yaml.safe_load(text)  # raises on invalid YAML: nothing is written then
        if not isinstance(data, dict):
            raise ValueError(f"{name}: no mapping")
        f = base / name
        if f.is_file():
            f.replace(base / f"{name}.{stamp}.sik")
        f.write_text(text, encoding="utf-8")
    return int(max((base / n).stat().st_mtime for n in TEXT_FILES.values() if (base / n).is_file()) or 0)


def schema(coordinator: P6CompanionCoordinator) -> dict[str, Any]:
    """What the script needs to place page texts: categories (with other spellings), field labels and the
    kinky.nl options in the 6profis scheme (shown label, lower case -> [category, entry])."""
    from .schema import CATEGORY_ALIASES, CATEGORY_ORDER, FIELDS

    maps = coordinator.maps
    kinky: dict[str, list[str]] = {}
    for label, key in list(getattr(maps, "kk_label_key", {}).items()) + [(k, k) for k in maps.kk_options]:
        target = maps.kk_options.get(key)
        if target:
            kinky[str(label).lower()] = [str(target[0]), str(target[1])]
    return {"kategorien": list(CATEGORY_ORDER), "kategorie_alias": dict(CATEGORY_ALIASES),
            "felder": [label for label, _ in FIELDS.values()], "kinky": kinky}


# ------------------------------------------------------------------ webhook
def async_register(hass: HomeAssistant, entry: P6CompanionConfigEntry) -> None:
    webhook.async_register(hass, DOMAIN, "P6 Companion", entry.data[CONF_WEBHOOK_ID], _handle,
                           allowed_methods=["POST"])
    entry.async_on_unload(lambda: webhook.async_unregister(hass, entry.data[CONF_WEBHOOK_ID]))


def _entry_for(hass: HomeAssistant, webhook_id: str) -> P6CompanionConfigEntry | None:
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        if entry.data.get(CONF_WEBHOOK_ID) == webhook_id:
            return entry
    return None


async def _handle(hass: HomeAssistant, webhook_id: str, request: web.Request) -> web.Response:
    entry = _entry_for(hass, webhook_id)
    if entry is None:
        return web.json_response({"error": "unknown"}, status=HTTPStatus.NOT_FOUND)
    if (request.content_length or 0) > MAX_BODY:
        return web.json_response({"error": "too large"}, status=HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
    key = entry.data[CONF_KEY]
    try:
        p = decrypt(key, await request.json())
    except ValueError:
        _LOGGER.warning("P6 Companion: data with a wrong key – is the address in the script up to date?")
        return web.json_response({"error": "key"}, status=HTTPStatus.FORBIDDEN)
    if p.get("format") != FORMAT or p.get("v") != 1:
        return web.json_response({"error": "format"}, status=HTTPStatus.BAD_REQUEST)
    coordinator = entry.runtime_data
    coordinator.note_user_agent(p.get("ua"))
    kind = p.get("kind")
    try:
        if kind == "status":
            urls = [str(u) for u in (p.get("urls") or [])][:50]
            ans: dict[str, Any] = {"results": {u: _state(coordinator, u) for u in urls}}
        elif kind == "set":
            ans = {"result": await _set(coordinator, p)}
        elif kind == "search":
            ans = {"result": _search(hass, entry, p)}
        elif kind == "texts_get":
            ans = await hass.async_add_executor_job(_texts_get, coordinator.maps.base)
            ans["schema"] = schema(coordinator)
        elif kind == "texts_put":
            stand = await hass.async_add_executor_job(_texts_put, coordinator.maps.base, p)
            await coordinator.async_reload_mappings()
            ans = {"stand": stand}
        else:
            return web.json_response(encrypt(key, {"error": "kind"}), status=HTTPStatus.BAD_REQUEST)
    except (ValueError, yaml.YAMLError) as err:
        return web.json_response(encrypt(key, {"error": str(err)[:200]}), status=HTTPStatus.BAD_REQUEST)
    return web.json_response(encrypt(key, {"ok": True, **ans}))
