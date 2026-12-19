"""Telegram menu (/p6 or the command of texte.yaml): suggestions, wish list and visited models, each with all photos and the sedcard."""

from __future__ import annotations

import asyncio
import logging
import re
from html import escape, unescape
from typing import TYPE_CHECKING, Any

from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.util import dt as dt_util

from . import ranking
from .const import OPT_TG_CHAT, OPT_TG_ENTRY
from .haus import P as HAUS, HausDialog
from .render import SITE_NAMES, display_vorlieben, km_text, kontakt_text, tabu_kat, u_html, visible_sedcard

if TYPE_CHECKING:
    from .coordinator import P6CompanionCoordinator

_LOGGER = logging.getLogger(__name__)

TG = "telegram_bot"
PREFIX = "/nt_"
LIMIT = 10  # models per list
ALBUM = 10  # photos per media group (Telegram limit)
PAUSE = 2.0  # seconds between two models, against the flood limit
TEXT_MAX = 4000  # Telegram allows 4096 characters per message
CAPTION_MAX = 1024  # characters of a photo caption (visible text, UTF-16)

LISTS = ("merkliste", "besucht")
TOP = 5  # models per list of menue.yaml (its "anzahl")
T_CLOSE = "Beenden ✖️"
T_CLEAR = "Schließen & Beenden 🗑️"
T_CLOSED = "Menü geschlossen."
T_MERKLISTE = "Merkliste"
T_MERKLISTE_LEER = "Die Merkliste ist leer."
T_HEAD = "<b>{titel}</b> · {n} von {gesamt}"
T_BUSY = "Moment, die letzte Liste kommt noch."
T_GONE = "Das Profil gibt es nicht mehr."
T_MERKEN = ("⭐ Merken", "⭐ Gemerkt ✓")
T_SET = {("interessant", True): "Gemerkt.", ("interessant", False): "Von der Merkliste genommen."}


def preset_filter(preset: dict[str, Any], moeglichst: bool = False) -> dict[str, Any]:
    """Filter values of a menu entry (menue.yaml "bedingungen"); "vorlieben" become preference criteria.

    moeglichst: also its "moeglichst" entries (to underline them, not as conditions).
    """
    cond = dict(preset.get("bedingungen") or {})
    wants = [str(w) for w in cond.pop("vorlieben", None) or []]
    if moeglichst:
        wants += [str(w) for w in preset.get("moeglichst") or []]
    for i, want in enumerate(wants, start=1):
        cond[f"vorliebe_{i}"] = want
    return cond


def _chunks(items: list[str]) -> list[list[str]]:
    """Albums of at most 10 photos, as even as possible (a media group needs at least two)."""
    if not items:
        return []
    count = -(-len(items) // ALBUM)
    size, rest = divmod(len(items), count)
    out, start = [], 0
    for i in range(count):
        end = start + size + (1 if i < rest else 0)
        out.append(items[start:end])
        start = end
    return out


def _visible(text: str) -> int:
    """Length as Telegram counts it: text without HTML tags, in UTF-16 units."""
    plain = unescape(re.sub(r"<[^>]+>", "", text))
    return len(plain.encode("utf-16-le")) // 2


def _join(main: list[str], vor: list[str], link: str) -> str:
    text = "\n".join(main)
    if vor:
        text += "\n\n" + "\n".join(vor)
    return text + (f"\n\n{link}" if link else "")


def _fit(main: list[str], link: str) -> tuple[str, list[str]]:
    """(caption with head and data, data lines that did not fit and come with the buttons)."""
    lines = list(main)
    while len(lines) > 1 and _visible(_join(lines, [], link)) > CAPTION_MAX - 2:
        lines.pop()
    dropped = [x for x in main[len(lines):] if x]
    return _join([*lines, "…"] if dropped else lines, [], link), dropped


def _ids(res: Any) -> list[int]:
    """Message ids of a send service response ({"chats": [{"message_id": id or [ids]}]})."""
    out: list[int] = []
    for chat in (res or {}).get("chats") or []:
        mid = chat.get("message_id")
        out += [int(i) for i in (mid if isinstance(mid, list) else [mid]) if i]
    return out


class Menue:
    """Listens to the menu command and the /nt_ buttons in one chat."""

    prefix = PREFIX

    def __init__(self, hass: HomeAssistant, coordinator: P6CompanionCoordinator) -> None:
        self.hass = hass
        self.c = coordinator
        opts = coordinator.config_entry.options
        self.chat = int(opts.get(OPT_TG_CHAT) or 0)
        self.entry_id = opts.get(OPT_TG_ENTRY) or None
        self._task: asyncio.Task | None = None
        self._fallback: list[list] = []  # without a database (tests)
        self._fallback_markiert: list[str] = []
        self.haus = HausDialog(self)

    @property
    def active(self) -> bool:
        return bool(self.chat)

    def t(self, key: str, **kw: Any) -> str:
        return self.c.maps.texte(key, **kw)

    @property
    def command(self) -> str:
        return "/" + self.t("telegram.befehl").strip().lstrip("/").lower()

    def _list_title(self, kind: str) -> str:
        return T_MERKLISTE if kind == "merkliste" else self.t("telegram.liste_besucht")

    def _set_text(self, flag: str, value: bool) -> str:
        if flag == "besucht":
            return self.t("telegram.gesetzt_besucht" if value else "telegram.entfernt_besucht")
        return T_SET[(flag, value)]

    @callback
    def async_start(self) -> list:
        return [
            self.hass.bus.async_listen("telegram_command", self._on_command),
            self.hass.bus.async_listen("telegram_callback", self._on_callback),
            *self.haus.async_start(),
        ]

    # ------------------------------------------------------------ telegram
    async def _call(self, service: str, data: dict[str, Any], response: bool = False) -> Any:
        if self.entry_id:
            data = {"config_entry_id": self.entry_id, **data}
        return await self.hass.services.async_call(
            TG, service, data, blocking=True, return_response=response or None
        )

    async def _send(self, text: str, keyboard: list | None = None, uid: str | None = None,
                    session: bool = True) -> int | None:
        data: dict[str, Any] = {"chat_id": self.chat, "message": text, "parse_mode": "html",
                                "disable_web_page_preview": True}
        if keyboard is not None:
            data["inline_keyboard"] = keyboard
        ids = _ids(await self._call("send_message", data, True))
        if session:
            self._merken(ids, uid)
        return ids[0] if ids else None

    @property
    def _session(self) -> list[list]:
        """Messages since the last clean-up as [message id, model uid or None]; kept in the database."""
        db = getattr(self.c, "db", None)
        return db.setdefault("telegram_sitzung", []) if isinstance(db, dict) else self._fallback

    @property
    def _markiert(self) -> list[str]:
        """Models marked (interesting or visited) with a button since the last clean-up."""
        db = getattr(self.c, "db", None)
        return db.setdefault("telegram_markiert", []) if isinstance(db, dict) else self._fallback_markiert

    def _merken(self, ids: list[int], uid: str | None) -> None:
        self._session.extend([i, uid] for i in ids)
        self._gespeichert()

    def _gespeichert(self) -> None:
        if save := getattr(self.c, "_schedule_save", None):
            save()

    async def _clean_up(self) -> None:
        """Delete the messages of the session, except the cards of models marked with a button in it."""
        if self._task and not self._task.done():
            self._task.cancel()
        keep = {uid for uid in self._markiert
                if (rec := self.c.models.get(uid)) and (rec.get("interessant") or rec.get("besucht"))}
        for mid, uid in list(self._session):
            if uid in keep:
                continue
            try:
                await self._call("delete_message", {"chat_id": self.chat, "message_id": mid})
            except Exception as err:  # noqa: BLE001 - older than 48 hours or already gone
                _LOGGER.debug("Nachricht %s nicht geloescht: %s", mid, err)
        self._session.clear()
        self._markiert.clear()
        self._gespeichert()

    async def _edit(self, message_id: int, text: str, keyboard: list | None = None) -> None:
        await self._call("edit_message", {"chat_id": self.chat, "message_id": message_id, "message": text,
                                          "parse_mode": "html", "inline_keyboard": keyboard or [],
                                          "disable_web_page_preview": True})

    async def _answer(self, cb_id: str, text: str = "") -> None:
        await self._call("answer_callback_query", {"callback_query_id": cb_id, "message": text})

    # --------------------------------------------------------------- events
    async def _on_command(self, event: Event) -> None:
        d = event.data
        if str(d.get("command") or "").lower() != self.command or int(d.get("chat_id") or 0) != self.chat:
            return
        if d.get("id"):
            self._merken([int(d["id"])], None)  # the command message itself goes with the clean-up too
        await self._menu()

    async def _on_callback(self, event: Event) -> None:
        d = event.data
        data = str(d.get("data") or "")
        if not data.startswith(PREFIX) or int(d.get("chat_id") or 0) != self.chat:
            return
        cb_id = str(d.get("id"))
        msg_id = int((d.get("message") or {}).get("message_id") or 0)
        action = data[len(PREFIX):]
        try:
            await self._button(cb_id, action, msg_id)
        except Exception:
            _LOGGER.exception("Telegram-Taste %s", data)

    async def _button(self, cb_id: str, action: str, msg_id: int) -> None:
        if action.startswith(HAUS):
            await self.haus.button(cb_id, action[len(HAUS):], msg_id)
            return
        if action == "schliessen":
            await self._answer(cb_id)
            await self._edit(msg_id, T_CLOSED)
            return
        if action == "aufraeumen":
            await self._answer(cb_id)
            await self._clean_up()
            return
        preset = action[1:].isdigit() and action.startswith("p") and int(action[1:]) < len(self.presets())
        if action in LISTS or preset:
            if self._task and not self._task.done():
                await self._answer(cb_id, T_BUSY)
                return
            await self._answer(cb_id)
            titel = (self._list_title(action) if action in LISTS else "") or str(self.presets()[int(action[1:])].get("name") or action)
            await self._edit(msg_id, f"<b>{escape(titel)}</b>")
            self._task = self.hass.async_create_background_task(self._send_list(action), "p6_companion telegram")
            return
        flag, _, uid = action.partition("_")
        flag = {"merken": "interessant", "besucht": "besucht"}.get(flag)
        rec = self.c.models.get(uid)
        if flag is None:
            await self._answer(cb_id)
            return
        if rec is None:
            await self._answer(cb_id, T_GONE)
            return
        value = not rec.get(flag)
        await self.c.async_set_flag(uid, flag, value)
        if value and uid not in self._markiert:  # marked in this session: her card survives the clean-up
            self._markiert.append(uid)
            self._gespeichert()
        await self._answer(cb_id, self._set_text(flag, value))
        await self._call("edit_replymarkup", {"chat_id": self.chat, "message_id": msg_id,
                                              "inline_keyboard": self._model_keys(uid)})

    # ----------------------------------------------------------------- menu
    def _counts(self) -> dict[str, int]:
        models = self.c.models.values()
        return {
            "auswahl": sum(1 for r in models if r.get("listed") and not r.get("dublette_von")),
            "merk": len(self.merkliste()),
            "besucht": len(self.besucht()),
        }

    def presets(self) -> list[dict[str, Any]]:
        return list((self.c.maps.menue or {}).get("eintraege") or [])

    async def _menu(self) -> None:
        buttons = [[str(p.get("name") or f"Liste {i + 1}"), f"{PREFIX}p{i}"] for i, p in enumerate(self.presets())]
        buttons += [[T_MERKLISTE, f"{PREFIX}merkliste"], [self._list_title("besucht"), f"{PREFIX}besucht"]]
        keys = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
        keys.append([[T_CLOSE, f"{PREFIX}schliessen"], [T_CLEAR, f"{PREFIX}aufraeumen"]])
        await self._send(self.t("telegram.menue", **self._counts()), keys)

    # ---------------------------------------------------------------- lists
    def preset_liste(self, preset: dict[str, Any]) -> list[tuple[dict[str, Any], ranking.Match, dict[str, Any]]]:
        """Listed, not yet visited models that strictly meet the conditions; best match with the wishes first.

        moeglichst: entries of which at least one is offered; more of them rank higher.
        """
        cond = preset_filter(preset)
        marks = preset_filter(preset, moeglichst=True)  # what to underline
        wanted = [str(x) for x in preset.get("moeglichst") or []]
        f = self.c.filters
        mode = f.get("sortierung") or "entfernung"
        today = dt_util.now().date()
        out = []
        for rec in self.c.models.values():
            # 2.12.8: the same model on several sites is sent once, as the dashboard shows it
            if not rec.get("listed") or rec.get("besucht") or rec.get("uninteressant") or rec.get("dublette_von"):
                continue
            view = self.c.view(rec)
            if view.get("ausgeschlossen") or not ranking.erfuellt(view, cond):
                continue
            n = sum(1 for w in wanted if ranking.hat_vorliebe(view, w))
            if wanted and not n:
                continue
            m, _ = ranking.match(view, f, self.c.gewichte)
            out.append((view, m, marks, n))
        out.sort(key=lambda x: (-x[3], -x[1].score) + ranking._sort_key(x[0], mode, today))  # noqa: SLF001
        return [(v, m, c) for v, m, c, _ in out]

    def merkliste(self) -> list[dict[str, Any]]:
        recs = [r for r in self.c.models.values()
                if r.get("interessant") and not r.get("besucht") and not r.get("uninteressant") and not r.get("dublette_von")]
        views = [self.c.view(r) for r in recs]
        views.sort(key=lambda v: (v["status"] != "gelistet", v.get("distanz") is None, v.get("distanz") or 0))
        return views

    def besucht(self) -> list[dict[str, Any]]:
        views = [self.c.view(r) for r in self.c.models.values()
                 if r.get("besucht") and not r.get("uninteressant") and not r.get("dublette_von")]
        views.sort(key=lambda v: v.get("besucht_am") or "", reverse=True)
        return views

    async def _send_list(self, kind: str) -> None:
        try:
            if kind.startswith("p"):
                preset = self.presets()[int(kind[1:])]
                titel = str(preset.get("name") or kind)
                items = self.preset_liste(preset)
                limit = int((self.c.maps.menue or {}).get("anzahl") or TOP)
                empty = self.t("telegram.leer_preset")
            else:
                views = self.merkliste() if kind == "merkliste" else self.besucht()
                items = [(v, None, None) for v in views]
                titel, limit = self._list_title(kind), LIMIT
                empty = T_MERKLISTE_LEER if kind == "merkliste" else self.t("telegram.leer_besucht")
            if not items:
                await self._send(empty)
            else:
                shown = items[:limit]
                await self._send(T_HEAD.format(titel=escape(titel), n=len(shown), gesamt=len(items)))
                for i, (view, match, cond) in enumerate(shown):
                    if i:
                        await asyncio.sleep(PAUSE)
                    await self._send_model(view, match, cond)
        except Exception:
            _LOGGER.exception("Telegram-Liste %s", kind)
        await self._menu()

    # ---------------------------------------------------------------- model
    def _base_url(self) -> str:
        try:
            return get_url(self.hass, allow_external=False, allow_cloud=False, prefer_external=False)
        except NoURLAvailableError:
            return get_url(self.hass)

    def _model_keys(self, uid: str) -> list:
        rec = self.c.models.get(uid) or {}
        return [[[T_MERKEN[bool(rec.get("interessant"))], f"{PREFIX}merken_{uid}"],
                 [self.t("telegram.knopf_besucht_an" if rec.get("besucht") else "telegram.knopf_besucht"),
                  f"{PREFIX}besucht_{uid}"]]]

    async def _send_model(self, view: dict[str, Any], match: ranking.Match | None,
                          cond: dict[str, Any] | None = None) -> None:
        """Photos with the sedcard as their caption, then the buttons (an album cannot carry buttons).

        A caption holds at most 1024 characters: what does not fit (preferences, taboos) goes with the buttons.
        """
        main, vor, link = self.sedcard_parts(view, match, cond)
        keys = self._model_keys(view["uid"])
        base = self._base_url()
        photos = [base + url for url in view.get("bilder") or []]
        uid = view["uid"]
        if not photos:
            await self._send(self.sedcard(view, match, cond), keys, uid)
            return
        caption, rest = _join(main, vor, link), None
        if _visible(caption) > CAPTION_MAX:
            caption, dropped = _fit(main, link)
            rest = _join([main[0], *dropped], vor, "")
        try:
            if len(photos) == 1:
                res = await self._call("send_photo", {
                    "chat_id": self.chat, "url": photos[0], "verify_ssl": False, "caption": caption,
                    "parse_mode": "html", "disable_notification": True, **({} if rest else {"inline_keyboard": keys})},
                    True)
                self._merken(_ids(res), uid)
            else:
                for i, album in enumerate(_chunks(photos)):
                    media = [{"media_type": "photo", "url": u, "verify_ssl": False} for u in album]
                    if i == 0:
                        media[0]["caption"] = caption
                    res = await self._call("send_media_group", {"chat_id": self.chat, "disable_notification": True,
                                                                "parse_mode": "html", "media": media}, True)
                    self._merken(_ids(res), uid)
        except Exception as err:  # noqa: BLE001 - the sedcard still comes, as text
            _LOGGER.warning("Bilder von %s nicht gesendet: %s", view["uid"], err)
            await self._send(self.sedcard(view, match, cond), keys, uid)
            return
        if rest is not None or len(photos) > 1:
            await self._send(rest if rest is not None else main[0], keys, uid)

    def sedcard_parts(self, view: dict[str, Any], match: ranking.Match | None,
                      cond: dict[str, Any] | None = None) -> tuple[list[str], list[str], str]:
        """(head and data lines, preference lines, link); the first line is the name.

        Underlined: what fulfils a wish of the filters or a condition of the menu entry (cond).
        """
        repl = self.c.maps.replace
        fmarks, vmarks = ranking.marks(view, self.c.filters)
        if cond:
            f2, v2 = ranking.marks(view, cond)
            fmarks, vmarks = fmarks | f2, vmarks | v2
        alter = view["sedcard"].get("alter")
        lines = [f"<b>{escape(view['name'])}{f', {alter}' if alter else ''}</b>"]
        where = [x for x in (view.get("haus"), view.get("ort"), km_text(view.get("distanz")),
                             SITE_NAMES.get(view["site"])) if x]
        lines.append(escape(" · ".join(where)))
        if view.get("anwesend"):
            lines.append("🟢 anwesend")
        if view.get("zeitraum"):
            lines.append(escape(view["zeitraum"]))
        if match is not None:
            treffer = "alle Kriterien" if match.exact else f"{match.hits} von {match.total} Kriterien"
            lines.append(f"🎯 {treffer}")
            fehlt = [c for c in match.missing if c not in match.tabus]
            if fehlt:
                lines.append(f"fehlt: {escape(', '.join(self._missing(fehlt)))}")
            if match.tabus:
                lines.append(f"Tabu: {escape(', '.join(self._missing(match.tabus)))}")
        if kontakt := kontakt_text(view):
            lines.append(kontakt)
        if view.get("besucht_am"):
            lines.append(escape(self.t("status.besucht_am_datum",
                                       datum=dt_util.parse_date(view["besucht_am"]).strftime("%d.%m.%Y"))))
        fields = visible_sedcard(view["sedcard"], self.c.hidden_fields, repl, view.get("anzeige"), fmarks)
        if fields:
            lines.append("")
            lines += [u_html(f"<b>{escape(repl.felder.get(label, label))}:</b> {escape(text)}")
                      for _, label, text in fields]
        vor = display_vorlieben(view["vorlieben"], view.get("aufpreise", {}), repl, self.c.hidden_vorlieben,
                                view.get("vorlieben_original"), vmarks, view.get("tabu_kategorien"))
        vor_lines = [u_html(f"<b>{escape(cat)}:</b> {escape(', '.join(items))}") for cat, items in vor
                     if not tabu_kat(cat, repl)]
        for cat, items in vor:  # taboos set apart, struck through: not to be read as offers
            if tabu_kat(cat, repl):
                vor_lines += [""] if vor_lines else []
                vor_lines.append(u_html(f"⛔ <b>{escape(cat)}:</b> <s>{escape(', '.join(items))}</s>"))
        links = view.get("links") or ([{"seite": SITE_NAMES.get(view["site"], view["site"]), "url": view["url"]}]
                                      if view.get("url") else [])
        link = " · ".join(f'<a href="{escape(x["url"], quote=True)}">Profil auf {escape(x["seite"])}</a>' for x in links)
        return lines, vor_lines, link

    def sedcard(self, view: dict[str, Any], match: ranking.Match | None, cond: dict[str, Any] | None = None) -> str:
        main, vor, link = self.sedcard_parts(view, match, cond)
        text = _join(main, vor, "")
        tail = f"\n\n{link}" if link else ""
        if len(text) + len(tail) > TEXT_MAX:
            cut = text[: TEXT_MAX - len(tail) - 2]
            text = cut[: cut.rfind("\n")] + "\n…"
        return text + tail

    def _missing(self, missing: list[str]) -> list[str]:
        repl = self.c.maps.replace
        out = []
        for crit in missing:
            if crit.startswith("vorliebe_"):
                want = str(self.c.filters.get(crit) or "")
                out.append(repl.item(want.split("|", 1)[-1]) if "|" in want else f"Vorliebe {crit[9:]}")
            else:
                label = ranking.CRITERIA[crit][0]
                out.append(repl.felder.get(label, label))
        return out
