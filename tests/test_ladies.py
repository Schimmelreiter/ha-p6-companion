"""ladies.de parsers with invented pages (structure only, no real adverts)."""

import json

from custom_components.p6_companion.coordinator import site_of
from custom_components.p6_companion.schema import FIELDS
from custom_components.p6_companion.sites import ladies

LIST = """
<div class="card-gallery-premium ladies-card top-teaser" id="card-gallery-11111111">
  <a class="card-link" href="/sex-anzeigen/huren-hostessen/koeln-anna-11111111">x</a>
</div>
<div class="card-gallery-premium ladies-card" id="card-gallery-22222222">
  <div class="card-thumb"><a class="card-link" href="/sex-anzeigen/huren-hostessen/musterstadt-bella-22222222">
  <img class="card-thumb-image" src="https://bilder1.example/b.jpg"></a></div>
  <p class="card-city">Musterstadt</p>
  <p class="card-name"> <span>Bella</span></p>
  <a class="card-advert-link" href="/sex-anzeigen/bordelle-laufhaeuser/musterstadt-haus-am-see-33333333">Haus am See</a>
</div>
<div class="card-gallery-standard ladies-card" id="card-gallery-44444444">
  <a class="card-link" href="/sex-anzeigen/huren-hostessen/musterstadt-carla-44444444"><img alt="Carla" class="card-thumb-image" loading="lazy" src="https://bilder1.example/c.jpg" /></a>
  <p class="card-city">Musterstadt</p><p class="card-name"><span>Carla</span></p>
</div>
<a href="?page=2">2</a>
"""

PERSON = {"@context": "https://schema.org", "@graph": [{"@type": "Person", "alternateName": "Bella",
          "address": {"streetAddress": "Musterweg 1", "postalCode": "12345", "addressLocality": "Musterstadt"},
          "telephone": "+49 151 00000000", "image": ["https://bilder1.example/1.jpg"],
          "knowsLanguage": ["de", "en"], "gender": "female", "jobTitle": "Hostess"}]}

AD = f"""
<script type="application/ld+json">{json.dumps(PERSON)}</script>
<div class="kurzprofil"><span class="profile-element"><span>75C</span></span>
<span class="profile-element"><span>KF 34</span></span><span class="profile-element"><span>165 cm</span></span>
<span class="profile-element"><span>total rasiert</span></span><span class="profile-element"><span>osteuropäisch</span></span>
<span class="profile-element"><span>GF6</span></span></div>
<div class="row-anzeige-profil"><div class="column-group">
<p class="attribute-heading"><strong>Service</strong></p>
<p class="attribute-item"><span>Küssen</span></p><p class="attribute-item"><span>Massage</span></p>
</div></div>
<div class="row-anzeige-location"><a class="card-link" href="/sex-anzeigen/bordelle-laufhaeuser/musterstadt-haus-am-see-33333333" aria-label="Haus am See"></a></div>
<a class="gallery_item" href="https://bilder1.example/g1.jpg"></a><a class="gallery_item" href="https://bilder1.example/g2.jpg"></a>
<div class="einzelansicht-text">Hallo,<br />ich bin neu hier.</div></section>
"""


def test_listing() -> None:
    items = ladies.parse_listing(LIST)
    assert [i.site_id for i in items] == ["22222222", "44444444"]
    b = items[0]
    assert (b.name, b.ort, b.haus, b.bild) == ("Bella", "Musterstadt", "Haus am See", "https://bilder1.example/b.jpg")
    assert b.url == "https://www.ladies.de/sex-anzeigen/huren-hostessen/musterstadt-bella-22222222"
    assert b.extra["haus_url"].endswith("-33333333")
    assert items[1].haus is None
    assert items[1].bild == "https://bilder1.example/c.jpg"  # alt before class
    assert ladies.has_next(LIST, 1) and not ladies.has_next(LIST, 2)


def test_profile() -> None:
    p = ladies.parse_profile(AD)
    assert not p.gone
    assert (p.name, p.ort, p.plz, p.typ) == ("Bella", "Musterstadt", "12345", "Hostess")
    s = p.sedcard
    assert (s["koerbchen"], s["konfektion"], s["groesse"], s["hauttyp"]) == ("C", 34, 165, "osteuropäisch")
    assert s["intimrasur"] == "komplett rasiert"
    assert s["sprachen"] == ["Deutsch", "Englisch"]
    assert set(s) <= set(FIELDS)  # only known keys
    assert "GF6" in p.vorlieben["Kurzprofil"]
    assert p.vorlieben["Service"] == ["Küssen", "Massage"]
    assert (p.haus, p.haus_url.endswith("-33333333")) == ("Haus am See", True)
    assert p.bilder == ["https://bilder1.example/g1.jpg", "https://bilder1.example/g2.jpg"]
    assert p.beschreibung and "neu hier" in p.beschreibung
    assert p.kontakt[0]["nummer"] == "+49 151 00000000"


def test_profile_gone_and_site_of() -> None:
    assert ladies.parse_profile("<html>nichts</html>").gone
    assert ladies.site_id("https://www.ladies.de/sex-anzeigen/huren-hostessen/x-bella-22222222") == "22222222"
    assert ladies.site_id("https://www.ladies.de/aachen/sex-anzeigen/huren-hostessen") is None
    assert site_of("https://www.ladies.de/sex-anzeigen/huren-hostessen/x-bella-22222222")[:2] == ("ladies", "22222222")
