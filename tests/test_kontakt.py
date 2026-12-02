"""Phone numbers and messengers from profile pages."""

from custom_components.p6_companion.render import kontakt_html, kontakt_text
from custom_components.p6_companion.textutil import kontakte

HTML = """
<a href="tel:02404 - 1234 - 56" class="event_festnetz1"><span>Telefon Festnetz:</span></a>
<a href="tel:0176 - 1234567" class="event_mobil1"><span>Telefon mobil:</span></a>
<a href="tel:0176 - 1234567">0176 - 1234567</a>
<a href="https://wa.me/491761234567?text=Hallo">WhatsApp</a>
<a href="https://t.me/beispiel">Telegram</a>
"""


def test_kontakte() -> None:
    k = kontakte(HTML)
    assert [(x["art"], x["url"]) for x in k] == [
        ("festnetz", "tel:02404123456"), ("mobil", "tel:01761234567"),
        ("whatsapp", "https://wa.me/491761234567"), ("telegram", "https://t.me/beispiel")]
    view = {"kontakt": k}
    assert "tel:01761234567" in kontakt_html(view) and "📱 0176 - 1234567" in kontakt_html(view)
    assert kontakt_text(view).startswith("☎️ 02404 - 1234 - 56 · 📱 0176 - 1234567")
