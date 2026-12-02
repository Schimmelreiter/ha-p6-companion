"""kinky.nl: house name and link from the company block."""

from custom_components.p6_companion.mapping import Mappings
from custom_components.p6_companion.sites import kinky

HTML = """<html><head><title>Hallo</title></head><body>
<div class="name-row"><h2>Anna, 23</h2></div>
<div class="profile-details">
 <p class="sc-info"><i aria-hidden="true" class="icon icon-female text-center"></i> <span>Frau</span></p>
 <p class="ad-company-category sc-info"><i aria-hidden="true" class="icon icon-hdr_auto"></i>
  <span> Privates Haus <a href="/advertenties/1234567-anna"><strong>( Club Beispiel 7 )</strong></a> </span></p>
 <p class="sc-info location-info m-0"><i aria-hidden="true" class="icon icon-location_on"></i> <span>Heerlen</span></p>
</div>
<section id="about-me"><div data-about-text><p>Hi</p></div></section>
</body></html>"""


def test_house_from_company_block() -> None:
    p = kinky.parse_profile(HTML, Mappings(None))
    assert p.name == "Anna"
    assert p.ort == "Heerlen"
    assert p.haus == "Club Beispiel 7"
    assert p.haus_url == "https://www.kinky.nl/advertenties/1234567-anna"
    assert p.typ == "Privates Haus"
