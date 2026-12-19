"""Filter evaluation and card selection (pure functions)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any

ANY = "egal"
CUPS = "ABCDEFGHIJK"

# criterion -> (label, kind, sedcard key)
CRITERIA: dict[str, tuple[str, str, str | None]] = {
    "entfernung": ("Entfernung", "max", None),
    "alter": ("Alter", "range", "alter"),
    "groesse": ("Größe", "range", "groesse"),
    "figur": ("Figur", "figur", "figur"),
    "koerbchen": ("Körbchengröße", "cupmin", "koerbchen"),
    "intimrasur": ("Intimrasur", "eq", "intimrasur"),
    "brueste": ("Brüste", "eq", "brueste"),
    "haarfarbe": ("Haarfarbe", "eq", "haarfarbe"),
    "haarlaenge": ("Haarlänge", "stufe", "haarlaenge"),
    "tattoos": ("Tattoos", "eq", "tattoos"),
    "piercings": ("Piercings", "eq", "piercings"),
    "herkunft": ("Herkunftsland", "eq", "herkunft"),
    "sprache": ("Sprachen", "in", "sprachen"),
    "hauttyp": ("Hauttyp", "eq", "hauttyp"),
    "temperament": ("Temperament", "in", "temperament"),
    "kategorie": ("Kategorie", "in", "kategorie"),
    "quelle": ("Seite", "site", None),
    "anwesend": ("Anwesend", "flag", None),
}
VORLIEBEN_COUNT = 20  # maximum; how many are offered is a main setting
for _i in range(1, VORLIEBEN_COUNT + 1):
    CRITERIA[f"vorliebe_{_i}"] = (f"Vorliebe {_i}", "vorliebe", None)
SORTS = ("entfernung", "neueste", "endet_bald")


# scales of the "ab … bis" selects (umbrella terms of gruppen.yaml "stufen")
STUFEN = {"haarlaenge": ["Kurz", "Mittel", "Lang"]}


@dataclass
class Match:
    uid: str
    exact: bool
    hits: int
    total: int
    missing: list[str]
    tabus: list[str] = field(default_factory=list)  # missing criteria the model even has as taboo
    score: int = 0  # +1 per hit (+2 blank variant), -1 per missing criterion, -2 per taboo, plus the weights
    plus: list[str] = field(default_factory=list)  # weighted features she has (bonus lists)
    minus: list[str] = field(default_factory=list)  # weighted features she lacks (penalty lists)


# 2.14: weights from the options. A feature is "Kategorie|Eintrag" (offer) or "feld=Wert" (profile data).
# Bonus lists: +2/+3 if she has it, nothing otherwise. Penalty lists: -2/-3 if she lacks it, nothing otherwise.
WEIGHT_LISTS = {"plus2": 2, "plus3": 3, "minus2": -2, "minus3": -3}


def weights(opts: dict[str, Any] | None) -> dict[str, int]:
    """{feature: weight} from the four option lists; a feature in several lists keeps the strongest."""
    out: dict[str, int] = {}
    for key, w in WEIGHT_LISTS.items():
        for feat in (opts or {}).get(key) or []:
            if abs(w) > abs(out.get(feat, 0)):
                out[feat] = w
    return out


def has_feature(view: dict[str, Any], feat: str) -> bool:
    """Does the model have the feature? An offer she lists as taboo counts as not offered."""
    if "|" in feat:
        if feat in set(view.get("tabu_treffer") or ()):
            return False
        return _check("vorliebe_1", view, {"vorliebe_1": feat}) is True
    key, _, want = feat.partition("=")
    if not want:
        return False
    if key == "figur":  # the computed level (BMI/dress size), not the self-description
        return str(view.get("figur") or "").lower() == want.lower()
    hits = (view.get("treffer") or {}).get(key)
    if hits is not None:  # values with their umbrella terms (gruppen.yaml), lower case
        return want.lower() in hits
    value = (view.get("sedcard") or {}).get(key)
    if isinstance(value, list):
        return want.lower() in {str(v).lower() for v in value}
    return value not in (None, "") and str(value).lower() == want.lower()


def _criterion_feature(crit: str, f: dict[str, Any]) -> str | None:
    """The feature an active search criterion asks for (to let its weight replace the +1/-1)."""
    _, kind, key = CRITERIA[crit]
    want = f.get(crit) or ANY
    if want == ANY:
        return None
    if kind == "vorliebe":
        return str(want)
    if kind in ("eq", "in") and key:
        return f"{key}={want}"
    return None


def _check(crit: str, view: dict[str, Any], f: dict[str, Any]) -> bool | None:
    """None = criterion inactive; else fulfilled?"""
    label, kind, key = CRITERIA[crit]
    s = view["sedcard"]
    if kind == "max":
        limit = f.get("entfernung_max") or 0
        if not limit:
            return None
        return view.get("distanz") is not None and view["distanz"] <= limit
    if kind == "range":
        lo, hi = f.get(f"{crit}_min") or 0, f.get(f"{crit}_max") or 0
        if not lo and not hi:
            return None
        v = s.get(key)
        return v is not None and (not lo or v >= lo) and (not hi or v <= hi)
    if kind == "stufe":
        scale = STUFEN.get(crit, [])
        lo, hi = f.get(f"{crit}_min") or ANY, f.get(f"{crit}_max") or ANY
        if lo == ANY and hi == ANY:
            return None
        idx = (view.get("stufen") or {}).get(key)
        if idx is None:
            return False
        i_lo = scale.index(lo) if lo in scale else 0
        i_hi = scale.index(hi) if hi in scale else len(scale) - 1
        return i_lo <= idx <= i_hi
    if kind == "figur":
        lo, hi = f.get("figur_min") or ANY, f.get("figur_max") or ANY
        if lo == ANY and hi == ANY:
            return None
        from .figur import matches

        return matches(view.get("figur"), None if lo == ANY else lo, None if hi == ANY else hi,
                       bool(view.get("figur_vielleicht_skinny")))
    if kind == "cupmin":
        want = f.get("koerbchen_min") or ANY
        if want == ANY:
            return None
        v = s.get(key)
        return bool(v) and v in CUPS and CUPS.index(v) >= CUPS.index(want)
    if kind in ("eq", "in"):
        want = f.get(crit) or ANY
        if want == ANY:
            return None
        hits = (view.get("treffer") or {}).get(key)
        if hits is not None:  # values with their umbrella terms (gruppen.yaml), lower case
            return str(want).lower() in hits
        value = s.get(key)
        if isinstance(value, list):
            return str(want).lower() in {str(v).lower() for v in value}
        return str(value or "").lower() == str(want).lower()
    if kind == "site":
        want = f.get("quelle") or ANY
        if want == ANY:
            return None
        return view["site"] == want
    if kind == "flag":  # information from house sites; unknown counts as not fulfilled
        if not f.get("nur_anwesend"):
            return None
        return view.get("anwesend") is True
    if kind == "vorliebe":
        want = f.get(crit) or ANY
        if want == ANY:
            return None
        cat, item = want.split("|", 1)
        hits = (view.get("vorlieben_treffer") or {}).get(cat)
        return item in (hits if hits is not None else (view["vorlieben"].get(cat) or []))
    return None


def evaluate(view: dict[str, Any], f: dict[str, Any]) -> tuple[list[str], list[str], bool]:
    """(fulfilled, missing, mandatory_ok)"""
    ok, miss = [], []
    mandatory_ok = True
    for crit in CRITERIA:
        res = _check(crit, view, f)
        if res is None:
            continue
        (ok if res else miss).append(crit)
        if not res and f.get(f"pflicht_{crit}"):
            mandatory_ok = False
    return ok, miss, mandatory_ok


def match(view: dict[str, Any], f: dict[str, Any], gewichte: dict[str, int] | None = None) -> tuple[Match, bool]:
    """(Match with score, taboos and weighted features, mandatory criteria fulfilled)"""
    ok, miss, mandatory_ok = evaluate(view, f)
    taboo = set(view.get("tabu_treffer") or ())
    # offered, but its meaning is a taboo (Französisch with "blank" as taboo): not a hit, a taboo
    turned = [c for c in ok if CRITERIA[c][1] == "vorliebe" and f.get(c) in taboo]
    ok = [c for c in ok if c not in turned]
    miss = miss + turned
    mandatory_ok = mandatory_ok and not any(f.get(f"pflicht_{c}") for c in turned)
    blank = set(view.get("vorlieben_blank") or ())
    gewichte = gewichte or {}
    lower = {k.lower(): k for k in gewichte}
    weighted = {c for c in ok + miss if (_criterion_feature(c, f) or "").lower() in lower}  # the weight replaces +1/-1
    score = 0
    for crit in ok:
        if crit not in weighted:
            score += 2 if CRITERIA[crit][1] == "vorliebe" and f.get(crit) in blank else 1
    tabus = [c for c in miss if CRITERIA[c][1] == "vorliebe" and f.get(c) in taboo]
    score -= len([c for c in miss if c not in weighted]) + len([c for c in tabus if c not in weighted])
    plus, minus = [], []
    for feat, w in gewichte.items():
        have = has_feature(view, feat)
        if w > 0 and have:
            score += w
            plus.append(feat)
        elif w < 0 and not have:
            score += w
            minus.append(feat)
    return Match(view["uid"], not miss, len(ok), len(ok) + len(miss), list(miss), tabus, score, plus, minus), mandatory_ok


def erfuellt(view: dict[str, Any], f: dict[str, Any]) -> bool:
    """Every active criterion of f is fulfilled (menu entries of menue.yaml)."""
    return all(_check(crit, view, f) is not False for crit in CRITERIA)


def hat_vorliebe(view: dict[str, Any], want: str) -> bool:
    """The model offers "Kategorie|Eintrag" (or an entry it stands for), and not as taboo."""
    return _check("vorliebe_1", view, {"vorliebe_1": want}) is True


def marks(view: dict[str, Any], f: dict[str, Any]) -> tuple[set[str], set[str]]:
    """What to underline: (sedcard fields that fulfil a wish, "Kategorie|Eintrag" of offers and taboos).

    A wish for an entry marks the entries behind it (its blank variant too) and the taboos that concern it.
    """
    fields: set[str] = set()
    entries: set[str] = set()
    quellen = view.get("quellen") or {}
    tabu_quellen = view.get("tabu_quellen") or {}
    for crit, (_, kind, key) in CRITERIA.items():
        res = _check(crit, view, f)
        if res is None:
            continue
        if kind == "vorliebe":
            want = str(f.get(crit))
            cat = want.split("|", 1)[0]
            entries |= {f"{cat}|{i}" for i in quellen.get(want, ())}
            entries |= {f"Tabus|{i}" for i in tabu_quellen.get(want, ())}
        elif res and key:
            fields.add(key)
    return fields, entries


def _sort_key(view: dict[str, Any], mode: str, today: date) -> tuple:
    if mode == "neueste":
        return (-(view.get("first_seen_ts") or 0),)
    if mode == "endet_bald":
        end = view.get("ende")
        return (end is None, end or date.max, view.get("distanz") or 1e9)
    return (view.get("distanz") is None, view.get("distanz") or 1e9)


def select(views: list[dict[str, Any]], f: dict[str, Any], today: date,
           gewichte: dict[str, int] | None = None) -> list[Match]:
    count = int(f.get("karten") or 7)
    mode = f.get("sortierung") or "entfernung"
    # the search shows what is still open: no "Interessant" or "Besucht" (own pages), "Uninteressant" only on request
    pool = [v for v in views if not v.get("interessant") and not v.get("besucht")
            and (not v.get("uninteressant") or f.get("auch_uninteressant"))]
    # 2.14 (owner's decision): the points alone decide; a full match only wins a tie. Missing mandatory
    # criteria still exclude a model.
    found = []
    for v in pool:
        m, mandatory_ok = match(v, f, gewichte)
        if m.exact or mandatory_ok:
            found.append((v, m))
    found.sort(key=lambda vm: (not vm[0].get("interessant"), -vm[1].score, not vm[1].exact) + _sort_key(vm[0], mode, today))
    return [m for _, m in found[:count]]
