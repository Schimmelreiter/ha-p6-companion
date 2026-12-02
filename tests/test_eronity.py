"""eroNity search and profile parsers (invented pages, structure only)."""

from custom_components.p6_companion.coordinator import site_of
from custom_components.p6_companion.schema import FIELDS
from custom_components.p6_companion.sites import eronity


def _box(name: str, commercial: bool, age: int = 30) -> str:
    label = '<div class="UniversialBox_title_label">kommerziell</div>' if commercial else ""
    return (f'<div class="UniversialBox UniversialBox_type_user"><div class="UniversialBox_title"><span>'
            f'<a target="_blank" href="profil.php?n={name}">{name}</a></span>{label}'
            '<i class="glyphicons glyphicons-gender-female"></i></div><div class="UniversialBox_content"><div class="row">'
            f'<div class="col-xs-3 "><a href="profil.php?n={name}"><div class="adultblank"><img class="thumbnail" src="/content/amateur/tn240/{name}.jpg"></div></a></div>'
            '<div class="col-xs-9"><div class="row"><div class="col-sm-12 no-padding boxtitlerow"><div style="x"><div class="col-sm-6">'
            '<div class="mod_userbox_label labelfont">Geschlecht</div><div class="mod_userbox_item">Frau</div><div style="x"></div>'
            f'<div class="mod_userbox_label labelfont">Alter</div><div class="mod_userbox_item">{age}</div><div style="x"></div>'
            '<div class="mod_userbox_label labelfont">Sexualität</div><div class="mod_userbox_item">Bisexuell</div><div style="x"></div>'
            f'<div class="mod_userbox_label labelfont">kommerziell</div><div class="mod_userbox_item">{"Ja" if commercial else "Nein"}</div><div style="x"></div>'
            '</div><div class="col-sm-6"><div class="mod_userbox_label labelfont">Stadt</div><div class="mod_userbox_item">'
            '<a href="city.php?cn=1">Musterstadt</a></div><div style="x"></div></div></div></div></div></div></div></div>')


PAGE = "<html><a href='index.php?job=logout'>x</a>" + _box("Anna_1", True) + _box("Berta_2", False) + "</html>"

PROFILE = """<h3>Anna_1</h3>
<div class="row"><div class="col-xs-4 labelfont">Geschlecht</div><div class="col-xs-4"><strong>Frau</strong></div></div>
<div class="row"><div class="col-xs-4 labelfont"></div><div class="col-xs-4">Bisexuell</div><div class="col-xs-4"></div></div>
<div class="row"><div class="col-xs-4 labelfont">Alter</div><div class="col-xs-4">30</div><div class="col-xs-4"></div></div>
<div class="row"><div class="col-xs-4 labelfont">Körperbau</div><div class="col-xs-4">Schlank</div><div class="col-xs-4"></div></div>
<div class="row"><div class="col-xs-4 labelfont">Grösse</div><div class="col-xs-4">165 cm</div><div class="col-xs-4"></div></div>
<div class="row"><div class="col-xs-4 labelfont">Stadt</div><div class="col-xs-8"><a href="city.php?cn=1">Musterstadt</a></div></div>
<div class="row"><div class="col-xs-4 labelfont">Entfernung</div><div class="col-xs-8" style="x"><div class="requirement jq_tt_trigger" data-ttip="Premium"><i class="glyphicons"></i></div>9 km</div></div>
<img class="modalbox_trigger" data-modalboxid="1" href="/content/amateur/nity/a.jpg" src="/content/amateur/tn240/a.jpg" />
<h5 id="ancommercials"><i></i>finanzielles Interesse</h5><div class="h5box"><div class="labelfonttitle">Ich biete an...</div>
<div class="container-fluid container_table"><div class="col-xs-12 col-sm-6">Sextreffen</div><div class="col-xs-12 col-sm-6">Private Fotos</div></div></div>
<div class="spacer"></div><h5 id="andescription"><i></i>Beschreibung</h5><div class="h5box"><br>Hallo<br>Ruf an: 0151 1234 5678</div>
<div class="spacer"></div><h5 id="aninterests"><i></i>Interessen</h5><div class="h5box"><div class="labelfonttitle"><div class="requirement jq_tt_trigger"><i></i></div>Ich mag...</div>
<div class="container-fluid container_table"><div class="col-xs-6">Oralsex</div><div class="col-xs-6"><span class="red">Dessous</span></div></div><div class="spacer"></div>
<div class="labelfonttitle">Ich bin hier für...</div><div class="container-fluid container_table"><div class="col-xs-6">Sextreffen</div></div></div><div class="spacer"></div><h5 id="anrelations">Verbindungen</h5>"""


def test_search_form() -> None:
    form = eronity.search_form("https://www.eronity.com/search.php?plz=52062&umkreis=25&geld=1&search_s_age_max=40")
    d = dict(form)
    assert (d["search_postcode"], d["geodistance"], d["usedistance"], d["search_lookingfor"]) == ("52062", "25", "1", "7")
    assert d["search_s_age_max"] == "40" and d["search_norip"] == "on" and ("search_sex[]", "Frau") in form
    assert eronity.only_commercial("https://www.eronity.com/search.php?plz=1")
    assert not eronity.only_commercial("https://www.eronity.com/search.php?alle=1")
    assert not eronity.load_profiles("https://www.eronity.com/search.php?plz=1")


def test_search() -> None:
    items = eronity.parse_search(PAGE)
    assert [i.site_id for i in items] == ["Anna_1"]
    it = items[0]
    assert it.url == "https://www.eronity.com/profil.php?n=Anna_1" and it.ort == "Musterstadt"
    assert it.bild == "https://www.eronity.com/content/amateur/nity/Anna_1.jpg"
    assert (it.extra["alter"], it.extra["geschlecht"], it.extra["kommerziell"]) == (30, "Girl", True)
    assert len(eronity.parse_search(PAGE, commercial_only=False)) == 2
    p = eronity.profile_from(it)
    assert p.sedcard["alter"] == 30 and p.typ == "kommerziell"


def test_profile() -> None:
    p = eronity.parse_profile(PROFILE)
    assert set(p.sedcard) <= set(FIELDS)
    assert (p.name, p.ort, p.sedcard["alter"], p.sedcard["groesse"], p.sedcard["figur"]) == ("Anna_1", "Musterstadt", 30, 165, "schlank")
    assert p.sedcard["orientierung"] == "bisexuell"
    assert p.vorlieben["Ich biete an"] == ["Sextreffen", "Private Fotos"]
    assert p.vorlieben["Ich mag"] == ["Oralsex", "Dessous"]
    assert p.vorlieben["Ich bin hier für"] == ["Sextreffen"]
    assert "Hallo" in p.beschreibung and p.kontakt[0]["url"] == "tel:015112345678"
    assert p.bilder == ["https://www.eronity.com/content/amateur/nity/a.jpg"]
    assert eronity.parse_profile("<html>Bitte einloggen</html>").gone
    assert site_of("https://www.eronity.com/profil.php?n=Anna_1")[:2] == ("eronity", "Anna_1")
