"""The same model found more than once: on other sites, or again on the same site under a new ad.

1. Phone number and first name: a number counts only if exactly one model of each site has it: houses advertise
   all their models with the house's number, so a number shared within one site says nothing about the person.
2. Pictures and first name (2.11): at least one picture is the same – the same file name (a re-posted ad keeps
   its files) or nearly the same picture (perceptual hash, e.g. with a faint watermark of another site).
   A phone number alone never joins two ads of the same site (a house number is the same for all its models).
3. By hand: "gleich_wie" joins a model to another one; "eigenstaendig" keeps it apart from rules 1 and 2.
The first names must agree ("Marlene bei Erotica" and "Marlene" do). Of the models found together, the one
marked "Interessant" or "Besucht" (else the oldest) is shown; the card takes the other data from the newest ad.
"""

from __future__ import annotations

import re
from typing import Any

MIN_DIGITS = 8
HASH_DIST = 10      # perceptual hashes (64 bit) closer than this are the same picture
MIN_FILE_NAME = 12  # shorter file names ("1.jpg") say nothing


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


def file_key(url: str) -> str:
    """The file name of a picture address (without query); "" if too short to mean anything."""
    name = re.sub(r"[?#].*$", "", str(url or "")).rstrip("/").rsplit("/", 1)[-1].lower()
    return name if len(name) >= MIN_FILE_NAME and "." in name else ""


def site_images(rec: dict[str, Any]) -> list[str]:
    prof = rec.get("profile") or {}
    imgs = [str(x.get("url") if isinstance(x, dict) else x) for x in (prof.get("bilder") or [])]
    if not imgs and (rec.get("listing") or {}).get("bild"):
        imgs = [str(rec["listing"]["bild"])]
    # 2.11: pictures that dropped out of the ad are kept (after the current ones)
    # 2.12.3: an old address of a current picture (other query, e.g. eroNity "?valid=") is no picture of its own
    keys = {file_key(u) for u in imgs} - {""}
    bare = {re.sub(r"[?#].*$", "", str(u)) for u in imgs}
    return [u for u in imgs if u] + [str(u) for u in (rec.get("bilder_alt") or [])
                                     if u and u not in imgs and re.sub(r"[?#].*$", "", str(u)) not in bare
                                     and (not file_key(u) or file_key(u) not in keys)]


def hash_dist(a: str, b: str) -> int:
    try:
        return bin(int(a, 16) ^ int(b, 16)).count("1")
    except ValueError:
        return 64


def same_picture(a: dict[str, Any], b: dict[str, Any]) -> bool:
    fa = {k for k in (file_key(u) for u in site_images(a)) if k}
    fb = {k for k in (file_key(u) for u in site_images(b)) if k}
    if fa & fb:
        return True
    ha = list((a.get("bild_hash") or {}).values())
    hb = list((b.get("bild_hash") or {}).values())
    return any(hash_dist(x, y) < HASH_DIST for x in ha for y in hb)


def model_name(rec: dict[str, Any]) -> str:
    return rec.get("name") or (rec.get("listing") or {}).get("name") or ""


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

    def join(uids: list[str]) -> None:
        roots = sorted({root(u) for u in uids}, key=lambda u: _rank(models[u]))
        for other in roots[1:]:
            parent[other] = roots[0]

    for recs in by_phone.values():
        recs = [r for r in recs if not r.get("eigenstaendig")]
        sites: dict[str, list[dict[str, Any]]] = {}
        for rec in recs:
            sites.setdefault(rec["site"], []).append(rec)
        if len(sites) < 2 or any(len(v) > 1 for v in sites.values()):
            continue  # one site only, or a shared (house) number
        names = {first_name(r.get("name")) for r in recs}
        if len(names) != 1 or "" in names:
            continue
        join([r["uid"] for r in recs])
    by_name: dict[str, list[dict[str, Any]]] = {}
    for rec in models.values():
        if (n := first_name(model_name(rec))) and not rec.get("eigenstaendig"):
            by_name.setdefault(n, []).append(rec)
    for recs in by_name.values():
        for i, a in enumerate(recs):
            for b in recs[i + 1:]:
                if same_picture(a, b):
                    join([a["uid"], b["uid"]])
    for rec in models.values():
        if (w := rec.get("gleich_wie")) and w in models and w != rec["uid"]:
            join([rec["uid"], w])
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
