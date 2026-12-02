"""Combined figure ("Figur") from BMI, the site's own statement and dress size.

Order: BMI (height + weight) > statement of the site > Konfektion.
If several levels match the BMI, the site's statement decides when it is one of
them, otherwise the first matching level wins.
"""

from __future__ import annotations

from typing import Any

LEVELS = ["Skinny", "Schlank", "Normal", "Athletisch", "Mollig", "Dick"]

# level -> [BMI from, BMI to, Konfektion from, Konfektion to]; None = open / not used
DEFAULT_RANGES: dict[str, list[float | None]] = {
    "Skinny": [None, 18.4, None, 32],
    "Schlank": [18.5, 21.4, 34, 36],
    "Normal": [21.5, 24.9, 38, 38],
    "Athletisch": [21.5, 26.9, None, None],
    "Mollig": [25.0, 29.9, 40, 44],
    "Dick": [30.0, None, 46, None],
}
# which bounds are configured at all (an all-None pair disables that way for a level)
UNUSED = {("Athletisch", "konfektion")}

# statements of the sites (lower case) -> level
STATEMENT = {
    "skinny": "Skinny", "dünn": "Skinny", "duenn": "Skinny",
    "schlank": "Schlank", "slank": "Schlank", "slim": "Schlank",
    "normal": "Normal", "normaal": "Normal",
    "athletisch": "Athletisch", "atletisch": "Athletisch", "athletic": "Athletisch", "sportlich": "Athletisch",
    "mollig": "Mollig", "curvy": "Mollig", "chubby": "Mollig", "kurvig": "Mollig", "vollschlank": "Mollig",
    "dick": "Dick", "dik": "Dick", "fat": "Dick",
}


# statements shown in brackets although they mean the level (other words than the level's name)
OWN_WORDS = {"dünn", "duenn", "curvy", "kurvig", "vollschlank", "sportlich"}


def original_text(statement: Any, level: str | None) -> str | None:
    """The site's statement for display beside the level: own words, or another level than the computed one."""
    said = statement_level(statement)
    if not said or not level:
        return None
    if said != level:
        return said
    text = str(statement).strip()
    return text[:1].upper() + text[1:] if text.lower() in OWN_WORDS else None


def statement_level(value: Any) -> str | None:
    if not value:
        return None
    return STATEMENT.get(str(value).strip().lower())


def _in(value: float, lo: float | None, hi: float | None) -> bool:
    if lo is None and hi is None:
        return False
    return (lo is None or value >= lo) and (hi is None or value <= hi)


def bmi(height_cm: Any, weight_kg: Any) -> float | None:
    try:
        h, w = float(height_cm) / 100, float(weight_kg)
    except (TypeError, ValueError):
        return None
    if not (1.2 <= h <= 2.3) or not (30 <= w <= 250):
        return None
    return round(w / (h * h), 1)


def derive(sedcard: dict[str, Any], ranges: dict[str, list[float | None]] | None = None) -> tuple[str | None, str | None]:
    """(level, source) with source in bmi | angabe | konfektion."""
    ranges = ranges or DEFAULT_RANGES
    said = statement_level(sedcard.get("figur"))
    value = bmi(sedcard.get("groesse"), sedcard.get("gewicht"))
    if value is not None:
        hits = [lv for lv in LEVELS if _in(value, *(ranges.get(lv) or [None] * 4)[:2])]
        if hits:
            return (said if said in hits else hits[0]), "bmi"
    if said:
        return said, "angabe"
    size = sedcard.get("konfektion")
    if isinstance(size, (int, float)):
        for lv in LEVELS:
            if _in(float(size), *(ranges.get(lv) or [None] * 4)[2:]):
                return lv, "konfektion"
    return None, None


def matches(level: str | None, lo: str | None, hi: str | None, maybe_skinny: bool) -> bool:
    """Is level inside lo..hi (both canonical, None = open)?"""
    if level not in LEVELS:
        return False
    i_lo = LEVELS.index(lo) if lo in LEVELS else 0
    i_hi = LEVELS.index(hi) if hi in LEVELS else len(LEVELS) - 1
    idx = [LEVELS.index(level)]
    if maybe_skinny:  # kinky has no level below "Schlank"
        idx.append(LEVELS.index("Skinny"))
    return any(i_lo <= i <= i_hi for i in idx)
