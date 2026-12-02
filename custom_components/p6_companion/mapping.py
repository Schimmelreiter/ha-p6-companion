"""Mapping files (site values -> canonical 6profis schema) and display replacements.

The bundled defaults live in ./data. A file of the same name in <config>/p6_companion/ is the user's own
version and is never written by the integration: ersetzungen.yaml is merged section by section over the
defaults, every other file replaces its default as a whole.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import logging
from pathlib import Path
import re
from typing import Any

import yaml

from .schema import FIELDS
from .texte import DEFAULTS as TEXT_DEFAULTS, Texte
from .textutil import clean

_LOGGER = logging.getLogger(__name__)

DATA_DIR = Path(__file__).parent / "data"
# sites whose offers are mapped by text with a plain "optionen" table
OPTION_SITES = ("erobella", "ladies", "eronity")
FILES = ("ersetzungen.yaml", "zuordnung_kaufmich.yaml", "zuordnung_kinky.yaml", "gruppen.yaml", "menue.yaml",
         *(f"zuordnung_{s}.yaml" for s in OPTION_SITES))

UNMAPPED = "Sonstiges (nicht zugeordnet)"
IGNORE = object()


def _targets(value: Any) -> list[tuple[str, str]]:
    """[Kategorie, Eintrag] or [[Kategorie, Eintrag], ...] -> [(Kategorie, Eintrag), ...]; ~ -> []."""
    if not value:
        return []
    if isinstance(value[0], (list, tuple)):
        return [(str(v[0]), str(v[1])) for v in value if v]
    return [(str(value[0]), str(value[1]))]


def _load(path: Path) -> dict[str, Any]:
    try:
        with path.open(encoding="utf-8") as fh:
            return yaml.safe_load(fh) or {}
    except (OSError, yaml.YAMLError) as err:
        _LOGGER.error("Datei %s konnte nicht gelesen werden: %s", path, err)
        return {}


def _version(path: Path) -> int:
    try:
        return int(_load(path).get("version") or 1)
    except (TypeError, ValueError, AttributeError):
        return 1


def outdated_user_files(user_dir: Path) -> list[str]:
    """User files (replacing a default as a whole) older than the bundled default (blocking I/O)."""
    out = []
    for name in FILES:
        if name == "ersetzungen.yaml":
            continue
        target = user_dir / name
        if target.exists() and _version(target) < _version(DATA_DIR / name):
            out.append(name)
    return out


def merge_sections(base: dict[str, Any], user: dict[str, Any]) -> dict[str, Any]:
    """ersetzungen.yaml: dict sections are merged key by key, everything else is replaced."""
    out = dict(base)
    for k, v in (user or {}).items():
        out[k] = {**base[k], **v} if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


def _lower_keys(d: dict | None) -> dict[str, Any]:
    return {str(k).strip().lower(): v for k, v in (d or {}).items()}


@dataclass
class Replacements:
    """Display-only replacements (ersetzungen.yaml)."""

    felder: dict[str, str] = field(default_factory=dict)
    kategorien: dict[str, str] = field(default_factory=dict)
    eintraege: dict[str, str] = field(default_factory=dict)
    streichen: list[str] = field(default_factory=list)
    kategorien_ausblenden: list[str] = field(default_factory=list)
    kategorien_nur_wenn: dict[str, str] = field(default_factory=dict)
    werte: dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Replacements:
        return cls(
            felder={str(k): str(v) for k, v in (d.get("felder") or {}).items()},
            kategorien={str(k): str(v) for k, v in (d.get("kategorien") or {}).items()},
            eintraege={str(k): str(v) for k, v in (d.get("eintraege") or {}).items()},
            streichen=[str(x) for x in d.get("streichen") or []],
            kategorien_ausblenden=[str(x) for x in d.get("kategorien_ausblenden") or []],
            kategorien_nur_wenn={str(k): str(v) for k, v in (d.get("kategorien_nur_wenn") or {}).items()},
            werte={str(k): str(v) for k, v in (d.get("werte") or {}).items()},
        )

    def field_label(self, key: str) -> str:
        label = FIELDS.get(key, (key, ""))[0]
        return self.felder.get(label, label)

    def category(self, name: str) -> str:
        return self.kategorien.get(name, name)

    def item(self, name: str) -> str:
        return self.eintraege.get(name, name)

    def value(self, text: Any) -> str:
        """Display text of a sedcard value (e.g. Kategorie "Hure")."""
        text = str(text)
        return self.werte.get(text, text)

    def is_struck(self, item: str) -> bool:
        for rule in self.streichen:
            if rule.endswith("*"):
                if item.lower().startswith(rule[:-1].lower()):
                    return True
            elif item.lower() == rule.lower():
                return True
        return False

    def visible_categories(self, vorlieben: dict[str, list[str]]) -> dict[str, list[str]]:
        """Apply hide rules; returns canonical names (not yet replaced)."""
        out: dict[str, list[str]] = {}
        for cat, items in vorlieben.items():
            if cat in self.kategorien_ausblenden:
                continue
            need = self.kategorien_nur_wenn.get(cat)
            if need and need not in items:
                continue
            keep = [i for i in items if not self.is_struck(i)]
            if keep:
                out[cat] = keep
        return out


class Mappings:
    """All mapping data, loaded from the user folder (fallback: bundled)."""

    def __init__(self, base: Path | None = None, load: bool = True) -> None:
        self.base = base
        if load:
            self.reload()
        else:  # filled by reload() in the executor (no file access in the event loop)
            self.reload_from({}, {}, {}, {})

    def reload_from(self, rep: dict, km: dict, kk: dict, dienste: dict, gruppen: dict | None = None,
                    menue: dict | None = None, sites: dict[str, dict] | None = None) -> None:
        self._apply(rep, km, kk, dienste, gruppen)
        self._apply_sites(sites or {})
        self.menue = menue or {}
        self.texte = Texte(TEXT_DEFAULTS)

    def reload(self) -> None:
        rep = merge_sections(_load(DATA_DIR / "ersetzungen.yaml"),
                             _load(self.base / "ersetzungen.yaml") if self.base and (self.base / "ersetzungen.yaml").exists() else {})
        self._apply(
            rep, self._file("zuordnung_kaufmich.yaml"),
            self._file("zuordnung_kinky.yaml"), _load(DATA_DIR / "kinky_dienste.yaml").get("dienste") or {},
            self._file("gruppen.yaml"),
        )
        self.menue = self._file("menue.yaml")
        self.texte = Texte.load(self.base)
        self._apply_sites({s: self._file(f"zuordnung_{s}.yaml") for s in OPTION_SITES})

    def _file(self, name: str) -> dict[str, Any]:
        if self.base and (self.base / name).exists():
            return _load(self.base / name)
        return _load(DATA_DIR / name)

    def _apply(self, rep: dict, km: dict, kk: dict, dienste: dict, gruppen: dict | None = None) -> None:
        from .gruppen import Gruppen

        self.replace = Replacements.from_dict(rep)
        self.gruppen = Gruppen(gruppen)
        # spelling of the sites for values stored in lower case ("bei Kund*in", "Escorts Einzelwohnung")
        labels = [str(v) for v in (km.get("bezeichnungen") or {}).values()]
        self.gruppen.schreibweise = {x.strip().lower(): x.strip() for x in labels if x and x.strip()}
        self.km_traits: dict[str, Any] = km.get("merkmale") or {}
        self.km_services: dict[str, Any] = km.get("services") or {}
        self.km_groups: dict[str, Any] = km.get("gruppen") or {}
        self.km_labels: dict[str, str] = km.get("bezeichnungen") or {}
        self.km_tags: dict[str, Any] = {str(k): v for k, v in (km.get("taetigkeiten") or {}).items()}
        self._km_label_keys: dict[str, list[str]] = {}
        for key, label in self.km_labels.items():
            self._km_label_keys.setdefault(str(label), []).append(str(key))
        self.kk_fields = _lower_keys(kk.get("eigenschaften"))
        self.kk_icons: dict[str, str] = kk.get("symbole") or {}
        self.kk_values = _lower_keys(kk.get("werte"))
        self.kk_options = _lower_keys(kk.get("optionen"))
        self.kk_fallback = kk.get("unbekannt_kategorie") or UNMAPPED
        self.kk_label_key: dict[str, str] = {}
        self.kk_key_label: dict[str, str] = {}
        for key, labels in dienste.items():
            self.kk_key_label[key] = labels.get("de") or key
            for lang in ("nl", "de", "en"):
                if labels.get(lang):
                    self.kk_label_key.setdefault(clean(labels[lang]).lower(), key)

    # ---------------------------------------------------------------- kaufmich
    def km_label(self, key: str) -> str:
        label = self.km_labels.get(key)
        if label:
            return label
        return key.replace("escort_service_", "").replace("_", " ").strip().capitalize()

    def km_service(self, group: str, key: str) -> tuple[str, str] | object | None:
        """(category, item) | IGNORE | None (=unmapped)."""
        if key in self.km_services:
            target = self.km_services[key]
            if not target:
                return IGNORE
            return str(target[0]), str(target[1])
        if group in self.km_groups:
            cat = self.km_groups[group]
            if not cat:
                return IGNORE
            return str(cat), self.km_label(key)
        return None

    def km_taboo_target(self, key: str) -> tuple[str | None, str] | None:
        """(category, entry) of a taboo: those of the service with the same key; None: ignored like it.

        What is a taboo in one profile is a service in another, so both get the same entry, replacements and
        hide rules. Without a service: no category and the text of the site.
        """
        key = key.removeprefix("Taboo.")
        for service in (key, f"escort_service_{key}"):
            target = self.km_service("", service)
            if target is IGNORE:
                return None
            if target is not None:
                return str(target[0]), str(target[1])
        return None, self.km_label(key)

    def km_taboo(self, key: str) -> str | None:
        target = self.km_taboo_target(key)
        return target[1] if target else None

    def km_taboo_text_target(self, text: str) -> tuple[str | None, str] | None:
        """(category, entry) of a stored kaufmich taboo (its text on the site); entries stay; None: ignored."""
        keys = self._km_label_keys.get(text)
        if keys is None:
            if not text.startswith("Taboo."):
                return self._entry_category(text), text  # already an entry, or unknown
            keys = [text]
        # several keys may share a text ("Natursekt"): the first one with a service entry
        for key in keys:
            k = key.removeprefix("Taboo.")
            if k in self.km_services or f"escort_service_{k}" in self.km_services:
                return self.km_taboo_target(key)
        return self.km_taboo_target(keys[0])

    def km_taboo_text(self, text: str) -> str | None:
        target = self.km_taboo_text_target(text)
        return target[1] if target else None

    def _entry_category(self, entry: str) -> str | None:
        for target in self.km_services.values():
            if target and str(target[1]) == entry:
                return str(target[0])
        return None

    def km_tag(self, tag: Any) -> str | list | None:
        """Kategorie name, [category, item] for a Vorliebe, or None (unknown)."""
        return self.km_tags.get(str(tag))

    # ------------------------------------------------------------------- kinky
    # ------------------------------------------------- erobella, ladies, ...
    def _apply_sites(self, files: dict[str, dict]) -> None:
        self.site_options: dict[str, dict[str, Any]] = {s: _lower_keys(f.get("optionen")) for s, f in files.items()}
        # eroNity: reception (empfang) from "Ich bin hier für" / "Ich biete an"
        self.site_empfang_table: dict[str, dict[str, Any]] = {s: _lower_keys(f.get("empfang")) for s, f in files.items()}
        # keys with "*" are patterns ("e*erl*cken"), tried after the exact keys
        self._site_patterns = {s: [(re.compile("^" + ".*".join(map(re.escape, k.split("*"))) + "$"), v)
                                   for k, v in t.items() if "*" in k] for s, t in self.site_options.items()}

    def site_option(self, site: str, text: str) -> tuple[str, str] | object | None:
        """(category, item) | IGNORE | None (=unmapped) for an offer of a site with an "optionen" table
        (an entry with several targets: the first)."""
        hit = self.site_targets(site, text)
        return hit[0] if isinstance(hit, list) else hit

    def site_targets(self, site: str, text: str) -> list[tuple[str, str]] | object | None:
        """[(category, item), ...] | IGNORE | None (=unmapped) for an offer of a site with an "optionen" table.

        Tried as written and without a leading abbreviation ("NS - Natursekt aktiv" -> "natursekt aktiv").
        An entry may name several targets: [[Kategorie, Eintrag], [Kategorie, Eintrag]].
        """
        table = self.site_options.get(site) or {}
        label = clean(text).lower()
        keys = (label, re.sub(r"^[a-z0-9/]{1,6}\s+-\s+", "", label))
        hit = next((table[k] for k in keys if k in table), None)
        found = any(k in table for k in keys)
        if not found:
            for rx, target in self._site_patterns.get(site, []):
                if any(rx.match(k) for k in keys):
                    hit, found = target, True
                    break
        if not found:
            return None
        return _targets(hit) or IGNORE

    def site_empfang(self, site: str, text: str) -> list[str] | None:
        """Reception values for an entry of the "empfang" table ([] = ignore, None = unknown)."""
        table = self.site_empfang_table.get(site) or {}
        label = clean(text).lower()
        if label not in table:
            return None
        v = table[label]
        if not v:
            return []
        return [str(x) for x in (v if isinstance(v, list) else [v])]

    def kk_value(self, text: str) -> str:
        text = clean(text)
        return str(self.kk_values.get(text.lower(), text))

    def kk_field(self, label: str) -> str | None:
        return self.kk_fields.get(clean(label).lower())

    def kk_option(self, text: str) -> tuple[str, str] | object | None:
        label = clean(text).lower()
        for key in (self.kk_label_key.get(label), label):
            if key and key in self.kk_options:
                target = self.kk_options[key]
                if not target:
                    return IGNORE
                return str(target[0]), str(target[1])
        return None

    def mapped_items(self) -> dict[str, set[str]]:
        """All (category -> items) the mapping files can produce."""
        out: dict[str, set[str]] = {}
        site_targets = [t for table in getattr(self, "site_options", {}).values() for v in table.values() for t in _targets(v)]
        for target in list(self.km_services.values()) + list(self.kk_options.values()) + site_targets:
            if target:
                out.setdefault(str(target[0]), set()).add(str(target[1]))
        for rule in self.km_traits.values():
            if rule.get("kategorie"):
                out.setdefault(rule["kategorie"], set()).update(str(v) for v in (rule.get("werte") or {}).values())
        return out


def add_offer(prof: Any, maps: Mappings | None, site: str, text: str, raw_category: str, report: bool = True) -> None:
    """Add an offer of a site with an "optionen" table to the profile's preferences.

    Mapped: under its 6profis category; ignored (~): left out; unknown: under "Sonstiges (nicht zugeordnet)"
    and reported (report=False: kept under raw_category instead). Without mappings (tests): raw_category.
    """
    if maps is None:
        prof.add(raw_category, text)
        return
    target = maps.site_targets(site, text)
    if target is IGNORE:
        return
    if target is None:
        if report:
            prof.add(UNMAPPED, text)
            prof.unmapped.append(text)
        else:
            prof.add(raw_category, text)
        return
    for cat, item in target:
        prof.add(cat, item)
