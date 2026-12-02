"""Diary words (texte.yaml): numbering of new and returning models."""

from dataclasses import dataclass
from datetime import date

from custom_components.p6_companion.tagebuch import Eintrag, Worte, anmerkung


@dataclass
class _Z:
    cells: dict

    def text(self, i: int) -> str:
        return self.cells.get(i, "")


@dataclass
class _B:
    zeilen: list


def _blatt(rows: list[tuple[str, str]]) -> _B:
    return _B([_Z({2: name, 7: note}) for name, note in rows])


def test_default_words() -> None:
    b = _blatt([("Anna", "Model 001"), ("Bea & Cleo", "Models 002 & 003")])
    e = Eintrag(date(2026, 12, 1), "Haus", ["Dana", "Bea"], 1, 100.0, 60, wieder=["Bea"])
    assert anmerkung(b, e) == "Model 004 · Wiederholung (Model 002)"


def test_own_words() -> None:
    w = Worte("Besuche", "Dame", "Damen")
    b = _blatt([("Anna", "Dame 007")])
    e = Eintrag(date(2026, 12, 1), "Haus", ["X", "Y"], 2, None, None)
    assert anmerkung(b, e, w) == "Damen 008 & 009"
    assert w.liste([5]) == "Dame 005"
