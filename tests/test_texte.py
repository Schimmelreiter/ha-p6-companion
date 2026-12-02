"""Texts by key: defaults, local overrides, placeholders."""

from pathlib import Path

from custom_components.p6_companion.mapping import Mappings, merge_sections, outdated_user_files
from custom_components.p6_companion.texte import DEFAULT_FILE, Texte, _read


def test_defaults_are_neutral_and_complete() -> None:
    d = _read(DEFAULT_FILE)
    assert d["name"] == "P6 Companion"
    assert d["telegram.befehl"] == "p6"
    for key in ("status.besucht", "status.besucht_am", "entitaet.besuchte_models", "haus.frage", "tagebuch.blatt"):
        assert d[key]


def test_user_overrides_only_known_keys(tmp_path: Path) -> None:
    (tmp_path / "texte.yaml").write_text(
        "name: Mein Scan\nstatus:\n  besucht: Erledigt\ngibtsnicht: x\n", encoding="utf-8")
    t = Texte.load(tmp_path)
    assert t("name") == "Mein Scan"
    assert t("status.besucht") == "Erledigt"
    assert t.overridden("status.besucht")
    assert not t.overridden("status.besucht_am")
    assert t("status.besucht_am") == "Besucht am"
    assert t.unknown == ["gibtsnicht"]


def test_placeholders_and_broken_override(tmp_path: Path) -> None:
    (tmp_path / "texte.yaml").write_text('status:\n  besucht_am_datum: "am {tag}"\n', encoding="utf-8")
    t = Texte.load(tmp_path)
    # the user's text uses an unknown placeholder: fall back to the default text
    assert t("status.besucht_am_datum", datum="01.12.2026") == "besucht am 01.12.2026"
    assert Texte.load(None)("haus.nichts", haus="X") == "Kein Eintrag für X."


def test_ersetzungen_merged_section_by_section(tmp_path: Path) -> None:
    base = {"felder": {"A": "a"}, "streichen": ["x"], "werte": {}}
    user = {"felder": {"B": "b"}, "streichen": ["y"]}
    assert merge_sections(base, user) == {"felder": {"A": "a", "B": "b"}, "streichen": ["y"], "werte": {}}
    (tmp_path / "ersetzungen.yaml").write_text("felder:\n  Gewicht: Masse\n", encoding="utf-8")
    m = Mappings(tmp_path)
    assert m.replace.felder["Gewicht"] == "Masse"
    assert m.texte("name") == "P6 Companion"


def test_local_files_never_written_and_outdated_reported(tmp_path: Path) -> None:
    menue = tmp_path / "menue.yaml"
    menue.write_text("version: 1\neintraege: []\n", encoding="utf-8")
    Mappings(tmp_path)
    assert menue.read_text(encoding="utf-8") == "version: 1\neintraege: []\n"
    assert outdated_user_files(tmp_path) == ["menue.yaml"]
    assert not (tmp_path / "gruppen.yaml").exists()
