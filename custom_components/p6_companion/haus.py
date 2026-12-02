"""After leaving a house: which of the models there were visited, and what it cost (Telegram dialog).

Configured in menue.yaml (section "haus"); without "person" it is off:
  haus:
    person: person.xyz          # whose leaving counts
    label: haus                 # zones with this label are houses
    mindestens_minuten: 30      # shorter stays are ignored
    tabelle: /share/Besuche.ods # visit table (sheet name: texte.yaml tagebuch.blatt); empty: no row
    todo_liste: todo.vorgemerkt  # optional: entries "Name im Haus" of the visited ones are checked off
    todo_besucht: todo.besucht   # optional: ... and added here (without attachments)

Buttons: every model listed for the house of the zone (whose period includes the day), "Andere …" (the name is
typed and only goes into the diary) and "Keine (weitere)". A chosen model is marked as visited (date of the visit)
and the question comes again without her. After "Keine (weitere)" the total costs are asked, then the row goes
into the diary.
"""

from __future__ import annotations

import logging
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from html import escape
from typing import TYPE_CHECKING, Any

from homeassistant.core import Event, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util

from . import tagebuch

if TYPE_CHECKING:
    from .telegram import Menue

_LOGGER = logging.getLogger(__name__)

P = "pf_"  # callback data after the menu prefix
T_BISHER = "\nBisher: {namen}"
T_ANDERE = "Andere …"
T_KEINE = ("Keine", "Keine weitere")
T_KOSTEN = "Was hat es insgesamt gekostet? Schick mir den Betrag als Antwort (z. B. 150)."
T_KOSTEN_FALSCH = "Bitte nur den Betrag, z. B. 150 oder 150,50."
T_FEHLER = "Die Zeile konnte nicht eingetragen werden: {err}"
T_ALT = "Diese Frage ist erledigt."
T_TODO = "\nTo Do: abgehakt {abgehakt}{neu}. Anhänge zieht nur die App mit („Aufgabe verschieben nach …“)."
T_TODO_TEST = "\nTo Do (Test, nichts geändert): würde abhaken {abgehakt}."
T_TEST = "🧪 <b>TEST</b> – es wird nichts markiert oder eingetragen.\n"


def norm(text: str) -> str:
    """Lower case letters and digits only (umlauts kept as base letters)."""
    t = unicodedata.normalize("NFKD", text.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in t if not unicodedata.combining(c)))


def gleiches_haus(zone: str, haus: str | None) -> bool:
    z, h = norm(zone), norm(haus or "")
    return bool(z and h) and (z == h or (len(z) >= 4 and z in h) or (len(h) >= 4 and h in z))


def betrag(text: str) -> float | None:
    m = re.fullmatch(r"\s*(\d+(?:[.,]\d{1,2})?)\s*(?:€|eur|euro)?\s*", text.lower())
    return float(m.group(1).replace(",", ".")) if m else None


def dauer_text(minuten: int) -> str:
    h, m = divmod(minuten, 60)
    return (f"{h} h {m} min" if m else f"{h} h") if h else f"{m} min"


@dataclass
class Besuch:
    nr: int
    zone: str
    haus: str
    tag: date
    minuten: int
    msg_id: int | None = None
    gewaehlt: list[tuple[str | None, str]] = field(default_factory=list)  # (uid or None, name)
    neu: int = 0
    wieder: list[str] = field(default_factory=list)  # names of the chosen models visited before
    wartet: str | None = None  # "name" or "kosten"
    test: bool = False  # nobody is marked, no row is written


class HausDialog:
    def __init__(self, menue: Menue) -> None:
        self.m = menue
        self.c = menue.c
        self.hass = menue.hass
        self.besuch: Besuch | None = None
        self._nr = 0

    @property
    def cfg(self) -> dict[str, Any]:
        return dict((self.c.maps.menue or {}).get("haus") or {})

    def t(self, key: str, **kw: Any) -> str:
        return self.c.maps.texte(key, **kw)

    @callback
    def async_start(self) -> list:
        person = self.cfg.get("person")
        if not person:
            return []
        return [async_track_state_change_event(self.hass, [str(person)], self._on_person),
                self.hass.bus.async_listen("telegram_text", self._on_text)]

    # ------------------------------------------------------------ zones
    def haus_zone(self, name: str) -> str | None:
        """Entity id of the house zone with this name (the state of a person in it)."""
        label = str(self.cfg.get("label") or "haus")
        reg = er.async_get(self.hass)
        for e in reg.entities.values():
            if e.domain == "zone" and label in e.labels:
                st = self.hass.states.get(e.entity_id)
                if st and st.name == name:
                    return e.entity_id
        return None

    def kandidaten(self, haus: str, tag: date, ohne: set[str]) -> list[dict[str, Any]]:
        out = []
        for rec in self.c.models.values():
            if not rec.get("listed") or rec["uid"] in ohne:
                continue
            view = self.c.view(rec)
            if not gleiches_haus(haus, view.get("haus")):
                continue
            ende = view.get("ende")
            if ende is not None and ende < tag:
                continue
            out.append(view)
        out.sort(key=lambda v: str(v.get("name") or "").lower())
        return out

    # ------------------------------------------------------------ events
    async def _on_person(self, event: Event) -> None:
        old, new = event.data.get("old_state"), event.data.get("new_state")
        if old is None or new is None or old.state == new.state:
            return
        zone = self.haus_zone(old.state)
        if zone is None:
            return
        minuten = int((new.last_changed - old.last_changed).total_seconds() // 60)
        if minuten < int(self.cfg.get("mindestens_minuten") or 30):
            return
        try:
            await self.starten(old.state, minuten, dt_util.as_local(old.last_changed).date())
        except Exception:
            _LOGGER.exception("Haus-Frage")

    async def starten(self, haus: str, minuten: int, tag: date, test: bool = False) -> None:
        """Start the dialog for a visit (also by the service p6_companion.haus_besuch)."""
        zone = self.haus_zone(haus)
        if zone is None:
            raise ValueError(f"Keine Haus-Zone namens {haus}")
        self._nr += 1
        self.besuch = Besuch(self._nr, zone, haus, tag, minuten, test=test)
        await self._frage()

    async def _on_text(self, event: Event) -> None:
        d = event.data
        b = self.besuch
        if b is None or not b.wartet or int(d.get("chat_id") or 0) != self.m.chat:
            return
        text = str(d.get("text") or "").strip()
        if not text or text.startswith("/"):
            return
        try:
            if b.wartet == "name":
                b.gewaehlt.append((None, text))
                b.neu += 1  # only in the diary: not known as visited before
                b.wartet = None
                await self._frage()
            elif b.wartet == "kosten":
                wert = betrag(text)
                if wert is None:
                    await self.m._send(T_KOSTEN_FALSCH, session=False)  # noqa: SLF001
                    return
                b.wartet = None
                await self._eintragen(wert)
        except Exception:
            _LOGGER.exception("Haus-Antwort")

    async def button(self, cb_id: str, action: str, msg_id: int) -> None:
        """action: "<nr>_u_<uid>", "<nr>_andere" or "<nr>_keine"."""
        nr, _, was = action.partition("_")
        b = self.besuch
        if b is None or str(b.nr) != nr or b.wartet == "kosten":
            await self.m._answer(cb_id, T_ALT)  # noqa: SLF001
            return
        await self.m._answer(cb_id)  # noqa: SLF001
        if was.startswith("u_"):
            uid = was[2:]
            rec = self.c.models.get(uid)
            if rec is None or any(u == uid for u, _ in b.gewaehlt):
                return
            name = str(self.c.view(rec).get("name") or uid)
            if rec.get("besucht"):
                b.wieder.append(name)
            else:
                b.neu += 1
                if not b.test:
                    await self.c.async_set_flag(uid, "besucht", True)
            if not b.test:
                await self.c.async_set_visit_date(uid, b.tag.isoformat())
            b.gewaehlt.append((uid, name))
            await self._frage(msg_id)
        elif was == "andere":
            b.wartet = "name"
            await self.m._edit(msg_id, self._kopf() + "\n\n" + self.t("haus.name_frage"))  # noqa: SLF001
        elif was == "keine":
            if not b.gewaehlt:
                await self.m._edit(msg_id, self.t("haus.nichts", haus=escape(b.haus)))  # noqa: SLF001
                self.besuch = None
                return
            b.wartet = "kosten"
            await self.m._edit(msg_id, self._kopf() + "\n\n" + T_KOSTEN)  # noqa: SLF001

    # ------------------------------------------------------------ steps
    def _kopf(self) -> str:
        b = self.besuch
        text = (T_TEST if b.test else "") + self.t("haus.frage", dauer=dauer_text(b.minuten), haus=escape(b.haus))
        if b.gewaehlt:
            text += T_BISHER.format(namen=escape(", ".join(n for _, n in b.gewaehlt)))
        return text

    async def _frage(self, msg_id: int | None = None) -> None:
        b = self.besuch
        nr = f"{self.m.prefix}{P}{b.nr}_"
        views = self.kandidaten(b.haus, b.tag, {u for u, _ in b.gewaehlt if u})
        keys = [[[str(v.get("name") or v["uid"]), f"{nr}u_{v['uid']}"]] for v in views]
        keys.append([[T_ANDERE, f"{nr}andere"], [T_KEINE[bool(b.gewaehlt)], f"{nr}keine"]])
        if msg_id:
            await self.m._edit(msg_id, self._kopf(), keys)  # noqa: SLF001
        else:
            b.msg_id = await self.m._send(self._kopf(), keys, session=False)  # noqa: SLF001

    async def _eintragen(self, kosten: float) -> None:
        b = self.besuch
        self.besuch = None
        namen = [n for _, n in b.gewaehlt]
        pfad = str(self.cfg.get("tabelle") or "")
        if not pfad:
            await self.m._send(self.t("haus.fertig_ohne", namen=escape(", ".join(namen))), session=False)  # noqa: SLF001
            return
        e = tagebuch.Eintrag(b.tag, b.haus, namen, b.neu, kosten, b.minuten, wieder=b.wieder)
        worte = tagebuch.Worte(self.t("tagebuch.blatt"), self.t("tagebuch.einzahl"), self.t("tagebuch.mehrzahl"))
        try:
            await self.hass.async_add_executor_job(tagebuch.vorschau if b.test else tagebuch.eintragen, pfad, e, worte)
        except Exception as err:  # noqa: BLE001 - tell the user, the marks stay
            _LOGGER.exception("Tagebuch")
            await self.m._send(T_FEHLER.format(err=escape(str(err))), session=False)  # noqa: SLF001
            return
        n = len(namen)
        todo = ""
        try:
            todo = await self._todo(b, namen)
        except Exception:  # noqa: BLE001 - the diary row is in; To Do is a bonus
            _LOGGER.exception("To Do abhaken")
        await self.m._send(self.t("haus.test_fertig" if b.test else "haus.fertig",  # noqa: SLF001
            datum=b.tag.strftime("%d.%m.%Y"), haus=escape(b.haus), namen=escape(e.markenname), n=n,
            models=self.t("haus.model_einzahl" if n == 1 else "haus.model_mehrzahl"), neu=b.neu,
            kosten=tagebuch.euro(kosten),
            dauer=dauer_text(b.minuten), anmerkung=escape(e.anmerkung)) + todo, session=False)

    async def _todo(self, b: Besuch, namen: list[str]) -> str:
        """Entries "Name im Haus" of the chosen ones in todo_liste: check off (and add to todo_besucht)."""
        liste = str(self.cfg.get("todo_liste") or "")
        if not liste or not namen:
            return ""
        resp = await self.hass.services.async_call("todo", "get_items", {"status": ["needs_action"]}, target={"entity_id": liste},
                                                   blocking=True, return_response=True)
        items = ((resp or {}).get(liste) or {}).get("items") or []
        treffer = todo_treffer(items, namen, b.haus)
        if not treffer:
            return ""
        summaries = [it["summary"] for it in treffer]
        if b.test:
            return T_TODO_TEST.format(abgehakt=escape(", ".join(summaries)))
        for it in treffer:
            await self.hass.services.async_call("todo", "update_item", {"item": it.get("uid") or it["summary"], "status": "completed"},
                                                target={"entity_id": liste}, blocking=True)
        neu = ""
        besucht = str(self.cfg.get("todo_besucht") or "")
        if besucht:
            for it in treffer:
                await self.hass.services.async_call("todo", "add_item", {
                    "item": it["summary"], "description": self.t("haus.todo_beschreibung", datum=b.tag.strftime("%d.%m.%Y"))},
                    target={"entity_id": besucht}, blocking=True)
            neu = self.t("haus.todo_uebernommen")
        return T_TODO.format(abgehakt=escape(", ".join(summaries)), neu=neu)


def todo_treffer(items: list[dict[str, Any]], namen: list[str], haus: str) -> list[dict[str, Any]]:
    """To-do entries "Name im Haus" matching one of the names (and, if the entry names a house, this house)."""
    out = []
    for it in items:
        name, _, im = str(it.get("summary") or "").partition(" im ")
        n = norm(name)
        if not n or (im and not gleiches_haus(haus, im)):
            continue
        if any(norm(x) == n or (len(n) >= 4 and n in norm(x)) or (len(norm(x)) >= 4 and norm(x) in n) for x in namen):
            out.append(it)
    return out
