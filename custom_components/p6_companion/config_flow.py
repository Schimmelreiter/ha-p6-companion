"""Config flow: one hub, options, and searches as subentries."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryData,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    ConfigEntrySelector,
    ConfigEntrySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from . import cookies
from .migrate import KEY as TAKEOVER_KEY, takeover_candidates
from .const import (
    COOKIE_SITES,
    OPT_USER_AGENT,
    CONF_LAT,
    CONF_LON,
    CONF_MAX_KM,
    CONF_SITE,
    CONF_URL,
    DEFAULT_MAX_KM,
    DEFAULTS,
    DOMAIN,
    EXTRA_HIDEABLE,
    GENDERS,
    NAME,
    OPT_FLARESOLVERR,
    OPT_FIGUR,
    OPT_GEWICHTUNG,
    OPT_GENDER,
    OPT_VORLIEBEN,
    OPT_HIDDEN_CATS,
    OPT_HIDDEN_FIELDS,
    OPT_HIDDEN_ITEMS,
    OPT_REFRESH,
    OPT_GRACE,
    OPT_SCAN_INTERVAL,
    OPT_TG_CHAT,
    OPT_TG_ENTRY,
    SITE_NAMES,
    SITES,
    SUBENTRY_SEARCH,
)
from .figur import DEFAULT_RANGES, LEVELS, UNUSED
from .mapping import Replacements
from .ranking import WEIGHT_LISTS
from .schema import CATEGORY_ORDER, FIELDS, SIXPROFIS_CATALOG, category_rank
from .sites import erobella, eronity, kaufmich, kinky, ladies, sixprofis

HOSTS = {"6profis": sixprofis.HOSTS, "kaufmich": kaufmich.HOSTS, "kinky": kinky.HOSTS, "ladies": ladies.HOSTS, "erobella": erobella.HOSTS, "eronity": eronity.HOSTS}


def _num(lo: float, hi: float, step: float | str = 1, unit: str | None = None) -> NumberSelector:
    cfg = NumberSelectorConfig(min=lo, max=hi, step=step, mode=NumberSelectorMode.BOX)
    if unit:
        cfg["unit_of_measurement"] = unit
    return NumberSelector(cfg)


class P6CompanionConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        candidates = await takeover_candidates(self.hass)
        if user_input is not None:
            old_id = user_input.get(TAKEOVER_KEY) or ""
            old = self.hass.config_entries.async_get_entry(old_id) if old_id in candidates else None
            if old is None:
                return self.async_create_entry(title=NAME, data={}, options=dict(DEFAULTS))
            return self.async_create_entry(
                title=NAME, data={TAKEOVER_KEY: old.entry_id}, options={**DEFAULTS, **old.options},
                subentries=[ConfigSubentryData(data=dict(s.data), subentry_type=s.subentry_type, title=s.title,
                                               unique_id=s.unique_id) for s in old.subentries.values()])
        if not candidates:
            return self.async_show_form(step_id="user")
        options = [SelectOptionDict(value="", label="—")] + [
            SelectOptionDict(value=eid, label=label) for eid, label in candidates.items()]
        return self.async_show_form(step_id="user", data_schema=vol.Schema({
            vol.Optional(TAKEOVER_KEY, default=""): SelectSelector(SelectSelectorConfig(options=options))}))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return P6CompanionOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(cls, config_entry: ConfigEntry) -> dict[str, type[ConfigSubentryFlow]]:
        return {SUBENTRY_SEARCH: SearchSubentryFlow}


def _both(display: str, canon: str) -> str:
    return display if display == canon else f"{display} ({canon})"


class P6CompanionOptionsFlow(OptionsFlow):
    """Step 1: general settings and hidden categories. Step 2: single entries per category."""

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}

    def _ctx(self) -> tuple[Any, Replacements]:
        coordinator = getattr(self.config_entry, "runtime_data", None)
        return coordinator, (coordinator.maps.replace if coordinator else Replacements())

    def _universe(self) -> dict[str, list[str]]:
        coordinator, _ = self._ctx()
        if coordinator:
            return coordinator.item_universe()
        return {c: sorted(i, key=str.lower) for c, i in SIXPROFIS_CATALOG.items()}

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            user_input = dict(user_input)
            coordinator, _ = self._ctx()
            for site in COOKIE_SITES:  # never kept in the options: parsed and put into the database
                text = (user_input.pop(f"cookies_{site}", None) or "").strip()
                if not text:
                    continue
                try:
                    jar = cookies.for_site(cookies.parse(text, cookies.SITE_DOMAINS[site][0]), site)
                except (ValueError, TypeError, KeyError):
                    jar = []
                if not jar:
                    errors[f"cookies_{site}"] = "cookies_ungueltig"
                elif coordinator is not None:
                    coordinator.set_cookies(site, jar)
        if user_input is not None and not errors:
            data = {**DEFAULTS, **self.config_entry.options, **user_input}
            data.pop("retention_days", None)  # replaced by the grace period
            for key in (OPT_SCAN_INTERVAL, OPT_GRACE, OPT_VORLIEBEN, *OPT_REFRESH.values()):
                data[key] = int(data[key])
            data[OPT_FLARESOLVERR] = (data.get(OPT_FLARESOLVERR) or "").strip()
            data[OPT_USER_AGENT] = (data.get(OPT_USER_AGENT) or "").strip()
            data[OPT_TG_ENTRY] = user_input.get(OPT_TG_ENTRY) or ""
            data[OPT_TG_CHAT] = int(user_input.get(OPT_TG_CHAT) or 0)
            self._data = data
            return await self.async_step_vorlieben()

        opts = {**DEFAULTS, **self.config_entry.options}
        coordinator, repl = self._ctx()
        field_opts = [
            SelectOptionDict(value=k, label=repl.felder.get(label, label))
            for k, (label, _) in FIELDS.items() if k != "geschlecht"
        ]
        field_opts += [SelectOptionDict(value=k, label=v) for k, v in EXTRA_HIDEABLE.items()]
        cats = sorted(set(CATEGORY_ORDER) | set(self._universe()), key=category_rank)
        cat_opts = [SelectOptionDict(value=c, label=_both(repl.category(c), c)) for c in cats]

        schema = vol.Schema({
            vol.Required(OPT_GENDER, default=opts[OPT_GENDER]): SelectSelector(
                SelectSelectorConfig(options=GENDERS, mode=SelectSelectorMode.DROPDOWN)
            ),
            vol.Required(OPT_VORLIEBEN, default=opts[OPT_VORLIEBEN]): _num(2, 20, 2),
            vol.Required(OPT_SCAN_INTERVAL, default=opts[OPT_SCAN_INTERVAL]): _num(10, 1440, 5, "min"),
            vol.Required("refresh_6profis", default=opts["refresh_6profis"]): _num(1, 168, 1, "h"),
            vol.Required("refresh_kaufmich", default=opts["refresh_kaufmich"]): _num(1, 168, 1, "h"),
            vol.Required("refresh_kinky", default=opts["refresh_kinky"]): _num(1, 168, 1, "h"),
            vol.Required("refresh_ladies", default=opts["refresh_ladies"]): _num(1, 168, 1, "h"),
            vol.Required("refresh_erobella", default=opts["refresh_erobella"]): _num(1, 168, 1, "h"),
            vol.Required(OPT_GRACE, default=opts[OPT_GRACE]): _num(0, 60, 1, "d"),
            vol.Optional(OPT_FLARESOLVERR, description={"suggested_value": opts[OPT_FLARESOLVERR]}): TextSelector(
                TextSelectorConfig(type=TextSelectorType.URL)
            ),
            vol.Optional(OPT_HIDDEN_FIELDS, default=opts[OPT_HIDDEN_FIELDS]): SelectSelector(
                SelectSelectorConfig(options=field_opts, multiple=True, mode=SelectSelectorMode.LIST)
            ),
            vol.Optional(OPT_HIDDEN_CATS, default=opts[OPT_HIDDEN_CATS]): SelectSelector(
                SelectSelectorConfig(options=cat_opts, multiple=True, mode=SelectSelectorMode.LIST)
            ),
            vol.Optional(
                OPT_TG_ENTRY, description={"suggested_value": opts[OPT_TG_ENTRY] or None}
            ): ConfigEntrySelector(ConfigEntrySelectorConfig(integration="telegram_bot")),
            vol.Optional(OPT_TG_CHAT, description={"suggested_value": opts[OPT_TG_CHAT] or None}): _num(
                -(10**13), 10**13, 1
            ),
            vol.Optional(OPT_USER_AGENT, description={"suggested_value": opts.get(OPT_USER_AGENT) or None}): TextSelector(),
            **{vol.Optional(f"cookies_{site}"): TextSelector(TextSelectorConfig(multiline=True)) for site in COOKIE_SITES},
        })
        from .skript import CONF_WEBHOOK_ID, script_address

        address = script_address(self.hass, self.config_entry) if self.config_entry.data.get(CONF_WEBHOOK_ID) else "–"
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors,
                                    description_placeholders={"skript_adresse": address})

    async def async_step_vorlieben(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        _, repl = self._ctx()
        hidden_cats = set(self._data.get(OPT_HIDDEN_CATS) or [])
        cats = [c for c in self._universe() if c not in hidden_cats and c not in repl.kategorien_ausblenden]
        universe = self._universe()
        labels = {c: _both(repl.category(c), c) for c in cats}
        if user_input is not None:
            # entries of hidden categories are dropped (the category takes precedence)
            items = [
                f"{c}|{i}" for c in cats for i in (user_input.get(labels[c]) or []) if i in universe[c]
            ]
            self._data[OPT_HIDDEN_ITEMS] = items
            return await self.async_step_figur()
        current = set(self._data.get(OPT_HIDDEN_ITEMS) or [])
        coordinator, _ = self._ctx()
        if coordinator:
            current = {coordinator.norm_item(i) for i in current}
        fields: dict[Any, Any] = {}
        for c in cats:
            items = sorted(universe[c], key=lambda i: repl.item(i).lower())
            options = [SelectOptionDict(value=i, label=_both(repl.item(i), i)) for i in items]
            default = [i for i in items if f"{c}|{i}" in current]
            fields[vol.Optional(labels[c], default=default)] = SelectSelector(
                SelectSelectorConfig(options=options, multiple=True, mode=SelectSelectorMode.DROPDOWN)
            )
        return self.async_show_form(step_id="vorlieben", data_schema=vol.Schema(fields))

    @staticmethod
    def _figur_fields() -> list[tuple[str, str, int]]:
        """(field name, level, index in the range list)"""
        out = []
        for level in LEVELS:
            for idx, part in enumerate(("BMI von", "BMI bis", "Konfektion von", "Konfektion bis")):
                if (level, "konfektion") in UNUSED and idx >= 2:
                    continue
                out.append((f"{level}: {part}", level, idx))
        return out

    async def async_step_figur(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        current = {**DEFAULT_RANGES, **(self._data.get(OPT_FIGUR) or self.config_entry.options.get(OPT_FIGUR) or {})}
        if user_input is not None:
            ranges = {lv: [None, None, None, None] for lv in LEVELS}
            for name, level, idx in self._figur_fields():
                value = user_input.get(name)
                ranges[level][idx] = float(value) if value not in (None, "") else None
            self._data[OPT_FIGUR] = ranges
            return await self.async_step_gewichtung()
        fields: dict[Any, Any] = {}
        for name, level, idx in self._figur_fields():
            value = current[level][idx]
            bmi = idx < 2
            fields[vol.Optional(name, description={"suggested_value": value})] = _num(
                0 if bmi else 20, 60 if bmi else 70, 0.1 if bmi else 1
            )
        return self.async_show_form(step_id="figur", data_schema=vol.Schema(fields))


    async def async_step_gewichtung(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """2.14: features that count double/triple, and features whose absence costs double/triple."""
        current = self._data.get(OPT_GEWICHTUNG) or self.config_entry.options.get(OPT_GEWICHTUNG) or {}
        if user_input is not None:
            self._data[OPT_GEWICHTUNG] = {k: list(user_input.get(k) or []) for k in WEIGHT_LISTS}
            return self.async_create_entry(data=self._data)
        coordinator, _ = self._ctx()
        pairs = coordinator.weight_options() if coordinator else []
        known = {v for v, _ in pairs}
        for k in WEIGHT_LISTS:  # keep chosen features that the current data does not show
            for feat in current.get(k) or []:
                if feat not in known:
                    known.add(feat)
                    pairs.append((feat, coordinator.feature_label(feat) if coordinator else feat))
        options = [SelectOptionDict(value=v, label=label) for v, label in pairs]
        fields = {
            vol.Optional(k, default=list(current.get(k) or [])): SelectSelector(
                SelectSelectorConfig(options=options, multiple=True, mode=SelectSelectorMode.DROPDOWN)
            )
            for k in WEIGHT_LISTS
        }
        return self.async_show_form(step_id="gewichtung", data_schema=vol.Schema(fields))


class SearchSubentryFlow(ConfigSubentryFlow):
    """Add or change a search (search URL or club page)."""

    def _schema(self, d: dict[str, Any]) -> vol.Schema:
        return vol.Schema({
            vol.Required(CONF_SITE, default=d.get(CONF_SITE, "6profis")): SelectSelector(
                SelectSelectorConfig(options=[SelectOptionDict(value=s, label=SITE_NAMES[s]) for s in SITES], mode=SelectSelectorMode.LIST)
            ),
            vol.Required("name", default=d.get("name", "")): TextSelector(),
            vol.Required(CONF_URL, default=d.get(CONF_URL, "")): TextSelector(TextSelectorConfig(type=TextSelectorType.URL)),
            vol.Required(CONF_MAX_KM, default=d.get(CONF_MAX_KM, DEFAULT_MAX_KM)): _num(0, 1000, 5, "km"),
            vol.Optional(CONF_LAT, description={"suggested_value": d.get(CONF_LAT)}): _num(-90, 90, "any"),
            vol.Optional(CONF_LON, description={"suggested_value": d.get(CONF_LON)}): _num(-180, 180, "any"),
        })

    async def _validate(self, user_input: dict[str, Any]) -> dict[str, str]:
        url = user_input[CONF_URL].strip()
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return {CONF_URL: "invalid_url"}
        if parsed.hostname in HOSTS[user_input[CONF_SITE]]:
            return {}
        if user_input[CONF_SITE] != "6profis":
            return {CONF_URL: "wrong_site"}
        # house site (own domain or *.6profis.de): its canonical address must point to 6profis.de
        coordinator = getattr(self._get_entry(), "runtime_data", None)
        if coordinator is None:
            return {} if parsed.hostname.endswith(".6profis.de") else {CONF_URL: "no_house_site"}
        try:
            html = await coordinator.fetcher.get_text("6profis", url)
        except Exception:  # noqa: BLE001
            return {CONF_URL: "cannot_fetch"}
        if not sixprofis.is_house_page(html):
            return {CONF_URL: "no_house_site"}
        if not sixprofis.parse_house_tiles(html, url):
            return {CONF_URL: "no_tiles"}
        return {}

    def _data(self, user_input: dict[str, Any]) -> dict[str, Any]:
        data = {
            CONF_SITE: user_input[CONF_SITE],
            CONF_URL: user_input[CONF_URL].strip(),
            CONF_MAX_KM: float(user_input.get(CONF_MAX_KM) or 0),
        }
        if user_input.get(CONF_LAT) is not None and user_input.get(CONF_LON) is not None:
            data[CONF_LAT] = float(user_input[CONF_LAT])
            data[CONF_LON] = float(user_input[CONF_LON])
        return data

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = await self._validate(user_input)
            if not errors:
                return self.async_create_entry(title=user_input["name"].strip(), data=self._data(user_input))
        return self.async_show_form(step_id="user", data_schema=self._schema(user_input or {}), errors=errors)

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        sub = self._get_reconfigure_subentry()
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = await self._validate(user_input)
            if not errors:
                return self.async_update_and_abort(
                    self._get_entry(), sub, title=user_input["name"].strip(), data=self._data(user_input)
                )
        current = {**sub.data, "name": sub.title}
        return self.async_show_form(step_id="reconfigure", data_schema=self._schema(user_input or current), errors=errors)
