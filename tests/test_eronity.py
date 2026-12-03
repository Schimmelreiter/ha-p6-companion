"""eroNity search and profile parsers (invented pages, structure only)."""

import asyncio

from custom_components.p6_companion.coordinator import site_of
from custom_components.p6_companion.mapping import Mappings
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
<div class="row"><div class="col-xs-4 labelfont">Gewicht</div><div class="col-xs-4">70 kg</div><div class="col-xs-4"></div></div>
<div class="row"><div class="col-xs-4 labelfont">Galerien</div><div class="col-xs-8">2</div></div>
<div class="row"><div class="col-xs-4 labelfont">Entfernung</div><div class="col-xs-8" style="x"><div class="requirement jq_tt_trigger" data-ttip="Premium"><i class="glyphicons"></i></div>9 km</div></div>
<img class="modalbox_trigger" data-modalboxid="1" href="/content/amateur/nity/a.jpg?valid=02" src="/content/amateur/tn240/a.jpg?valid=02" />
<h5 id="angalleries"><i></i><a href="amateurpics.php?n=Anna_1">Galerien</a></h5><div class="space"></div><div class="container-fluid"><div class="row">
<div class="col-xs-6 padding4"><div class="gallery_box"><a href="gallery.php?id=501"><img class="gallerythumbnail" src="/content/galleries/tnX/1/501-1.jpg" /></a></div></div>
<div class="col-xs-6 padding4"><div class="gallery_box"><a href="gallery.php?id=502"><img class="gallerythumbnail" src="/content/galleries/tnX/1/502-1.jpg" /></a></div></div></div></div>
<h5 id="ancommercials"><i></i>finanzielles Interesse</h5><div class="h5box"><div class="labelfonttitle">Ich biete an...</div>
<div class="container-fluid container_table"><div class="col-xs-12 col-sm-6">Sex gegen Bezahlung</div><div class="col-xs-12 col-sm-6">Private Fotos</div><div class="col-xs-12 col-sm-6">Neues Angebot</div></div></div>
<div class="spacer"></div><h5 id="andescription"><i></i>Beschreibung</h5><div class="h5box"><br>Hallo<br>Ruf an: 0151 1234 5678</div>
<div class="spacer"></div><h5 id="aninterests"><i></i>Interessen</h5><div class="h5box"><div class="labelfonttitle"><div class="requirement jq_tt_trigger"><i></i></div>Ich mag...</div>
<div class="container-fluid container_table"><div class="col-xs-6">Oralsex</div><div class="col-xs-6"><span class="red">Dessous</span></div><div class="col-xs-6">Zärtlicher Sex</div><div class="col-xs-6">Tattoo</div></div><div class="spacer"></div>
<div class="labelfonttitle">Ich bin hier für...</div><div class="container-fluid container_table"><div class="col-xs-6">Sextreffen</div><div class="col-xs-6">Chats</div><div class="col-xs-6">Freundschaften</div></div><div class="spacer"></div>
<div class="labelfonttitle">3 EroMatch Übereinstimmungen</div><div class="container-fluid container_table"><div class="col-xs-6">Oralsex</div></div></div><div class="spacer"></div><h5 id="anrelations">Verbindungen</h5>"""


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


def test_profile_raw() -> None:
    """Without mappings (tests of the page only): the lists under their own headings."""
    p = eronity.parse_profile(PROFILE + "<a href='index.php?job=logout'>x</a>")
    assert set(p.sedcard) <= set(FIELDS)
    assert (p.name, p.ort, p.sedcard["alter"], p.sedcard["groesse"], p.sedcard["figur"]) == ("Anna_1", "Musterstadt", 30, 165, "schlank")
    assert p.sedcard["orientierung"] == "bisexuell" and p.sedcard["gewicht"] == 70
    assert p.vorlieben["Ich biete an"] == ["Sex gegen Bezahlung", "Private Fotos", "Neues Angebot"]
    assert p.vorlieben["Ich mag"] == ["Oralsex", "Dessous", "Zärtlicher Sex", "Tattoo"]
    assert "Ich bin hier für" not in p.vorlieben and not any("EroMatch" in k for k in p.vorlieben)
    assert "Hallo" in p.beschreibung and p.kontakt[0]["url"] == "tel:015112345678"
    # one address per picture: "?valid=" is dropped
    assert p.bilder == ["https://www.eronity.com/content/amateur/nity/a.jpg"]
    assert eronity.parse_profile("<html><a href='index.php?job=logout'>x</a>Profil nicht gefunden</html>").gone
    assert site_of("https://www.eronity.com/profil.php?n=Anna_1")[:2] == ("eronity", "Anna_1")


def test_profile_logged_out_is_no_removal() -> None:
    """A login page is no deleted profile (the model must not drop out)."""
    try:
        eronity.parse_profile("<html>Bitte einloggen</html>")
    except RuntimeError:
        return
    raise AssertionError("login page taken for a profile")


def test_profile_mapped() -> None:
    p = eronity.parse_profile(PROFILE, Mappings(None))
    v = p.vorlieben
    assert v["Französisch"] == ["Französisch"] and v["Kleidung"] == ["Dessous"]
    assert v["Zärtlichkeiten"] == ["Schmusen", "GFE"]  # one entry, two targets
    assert v["Sonstiges"] == ["Foto / Film"]
    assert "Ich mag" not in v and "Ich biete an" not in v  # Tattoo, Sex gegen Bezahlung: ignored as offer
    # reception: Sextreffen and Sex gegen Bezahlung -> nach absprache, Chats -> online, Freundschaften ignored
    assert p.sedcard["empfang"] == ["nach absprache", "online"]
    assert p.unmapped == ["Neues Angebot"] and v["Sonstiges (nicht zugeordnet)"] == ["Neues Angebot"]


def test_mapping_file_complete() -> None:
    """Every entry eroNity offers is in the table (with a target or ~)."""
    m = Mappings(None)
    mag = ["Normaler Sex", "Zärtlicher Sex", "Harter Sex", "Analsex", "Oralsex", "Deepthroat", "Massagen",
           "Fisting / Fxustfxck", "Natursekt / Pinkeln", "Squirting", "Bondage (BD)/ Fesseln", "SadoMaso (SM)",
           "Spanking", "Wachs", "Klammern", "Dominieren", "Unterwerfen", "Rollenspiele", "Füsse", "Trampling",
           "FaceSitting", "Schuhe", "Dessous", "Leder", "Nylon / Lycra", "Latex / Lack", "Uniformen",
           "Damenwäscheträger (DWT)", "SexToys / Dildos", "Anal Toys / plugs", "Intimschmuck", "Intimrasur",
           "Schamhaar", "Piercing", "Tattoo", "Smoking", "Mollig / Rubensfigur", "reife Frauen / Männer",
           "Oldies (Ältere)", "Zuschauen / Voyeur", "zeigen / Exhibitionist", "Striptease", "Outdoor / Public",
           "Swinger", "Partnertausch", "GangBang / Gruppensex", "Flotter Dreier (FFM)", "Flotter Dreier (MMF)",
           "Transsexualität", "Videodreh", "Fotografieren", "Fotomodell", "Dirty Talk", "Telefonsex",
           "Emailsex / Sexchat", "Webcam Sex", "Bilder veredeln", "FKK"]
    biete = ["Sex gegen Bezahlung", "Sexuelle Dienstleistung", "Begleitservice", "Webcamsex", "Telefonsex",
             "Private Fotos", "Private Videos", "Foto Model", "Getragene Wäsche", "Biete Clubräume",
             "Veranstalte Events oder Partys"]
    hier = ["Bildertausch", "Chats", "Clubbesuche", "Fetisch Auslebung", "Fotoshootings", "Freundschaften",
            "Geld verdienen", "Internetsex", "One-Night-Stands", "Partnerschaft", "Seitensprung", "Sextreffen",
            "Sexuellen Austausch", "Telefonsex", "Unterhaltung", "Webcamsex", "Selbstbefriedigung",
            "spezielle Dinge", "Partnertausch"]
    assert [x for x in mag + biete if m.site_targets("eronity", x) is None] == []
    assert [x for x in hier + biete if m.site_empfang("eronity", x) is None] == []
    assert m.site_targets("eronity", "Natursekt / Pinkeln") == [("Sekt und Kaviar", "NS bei mir")]
    assert m.site_empfang("eronity", "Begleitservice") == ["hausbesuch", "im hotel"]
    assert m.site_empfang("eronity", "Biete Clubräume") == []
    # erobella and ladies keep their single targets
    assert m.site_option("erobella", "Blowjob") == ("Französisch", "Französisch")


GALLERY = """<h1>Galerie von <a href="profil.php?n={nick}" class="frau"> <i></i> {nick} </a> </h1>
<div class="picingallery"><a href="image.php?crygid=abc&amp;n=8"><div><img src="/content/galleries/tnX/1/{gid}-1.jpg" alt="" class=" thumbnailingallery" /></div></a></div>
<div class="picingallery"><a href="image.php?crygid=abd&amp;n=8"><div><img src="/content/galleries/tnX/1/{gid}-2.jpg" alt="" class=" thumbnailingallery" /></div></a></div>"""
VIEWER = """<a href="x"><img class="thumbnail_mini  thumbnail_mini_active" src="/content/galleries/tnX/1/501-1.jpg" /></a>
<div class="image"><a href="x"><img src="/content/galleries/bigY/1/501-1.jpg" border="0" class="pic" /></a></div>"""


class FakeFetcher:
    def __init__(self, pages: dict[str, str]) -> None:
        self.pages, self.calls, self.jar = pages, [], {}

    async def get_page(self, site: str, url: str, **kw):
        self.calls.append(url.replace(eronity.BASE, ""))
        for key, html in self.pages.items():
            if url.endswith(key):
                return 200, html
        return 404, ""


def _fetcher() -> FakeFetcher:
    return FakeFetcher({
        "profil.php?n=Anna_1": PROFILE + "<a href='index.php?job=logout'>x</a>",
        "gallery.php?id=501": GALLERY.format(nick="Anna_1", gid=501),
        "gallery.php?id=502": GALLERY.format(nick="Jemand_Anders", gid=502),  # not hers: left out
        "image.php?crygid=abc&n=8": VIEWER,
    })


def test_profile_with_galleries() -> None:
    f = _fetcher()
    site = eronity.Eronity(f, Mappings(None))
    url = eronity.profile_url("Anna_1")
    p = asyncio.run(site.profile(url))  # kept without a search result: loaded by its address
    assert p.bilder == ["https://www.eronity.com/content/amateur/nity/a.jpg",
                        "https://www.eronity.com/content/galleries/bigY/1/501-1.jpg",
                        "https://www.eronity.com/content/galleries/bigY/1/501-2.jpg"]
    assert p.sedcard["empfang"] == ["nach absprache", "online"]
    # galleries are not loaded again
    f.calls.clear()
    p2 = asyncio.run(site.profile(url))
    assert f.calls == ["profil.php?n=Anna_1"] and p2.bilder == p.bilder


def test_private_member_is_not_loaded() -> None:
    f = _fetcher()
    site = eronity.Eronity(f, Mappings(None))
    items = eronity.parse_search(PAGE, commercial_only=False)
    for it in items:
        it.extra["profile"] = False
        site._seen[it.url] = it
    p = asyncio.run(site.profile(eronity.profile_url("Berta_2")))
    assert f.calls == [] and p.sedcard["alter"] == 30


def test_gallery_list_when_profile_shows_fewer() -> None:
    page = PROFILE.replace('<div class="col-xs-8">2</div>', '<div class="col-xs-8">3</div>') + "<a href='index.php?job=logout'>x</a>"
    lst = ('<div class="gallery_box"><a href="gallery.php?id=501">a</a></div><div class="gallery_box"><a href="gallery.php?id=503">b</a></div>'
           '<a href="amateurpics.php?n=Anna_1&amp;start=2">2</a>')
    f = FakeFetcher({"profil.php?n=Anna_1": page, "amateurpics.php?n=Anna_1": lst,
                     "amateurpics.php?n=Anna_1&start=2": '<div class="gallery_box"><a href="gallery.php?id=504">c</a></div>',
                     "gallery.php?id=501": GALLERY.format(nick="Anna_1", gid=501),
                     "gallery.php?id=503": GALLERY.format(nick="Anna_1", gid=503),
                     "gallery.php?id=504": GALLERY.format(nick="Anna_1", gid=504),
                     "image.php?crygid=abc&n=8": VIEWER})
    p = asyncio.run(eronity.Eronity(f, Mappings(None)).profile(eronity.profile_url("Anna_1")))
    assert [b.rsplit("/", 1)[-1] for b in p.bilder] == ["a.jpg", "501-1.jpg", "501-2.jpg", "503-1.jpg", "503-2.jpg", "504-1.jpg", "504-2.jpg"]


class SurveyFetcher(FakeFetcher):
    """The first call of every page answers with a survey page (logged in, no profile)."""

    def __init__(self, pages: dict[str, str]) -> None:
        super().__init__(pages)
        self.asked: set[str] = set()

    async def get_page(self, site: str, url: str, **kw):
        if url not in self.asked:
            self.asked.add(url)
            self.calls.append("Befragung")
            return 200, "<html><a href='index.php?job=logout'>x</a><h1>Wie zufrieden bist Du?</h1></html>"
        return await super().get_page(site, url, **kw)


def test_survey_page_is_no_deleted_profile() -> None:
    f = SurveyFetcher(_fetcher().pages)
    p = asyncio.run(eronity.Eronity(f, Mappings(None)).profile(eronity.profile_url("Anna_1")))
    assert not p.gone and p.sedcard["alter"] == 30
    assert [b.rsplit("/", 1)[-1] for b in p.bilder] == ["a.jpg", "501-1.jpg", "501-2.jpg"]


def test_old_address_of_same_picture() -> None:
    from custom_components.p6_companion import dedupe

    rec = {"profile": {"bilder": ["https://www.eronity.com/content/amateur/nity/123456789.jpg"]},
           "bilder_alt": ["https://www.eronity.com/content/amateur/nity/123456789.jpg?valid=02",
                          "https://www.eronity.com/content/amateur/nity/987654321.jpg"]}
    assert dedupe.site_images(rec) == ["https://www.eronity.com/content/amateur/nity/123456789.jpg",
                                       "https://www.eronity.com/content/amateur/nity/987654321.jpg"]
    # short file names (no file key): the same address without query
    rec = {"profile": {"bilder": ["https://www.eronity.com/content/amateur/nity/12345.jpg"]},
           "bilder_alt": ["https://www.eronity.com/content/amateur/nity/12345.jpg?valid=02"]}
    assert dedupe.site_images(rec) == ["https://www.eronity.com/content/amateur/nity/12345.jpg"]


START = ('<html><head><link rel="canonical" href="https://www.eronity.com/start.php?tar=L3Rlc3QucGhw" /></head>'
         "<a href='index.php?job=logout'>x</a><h1>CheckList</h1></html>")


def test_start_page_is_no_deleted_profile() -> None:
    """2.12.5: the members' start page instead of the profile, every time: an error, not "gone"."""
    assert eronity.is_start_page(START) and not eronity.is_start_page(PROFILE)
    f = FakeFetcher({"profil.php?n=Anna_1": START})
    try:
        asyncio.run(eronity.Eronity(f, Mappings(None)).profile(eronity.profile_url("Anna_1")))
    except RuntimeError as err:
        assert "Startseite" in str(err) and len(f.calls) == 1 + eronity.RETRIES
    else:
        raise AssertionError("start page taken for a deleted profile")
