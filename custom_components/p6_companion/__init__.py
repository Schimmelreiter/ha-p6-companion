"""P6 Companion: watches searches on 6profis.de, kaufmich.com, kinky.nl, ladies.de, erobella.com and eroNity."""

from __future__ import annotations

import logging

from aiohttp import web
import voluptuous as vol

from homeassistant.components.http import HomeAssistantView
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv, device_registry as dr, entity_registry as er
from homeassistant.helpers.http import KEY_HASS
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import P6CompanionCoordinator
from .entity import hub_device
from .migrate import async_takeover
from .skript import async_register as async_register_script, ensure_secret
from .telegram import Menue

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.SENSOR, Platform.SWITCH, Platform.DATE, Platform.SELECT, Platform.NUMBER, Platform.BUTTON]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type P6CompanionConfigEntry = ConfigEntry[P6CompanionCoordinator]


def _coordinators(hass: HomeAssistant) -> list[P6CompanionCoordinator]:
    return [e.runtime_data for e in hass.config_entries.async_loaded_entries(DOMAIN)]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    if hass.http is not None:
        hass.http.register_view(ImageView())
        await _register_icons(hass)

    async def reload_mappings(call: ServiceCall) -> None:
        for c in _coordinators(hass):
            await c.async_reload_mappings()

    async def refresh(call: ServiceCall) -> None:
        for c in _coordinators(hass):
            await c.async_request_refresh()

    async def export_values(call: ServiceCall) -> None:
        for c in _coordinators(hass):
            await c.async_export_values()

    async def set_comment(call: ServiceCall) -> None:
        uid = call.data["uid"]
        for c in _coordinators(hass):
            if await c.async_set_comment(uid, call.data.get("kommentar") or ""):
                return
        raise ServiceValidationError(f"Unbekanntes Model {uid}")

    async def haus_besuch(call: ServiceCall) -> None:
        haus = call.data["haus"]
        if haus.startswith("zone.") and (st := hass.states.get(haus)):
            haus = st.name
        tag = call.data.get("datum") or dt_util.now().date()
        menues = [m for c in _coordinators(hass) if (m := getattr(c, "menue", None)) and m.active]
        if not menues:
            raise ServiceValidationError("Kein Telegram-Chat eingestellt")
        try:
            await menues[0].haus.starten(haus, call.data["minuten"], tag, call.data["test"])
        except ValueError as err:
            raise ServiceValidationError(str(err)) from err

    hass.services.async_register(DOMAIN, "haus_besuch", haus_besuch, schema=vol.Schema({
        vol.Required("haus"): cv.string, vol.Optional("minuten", default=60): vol.All(vol.Coerce(int), vol.Range(min=1)),
        vol.Optional("datum"): cv.date, vol.Optional("test", default=False): cv.boolean}))
    hass.services.async_register(DOMAIN, "set_comment", set_comment, schema=vol.Schema(
        {vol.Required("uid"): cv.string, vol.Optional("kommentar", default=""): cv.string}))

    async def gleiches_model(call: ServiceCall) -> None:
        """2.11: join two ads of the same model by hand (also with different names); wie "" = automatic again,
        "eigenstaendig" = never joined automatically."""
        uid, wie = call.data["uid"].strip().upper(), call.data.get("wie", "").strip()
        wie = "eigenstaendig" if wie.lower() in ("eigenstaendig", "eigenständig") else wie.upper()
        for c in _coordinators(hass):
            if uid in c.models:
                if wie not in ("", "eigenstaendig") and wie not in c.models:
                    raise ServiceValidationError(f"Unbekanntes Model {wie}")
                await c.async_set_same(uid, wie)
                return
        raise ServiceValidationError(f"Unbekanntes Model {uid}")

    hass.services.async_register(DOMAIN, "gleiches_model", gleiches_model, schema=vol.Schema(
        {vol.Required("uid"): cv.string, vol.Optional("wie", default=""): cv.string}))
    async def add_model(call: ServiceCall) -> ServiceResponse:
        cs = _coordinators(hass)
        if not cs:
            raise ServiceValidationError("P6 Companion ist nicht eingerichtet")
        d = call.data
        try:
            uid = await cs[0].async_add_model(
                d["name"], d.get("url") or None, d.get("haus") or None, d["status"],
                d["datum"].isoformat() if d.get("datum") else None, d.get("kommentar") or None, d.get("bilder") or None)
        except ValueError as err:
            raise ServiceValidationError(str(err)) from err
        return {"uid": uid}

    hass.services.async_register(DOMAIN, "add_model", add_model, schema=vol.Schema({
        vol.Required("name"): cv.string, vol.Optional("url"): cv.string, vol.Optional("haus"): cv.string,
        vol.Optional("status", default="interessant"): vol.In(["interessant", "besucht"]), vol.Optional("datum"): cv.date,
        vol.Optional("kommentar"): cv.string, vol.Optional("bilder"): cv.string}), supports_response=SupportsResponse.OPTIONAL)
    hass.services.async_register(DOMAIN, "reload_mappings", reload_mappings)
    hass.services.async_register(DOMAIN, "export_values", export_values)
    hass.services.async_register(DOMAIN, "refresh", refresh)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: P6CompanionConfigEntry) -> bool:
    await async_takeover(hass, entry)
    coordinator = P6CompanionCoordinator(hass, entry)
    await coordinator.async_load()
    entry.runtime_data = coordinator
    reg, info = dr.async_get(hass), hub_device(entry)
    if hasattr(reg, "async_get_or_create_from_info"):
        # 2.12.6: device infos are dataclasses since Home Assistant 2026.12 (unpacking stops working in 2027.12)
        hub = reg.async_get_or_create_from_info(config_entry_id=entry.entry_id, device_info=info)
    else:
        hub = reg.async_get_or_create(config_entry_id=entry.entry_id, **info)
    coordinator.hub_device_id = hub.id
    _remove_obsolete_entities(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    ensure_secret(hass, entry)  # before the update listener: creating the secret must not reload
    async_register_script(hass, entry)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    menue = Menue(hass, coordinator)
    coordinator.menue = menue
    if menue.active:
        for unsub in menue.async_start():
            entry.async_on_unload(unsub)
    # The first run can take several minutes (polite request spacing) -> do not block startup.
    entry.async_create_background_task(hass, coordinator.async_refresh(), f"{DOMAIN}_first_refresh")
    return True


FRONTEND_FILES = ("p6-icons.js", "p6-companion-card.js")


async def _register_icons(hass: HomeAssistant) -> None:
    """Frontend modules: icon set (p6:figur, …) and the dashboard card custom:p6-companion-card."""
    from pathlib import Path

    try:
        from homeassistant.components.frontend import add_extra_js_url
    except ImportError:  # frontend package missing (tests)
        return
    from homeassistant.components.http import StaticPathConfig

    folder = Path(__file__).parent / "frontend"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(f"/p6_companion/{name}", str(folder / name), True) for name in FRONTEND_FILES]
    )
    for name in FRONTEND_FILES:
        version = (await hass.async_add_executor_job((folder / name).stat)).st_mtime_ns
        try:
            add_extra_js_url(hass, f"/p6_companion/{name}?v={version}")
        except KeyError:  # frontend not loaded (e.g. tests)
            _LOGGER.debug("Frontend nicht geladen – %s nicht angemeldet", name)


OBSOLETE = (
    ("select", "filter_geschlecht"), ("switch", "filter_pflicht_geschlecht"), ("switch", "filter_pflicht_vorlieben"),
    ("select", "filter_figur"), ("number", "filter_konfektion_min"), ("number", "filter_konfektion_max"),
    ("switch", "filter_pflicht_konfektion"), ("select", "filter_haarlaenge"),
    ("switch", "filter_nur_interessant"),  # 2.9.0: replaced by filter_auch_uninteressant
)


def _remove_obsolete_entities(hass: HomeAssistant, entry: P6CompanionConfigEntry) -> None:
    reg = er.async_get(hass)
    count = entry.runtime_data.vorlieben_count
    unused = [("select", f"filter_vorliebe_{i}") for i in range(count + 1, 21)]
    unused += [("switch", f"filter_pflicht_vorliebe_{i}") for i in range(count + 1, 21)]
    for platform, key in (*OBSOLETE, *unused):
        eid = reg.async_get_entity_id(platform, DOMAIN, f"{entry.entry_id}_{key}")
        if eid:
            reg.async_remove(eid)


async def async_unload_entry(hass: HomeAssistant, entry: P6CompanionConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        await entry.runtime_data.async_shutdown()
    return ok


async def _async_reload(hass: HomeAssistant, entry: P6CompanionConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


class ImageView(HomeAssistantView):
    """Serves model photos (signed URLs, cached on disk)."""

    url = "/api/p6_companion/bild/{uid}/{idx}"
    name = "api:p6_companion:bild"
    requires_auth = False

    async def get(self, request: web.Request, uid: str, idx: str) -> web.Response:
        hass: HomeAssistant = request.app[KEY_HASS]
        try:
            index = int(idx)
        except ValueError:
            return web.Response(status=404)
        for c in _coordinators(hass):
            if uid not in c.models or request.query.get("s") != c.image_sig(uid, index):
                continue
            try:
                result = await c.async_image(uid, index)
            except Exception as err:  # noqa: BLE001
                _LOGGER.debug("Bild %s/%s: %s", uid, index, err)
                result = None
            if result is None:
                return web.Response(status=404)
            data, ctype = result
            return web.Response(body=data, content_type=ctype.split(";")[0],
                                headers={"Cache-Control": "private, max-age=86400"})
        return web.Response(status=404)
