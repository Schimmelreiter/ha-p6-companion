"""Add a row to the diary sheet (texte.yaml tagebuch.blatt) of the visit table (OpenDocument spreadsheet) without LibreOffice.

The file is a zip with content.xml. The row is a copy of the last diary row (its cell formats) with new contents,
put after the last row with an earlier or the same date. Afterwards the cached results of all formulas of the
workbook that only use SUM, cell references (also to other sheets) and arithmetic are calculated again, so
totals on other sheets (e.g. "SUM($Tagebuch.E2:E1000)") are right before LibreOffice opens the file.
"""

from __future__ import annotations

import html
import os
import re
import tempfile
import zipfile
from dataclasses import dataclass, field
from datetime import date

HEADER = "Datum"
COLUMNS = 12  # cells kept one by one per row (the rest stays as XML)
ROW = re.compile(r"<table:table-row\b([^>]*?)(?:/>|>(.*?)</table:table-row>)", re.S)
CELL = re.compile(r"<table:(table-cell|covered-table-cell)\b([^>]*?)(?:/>|>(.*?)</table:\1>)", re.S)
REPEAT_COLS = re.compile(r'\s*table:number-columns-repeated="(\d+)"')
REPEAT_ROWS = re.compile(r'\s*table:number-rows-repeated="(\d+)"')
VALUE_ATTRS = re.compile(r'\s*(office|calcext):[a-z-]+="[^"]*"')
TABLE = re.compile(r'<table:table table:name="([^"]*)"')


def _attr(attrs: str, name: str) -> str | None:
    m = re.search(rf'\b{re.escape(name)}="([^"]*)"', attrs)
    return html.unescape(m.group(1)) if m else None


def _esc(text: str) -> str:
    return html.escape(text, quote=True)


@dataclass
class Zelle:
    tag: str
    attrs: str
    body: str | None

    @property
    def wert(self) -> float | None:
        v = _attr(self.attrs, "office:value")
        return float(v) if v is not None else None

    @property
    def datum(self) -> str | None:
        return _attr(self.attrs, "office:date-value")

    @property
    def formel(self) -> str | None:
        return _attr(self.attrs, "table:formula")

    @property
    def text(self) -> str:
        if not self.body:
            return ""
        return html.unescape(re.sub(r"<[^>]+>", "", self.body))

    def xml(self, repeat: int = 1) -> str:
        attrs = self.attrs + (f' table:number-columns-repeated="{repeat}"' if repeat > 1 else "")
        if self.body is None:
            return f"<table:{self.tag}{attrs}/>"
        return f"<table:{self.tag}{attrs}>{self.body}</table:{self.tag}>"


@dataclass
class Zeile:
    attrs: str
    zellen: list[Zelle]
    rest: str
    wiederholt: int = 1

    @classmethod
    def lesen(cls, attrs: str, body: str | None) -> Zeile:
        zellen: list[Zelle] = []
        rest: list[str] = []
        for m in CELL.finditer(body or ""):
            tag, a, inner = m.group(1), m.group(2), m.group(3)
            n = int((REPEAT_COLS.search(a) or [0, 1])[1])
            a = REPEAT_COLS.sub("", a)
            while n and len(zellen) < COLUMNS:
                zellen.append(Zelle(tag, a, inner))
                n -= 1
            if n:
                rest.append(Zelle(tag, a, inner).xml(n))
        rep = REPEAT_ROWS.search(attrs)
        return cls(attrs, zellen, "".join(rest), int(rep.group(1)) if rep else 1)

    def xml(self) -> str:
        return f"<table:table-row{self.attrs}>{''.join(z.xml() for z in self.zellen)}{self.rest}</table:table-row>"

    def text(self, i: int) -> str:
        return self.zellen[i].text if i < len(self.zellen) else ""

    @property
    def leer(self) -> bool:
        return not any(z.text or z.wert is not None or z.datum for z in self.zellen)


@dataclass
class Blatt:
    name: str
    start: int  # offset of its first row in content.xml
    ende: int  # offset after its last row
    zeilen: list[Zeile]


def _blaetter(xml: str) -> list[Blatt]:
    out = []
    for m in TABLE.finditer(xml):
        t1 = xml.index("</table:table>", m.start())
        zeilen, start, ende = [], None, None
        for r in ROW.finditer(xml, m.start(), t1):
            start = r.start() if start is None else start
            ende = r.end()
            zeilen.append(Zeile.lesen(r.group(1), r.group(2)))
        if start is not None:
            out.append(Blatt(html.unescape(m.group(1)), start, ende, zeilen))
    return out


@dataclass
class Eintrag:
    datum: date
    haus: str
    namen: list[str]
    neu: int
    kosten: float | None
    dauer: int | None
    anmerkung: str = ""  # empty: numbered like the rows before ("Model 024", "Wiederholung (Model 002)")
    wieder: list[str] = field(default_factory=list)  # names of the models visited before

    @property
    def markenname(self) -> str:
        return " & ".join(self.namen)


@dataclass
class Worte:
    """Words of the diary (texte.yaml): sheet name, "Model 024", "Models 024 & 025"."""

    blatt: str = "Tagebuch"
    einzahl: str = "Model"
    mehrzahl: str = "Models"

    @property
    def nummern_re(self) -> re.Pattern[str]:
        worte = sorted({self.einzahl, self.mehrzahl}, key=len, reverse=True)
        return re.compile(r"(?:" + "|".join(re.escape(w) for w in worte) + r")\s+(\d{3}(?:\s*&\s*\d{3})*)")

    def liste(self, nummern: list[int]) -> str:
        return f"{self.mehrzahl if len(nummern) > 1 else self.einzahl} " + " & ".join(f"{n:03d}" for n in nummern)


def nummern(blatt: Blatt, worte: Worte | None = None) -> tuple[int, dict[str, int]]:
    """Highest number of a model in the notes, and name -> number (from rows with as many names as numbers)."""
    hoechste, namen = 0, {}
    _NUMMERN = (worte or Worte()).nummern_re
    for z in blatt.zeilen:
        text = z.text(7)
        alle = [int(n) for m in _NUMMERN.finditer(text) for n in re.findall(r"\d{3}", m.group(1))]
        hoechste = max([hoechste, *alle])
        eigene = [int(n) for m in _NUMMERN.finditer(re.sub(r"Wiederholung\s*\([^)]*\)", "", text))
                  for n in re.findall(r"\d{3}", m.group(1))]
        teile = [n.strip() for n in z.text(2).split("&") if n.strip()]
        if eigene and len(eigene) == len(teile):
            for name, n in zip(teile, eigene, strict=True):
                namen.setdefault(name.lower(), n)
    return hoechste, namen


def anmerkung(blatt: Blatt, e: Eintrag, worte: Worte | None = None) -> str:
    """"Model 024" / "Models 024 & 025" for new models, "Wiederholung (Model 002)" for the others."""
    worte = worte or Worte()
    hoechste, bekannt = nummern(blatt, worte)
    wieder = {n.lower() for n in e.wieder}
    neue = [hoechste + i + 1 for i in range(sum(1 for n in e.namen if n.lower() not in wieder))]
    alte = [bekannt[n.lower()] for n in e.namen if n.lower() in wieder and n.lower() in bekannt]
    teile = [worte.liste(neue)] if neue else []
    if wieder:
        teile.append(f"Wiederholung ({worte.liste(alte)})" if alte else "Wiederholung")
    return " · ".join(teile)


def euro(wert: float, cent: bool = False) -> str:
    """1234.5 -> "1.234,50 €" (cent=False: whole amounts without ",00")."""
    text = f"{wert:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if not cent and text.endswith(",00"):
        text = text[:-3]
    return f"{text} €"


def _leer(v: Zelle) -> Zelle:
    return Zelle("table-cell", VALUE_ATTRS.sub("", re.sub(r'\s*table:formula="[^"]*"', "", v.attrs)), None)


def _text(v: Zelle, text: str) -> Zelle:
    z = _leer(v)
    if not text:
        return z
    return Zelle("table-cell", z.attrs + ' office:value-type="string" calcext:value-type="string"',
                 f"<text:p>{_esc(text)}</text:p>")


def _zahl(v: Zelle, wert: float | None) -> Zelle:
    z = _leer(v)
    if wert is None:
        return z
    if _attr(v.attrs, "office:value-type") == "currency":
        cur = _attr(v.attrs, "office:currency") or "EUR"
        anzeige = euro(wert, cent=True)
        return Zelle("table-cell", z.attrs + f' office:value-type="currency" office:currency="{cur}" '
                     f'office:value="{wert:g}" calcext:value-type="currency"', f"<text:p>{_esc(anzeige)}</text:p>")
    return Zelle("table-cell", z.attrs + f' office:value-type="float" office:value="{wert:g}" calcext:value-type="float"',
                 f"<text:p>{wert:g}</text:p>")


def _datum(v: Zelle, d: str) -> Zelle:
    z = _leer(v)
    return Zelle("table-cell", z.attrs + f' office:value-type="date" office:date-value="{d}" calcext:value-type="date"',
                 f"<text:p>{d}</text:p>")


def zeile_einfuegen(blatt: Blatt, e: Eintrag) -> int:
    """Insert the diary row; returns its index in blatt.zeilen."""
    kopf = next((i for i, z in enumerate(blatt.zeilen) if z.text(0).strip() == HEADER), None)
    if kopf is None:
        raise ValueError(f'"{blatt.name}": keine Kopfzeile "{HEADER}"')
    ende = kopf + 1
    while ende < len(blatt.zeilen) and not blatt.zeilen[ende].leer:
        ende += 1
    daten = range(kopf + 1, ende)
    vorlage = next((blatt.zeilen[i] for i in reversed(daten) if blatt.zeilen[i].zellen and
                    blatt.zeilen[i].zellen[0].datum), None)
    if vorlage is None:
        raise ValueError(f'"{blatt.name}": keine Zeile mit Datum als Vorlage')
    v = list(vorlage.zellen) + [Zelle("table-cell", "", None)] * (9 - len(vorlage.zellen))
    for s in range(9):  # per column the format of its last filled cell (e.g. currency for the costs)
        for i in reversed(daten):
            z = blatt.zeilen[i].zellen[s] if s < len(blatt.zeilen[i].zellen) else None
            if z is not None and (z.wert is not None or z.datum or z.text):
                v[s] = z
                break
    tag = e.datum.isoformat()
    zellen = [_datum(v[0], tag), _text(v[1], e.haus), _text(v[2], e.markenname), _zahl(v[3], len(e.namen)),
              _zahl(v[4], e.neu), _zahl(v[5], e.kosten), _zahl(v[6], e.dauer), _text(v[7], e.anmerkung),
              _leer(v[8])]
    neu = Zeile(REPEAT_ROWS.sub("", vorlage.attrs), zellen, "")
    pos = ende
    for i in reversed(daten):  # after the last row with an earlier or the same date
        d = blatt.zeilen[i].zellen[0].datum if blatt.zeilen[i].zellen else None
        if d and d[:10] <= tag:
            pos = i + 1
            break
        pos = i
    blatt.zeilen.insert(pos, neu)
    return pos


# ---------------------------------------------------------------- formulas
_REF = re.compile(r"\[(?:\$?'?([^.'\[\]:]+)'?)?\.\$?([A-Z]+)\$?(\d+)(?::(?:\$?'?([^.'\[\]:]+)'?)?\.\$?([A-Z]+)\$?(\d+))?\]")


def _nr(buchstaben: str) -> int:
    n = 0
    for c in buchstaben:
        n = n * 26 + ord(c) - 64
    return n - 1


def neu_berechnen(blaetter: list[Blatt]) -> None:
    """Recalculate the cached results of the numeric formulas (SUM, references, arithmetic) of all sheets."""
    werte: dict[tuple[str, int, int], float] = {}
    formeln: list[tuple[str, int, int, Zelle]] = []
    for b in blaetter:
        nr = 0
        for z in b.zeilen:
            for s, zelle in enumerate(z.zellen):
                if zelle.formel:
                    formeln.append((b.name, nr, s, zelle))
                if zelle.wert is not None:
                    werte[(b.name, nr, s)] = zelle.wert
            nr += z.wiederholt

    def ausdruck(blatt: str, f: str) -> str:
        def bereich(m: re.Match) -> str:
            b0 = m.group(1) or blatt
            s0, r0 = _nr(m.group(2)), int(m.group(3)) - 1
            if not m.group(5):
                return repr(werte.get((b0, r0, s0), 0.0))
            s1, r1 = _nr(m.group(5)), int(m.group(6)) - 1
            return "[" + ",".join(repr(v) for (b, r, s), v in werte.items()
                                  if b == b0 and r0 <= r <= r1 and s0 <= s <= s1) + "]"
        return _REF.sub(bereich, f).replace("SUM(", "sum(").replace(";", ",")

    for _ in range(5):  # formulas may use other formulas
        for b, r, s, zelle in formeln:
            text = ausdruck(b, zelle.formel.split("=", 1)[1])
            if re.search(r"[^0-9eE.+\-*/(),\[\] ]", text.replace("sum", "")):
                continue  # not a formula this module understands (e.g. HYPERLINK): keep its cached result
            try:
                werte[(b, r, s)] = float(eval(text, {"__builtins__": {}}, {"sum": sum}))  # noqa: S307 - numbers only
            except (SyntaxError, ZeroDivisionError, TypeError):
                continue
    for b, r, s, zelle in formeln:
        if (b, r, s) not in werte or zelle.wert is None:  # only numeric results are cached as a value
            continue
        v = werte[(b, r, s)]
        if zelle.wert == v:
            continue
        typ = _attr(zelle.attrs, "office:value-type")
        zelle.attrs = re.sub(r'office:value="[^"]*"', f'office:value="{v:g}"', zelle.attrs)
        anzeige = (f"{v * 100:.2f}".replace(".", ",") + " %") if typ == "percentage" else f"{v:g}".replace(".", ",")
        zelle.body = f"<text:p>{_esc(anzeige)}</text:p>"


# ---------------------------------------------------------------- file
def _diary(pfad: str, worte: Worte) -> tuple[str, list[Blatt], Blatt]:
    with zipfile.ZipFile(pfad) as f:
        xml = f.read("content.xml").decode("utf-8")
    blaetter = _blaetter(xml)
    blatt = next((b for b in blaetter if b.name == worte.blatt), None)
    if blatt is None:
        raise ValueError(f'Kein Blatt "{worte.blatt}" in {os.path.basename(pfad)}')
    return xml, blaetter, blatt


def vorschau(pfad: str, e: Eintrag, worte: Worte | None = None) -> str:
    """The note the row would get, without changing the file."""
    worte = worte or Worte()
    _, _, blatt = _diary(pfad, worte)
    if not e.anmerkung:
        e.anmerkung = anmerkung(blatt, e, worte)
    return e.anmerkung


def eintragen(pfad: str, e: Eintrag, worte: Worte | None = None) -> str:
    """Add the row to the file (atomically: a new zip, then rename); returns its note."""
    worte = worte or Worte()
    xml, blaetter, blatt = _diary(pfad, worte)
    if not e.anmerkung:
        e.anmerkung = anmerkung(blatt, e, worte)
    zeile_einfuegen(blatt, e)
    neu_berechnen(blaetter)
    for b in sorted(blaetter, key=lambda b: b.start, reverse=True):  # from the end: offsets stay valid
        xml = xml[:b.start] + "".join(z.xml() for z in b.zeilen) + xml[b.ende:]
    verz = os.path.dirname(os.path.abspath(pfad))
    fd, tmp = tempfile.mkstemp(prefix=".p6_companion-", suffix=".tmp", dir=verz)
    os.close(fd)
    try:
        with zipfile.ZipFile(pfad) as alt, zipfile.ZipFile(tmp, "w") as neu:
            for info in alt.infolist():  # mimetype first and stored, as the format requires
                daten = xml.encode("utf-8") if info.filename == "content.xml" else alt.read(info.filename)
                neu.writestr(info, daten, compress_type=info.compress_type)
        os.chmod(tmp, os.stat(pfad).st_mode & 0o777)
        os.replace(tmp, pfad)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    return e.anmerkung
