"""Filter selects (options filled from the data; display names with replacements)."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import SITE_NAMES
from .coordinator import P6CompanionCoordinator
from .entity import HubEntity, filter_device
from .filters import CUPS, SELECT_FILTERS, SORT_LABELS, default, enabled
from .figur import LEVELS
from .ranking import ANY, STUFEN

ANY_LABEL = "egal"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    coordinator: P6CompanionCoordinator = entry.runtime_data
    add([FilterSelect(coordinator, key) for key in SELECT_FILTERS if enabled(key, coordinator.vorlieben_count)])


class FilterSelect(HubEntity, SelectEntity, RestoreEntity):
    """Stores the canonical value, shows display text."""

    _attr_icon = "p6:scan"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: P6CompanionCoordinator, key: str) -> None:
        super().__init__(coordinator, f"filter_{key}", filter_device(coordinator.config_entry))
        self.key = key
        self.source = SELECT_FILTERS[key]
        self._value = default(key)

    def _pairs(self) -> list[tuple[str, str]]:
        """[(canonical, display)]"""
        c = self.coordinator
        if self.source == "@sort":
            return list(SORT_LABELS.items())
        if self.source == "@cups":
            pairs = [(x, f"ab {x}") for x in CUPS]
        elif self.source == "@figur":
            pairs = [(x, x) for x in LEVELS]
        elif self.source == "@haarlaenge":
            pairs = [(x, c.maps.replace.value(x)) for x in STUFEN["haarlaenge"]]
        elif self.source == "@sites":
            pairs = list(SITE_NAMES.items())
        elif self.source == "@vorlieben":
            pairs = c.vorlieben_values()
        else:
            pairs = [(v, c.maps.replace.value(v)) for v in c.option_values(self.source)]
        pairs = [(ANY, ANY_LABEL)] + pairs
        if self._value not in {p[0] for p in pairs}:
            pairs.append((self._value, self._display_unknown(self._value)))
        return pairs

    def _display_unknown(self, value: str) -> str:
        if "|" in value:
            cat, item = value.split("|", 1)
            repl = self.coordinator.maps.replace
            return f"{repl.item(item)} ({repl.category(cat)})"
        return value

    @property
    def options(self) -> list[str]:
        seen, out = set(), []
        for _, label in self._pairs():
            while label in seen:
                label += " "
            seen.add(label)
            out.append(label)
        return out

    @property
    def current_option(self) -> str | None:
        for (canon, _), label in zip(self._pairs(), self.options, strict=False):
            if canon == self._value:
                return label
        return ANY_LABEL

    async def async_select_option(self, option: str) -> None:
        for (canon, _), label in zip(self._pairs(), self.options, strict=False):
            if label == option:
                self._value = canon
                break
        self.coordinator.set_filter(self.key, self._value)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last and last.attributes.get("wert") is not None:
            self._value = last.attributes["wert"]
        if self.source == "@vorlieben" and "|" in str(self._value):
            cat = str(self._value).split("|", 1)[0]
            if cat in self.coordinator.hidden_vorlieben or self._value in self.coordinator.hidden_vorlieben:
                self._value = ANY  # marked as not relevant in the meantime
        self.coordinator.filters[self.key] = self._value

    @property
    def extra_state_attributes(self) -> dict[str, str]:
        return {"wert": self._value}
