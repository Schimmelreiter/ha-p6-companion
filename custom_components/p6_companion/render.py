"""Markdown for dashboard cards and the detail popup (display names applied here)."""

from __future__ import annotations

from html import escape
from typing import Any

from .const import SITE_NAMES
from .mapping import Replacements
from .schema import FIELDS, category_rank

TABUS = "Tabus"
# underline marks; they survive escaping and become <u> at the end (u_html)
U_OPEN, U_CLOSE = "\x01", "\x02"


def _u(text: str, on: bool) -> str:
    return f"{U_OPEN}{text}{U_CLOSE}" if on else text


TABU_COLOR = "#ff8a8a"  # light red, readable on dark backgrounds


def tabu_kat(cat: str, repl: Replacements) -> bool:
    """Is this displayed category the taboos? (they are set apart from the offers)"""
    return cat == repl.category(TABUS)


def _md_vor(vor: list[tuple[str, list[str]]], repl: Replacements) -> str:
    offers = [f"**{cat}:** {', '.join(items)}" for cat, items in vor if not tabu_kat(cat, repl)]
    text = "  \n".join(offers)
    for cat, items in vor:
        if tabu_kat(cat, repl):
            line = f'⛔ <font color="{TABU_COLOR}"><b>{cat}:</b> {", ".join(items)}</font>'
            text = f"{text}\n\n{line}" if text else line
    return text


def u_html(text: str) -> str:
    return text.replace(U_OPEN, "<u>").replace(U_CLOSE, "</u>")


def _marks(view: dict[str, Any]) -> tuple[set[str], set[str]]:
    m = view.get("marken") or (set(), set())
    return set(m[0]), set(m[1])

# order of fields on the card
CARD_FIELDS = [
    "figur", "groesse", "gewicht", "koerbchen", "konfektion", "hauttyp",
    "haarfarbe", "haarlaenge", "tattoos", "piercings", "intimrasur", "koerperhaar", "brueste", "herkunft",
    "sprachen", "temperament", "orientierung", "raucher", "empfang",
]


def km_text(km: float | None) -> str | None:
    if km is None:
        return None
    return f"{km:.1f} km".replace(".", ",") if km < 10 else f"{km:.0f} km"


def _value(key: str, value: Any, sedcard: dict[str, Any], repl: Replacements | None = None) -> str:
    show = repl.value if repl else str
    if isinstance(value, list):
        items = [show(v) for v in value]
        if key == "empfang":
            items = [v[:1].upper() + v[1:] for v in items]
        return ", ".join(items)
    if key == "groesse":
        return f"{value} cm"
    if key == "gewicht":
        return f"{value} kg"
    if repl and key not in ("groesse", "gewicht", "koerbchen"):
        value = show(value)
    if key == "figur":
        extra = [str(x) for x in (sedcard.get("figur_original"), sedcard.get("figur_hinweis")) if x]
        return f"{value} ({', '.join(extra)})" if extra else str(value)
    if key == "koerbchen":
        text = str(sedcard.get("koerbchen_text") or "")
        text = text if len(text) > 2 else str(value)
        art = sedcard.get("brueste")  # natural or silicone: beside the cup, filtered on its own
        return f"{text} ({repl.value(art) if repl else art})" if art else text
    return str(value)


def visible_sedcard(
    sedcard: dict[str, Any], hidden: set[str], repl: Replacements | None = None, anzeige: dict[str, str] | None = None,
    marks: set[str] | None = None,
) -> list[tuple[str, str, str]]:
    """[(key, canonical label, text)] for relevant, non-empty fields; anzeige: texts with umbrella terms.

    marks: fields that fulfil a wish, their text is marked for underlining (u_html).
    """
    out = []
    skip = ("alter", "koerbchen_text", "figur_hinweis", "figur_original", "brueste")
    keys = CARD_FIELDS + [k for k in sedcard if k not in CARD_FIELDS and k not in skip]
    for key in keys:
        if key in hidden or key not in sedcard or key in ("alter", "geschlecht", "brueste"):
            continue
        val = sedcard[key]
        if val in (None, "", []):
            continue
        label = FIELDS.get(key, (key[2:].replace("_", " ").capitalize() if key.startswith("x_") else key, ""))[0]
        if anzeige and key in anzeige and not anzeige[key]:
            continue  # nothing left to show (gruppen.yaml anzeige_weglassen)
        text = (anzeige or {}).get(key) or _value(key, val, sedcard, repl)
        marked = key in (marks or ()) or key == "koerbchen" and "brueste" in (marks or ())
        out.append((key, label, _u(text, marked)))
    return out


def display_vorlieben(
    vorlieben: dict[str, list[str]], aufpreise: dict[str, str], repl: Replacements, hidden: set[str],
    original: dict[str, dict[str, str]] | None = None, marks: set[str] | None = None,
    tabu_kategorien: dict[str, str] | None = None,
) -> list[tuple[str, list[str]]]:
    """hidden: category names and single entries as 'Kategorie|Eintrag' (category wins).

    original: renamed entries -> their old name, shown in brackets. A taboo shows the replacement of its
    entry, else the text of the site (original); it is hidden when its entry is struck or deselected as an
    offer (tabu_kategorien: category of that offer). marks: "Kategorie|Eintrag" to underline.
    """
    out = []
    visible = repl.visible_categories({c: i for c, i in vorlieben.items() if c != TABUS})
    if vorlieben.get(TABUS) and TABUS not in repl.kategorien_ausblenden:
        kats = tabu_kategorien or {}

        def offer_hidden(item: str) -> bool:
            cat = kats.get(item)
            return repl.is_struck(item) or bool(cat) and (
                cat in hidden or cat in repl.kategorien_ausblenden or f"{cat}|{item}" in hidden)

        visible[TABUS] = [i for i in vorlieben[TABUS] if not offer_hidden(i)]
    for cat in sorted(visible, key=category_rank):
        if cat in hidden:
            continue
        shown = []
        for item in visible[cat]:
            if f"{cat}|{item}" in hidden:
                continue
            old = (original or {}).get(cat, {}).get(item)
            if cat == TABUS:
                text = repl.eintraege.get(item) or old or item
            else:
                text = repl.item(item)
                if old:
                    text = f"{text} ({repl.item(old)})"
            extra = aufpreise.get(f"{cat}|{item}")
            shown.append(_u(f"{text} ({extra})" if extra else text, f"{cat}|{item}" in (marks or ())))
        if shown:
            out.append((repl.category(cat), shown))
    return out


def status_line(view: dict[str, Any]) -> str:
    if view["status"] == "gelistet":
        return "gelistet"
    if view["status"] == "dauerhaft":
        text = view.get("text_dauerhaft") or "dauerhaft gespeichert"
        return f"{text} · {view['text_besucht_am']}" if view.get("text_besucht_am") else text
    days = view.get("tage_verbleibend")
    when = "heute" if not days else f"in {days} {'Tag' if days == 1 else 'Tagen'}"
    return f"⚠️ **nicht mehr gelistet – wird {when} gelöscht**"


def _head(view: dict[str, Any]) -> list[str]:
    name = view["name"]
    alter = view["sedcard"].get("alter")
    lines = [f"### {name}{f', {alter}' if alter else ''}"]
    sites = " + ".join(x["seite"] for x in view.get("links") or []) or SITE_NAMES.get(view["site"])
    where = [x for x in (view.get("haus"), view.get("ort"), km_text(view.get("distanz")), sites) if x]
    lines.append(" · ".join(where))
    if view.get("anwesend"):
        lines.append("🟢 **anwesend**")
    if view.get("zeitraum"):
        lines.append(f"**{view['zeitraum']}**")
    return lines


# list-like fields that can get long -> shown below the table, full width
LONG_FIELDS = {"sprachen", "temperament", "empfang", "kategorie"}


def two_columns(pairs: list[tuple[str, str]]) -> str:
    """HTML table with two label/value columns, filled top-down (left half, then right half)."""
    half = (len(pairs) + 1) // 2
    left, right = pairs[:half], pairs[half:]
    cell = lambda p: f'<td width="50%"><b>{escape(p[0])}:</b> {escape(p[1])}</td>' if p else '<td width="50%"></td>'  # noqa: E731
    rows = [f"<tr>{cell(left[i])}{cell(right[i] if i < len(right) else None)}</tr>" for i in range(half)]
    return f'<table width="100%">{"".join(rows)}</table>'


def card_markdown(
    view: dict[str, Any], repl: Replacements, hidden_fields: set[str], hidden_cats: set[str], image: bool = True
) -> str:
    parts = []
    if image and view.get("bild"):
        parts.append(f'<img src="{view["bild"]}" width="100%">')
    parts += _head(view)
    fields = visible_sedcard(view["sedcard"], hidden_fields, repl, view.get("anzeige"), _marks(view)[0])
    short = [(repl.felder.get(label, label), text) for key, label, text in fields if key not in LONG_FIELDS]
    long = [(repl.felder.get(label, label), text) for key, label, text in fields if key in LONG_FIELDS]
    if short:
        parts.append(two_columns(short))
    if long:
        parts.append("  \n".join(f"**{label}:** {text}" for label, text in long))
    vor = display_vorlieben(view["vorlieben"], view.get("aufpreise", {}), repl, hidden_cats,
                            view.get("vorlieben_original"), _marks(view)[1], view.get("tabu_kategorien"))
    if vor:
        parts.append(_md_vor(vor, repl))
    parts.append(f"`{view['uid']}` · {status_line(view)}")
    return u_html("\n\n".join(parts))


def details_markdown(
    view: dict[str, Any], repl: Replacements, hidden_fields: set[str], hidden_cats: set[str], part: str = "all"
) -> str:
    """part: all (head, data, photos) | head (name, place, period) | body (data without photos)."""
    head = _head(view)
    if view.get("titel") and view["titel"] != view["name"]:
        head.append(f"_{view['titel']}_")
    if part == "head":
        return "\n\n".join(head)
    parts = [] if part == "body" else head
    fields = visible_sedcard(view["sedcard"], hidden_fields, repl, view.get("anzeige"), _marks(view)[0])
    if view["sedcard"].get("alter") and "alter" not in hidden_fields:
        fields.insert(0, ("alter", "Alter", str(view["sedcard"]["alter"])))
    if fields:
        rows = [f"| {repl.felder.get(label, label)} | {text} |" for _, label, text in fields]
        parts.append("| | |\n|---|---|\n" + "\n".join(rows))
    vor = display_vorlieben(view["vorlieben"], view.get("aufpreise", {}), repl, hidden_cats,
                            view.get("vorlieben_original"), _marks(view)[1], view.get("tabu_kategorien"))
    if vor:
        parts.append("#### Vorlieben\n" + _md_vor(vor, repl))
    if view.get("preise") and "preise" not in hidden_fields:
        prices = [price_text(p) if view["site"] == "kinky" else p for p in view["preise"]]
        parts.append("#### Preise\n" + "  \n".join(prices))
    if view.get("beschreibung") and "beschreibung" not in hidden_fields:
        parts.append("#### Beschreibung\n" + view["beschreibung"])
    info = [f"`{view['uid']}`", status_line(view)]
    if view.get("url") and view["status"] == "gelistet":
        info.append(f"[Profil auf {SITE_NAMES.get(view['site'], view['site'])}]({view['url']})")
    parts.append(" · ".join(info))
    # all photos in full size below the data (scaled down to the popup width only)
    if part == "all":
        parts += [f'<img src="{url}">' for url in view.get("bilder") or []]
    return u_html("\n\n".join(parts))


# ------------------------------------------------------------------ prices
_PRICE_HEADS = {"prijzen", "preise", "prices", "prijs", "preis", "price", "tarieven", "tarife"}
_PRICE_WORDS = [
    (r"\bhalf uur\b", "30 Min."), (r"\bhalfuur\b", "30 Min."), (r"\bkwartier\b", "15 Min."),
    (r"\b(\d+)\s*minuten\b", r"\1 Min."), (r"\b(\d+)\s*min\.?(?=\s|$|:)", r"\1 Min."),
    (r"\b(\d+)\s*uur\b", r"\1 Std."), (r"\buur\b", "Std."), (r"\bnacht\b", "Nacht"),
    (r"\bper\b", "pro"), (r"\bminuten\b", "Min."),
]


def price_text(line: str) -> str:
    """'Prijzen: 30 minuten € 100' -> '30 Min.: 100 €' (kinky.nl texts are Dutch)."""
    import re

    text = " ".join(str(line).split())
    head, sep, rest = text.partition(":")
    prefix = ""
    if sep and head.strip().lower() in _PRICE_HEADS:
        text = rest.strip()
    elif sep and re.search(r"\d", rest) and not re.search(r"\d", head):
        prefix, text = f"{head.strip()} · ", rest.strip()
    for pattern, repl in _PRICE_WORDS:
        text = re.sub(pattern, repl, text, flags=re.I)
    text = re.sub(r"€\s*(\d+(?:[.,]\d+)?)", r"\1 €", text)
    m = re.match(r"^(.*?)[\s:]+(\d+(?:[.,]\d+)?\s*€.*)$", text)
    if m and m.group(1) and not m.group(1).endswith(":"):
        text = f"{m.group(1)}: {m.group(2)}"
    return prefix + text


# ------------------------------------------------------------- HTML for the own dashboard card
def _h(text: Any) -> str:
    return escape(str(text), quote=True)


def _head_html(view: dict[str, Any]) -> str:
    alter = view["sedcard"].get("alter")
    name = f'{_h(view["name"])}{_h(f", {alter}") if alter else ""}'
    url = str(view.get("url") or "")
    if url.startswith(("https://", "http://")):  # 2.11.1: the name opens the profile
        name = f'<a href="{_h(url)}" target="_blank" rel="noopener noreferrer">{name}</a>'
    out = [f"<h3>{name}</h3>"]
    sites = " + ".join(x["seite"] for x in view.get("links") or []) or SITE_NAMES.get(view["site"])
    where = [x for x in (view.get("haus"), view.get("ort"), km_text(view.get("distanz")), sites) if x]
    if where:
        out.append(f'<div class="where">{_h(" · ".join(where))}</div>')
    if view.get("anwesend"):
        out.append('<div class="present">🟢 <b>anwesend</b></div>')
    if view.get("zeitraum"):
        out.append(f'<div class="period"><b>{_h(view["zeitraum"])}</b></div>')
    return "".join(out)


def _status_html(view: dict[str, Any]) -> str:
    text = status_line(view)
    if text.startswith("⚠️"):
        return f'<span class="warn">{_h(text.replace("**", ""))}</span>'
    return _h(text)


def _vorlieben_html(view: dict[str, Any], repl: Replacements, hidden: set[str]) -> str:
    vor = display_vorlieben(view["vorlieben"], view.get("aufpreise", {}), repl, hidden,
                            view.get("vorlieben_original"), _marks(view)[1], view.get("tabu_kategorien"))
    return "".join(
        f'<div class="tabu">⛔ <b>{_h(cat)}:</b> {_h(", ".join(items))}</div>' if tabu_kat(cat, repl)
        else f"<div><b>{_h(cat)}:</b> {_h(', '.join(items))}</div>" for cat, items in vor)


KONTAKT_ICON = {"festnetz": "☎️", "mobil": "📱", "telefon": "📞", "whatsapp": "💬 WhatsApp", "telegram": "✈️ Telegram"}


def kontakt_html(view: dict[str, Any]) -> str:
    """Phone numbers and messengers as links (tel:, wa.me, t.me)."""
    links = []
    for k in view.get("kontakt") or []:
        icon = KONTAKT_ICON.get(k.get("art"), "📞")
        text = icon if k.get("art") in ("whatsapp", "telegram") else f"{icon} {k.get('nummer')}"
        links.append(f'<a href="{_h(k.get("url"))}" target="_blank" rel="noopener noreferrer">{_h(text)}</a>')
    return f'<div class="kontakt">{" · ".join(links)}</div>' if links else ""


def links_html(view: dict[str, Any]) -> str:
    """Profile links, one per site (several when the model was found on several sites)."""
    links = [f'<a href="{_h(x["url"])}" target="_blank" rel="noopener noreferrer">{_h(x["seite"])}</a>'
             for x in view.get("links") or []]
    return f'<div class="links">🔗 {" · ".join(links)}</div>' if links else ""


def kontakt_text(view: dict[str, Any]) -> str:
    """The same for Telegram (HTML subset)."""
    from html import escape

    out = []
    for k in view.get("kontakt") or []:
        icon = KONTAKT_ICON.get(k.get("art"), "📞")
        if k.get("art") in ("whatsapp", "telegram"):
            out.append(f'<a href="{escape(k.get("url") or "", quote=True)}">{escape(icon)}</a>')
        else:
            out.append(f"{icon} {escape(k.get('nummer') or '')}")
    return " · ".join(out)


def card_html(view: dict[str, Any], repl: Replacements, hidden_fields: set[str], hidden: set[str]) -> str:
    parts = [_head_html(view)]
    fields = visible_sedcard(view["sedcard"], hidden_fields, repl, view.get("anzeige"), _marks(view)[0])
    short = [(repl.felder.get(label, label), text) for key, label, text in fields if key not in LONG_FIELDS]
    long = [(repl.felder.get(label, label), text) for key, label, text in fields if key in LONG_FIELDS]
    if short:
        parts.append(two_columns(short).replace('<table width="100%">', '<table class="pairs">'))
    if long:
        parts.append('<div class="long">' + "".join(f"<div><b>{_h(a)}:</b> {_h(b)}</div>" for a, b in long) + "</div>")
    vor = _vorlieben_html(view, repl, hidden)
    if vor:
        parts.append(f'<div class="vor">{vor}</div>')
    if kontakt := kontakt_html(view):
        parts.append(kontakt)
    if len(view.get("links") or []) > 1:
        parts.append(links_html(view))
    parts.append(f'<div class="status"><code>{_h(view["uid"])}</code> · {_status_html(view)}</div>')
    return u_html("".join(parts))


def details_head_html(view: dict[str, Any]) -> str:
    out = _head_html(view)
    if view.get("titel") and view["titel"] != view["name"]:
        out += f'<div class="title"><i>{_h(view["titel"])}</i></div>'
    return out


def details_body_html(view: dict[str, Any], repl: Replacements, hidden_fields: set[str], hidden: set[str]) -> str:
    parts = []
    fields = visible_sedcard(view["sedcard"], hidden_fields, repl, view.get("anzeige"), _marks(view)[0])
    if view["sedcard"].get("alter") and "alter" not in hidden_fields:
        fields.insert(0, ("alter", "Alter", str(view["sedcard"]["alter"])))
    if fields:
        rows = "".join(f"<tr><th>{_h(repl.felder.get(label, label))}</th><td>{_h(text)}</td></tr>" for _, label, text in fields)
        parts.append(f'<table class="sedcard">{rows}</table>')
    vor = _vorlieben_html(view, repl, hidden)
    if vor:
        parts.append(f"<h4>Vorlieben</h4><div class=\"vor\">{vor}</div>")
    if view.get("preise") and "preise" not in hidden_fields:
        prices = "".join(f"<div>{_h(price_text(p) if view['site'] == 'kinky' else p)}</div>" for p in view["preise"])
        parts.append(f"<h4>Preise</h4>{prices}")
    if view.get("beschreibung") and "beschreibung" not in hidden_fields:
        parts.append(f'<h4>Beschreibung</h4><div class="text">{_h(view["beschreibung"])}</div>')
    if kontakt := kontakt_html(view):
        parts.append(kontakt)
    info = [f"<code>{_h(view['uid'])}</code>", _status_html(view)]
    for x in view.get("links") or []:
        if view["status"] == "gelistet" or x["url"] != view.get("url"):
            info.append(f'<a href="{_h(x["url"])}" target="_blank" rel="noopener noreferrer">Profil auf {_h(x["seite"])}</a>')
    parts.append(f'<div class="status">{" · ".join(info)}</div>')
    return u_html("".join(parts))
