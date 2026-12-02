"""erobella and ladies offers mapped to the 6profis schema (with the bundled mapping files)."""

from custom_components.p6_companion.mapping import IGNORE, UNMAPPED, Mappings
from custom_components.p6_companion.sites import erobella, ladies
from tests.test_erobella import USER, _page
from tests.test_ladies import AD

MAPS = Mappings()


def test_site_option() -> None:
    assert MAPS.site_option("erobella", "NS - Natursekt aktiv") == ("Sekt und Kaviar", "NS bei Dir")
    assert MAPS.site_option("erobella", "DT - Deep Throat") == ("Französisch", "DT")
    pat = Mappings(load=False)
    pat.reload_from({}, {}, {}, {}, sites={"x": {"optionen": {"m*st*r": ["A", "B"], "*zz": None}}})
    assert pat.site_option("x", "Muster") == ("A", "B") and pat.site_option("x", "Mister") == ("A", "B")
    assert pat.site_option("x", "AB - Jazz") is IGNORE and pat.site_option("x", "Most") is None
    assert MAPS.site_option("erobella", "Hostess") is IGNORE
    assert MAPS.site_option("erobella", "Unbekannter Dienst") is None
    assert MAPS.site_option("ladies", "Zungenanal passiv") == ("AV", "ZA bei mir")
    assert MAPS.site_option("ladies", "Gesichtsbesamung passiv") == ("Cumshot", "GB")


def test_erobella_profile() -> None:
    user = {**USER, "services": [{"title": "GV - Geschlechtsverkehr"}, {"title": "Blowjob"}, {"title": "Neu XY"},
                                 {"title": "Hostess"}]}
    p = erobella.parse_profile(_page(preFetchedUser=user), MAPS)
    assert p.vorlieben == {"Sonstiges": ["GV"], "Französisch": ["Französisch"], UNMAPPED: ["Neu XY"]}
    assert p.unmapped == ["Neu XY"]


def test_ladies_profile() -> None:
    p = ladies.parse_profile(AD.replace("<span>Küssen</span>", "<span>Zungenküsse</span>"), maps=MAPS)
    assert sorted(p.vorlieben["Zärtlichkeiten"]) == ["GFE", "Zungenküssen"]
    assert p.vorlieben[UNMAPPED] == ["Massage"] and p.unmapped == ["Massage"]
    assert "Kurzprofil" not in p.vorlieben  # GF6 mapped
