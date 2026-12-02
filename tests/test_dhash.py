"""2.11: picture fingerprints survive scaling and a faint watermark (invented pictures)."""

from io import BytesIO

from PIL import Image, ImageDraw

from custom_components.p6_companion import dedupe
from custom_components.p6_companion.coordinator import dhash


def _bild(w=400, h=600, mark=False, seed=0):
    im = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(im)
    for i in range(12):
        x = (i * 53 + seed * 97) % w
        d.ellipse((x, (i * 71) % h, x + w // 4, (i * 71) % h + h // 5), fill=((i * 40) % 255, 90, 160))
    if mark:  # faint watermark across the picture
        o = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(o).text((w // 4, h // 2), "kinky.nl kinky.nl", fill=(255, 255, 255, 60))
        im = Image.alpha_composite(im.convert("RGBA"), o).convert("RGB")
    b = BytesIO()
    im.save(b, "JPEG", quality=85)
    return b.getvalue()


def test_dhash() -> None:
    a = dhash(_bild())
    b = dhash(_bild(800, 1200, mark=True))
    c = dhash(_bild(seed=5))
    assert a and b and c
    assert dedupe.hash_dist(a, b) < dedupe.HASH_DIST
    assert dedupe.hash_dist(a, c) >= dedupe.HASH_DIST
    assert dhash(b"kein Bild") is None
