"""Umbrella terms (gruppen.yaml): filter by umbrella term, show "Umbrella (fine value)".

Applied when a model is viewed, not when it is read, so changes reach all stored models at once.
Pure functions; the replacements of ersetzungen.yaml are only used for display texts.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from typing import Any

from .mapping import Replacements

ANY_MEMBER = "*"
LIST_FIELDS = {"herkunft", "piercings"}  # several values possible (two countries, several places)
_SPLIT = re.compile(r"\s*(?:[-/,;&+]|\bund\b|\s)\s*")


def _low(text: Any) -> str:
    return str(text).strip().lower()


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def _as_list(value: Any) -> list[str]:
    if value in (None, "", []):
        return []
    if isinstance(value, str) and value.startswith("[") and value.endswith("]"):
        try:  # older 6profis values: a list stored as its text "['bauchnabel', 'zunge']"
            parsed = ast.literal_eval(value)
        except (ValueError, SyntaxError):
            parsed = None
        if isinstance(parsed, list):
            return [str(x) for x in parsed if str(x).strip()]
    return [str(x) for x in value] if isinstance(value, list) else [str(value)]


@dataclass
class Result:
    sedcard: dict[str, Any]
    anzeige: dict[str, str] = field(default_factory=dict)  # field -> display text
    treffer: dict[str, set[str]] = field(default_factory=dict)  # field -> lower values and umbrella terms
    vorlieben: dict[str, list[str]] = field(default_factory=dict)
    vorlieben_treffer: dict[str, set[str]] = field(default_factory=dict)  # category -> entries and umbrella entries
    vorlieben_original: dict[str, dict[str, str]] = field(default_factory=dict)  # category -> {entry: original}
    tabu_treffer: set[str] = field(default_factory=set)  # "Kategorie|Eintrag" the model has as taboo
    tabu_kategorien: dict[str, str] = field(default_factory=dict)  # taboo entry -> category of its service
    vorlieben_blank: set[str] = field(default_factory=set)  # "Kategorie|Eintrag" whose blank variant is offered
    stufen: dict[str, int] = field(default_factory=dict)  # field -> index of its umbrella term on the scale
    quellen: dict[str, set[str]] = field(default_factory=dict)  # "Kat|Eintrag" -> offered entries that make it a hit
    tabu_quellen: dict[str, set[str]] = field(default_factory=dict)  # "Kat|Eintrag" -> taboo entries behind it


class Gruppen:
    """Umbrella terms, corrections and derived values from gruppen.yaml."""

    def __init__(self, data: dict[str, Any] | None = None) -> None:
        data = data or {}
        # field -> [(umbrella, {lower members}, any member)] in file order
        self.felder: dict[str, list[tuple[str, set[str], bool]]] = {}
        for key, groups in (data.get("felder") or {}).items():
            self.felder[str(key)] = [
                (str(name), {_low(m) for m in (members or []) if m != ANY_MEMBER}, ANY_MEMBER in (members or []))
                for name, members in (groups or {}).items()
            ]
        self.ohne_klammer = {_low(x) for x in data.get("ohne_klammer") or []}
        # field -> umbrella terms never shown (filters and exclusions still see them)
        self.anzeige_weglassen = {str(k): {_low(x) for x in v or []}
                                  for k, v in (data.get("anzeige_weglassen") or {}).items()}
        self.schreibweise: dict[str, str] = {}  # lower value -> spelling of the site (set by Mappings)
        # regions of Herkunftsland (filter only); a region may contain regions
        self.regionen: dict[str, set[str]] = {
            str(name): {_low(m) for m in members or []} for name, members in (data.get("regionen") or {}).items()
        }
        self.korrekturen: dict[str, dict[str, dict[str, str]]] = {
            str(site): {str(k): {_low(a): str(b) for a, b in (m or {}).items()} for k, m in (fields or {}).items()}
            for site, fields in (data.get("korrekturen") or {}).items()
        }
        self.herkunft_aus_hauttyp = {_low(a): str(b) for a, b in (data.get("herkunft_aus_hauttyp") or {}).items()}
        self.temperament_aus_kategorie = {
            _low(a): str(b) for a, b in (data.get("temperament_aus_kategorie") or {}).items()
        }
        self.kategorie_weglassen = {_low(x) for x in data.get("kategorie_weglassen") or []}
        vor = data.get("vorlieben") or {}
        self.umbenennen = {str(c): {str(a): str(b) for a, b in (m or {}).items()}
                           for c, m in (vor.get("umbenennen") or {}).items()}
        self.original_in_klammern = {str(x) for x in vor.get("original_in_klammern") or []}
        self.oberbegriffe: dict[str, dict[str, list[str]]] = {
            str(c): {str(h): [str(x) for x in members or []] for h, members in (m or {}).items()}
            for c, m in (vor.get("oberbegriffe") or {}).items()
        }
        # filter "Kategorie|Eintrag" -> sites it applies to (others: only the entry itself)
        self.nur_seiten = {str(k): {str(x) for x in v or []} for k, v in (vor.get("nur_seiten") or {}).items()}
        # "Kategorie|Eintrag" -> blank variant: offered, it counts double in the ranking
        self.blank = {str(k): str(v) for k, v in (vor.get("blank") or {}).items()}
        self.blank_tabu_zaehlt = {str(x) for x in vor.get("blank_tabu_zaehlt") or []}
        aus = data.get("ausschliessen") or {}
        self.nur_empfang = {_low(x) for x in aus.get("nur_empfang") or []}
        self.nur_angebote = {str(x) for x in aus.get("nur_angebote") or []}
        self.stufen_def = {str(k): [str(x) for x in v or []] for k, v in (data.get("stufen") or {}).items()}
        self.aus_empfang = {_low(a): (str(b[0]), str(b[1])) for a, b in (vor.get("aus_empfang") or {}).items()
                            if isinstance(b, list) and len(b) == 2}
        # values (countries), not regions: a member that names another region is a region
        self._countries = {m for region, members in self.regionen.items() for m in members
                           if not any(m == _low(r) and r != region for r in self.regionen)}

    # ------------------------------------------------------------ fields
    def gruppe(self, key: str, value: str) -> str | None:
        low = _low(value)
        for name, members, _ in self.felder.get(key, []):
            if low in members or low == _low(name):
                return name
        for name, _, anything in self.felder.get(key, []):
            if anything:
                return name
        return None

    def regionen_von(self, country: str) -> set[str]:
        """All regions (transitively) that contain a country or region."""
        out: set[str] = set()
        todo = [_low(country)]
        while todo:
            item = todo.pop()
            for region, members in self.regionen.items():
                if item in members and region not in out:
                    out.add(region)
                    todo.append(_low(region))
        return out

    def filter_werte(self, key: str, present: list[str]) -> list[str]:
        """Filter options of a field: umbrella terms present (file order), then values without one."""
        if key == "herkunft" and self.regionen:
            found: set[str] = set()
            for v in present:
                found |= self.regionen_von(v)
            # a region that only holds itself (Türkei) stays a country; a value named like a region is that region
            regions = [r for r in self.regionen if r in found and self.regionen[r] - {_low(r)}]
            named = {_low(r) for r in regions}
            return regions + sorted((v for v in present if _low(v) not in named), key=str.lower)
        if key not in self.felder:
            return present
        groups = {self.gruppe(key, v) for v in present}
        ordered = [name for name, _, _ in self.felder[key] if name in groups]
        rest = sorted({v for v in present if self.gruppe(key, v) is None}, key=str.lower)
        return ordered + rest

    def _korrigiert(self, site: str, key: str, value: str) -> str:
        for scope in (site, "alle"):
            fix = self.korrekturen.get(scope, {}).get(key, {})
            if _low(value) in fix:
                return fix[_low(value)]
        return value

    def _split_countries(self, values: list[str]) -> list[str]:
        out: list[str] = []
        for v in values:
            parts = [p for p in _SPLIT.split(v) if p]
            if len(parts) > 1 and self._countries and all(_low(p) in self._countries for p in parts):
                out += parts
            else:
                out.append(v)
        return list(dict.fromkeys(out))

    def _text(self, key: str, values: list[str], repl: Replacements) -> str | None:
        """Display text of a field with umbrella terms, None if no value has one."""
        parts: dict[str, list[str]] = {}
        any_group = False
        for v in values:
            g = self.gruppe(key, v)
            if _low(g or v) in self.anzeige_weglassen.get(key, ()):
                any_group = True
                continue
            if g is None:
                parts.setdefault(repl.value(v), [])
                continue
            any_group = True
            fine = parts.setdefault(repl.value(g), [])
            if _low(v) != _low(g) and _low(v) not in self.ohne_klammer:
                shown = repl.value(v)
                if shown != v:  # own replacement (ersetzungen.yaml): exactly as written
                    fine.append(shown)
                else:
                    fine.append(_cap(self.schreibweise.get(_low(shown), shown)))
        if not any_group:
            return None
        return ", ".join(f"{g} ({', '.join(f)})" if f else g for g, f in parts.items())

    # -------------------------------------------------------------- apply
    def anwenden(self, site: str, sedcard: dict[str, Any], vorlieben: dict[str, list[str]],
                 repl: Replacements, tabu_kategorien: dict[str, str] | None = None) -> Result:
        s = dict(sedcard)
        for key in list(s):
            if key in ("koerbchen_text", "figur_hinweis", "figur_original", "alter", "groesse", "gewicht",
                       "konfektion"):
                continue
            values = _as_list(s[key])
            fixed = [self._korrigiert(site, key, v) for v in values]
            if key == "herkunft":
                fixed = self._split_countries(fixed)
            if key in LIST_FIELDS or isinstance(s[key], list):
                s[key] = fixed
            elif fixed != values:
                s[key] = fixed[0]
        if not s.get("herkunft") and s.get("hauttyp"):
            country = self.herkunft_aus_hauttyp.get(_low(s["hauttyp"]))
            if country:
                s["herkunft"] = [country]
        if s.get("kategorie") and self.temperament_aus_kategorie:
            temp = _as_list(s.get("temperament"))
            for kat in _as_list(s["kategorie"]):
                t = self.temperament_aus_kategorie.get(_low(kat))
                if t and t not in temp:
                    temp.append(t)
            if temp:
                s["temperament"] = temp
        if s.get("kategorie") and self.kategorie_weglassen:
            kept = [k for k in _as_list(s["kategorie"]) if _low(k) not in self.kategorie_weglassen]
            if kept:
                s["kategorie"] = kept
            else:
                s.pop("kategorie")

        res = Result(sedcard=s)
        for key, value in s.items():
            if key in ("koerbchen_text", "figur_hinweis", "figur_original"):
                continue
            values = _as_list(value)
            if not values:
                continue
            hits = {_low(v) for v in values}
            for v in values:
                g = self.gruppe(key, v)
                if g:
                    hits.add(_low(g))
                if key == "herkunft":
                    hits |= {_low(r) for r in self.regionen_von(v)}
            res.treffer[key] = hits
            for i, name in enumerate(self.stufen_def.get(key, [])):
                if _low(name) in hits:
                    res.stufen[key] = i
            if key in self.felder:
                text = self._text(key, values, repl)
                if text is not None:  # "" = nothing to show
                    res.anzeige[key] = text

        # preferences: rename, add from Empfang, umbrella entries
        vor: dict[str, list[str]] = {}
        for cat, items in vorlieben.items():
            ren = self.umbenennen.get(cat, {})
            out = vor.setdefault(cat, [])
            for item in items:
                new = ren.get(item, item)
                if new != item and item in self.original_in_klammern:
                    res.vorlieben_original.setdefault(cat, {})[new] = item
                if new not in out:
                    out.append(new)
        for v in _as_list(s.get("empfang")):
            g = self.gruppe("empfang", v) or v
            target = self.aus_empfang.get(_low(g))
            if target:
                items = vor.setdefault(target[0], [])
                if target[1] not in items:
                    items.append(target[1])
        res.vorlieben = vor
        taboos = set(vor.get("Tabus") or [])
        kats = dict(tabu_kategorien or {})
        res.tabu_kategorien = kats
        for cat, items in vor.items():
            hits = set(items)
            for item in items:
                res.quellen.setdefault(f"{cat}|{item}", set()).add(item)
            for head, members in self.oberbegriffe.get(cat, {}).items():
                sites = self.nur_seiten.get(f"{cat}|{head}")
                if sites is not None and site not in sites:
                    continue
                present = set(items) if ANY_MEMBER in members else {i for i in items if i in members}
                if present:
                    hits.add(head)
                    res.quellen.setdefault(f"{cat}|{head}", set()).update(present)
            res.vorlieben_treffer[cat] = hits if cat == "Tabus" else hits - taboos  # a taboo is never a hit
        for entry in taboos:
            cat = kats.get(entry)
            if not cat:
                continue
            res.tabu_treffer.add(f"{cat}|{entry}")
            res.tabu_quellen.setdefault(f"{cat}|{entry}", set()).add(entry)
            for head, members in self.oberbegriffe.get(cat, {}).items():
                if entry in members or ANY_MEMBER in members:
                    res.tabu_quellen.setdefault(f"{cat}|{head}", set()).add(entry)
        for base, blank in self.blank.items():
            cat = base.split("|", 1)[0]
            if blank in (vor.get(cat) or []) and blank not in taboos:
                res.vorlieben_blank.add(base)
                res.quellen.setdefault(base, set()).add(blank)
            if f"{cat}|{blank}" in res.tabu_treffer:
                res.tabu_quellen.setdefault(base, set()).add(blank)
                if base in self.blank_tabu_zaehlt:
                    res.tabu_treffer.add(base)  # without it is what is meant: its taboo is a taboo of the entry
        return res

    def ausgeschlossen(self, sedcard: dict[str, Any], angebote: set[str]) -> str | None:
        """Why a model is not wanted at all (only online/office, only unwanted offers); None: wanted."""
        empfang = {_low(self.gruppe("empfang", v) or v) for v in _as_list(sedcard.get("empfang"))}
        if empfang and self.nur_empfang and empfang <= self.nur_empfang:
            return "nur " + ", ".join(sorted(empfang))
        if angebote and self.nur_angebote and angebote <= self.nur_angebote:
            return "nur " + ", ".join(sorted(angebote))
        return None

    def vorlieben_koepfe(self, cat: str, items: set[str]) -> set[str]:
        """Umbrella entries of a category that one of the entries belongs to."""
        return {head for head, members in self.oberbegriffe.get(cat, {}).items()
                if ANY_MEMBER in members or items & set(members)}
