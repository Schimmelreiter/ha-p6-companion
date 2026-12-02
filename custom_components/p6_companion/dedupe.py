"""The same model on several sites: found by phone number and first name.

A number counts only if exactly one model of each site has it: houses advertise all their models with the
house's number, so a number shared within one site says nothing about the person. The first names must agree
as well ("Marlene bei Erotica" and "Marlene" do). Of the models found together, the one marked "Interessant"
or "Besucht" (else the oldest) is shown; the others only add their profile links to its card.
"""

from __future__ import annotations

import re
from typing import Any

MIN_DIGITS = 8


def phone_key(number: str) -> str | None:
    """Comparable form: the last ten digits (+49 151 ..., 0151 ..., 0049151 ... are the same)."""
    digits = re.sub(r"\D", "", number or "")
    return digits[-10:] if len(digits) >= MIN_DIGITS else None


def first_name(name: str | None) -> str:
    words = re.findall(r"[^\W\d_]+", (name or "").lower())
    return words[0] if words else ""


def _phones(rec: dict[str, Any]) -> set[str]:
    kontakt = (rec.get("profile") or {}).get("kontakt") or []
    return {k for k in (phone_key(c.get("nummer", "")) for c in kontakt) if k}


def _rank(rec: dict[str, Any]) -> tuple:
    return (not (rec.get("besucht") or rec.get("interessant") or rec.get("kommentar")),
            rec.get("first_seen") or "", rec["uid"])


def find(models: dict[str, dict[str, Any]]) -> dict[str, str]:
    """{uid of a duplicate: uid of the model shown}."""
    by_phone: dict[str, list[dict[str, Any]]] = {}
    for rec in models.values():
        for key in _phones(rec):
            by_phone.setdefault(key, []).append(rec)
    parent: dict[str, str] = {}

    def root(uid: str) -> str:
        while parent.get(uid, uid) != uid:
            uid = parent[uid]
        return uid

    for recs in by_phone.values():
        sites: dict[str, list[dict[str, Any]]] = {}
        for rec in recs:
            sites.setdefault(rec["site"], []).append(rec)
        if len(sites) < 2 or any(len(v) > 1 for v in sites.values()):
            continue  # one site only, or a shared (house) number
        names = {first_name(r.get("name")) for r in recs}
        if len(names) != 1 or "" in names:
            continue
        roots = sorted({root(r["uid"]) for r in recs}, key=lambda u: _rank(models[u]))
        for other in roots[1:]:
            parent[other] = roots[0]
    out = {}
    for uid in parent:
        top = root(uid)
        if top != uid:
            out[uid] = top
    # the shown model must be the best ranked of its group
    groups: dict[str, list[str]] = {}
    for uid, top in out.items():
        groups.setdefault(top, [top]).append(uid)
    result = {}
    for members in groups.values():
        members.sort(key=lambda u: _rank(models[u]))
        for uid in members[1:]:
            result[uid] = members[0]
    return result
