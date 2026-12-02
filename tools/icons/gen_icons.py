"""Builds the icon sets (24x24, one path each, nonzero fill) and writes the frontend files.

    python3 tools/icons/gen_icons.py [--preview DIR]

Shapes are drawn clockwise (screen coordinates); holes counter-clockwise. Font glyphs (€, $) come from
DejaVu Sans Bold and are counter-clockwise after flipping, so on a clockwise shape they become holes; drawn
alone they are reversed to clockwise.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_font = TTFont(FONT)


def f(x: float) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".")


def circle(cx: float, cy: float, r: float, cw: bool = True) -> str:
    s = 1 if cw else 0
    return (f"M{f(cx - r)} {f(cy)}A{f(r)} {f(r)} 0 1 {s} {f(cx + r)} {f(cy)}"
            f"A{f(r)} {f(r)} 0 1 {s} {f(cx - r)} {f(cy)}Z")


def ellipse(cx: float, cy: float, rx: float, ry: float, rot: float = 0, cw: bool = True) -> str:
    a = math.radians(rot)
    dx, dy = rx * math.cos(a), rx * math.sin(a)
    s = 1 if cw else 0
    return (f"M{f(cx - dx)} {f(cy - dy)}A{f(rx)} {f(ry)} {f(rot)} 1 {s} {f(cx + dx)} {f(cy + dy)}"
            f"A{f(rx)} {f(ry)} {f(rot)} 1 {s} {f(cx - dx)} {f(cy - dy)}Z")


def rrect(x: float, y: float, w: float, h: float, r: float, cw: bool = True) -> str:
    r = min(r, w / 2, h / 2)
    if cw:
        return (f"M{f(x + r)} {f(y)}H{f(x + w - r)}A{f(r)} {f(r)} 0 0 1 {f(x + w)} {f(y + r)}V{f(y + h - r)}"
                f"A{f(r)} {f(r)} 0 0 1 {f(x + w - r)} {f(y + h)}H{f(x + r)}A{f(r)} {f(r)} 0 0 1 {f(x)} {f(y + h - r)}"
                f"V{f(y + r)}A{f(r)} {f(r)} 0 0 1 {f(x + r)} {f(y)}Z")
    return (f"M{f(x + r)} {f(y)}A{f(r)} {f(r)} 0 0 0 {f(x)} {f(y + r)}V{f(y + h - r)}A{f(r)} {f(r)} 0 0 0 {f(x + r)} {f(y + h)}"
            f"H{f(x + w - r)}A{f(r)} {f(r)} 0 0 0 {f(x + w)} {f(y + h - r)}V{f(y + r)}A{f(r)} {f(r)} 0 0 0 {f(x + w - r)} {f(y)}Z")


def poly(*pts: tuple[float, float]) -> str:
    return "M" + "L".join(f"{f(x)} {f(y)}" for x, y in pts) + "Z"


def glyph(char: str, cx: float, cy: float, height: float, hole: bool = True) -> str:
    """A font glyph centred at (cx, cy), cap height `height`."""
    gs = _font.getGlyphSet()
    name = _font.getBestCmap()[ord(char)]
    rec = RecordingPen()
    gs[name].draw(rec)
    xs, ys = [], []
    for _op, args in rec.value:
        for p in args:
            xs.append(p[0])
            ys.append(p[1])
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    k = height / (y1 - y0)
    tx, ty = cx - (x0 + x1) / 2 * k, cy + (y0 + y1) / 2 * k
    svg = SVGPathPen(None, ntos=f)
    pen = TransformPen(svg, (k, 0, 0, -k, tx, ty))
    rec.replay(ReverseContourPen(pen) if hole else pen)
    return svg.getCommands()


def raw(d: str) -> str:
    return d


def from_svg(name: str, margin: float = 0.5) -> str:
    """The path of an SVG file next to this script, fitted into the 24x24 box (centred, aspect kept)."""
    from fontTools.pens.boundsPen import ControlBoundsPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.svgLib.path import parse_path

    d = re.search(r'\sd="([^"]+)"', Path(__file__).with_name(name).read_text()).group(1)
    bounds = ControlBoundsPen(None)
    parse_path(d, bounds)
    x0, y0, x1, y1 = bounds.bounds
    k = (24 - 2 * margin) / max(x1 - x0, y1 - y0)
    dx, dy = 12 - k * (x0 + x1) / 2, 12 - k * (y0 + y1) / 2
    out = SVGPathPen(None, ntos=f)
    parse_path(d, TransformPen(out, (k, 0, 0, k, dx, dy)))
    return out.getCommands()


# ------------------------------------------------------------------ shared figures
def woman_pose(dx: float = 0, dy: float = 0, s: float = 1, mirror: bool = False) -> list[str]:
    """Standing woman, hip cocked, hand on the hip, long hair, high heels (facing right; mirrored: left)."""
    m = -1 if mirror else 1

    def t(x, y):
        return f(dx + m * x * s) + " " + f(dy + y * s)

    head = circle(dx + m * 7.6 * s, dy + 2.5 * s, 2.0 * s)
    hair = ("M" + t(5.6, 2.3) + "C" + t(5.5, 4.6) + " " + t(5.0, 6.6) + " " + t(5.6, 8.4)
            + "L" + t(6.9, 7.9) + "L" + t(7.0, 4.0) + "Z")
    body = ("M" + t(6.7, 4.4) + "L" + t(8.5, 4.4)
            + "C" + t(9.7, 4.8) + " " + t(10.3, 5.5) + " " + t(10.1, 6.4)  # shoulder
            + "C" + t(10.0, 7.2) + " " + t(10.6, 7.6) + " " + t(10.3, 8.4)  # bust
            + "C" + t(10.0, 9.1) + " " + t(9.0, 9.4) + " " + t(8.9, 10.3)  # under the bust, waist
            + "C" + t(8.8, 11.3) + " " + t(10.9, 12.2) + " " + t(10.9, 13.8)  # hip
            + "C" + t(10.9, 15.6) + " " + t(10.0, 17.2) + " " + t(10.2, 19.6)  # front thigh to knee
            + "L" + t(10.9, 22.0) + "L" + t(12.4, 23.2) + "L" + t(9.9, 23.2) + "L" + t(9.6, 22.3)  # shoe
            + "L" + t(8.9, 19.8) + "C" + t(8.7, 18.2) + " " + t(8.3, 16.6) + " " + t(8.0, 15.6)  # inner leg
            + "C" + t(7.6, 17.0) + " " + t(7.4, 18.6) + " " + t(6.6, 20.0)  # back leg, knee forward
            + "L" + t(5.4, 22.6) + "L" + t(5.6, 23.2) + "L" + t(3.6, 23.2) + "L" + t(4.6, 22.1)  # heel
            + "L" + t(5.4, 19.6) + "C" + t(5.9, 17.6) + " " + t(5.4, 15.4) + " " + t(5.6, 13.6)
            + "C" + t(5.8, 12.0) + " " + t(6.9, 11.2) + " " + t(6.8, 10.0)  # back hip, waist
            + "C" + t(6.7, 8.6) + " " + t(5.9, 7.6) + " " + t(6.0, 6.2)  # back
            + "C" + t(6.0, 5.2) + " " + t(6.3, 4.7) + " " + t(6.7, 4.4) + "Z")
    arm = ("M" + t(9.9, 5.9) + "C" + t(11.6, 6.8) + " " + t(12.6, 8.3) + " " + t(12.6, 9.6)
           + "C" + t(12.5, 10.6) + " " + t(11.4, 11.4) + " " + t(10.5, 12.1)
           + "L" + t(9.9, 11.4) + "C" + t(10.6, 10.8) + " " + t(11.5, 10.2) + " " + t(11.4, 9.6)
           + "C" + t(11.3, 8.6) + " " + t(10.5, 7.8) + " " + t(9.7, 7.2) + "Z")
    return [head, hair, body, arm]


def woman_bent(dx: float = 0, dy: float = 0) -> list[str]:
    """Woman bent over, hands on the knees, bottom pushed up and out (facing left), on high heels."""
    def t(x, y):
        return f(dx + x) + " " + f(dy + y)

    head = circle(dx + 4.8, dy + 8.6, 2.0)
    hair = "M" + t(2.6, 9.0) + "C" + t(2.2, 10.6) + " " + t(2.6, 12.4) + " " + t(3.4, 13.4) + "L" + t(4.8, 12.6) + "L" + t(4.6, 10.2) + "Z"
    body = ("M" + t(6.0, 8.6) + "C" + t(8.0, 8.4) + " " + t(9.6, 9.4) + " " + t(11.0, 9.6)  # back
            + "C" + t(12.4, 9.6) + " " + t(13.0, 6.4) + " " + t(15.4, 6.2)  # bottom up
            + "C" + t(17.6, 6.0) + " " + t(18.4, 8.4) + " " + t(17.6, 10.4)  # bottom round
            + "C" + t(17.2, 12.0) + " " + t(16.8, 13.8) + " " + t(16.9, 16.0)  # back of the thigh
            + "L" + t(17.6, 21.4) + "L" + t(18.9, 23.2) + "L" + t(16.6, 23.2) + "L" + t(16.3, 21.8)  # heel
            + "L" + t(15.6, 16.6) + "L" + t(15.6, 21.8) + "L" + t(16.0, 23.2) + "L" + t(13.4, 23.2)
            + "L" + t(14.2, 21.6) + "L" + t(14.4, 16.4)  # front leg
            + "C" + t(14.4, 14.4) + " " + t(14.0, 12.8) + " " + t(13.2, 12.2)  # front thigh to the belly
            + "C" + t(11.6, 12.2) + " " + t(9.8, 12.6) + " " + t(8.4, 12.2)  # belly
            + "C" + t(7.2, 11.8) + " " + t(6.2, 11.2) + " " + t(5.8, 10.6) + "Z")
    bust = ellipse(dx + 8.4, dy + 12.6, 1.6, 1.15, 15)
    arm = poly((dx + 6.2, dy + 9.6), (dx + 7.4, dy + 9.8), (dx + 14.8, dy + 15.4), (dx + 14.4, dy + 16.6))
    return [head, hair, body, bust, arm]


def penis(dx: float = 0, dy: float = 0, s: float = 1, rot: float = 0) -> list[str]:
    """Erect penis, glans up (rotation in degrees around its base)."""
    def tp(x, y):
        a = math.radians(rot)
        x, y = x * s, y * s
        return dx + x * math.cos(a) - y * math.sin(a), dy + x * math.sin(a) + y * math.cos(a)

    def pt(x, y):
        x, y = tp(x, y)
        return f(x) + " " + f(y)
    shaft = ("M" + pt(-1.7, 0) + "L" + pt(-1.7, -8.9) + "C" + pt(-1.1, -9.25) + " " + pt(1.1, -9.25) + " "
             + pt(1.7, -8.9) + "L" + pt(1.7, 0) + "Z")
    glans = ("M" + pt(-2.4, -9.3) + "C" + pt(-2.7, -11.6) + " " + pt(-1.6, -13.3) + " " + pt(0, -13.3)
             + "C" + pt(1.6, -13.3) + " " + pt(2.7, -11.6) + " " + pt(2.4, -9.3)
             + "C" + pt(1.3, -9.75) + " " + pt(-1.3, -9.75) + " " + pt(-2.4, -9.3) + "Z")
    slit = ("M" + pt(-0.18, -13.25) + "L" + pt(0.18, -13.25) + "L" + pt(0.12, -12.1) + "L" + pt(-0.12, -12.1) + "Z")
    bx1, by1 = tp(-1.9, 0.3)
    bx2, by2 = tp(1.9, 0.3)
    return [shaft, glans, _rev(slit), circle(bx1, by1, 2.1 * s), circle(bx2, by2, 2.1 * s)]


def _rev(d: str) -> str:
    """Reverse a polygon path (M..L..Z) so that it cuts a hole."""
    pts = re.findall(r"[ML]([-\d.]+) ([-\d.]+)", d)
    return "M" + "L".join(f"{x} {y}" for x, y in reversed(pts)) + "Z"


def coin(cx: float, cy: float, r: float, char: str = "€") -> list[str]:
    return [circle(cx, cy, r), glyph(char, cx, cy, r * 1.15)]


def banknote(x: float, y: float, w: float, h: float, char: str = "€") -> list[str]:
    return [rrect(x, y, w, h, 0.8), rrect(x + 0.9, y + 0.9, w - 1.8, h - 1.8, 0.4, cw=False),
            glyph(char, x + w / 2, y + h / 2, h * 0.55, hole=False)]


def man(dx: float = 0, dy: float = 0) -> list[str]:
    """Simple standing man (pictogram)."""
    return [circle(dx + 3.0, dy + 2.4, 2.0),
            rrect(dx + 0.4, dy + 5.0, 5.2, 8.6, 1.6),
            rrect(dx + 0.9, dy + 12.0, 1.9, 11.0, 0.9), rrect(dx + 3.2, dy + 12.0, 1.9, 11.0, 0.9)]


def drop(cx: float, cy: float, r: float) -> str:
    return (f"M{f(cx)} {f(cy - 2.4 * r)}C{f(cx + 0.4 * r)} {f(cy - 1.4 * r)} {f(cx + r)} {f(cy - 0.8 * r)} {f(cx + r)} {f(cy)}"
            f"A{f(r)} {f(r)} 0 0 1 {f(cx - r)} {f(cy)}C{f(cx - r)} {f(cy - 0.8 * r)} {f(cx - 0.4 * r)} {f(cy - 1.4 * r)} {f(cx)} {f(cy - 2.4 * r)}Z")


def heart(cx: float, cy: float, s: float, hole: bool = False) -> str:
    m = -1 if hole else 1  # mirrored = drawn the other way round

    def p(x, y):
        return f(cx + m * x * s) + " " + f(cy + y * s)
    return ("M" + p(0, 1) + "C" + p(-0.2, 0.8) + " " + p(-1, 0.2) + " " + p(-1, -0.35)
            + "C" + p(-1, -0.8) + " " + p(-0.55, -1) + " " + p(-0.3, -1) + "C" + p(-0.1, -1) + " " + p(0, -0.85) + " " + p(0, -0.75)
            + "C" + p(0, -0.85) + " " + p(0.1, -1) + " " + p(0.3, -1) + "C" + p(0.55, -1) + " " + p(1, -0.8) + " " + p(1, -0.35)
            + "C" + p(1, 0.2) + " " + p(0.2, 0.8) + " " + p(0, 1) + "Z")


# ------------------------------------------------------------------ the sets
P6 = {
    "nutte": woman_pose(-1.5, 0) + coin(18.6, 5.2, 4.6),
    "freier": man(0.4, 0.8) + [rrect(4.4, 6.2, 4.4, 1.7, 0.85)] + banknote(7.4, 3.0, 7.0, 4.4)
              + woman_pose(26.9, 0.8, 0.95, mirror=True)[:3]
              + [poly((17.9, 5.6), (18.0, 7.0), (14.9, 6.4), (13.6, 6.2), (13.6, 5.0), (14.9, 5.0))],
    "bezahlt": banknote(1.2, 6.0, 21.6, 12.0),
    "penis_geld": penis(8.0, 21.0, 1.25) + coin(18.4, 6.0, 4.6),
    "rotlicht": [raw("M10.6 1H13.4V3.4H10.6Z"), rrect(7.0, 3.0, 10.0, 2.0, 0.8),
                 ellipse(12, 13.2, 6.6, 8.2), heart(12, 13.2, 4.0, hole=True)],
    # house with a red-light lamp and the euro sign, a whore posing in front of it
    "puff": [poly((17.8, 2.4), (23.9, 8.4), (23.9, 9.6), (23.0, 9.6), (23.0, 23.2), (12.6, 23.2), (12.6, 9.6),
                  (11.7, 9.6), (11.7, 8.4)),
             glyph("€", 17.8, 13.8, 4.6),
             rrect(16.3, 18.6, 3.0, 4.6, 1.0, cw=False),
             circle(17.8, 6.9, 1.1, cw=False)]
            + woman_pose(-1.6, 1.2, 0.92),
}
SC = {
    "schlampe": woman_bent(0, 0),
    "penis": penis(12.0, 22.0, 1.55),
    "gangbang": woman_pose(4.6, 0.6, 0.97)
                + penis(2.0, 12.6, 0.6, 90) + penis(22.6, 13.0, 0.55, -90) + penis(1.6, 1.8, 0.55, 120),
    "sperma": [drop(7.4, 9.0, 3.0), drop(15.6, 7.0, 2.2), drop(14.6, 18.4, 3.4), drop(5.6, 19.6, 1.6)],
    "paar": man(1.6, 0.6) + woman_pose(7.0, 0.6, 0.97) + [heart(19.6, 4.2, 3.4)],
    "schlampe-alternative": [from_svg("schlampe-alternative.svg")],  # supplied by the user (silhouette)
}


def path_of(parts: list[str]) -> str:
    return re.sub(r"\s+", " ", "".join(parts)).strip()


def js(prefix: str, icons: dict[str, list[str]], comment: str, fallback: str) -> str:
    data = json.dumps({k: path_of(v) for k, v in icons.items()}, ensure_ascii=False)
    return f"""// {comment}
// Generated by tools/icons/gen_icons.py – do not edit.
(() => {{
  const ICONS = {data};
  window.customIcons = window.customIcons || {{}};
  window.customIcons.{prefix} = {{
    getIcon: async (name) => ({{ path: ICONS[name] || ICONS.{fallback}, viewBox: "0 0 24 24" }}),
    getIconList: async () => Object.keys(ICONS).map((name) => ({{ name }})),
  }};
}})();
"""


ROOT = Path(__file__).resolve().parents[2]
P6_JS = ROOT / "custom_components/p6_companion/frontend/p6-icons.js"
BASIS = Path(__file__).with_name("p6_basis.json")  # older icons (figur, scan, besucht, haus), kept as paths


def write(sc_js: Path | None = None) -> None:
    basis = json.loads(BASIS.read_text())
    p6 = {**{k: [v] for k, v in basis.items()}, **P6}
    P6_JS.write_text(js("p6", p6, "P6 Companion icon set: " + ", ".join(f"p6:{k}" for k in p6), "figur"))
    if sc_js:
        sc_js.parent.mkdir(parents=True, exist_ok=True)
        sc_js.write_text(js("sc", SC, "Swinger Companion icon set: " + ", ".join(f"sc:{k}" for k in SC)
                            + " (from ha-p6-companion tools/icons)", "schlampe"))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--write":
        write(Path(sys.argv[2]) if len(sys.argv) > 2 else None)
    if len(sys.argv) > 2 and sys.argv[1] == "--preview":
        out = Path(sys.argv[2])
        out.mkdir(parents=True, exist_ok=True)
        for prefix, icons in (("p6", P6), ("sc", SC)):
            for name, parts in icons.items():
                (out / f"{prefix}-{name}.svg").write_text(
                    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{path_of(parts)}"/></svg>')
