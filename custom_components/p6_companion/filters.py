"""Filter definitions shared by the select/number/switch platforms."""

from __future__ import annotations

from .ranking import ANY, CRITERIA, VORLIEBEN_COUNT

# (key, sedcard key for options or special source)
SELECT_FILTERS: dict[str, str] = {
    "figur_min": "@figur",
    "figur_max": "@figur",
    "koerbchen_min": "@cups",
    "intimrasur": "intimrasur",
    "brueste": "brueste",
    "haarfarbe": "haarfarbe",
    "haarlaenge_min": "@haarlaenge",
    "haarlaenge_max": "@haarlaenge",
    "tattoos": "tattoos",
    "piercings": "piercings",
    "herkunft": "herkunft",
    "sprache": "sprachen",
    "hauttyp": "hauttyp",
    "temperament": "temperament",
    "kategorie": "kategorie",
    "quelle": "@sites",
    **{f"vorliebe_{i}": "@vorlieben" for i in range(1, VORLIEBEN_COUNT + 1)},
    "sortierung": "@sort",
}

# key -> (min, max, step, unit, default); "ab" fields without unit
NUMBER_FILTERS: dict[str, tuple[float, float, float, str | None, float]] = {
    "entfernung_max": (0, 1000, 5, "km", 0),
    "alter_min": (0, 99, 1, None, 0),
    "alter_max": (0, 99, 1, "Jahre", 0),
    "groesse_min": (0, 220, 1, None, 0),
    "groesse_max": (0, 220, 1, "cm", 0),
    "karten": (1, 40, 1, "Karten", 7),
}

SWITCH_FILTERS = ["auch_uninteressant", "nur_anwesend"] + [f"pflicht_{c}" for c in CRITERIA]

SORT_LABELS = {"entfernung": "Entfernung", "neueste": "Neueste", "endet_bald": "Endet bald"}
CUPS = ["A", "B", "C", "D", "E", "F", "G", "H"]

FILTER_ORDER: list[tuple[str, str]] = (
    [("number", k) for k in NUMBER_FILTERS if k != "karten"]
    + [("select", k) for k in SELECT_FILTERS if k != "sortierung"]
    + [("switch", "nur_anwesend"), ("select", "sortierung"), ("number", "karten"), ("switch", "auch_uninteressant")]
    + [("switch", f"pflicht_{c}") for c in CRITERIA]
)

DEFAULT_SELECT = {"sortierung": "entfernung"}


def _lock(crit: str) -> tuple[str, str, str]:
    return ("switch", f"pflicht_{crit}", "")


# Rows of the compact filter card: (platform, key, label). An empty label marks a
# lock (Pflicht) cell, shown as icon only in a narrow fixed column. Labels of
# sedcard fields are passed through the replacements (ersetzungen.yaml) at runtime.
FILTER_ROWS: list[list[tuple[str, str, str]]] = [
    [("select", "sortierung", "Sortierung"), ("number", "karten", "Karten")],
    [("number", "entfernung_max", "Entfernung bis"), _lock("entfernung")],
    [("number", "alter_min", "Alter"), ("number", "alter_max", "bis"), _lock("alter")],
    [("number", "groesse_min", "Größe"), ("number", "groesse_max", "bis"), _lock("groesse")],
    [("select", "figur_min", "Figur"), ("select", "figur_max", "bis"), _lock("figur")],
    *[[("select", a, la), _lock(ca), ("select", b, lb), _lock(cb)] for (a, la, ca), (b, lb, cb) in (
        (("koerbchen_min", "Körbchengröße", "koerbchen"), ("intimrasur", "Intimrasur", "intimrasur")),
        (("haarfarbe", "Haarfarbe", "haarfarbe"), ("haarlaenge_min", "Haarlänge ab", "haarlaenge")),
        (("tattoos", "Tattoos", "tattoos"), ("piercings", "Piercings", "piercings")),
        (("herkunft", "Herkunftsland", "herkunft"), ("sprache", "Sprachen", "sprache")),
        (("hauttyp", "Hauttyp", "hauttyp"), ("temperament", "Temperament", "temperament")),
        (("kategorie", "Kategorie", "kategorie"), ("quelle", "Seite", "quelle")),
    )],
    [("select", "brueste", "Brüste"), _lock("brueste"), ("", "", ""), ("", "", "")],
    *[[("select", f"vorliebe_{i}", f"Vorliebe {i}"), _lock(f"vorliebe_{i}"),
       ("select", f"vorliebe_{i + 1}", f"Vorliebe {i + 1}"), _lock(f"vorliebe_{i + 1}")]
      for i in range(1, VORLIEBEN_COUNT + 1, 2)],
    [("switch", "nur_anwesend", "Nur anwesende"), _lock("anwesend"), ("switch", "auch_uninteressant", "Auch uninteressante"),
     ("", "", "")],  # empty lock column keeps the halves aligned
]


def vorliebe_index(key: str) -> int | None:
    """vorliebe_7 / pflicht_vorliebe_7 -> 7"""
    tail = key.removeprefix("pflicht_")
    if tail.startswith("vorliebe_") and tail[9:].isdigit():
        return int(tail[9:])
    return None


def enabled(key: str, count: int) -> bool:
    """Is this filter entity used with `count` Vorlieben?"""
    idx = vorliebe_index(key)
    return idx is None or idx <= count


def default(key: str):
    if key in NUMBER_FILTERS:
        return NUMBER_FILTERS[key][4]
    if key in SWITCH_FILTERS:
        return False
    return DEFAULT_SELECT.get(key, ANY)
