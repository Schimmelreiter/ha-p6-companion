"""Sensors: hub (selection, visited, counts), searches, models (profile, status)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import MATCH_ALL
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from . import cookies
from .const import COOKIE_SITES, DOMAIN, SITE_NAMES, STATUS_KEPT, STATUS_LISTED, STATUS_PERMANENT
from .coordinator import P6CompanionCoordinator
from .entity import HubEntity, ModelEntity, hub_device, search_device, setup_model_platform
from .filters import FILTER_ORDER, FILTER_ROWS
from .ranking import CRITERIA

# keys of model entities (platform, key) -> used to resolve entity ids for the dashboard
MODEL_ENTITY_KEYS = {
    "profil": "sensor", "status": "sensor", "interessant": "switch",
    "besucht": "switch", "besucht_am": "date", "uninteressant": "switch", "gleich_wie": "select",
}


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    coordinator: P6CompanionCoordinator = entry.runtime_data
    add([SelectionSensor(coordinator), VisitedSensor(coordinator), ListedSensor(coordinator),
         *[LoginSensor(coordinator, site) for site in COOKIE_SITES]])
    for sub_id in coordinator.searches():
        add([SearchHitsSensor(coordinator, sub_id), SearchNewSensor(coordinator, sub_id),
             SearchLastSensor(coordinator, sub_id)], config_subentry_id=sub_id)
    setup_model_platform(
        hass, entry, add, lambda c, uid: [ProfileSensor(c, uid), StatusSensor(c, uid)]
    )


CARD_TEXTS = ("status.besucht", "status.besucht_am")


def card_texts(coordinator: P6CompanionCoordinator) -> dict[str, str]:
    """Texts the dashboard card shows (texte.yaml)."""
    return {k: coordinator.maps.texte(k) for k in CARD_TEXTS}


def model_entity_ids(hass: HomeAssistant, coordinator: P6CompanionCoordinator, uid: str) -> dict[str, str | None]:
    reg = er.async_get(hass)
    base = coordinator.config_entry.entry_id
    return {
        key: reg.async_get_entity_id(platform, DOMAIN, f"{base}_{uid}_{key}")
        for key, platform in MODEL_ENTITY_KEYS.items()
    }


# ----------------------------------------------------------------------- hub
class SelectionSensor(HubEntity, SensorEntity):
    """The cards to show (exact matches first, then best partial matches)."""

    _attr_icon = "p6:figur"
    _unrecorded_attributes = frozenset({MATCH_ALL})

    def __init__(self, coordinator: P6CompanionCoordinator) -> None:
        super().__init__(coordinator, "auswahl", hub_device(coordinator.config_entry))

    @property
    def native_value(self) -> int:
        return len(self.coordinator.selection)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        reg = er.async_get(self.hass)
        base = self.coordinator.config_entry.entry_id
        repl = self.coordinator.maps.replace
        felder = repl.felder
        filt = self.coordinator.filters

        def missing_label(crit: str) -> str:
            if crit.startswith("vorliebe_"):
                want = str(filt.get(crit) or "")
                return repl.item(want.split("|", 1)[-1]) if "|" in want else f"Vorliebe {crit[9:]}"
            label = CRITERIA[crit][0]
            return felder.get(label, label)

        cards = []
        for m in self.coordinator.selection:
            ids = model_entity_ids(self.hass, self.coordinator, m.uid)
            cards.append({
                "uid": m.uid,
                **ids,
                "bilder": self.coordinator.view(self.coordinator.models[m.uid]).get("bilder") or [],
                "exakt": m.exact,
                "treffer": "alle Kriterien" if m.exact else f"{m.hits} von {m.total} Kriterien",
                "fehlt": ", ".join(missing_label(x) for x in m.missing if x not in m.tabus),
                "tabu": ", ".join(missing_label(x) for x in m.tabus),
                "punkte": m.score,
                # 2.14: weighted features she has / lacks (options "Gewichtung")
                "plus": ", ".join(self.coordinator.feature_label(x) for x in m.plus),
                "minus": ", ".join(self.coordinator.feature_label(x) for x in m.minus),
            })
        filters = []
        for platform, key in FILTER_ORDER:
            eid = reg.async_get_entity_id(platform, DOMAIN, f"{base}_filter_{key}")
            if eid:
                filters.append(eid)
        rows = []
        for row in FILTER_ROWS:
            cells = []
            for platform, key, label in row:
                if not platform:
                    cells.append({"leer": True, "schloss": False})
                    continue
                eid = reg.async_get_entity_id(platform, DOMAIN, f"{base}_filter_{key}")
                if eid:
                    cells.append({"entity": eid, "name": felder.get(label, label), "schloss": not label, "leer": False})
            if any("entity" in c for c in cells):
                rows.append(cells)
        return {
            "karten": cards,
            "filter": filters,
            "filter_zeilen": rows,
            "exakt": sum(1 for m in self.coordinator.selection if m.exact),
            "texte": card_texts(self.coordinator),
        }


class VisitedSensor(HubEntity, SensorEntity):
    _attr_icon = "p6:besucht"
    _unrecorded_attributes = frozenset({MATCH_ALL})

    def __init__(self, coordinator: P6CompanionCoordinator) -> None:
        super().__init__(coordinator, "besucht_liste", hub_device(coordinator.config_entry))

    def _visited(self) -> list[dict[str, Any]]:
        # 2.11: another ad of the same model counts once (the shown one carries the marks)
        return [r for r in self.coordinator.models.values() if r.get("besucht") and not r.get("uninteressant") and not r.get("dublette_von")]

    def _marked(self) -> list[dict[str, Any]]:
        """Visited first (newest visit first), then "Interessant" (listed first, nearest first)."""
        c = self.coordinator
        visited = sorted(self._visited(), key=lambda r: r.get("besucht_am") or "", reverse=True)
        interesting = [r for r in c.models.values()
                       if r.get("interessant") and not r.get("besucht") and not r.get("uninteressant") and not r.get("dublette_von")]
        interesting.sort(key=lambda r: (c.view(r).get("status") != STATUS_LISTED, c.view(r).get("distanz") is None, c.view(r).get("distanz") or 0))
        return visited + interesting

    @property
    def native_value(self) -> int:
        return len(self._visited())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        c = self.coordinator
        return {"texte": card_texts(c), "models": [
            {"uid": r["uid"], "name": r.get("name"), "besucht_am": r.get("besucht_am"),
             "gruppe": "besucht" if r.get("besucht") else "interessant",
             "bilder": c.view(r).get("bilder") or [],
             **model_entity_ids(self.hass, c, r["uid"])}
            for r in self._marked()
        ]}


class ListedSensor(HubEntity, SensorEntity):
    _attr_icon = "mdi:account-multiple"
    _attr_native_unit_of_measurement = "Models"

    def __init__(self, coordinator: P6CompanionCoordinator) -> None:
        super().__init__(coordinator, "gelistet", hub_device(coordinator.config_entry))

    @property
    def native_value(self) -> int:
        return sum(1 for r in self.coordinator.models.values() if r.get("listed"))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        per_site: dict[str, int] = {}
        for r in self.coordinator.models.values():
            if r.get("listed"):
                per_site[SITE_NAMES[r["site"]]] = per_site.get(SITE_NAMES[r["site"]], 0) + 1
        return {
            "pro_seite": per_site,
            "gespeichert_gesamt": len(self.coordinator.models),
            "profile_ausstehend": sum(1 for r in self.coordinator.models.values() if r.get("listed") and not r.get("profile")),
            "abrufe_seit_start": self.coordinator.fetcher.requests,
        }


# ------------------------------------------------------------------ searches
class _SearchSensor(HubEntity, SensorEntity):
    def __init__(self, coordinator: P6CompanionCoordinator, sub_id: str, key: str) -> None:
        super().__init__(coordinator, key, search_device(coordinator.config_entry, sub_id))
        self.sub_id = sub_id
        self._attr_unique_id = f"{sub_id}_{key}"

    @property
    def state_info(self) -> dict[str, Any]:
        return self.coordinator.search_state.get(self.sub_id, {})


class SearchHitsSensor(_SearchSensor):
    _attr_icon = "mdi:magnify"
    _attr_native_unit_of_measurement = "Treffer"

    def __init__(self, coordinator: P6CompanionCoordinator, sub_id: str) -> None:
        super().__init__(coordinator, sub_id, "treffer")

    @property
    def native_value(self) -> int | None:
        return self.state_info.get("count")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        s = self.state_info
        return {"fehler": s.get("error"), "vollstaendig": s.get("complete"), "letzter_versuch": s.get("last_try")}


class SearchNewSensor(_SearchSensor):
    _attr_icon = "mdi:new-box"
    _attr_native_unit_of_measurement = "Models"

    def __init__(self, coordinator: P6CompanionCoordinator, sub_id: str) -> None:
        super().__init__(coordinator, sub_id, "neu")

    @property
    def native_value(self) -> int | None:
        return self.state_info.get("new")


class SearchLastSensor(_SearchSensor):
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: P6CompanionCoordinator, sub_id: str) -> None:
        super().__init__(coordinator, sub_id, "letzter_lauf")

    @property
    def native_value(self) -> datetime | None:
        return dt_util.parse_datetime(self.state_info.get("last_ok") or "") or None


# -------------------------------------------------------------------- models
class ProfileSensor(ModelEntity, SensorEntity):
    """All data of one model; state = period or listing status."""

    _attr_icon = "mdi:account-heart"
    _unrecorded_attributes = frozenset({MATCH_ALL})

    def __init__(self, coordinator: P6CompanionCoordinator, uid: str) -> None:
        super().__init__(coordinator, uid, "profil")

    def fingerprint(self):
        c, v = self.coordinator, self.coordinator.view(self.rec)
        return (c.card(self.uid), c.details(self.uid), c._md(self.uid, "card_html"), c._md(self.uid, "body_html"), v["status"], v.get("tage_verbleibend"), v["interessant"],
                v["besucht"], v.get("besucht_am"), v.get("kommentar"), v.get("anwesend"), v.get("url"), v.get("zeitraum"), v.get("distanz"))

    @property
    def native_value(self) -> str | None:
        if not self.available:
            return None
        view = self.coordinator.view(self.rec)
        return (view.get("zeitraum") or view["status"].replace("_", " "))[:250]

    @property
    def entity_picture(self) -> str | None:
        if not self.available:
            return None
        return self.coordinator.view(self.rec).get("bild")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        if not self.available:
            return {}
        c = self.coordinator
        view = c.view(self.rec)
        sedcard = {k: v for k, v in view["sedcard"].items() if k not in c.hidden_fields and k not in ("figur_hinweis", "figur_original")}
        vorlieben = c.relevant_vorlieben(view["vorlieben"])
        return {
            "uid": view["uid"],
            "name": view["name"],
            "seite": SITE_NAMES[view["site"]],
            "haus": view.get("haus"),
            "typ": view.get("typ"),
            "ort": view.get("ort"),
            "distanz": view.get("distanz"),
            "zeitraum": view.get("zeitraum"),
            "anwesend": view.get("anwesend"),
            "ende": view["ende"].isoformat() if view.get("ende") else None,
            "status": view["status"],
            "tage_verbleibend": view.get("tage_verbleibend"),
            "interessant": view["interessant"],
            "besucht": view["besucht"],
            "besucht_am": view.get("besucht_am"),
            "kommentar": view.get("kommentar"),
            **sedcard,
            "vorlieben": vorlieben,
            "bild": view.get("bild"),
            "bilder": view.get("bilder"),
            "url": view.get("url"),
            "details_geladen": view["details_geladen"],
            "karte": c.card(self.uid),
            "details": c.details(self.uid),
            # HTML for the own dashboard card (photos come as slideshow)
            "karte_html": c._md(self.uid, "card_html"),
            "kopf_html": c._md(self.uid, "head_html"),
            "details_html": c._md(self.uid, "body_html"),
        }


class StatusSensor(ModelEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [STATUS_LISTED, STATUS_KEPT, STATUS_PERMANENT]
    _attr_icon = "mdi:clipboard-text-clock-outline"

    def __init__(self, coordinator: P6CompanionCoordinator, uid: str) -> None:
        super().__init__(coordinator, uid, "status")

    def fingerprint(self):
        v = self.coordinator.view(self.rec)
        return (v["status"], v.get("tage_verbleibend"))

    @property
    def native_value(self) -> str | None:
        if not self.available:
            return None
        return self.coordinator.view(self.rec)["status"]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        if not self.available:
            return {}
        return {"tage_verbleibend": self.coordinator.view(self.rec).get("tage_verbleibend")}


class LoginSensor(HubEntity, SensorEntity):
    """Login cookies of a site: none, entered, logged in, expired (names and dates only, never values)."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["keine", "eingetragen", "angemeldet", "abgelaufen"]
    _attr_icon = "mdi:cookie-lock-outline"

    def __init__(self, coordinator: P6CompanionCoordinator, site: str) -> None:
        super().__init__(coordinator, f"anmeldung_{site}", hub_device(coordinator.config_entry))
        self.site = site
        self._attr_translation_placeholders = {"seite": SITE_NAMES.get(site, site)}

    @property
    def native_value(self) -> str:
        jar = (self.coordinator.db.get("cookies") or {}).get(self.site) or []
        if not jar:
            return "keine"
        info = cookies.summary(jar)
        if not info["anzahl"]:
            return "abgelaufen"
        login = self.coordinator.fetcher.login.get(self.site)
        if login is None:
            return "eingetragen"
        return "angemeldet" if login["ok"] else "abgelaufen"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        jar = (self.coordinator.db.get("cookies") or {}).get(self.site) or []
        info = cookies.summary(jar)
        status = (self.coordinator.db.get("cookie_status") or {}).get(self.site) or {}
        login = self.coordinator.fetcher.login.get(self.site)
        ts = lambda t: dt_util.utc_from_timestamp(t).isoformat() if t else None  # noqa: E731
        return {"cookies": info["anzahl"], "laeuft_ab": ts(info["laeuft_ab"]), "zuletzt_erneuert": status.get("erneuert"),
                "zuletzt_geprueft": ts(login["at"]) if login else None}
