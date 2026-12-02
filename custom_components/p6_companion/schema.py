"""Common data schema. The 6profis.de wording is the canonical ("original") one.

Filters, stored attributes and mapping files all use these canonical names;
replacements from ersetzungen.yaml are applied for display only.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

# key -> (canonical label, kind)   kind: int | str | list | cup
FIELDS: dict[str, tuple[str, str]] = {
    "alter": ("Alter", "int"),
    "geschlecht": ("Geschlecht", "str"),
    "koerbchen": ("Körbchengröße", "cup"),
    "konfektion": ("Konfektion", "int"),
    "groesse": ("Größe", "int"),
    "gewicht": ("Gewicht", "int"),
    "figur": ("Figur", "str"),
    "hauttyp": ("Hauttyp", "str"),
    "haarfarbe": ("Haarfarbe", "str"),
    "haarlaenge": ("Haarlänge", "str"),
    "tattoos": ("Tattoos", "str"),
    "piercings": ("Piercings", "list"),
    "intimrasur": ("Intimrasur", "str"),
    "brueste": ("Brüste", "str"),
    "koerperhaar": ("Körperbehaarung", "str"),
    "identitaet": ("Geschlechtsidentität", "str"),
    "herkunft": ("Herkunftsland", "str"),
    "sprachen": ("Sprachen", "list"),
    "temperament": ("Temperament", "list"),
    "orientierung": ("Orientierung", "str"),
    "raucher": ("Raucher", "str"),
    "empfang": ("Empfang", "list"),
    "kategorie": ("Kategorie", "list"),
}

# Fields that keep their capitalisation (proper names); all other str values are lowercased
KEEP_CASE = {"herkunft", "sprachen", "geschlecht", "kategorie"}

# 6profis sedcard labels -> field key
SIXPROFIS_LABELS = {
    "alter": "alter",
    "geschlecht": "geschlecht",
    "körbchengröße": "koerbchen",
    "bh": "koerbchen",
    "konfektion": "konfektion",
    "größe": "groesse",
    "gewicht": "gewicht",
    "figur": "figur",
    "hauttyp": "hauttyp",
    "haarfarbe": "haarfarbe",
    "haarlänge": "haarlaenge",
    "tattoos": "tattoos",
    "piercings": "piercings",
    "intimrasur": "intimrasur",
    "herkunftsland": "herkunft",
    "herkunft": "herkunft",
    "nationalität": "herkunft",
    "konfektionsgröße": "konfektion",
    "körbchen": "koerbchen",
    "cupmaat": "koerbchen",
    "sprachen": "sprachen",
    "temperament": "temperament",
    "orientierung": "orientierung",
    "raucher": "raucher",
}

# Category order as on 6profis profiles; our own additions at the end.
CATEGORY_ORDER = [
    "Französisch", "Stellungen", "Kleidung", "Massage", "AV", "Sekt und Kaviar", "SM",
    "Escort", "Zärtlichkeiten", "Cumshot", "Zielgruppe", "Sonstiges", "Online", "Tabus",
    "Sonstiges (nicht zugeordnet)",
]
# other spellings of 6profis categories (detail search, house sites)
CATEGORY_ALIASES = {
    "franzoesisch": "Französisch", "anal": "AV", "sektundkaviar": "Sekt und Kaviar",
    "sekt & kaviar": "Sekt und Kaviar", "zaertlichkeiten": "Zärtlichkeiten",
}
# complete 6profis catalog (detail search on www.6profis.de)
SIXPROFIS_CATALOG: dict[str, list[str]] = {
    "Französisch": ["Französisch", "DT", "E*erl*cken"],
    "Stellungen": ["69", "Spanisch", "Facesitting", "Sandwich", "Dreier"],
    "Kleidung": ["Dessous", "Nylon & Strapse", "Lack & Leder", "Latex", "Kostümierung"],
    "Massage": ["Body to Body", "Öl-Massage", "Hodenmassage", "Thai Massage", "Tantra Massage",
                "Bizarr Massage", "Handmassage", "1000-Dollar-Punkt", "Nuru Massage", "4-Hand Massage"],
    "AV": ["A-Massage", "ZA bei Dir", "ZA bei mir", "AV bei Dir", "AV bei mir"],
    "Sekt und Kaviar": ["NS bei Dir", "NS bei mir", "KV bei Dir", "KV bei mir"],
    "SM": ["Bondage", "SM", "Peitsche", "Wachs", "Sklavenbeh.", "Erziehung", "Umschnalldildo", "Rollenspiele"],
    "Escort": ["Begleitungen", "Dinnerdate", "Hausbesuche", "Hotelbesuche", "Büroservice", "Outdoor",
               "Straße/Wohnwagen", "nicht besuchbar", "InCall / besuchbar", "Livecam-Chat"],
    "Zärtlichkeiten": ["Küssen", "Schmusen", "Zungenküssen", "Körperküssen"],
    "Cumshot": ["KB", "GB", "Sp****spiele"],
    "Zielgruppe": ["Herren", "Damen", "Paare", "Behinderte", "Transsexuelle", "Gruppen", "Rentnerservice"],
    "Sonstiges": ["Toys", "Bi-Spiele", "Striptease", "FF", "Kliniksex", "GV", "kein GV / OV", "Badespaß",
                  "Intimrasur", "Squirting", "Schuh- und Fußer.", "Dirty Talk", "Foto / Film", "Fingerspiele"],
}


def canonical_category(name: str) -> str:
    key = " ".join(name.split()).strip()
    return CATEGORY_ALIASES.get(key.lower(), key)


def category_rank(name: str) -> tuple[int, str]:
    return (CATEGORY_ORDER.index(name) if name in CATEGORY_ORDER else len(CATEGORY_ORDER), name.lower())


GENDER_CANON = {
    "girl": "Girl", "frau": "Girl", "woman": "Girl", "vrouw": "Girl", "female": "Girl",
    "boy": "Boy", "mann": "Boy", "man": "Boy", "male": "Boy",
    "trans": "Trans", "shemale": "Trans", "transsexual": "Trans", "ts": "Trans",
    "paar": "Paar", "couple": "Paar", "stel": "Paar",
}

LANGUAGES = {
    "de": "Deutsch", "en": "Englisch", "nl": "Niederländisch", "fr": "Französisch",
    "es": "Spanisch", "it": "Italienisch", "pt": "Portugiesisch", "pl": "Polnisch",
    "ru": "Russisch", "uk": "Ukrainisch", "ro": "Rumänisch", "bg": "Bulgarisch",
    "hu": "Ungarisch", "cs": "Tschechisch", "sk": "Slowakisch", "hr": "Kroatisch",
    "sr": "Serbisch", "bs": "Bosnisch", "sq": "Albanisch", "el": "Griechisch",
    "tr": "Türkisch", "ar": "Arabisch", "th": "Thailändisch", "vi": "Vietnamesisch",
    "zh": "Chinesisch", "ja": "Japanisch", "lv": "Lettisch", "lt": "Litauisch",
    "et": "Estnisch", "da": "Dänisch", "sv": "Schwedisch", "nb": "Norwegisch",
    "no": "Norwegisch", "fi": "Finnisch", "mk": "Mazedonisch", "sl": "Slowenisch",
    "ku": "Kurdisch", "fa": "Persisch", "he": "Hebräisch", "hi": "Hindi",
    # English names (kinky.nl flags)
    "german": "Deutsch", "english": "Englisch", "dutch": "Niederländisch",
    "french": "Französisch", "spanish": "Spanisch", "italian": "Italienisch",
    "portuguese": "Portugiesisch", "polish": "Polnisch", "russian": "Russisch",
    "romanian": "Rumänisch", "bulgarian": "Bulgarisch", "hungarian": "Ungarisch",
    "czech": "Tschechisch", "turkish": "Türkisch", "arabic": "Arabisch",
    "thai": "Thailändisch", "ukrainian": "Ukrainisch", "greek": "Griechisch",
    "chinese": "Chinesisch", "japanese": "Japanisch",
    # Dutch
    "duits": "Deutsch", "engels": "Englisch", "nederlands": "Niederländisch",
    "frans": "Französisch", "spaans": "Spanisch", "italiaans": "Italienisch",
    "pools": "Polnisch", "russisch": "Russisch", "roemeens": "Rumänisch",
}

COUNTRIES = {
    "DE": "Deutschland", "NL": "Niederlande", "BE": "Belgien", "AT": "Österreich",
    "CH": "Schweiz", "PL": "Polen", "CZ": "Tschechien", "SK": "Slowakei",
    "HU": "Ungarn", "RO": "Rumänien", "BG": "Bulgarien", "HR": "Kroatien",
    "RS": "Serbien", "BA": "Bosnien und Herzegowina", "AL": "Albanien",
    "MK": "Nordmazedonien", "GR": "Griechenland", "TR": "Türkei", "UA": "Ukraine",
    "RU": "Russland", "MD": "Moldau", "BY": "Belarus", "LV": "Lettland",
    "LT": "Litauen", "EE": "Estland", "FR": "Frankreich", "ES": "Spanien",
    "PT": "Portugal", "IT": "Italien", "GB": "Großbritannien", "IE": "Irland",
    "DK": "Dänemark", "SE": "Schweden", "NO": "Norwegen", "FI": "Finnland",
    "BR": "Brasilien", "CO": "Kolumbien", "VE": "Venezuela", "DO": "Dominikanische Republik",
    "CU": "Kuba", "MX": "Mexiko", "AR": "Argentinien", "PE": "Peru", "EC": "Ecuador",
    "TH": "Thailand", "VN": "Vietnam", "CN": "China", "PH": "Philippinen",
    "NG": "Nigeria", "GH": "Ghana", "KE": "Kenia", "AO": "Angola", "CV": "Kap Verde",
    "MA": "Marokko", "TN": "Tunesien", "US": "USA", "GE": "Georgien", "GP": "Guadeloupe",
    "BH": "Bahrain", "SI": "Slowenien", "LU": "Luxemburg", "ME": "Montenegro",
}


@dataclass
class ListingItem:
    """One tile/hit of a search result."""

    site: str
    site_id: str
    url: str
    name: str
    ort: str | None = None
    distanz: float | None = None
    zeitraum: str | None = None
    bild: str | None = None
    haus: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class Profile:
    """Normalised profile data (canonical names)."""

    name: str | None = None
    titel: str | None = None
    zeitraum: str | None = None
    typ: str | None = None
    haus: str | None = None
    haus_url: str | None = None
    ort: str | None = None
    plz: str | None = None
    sedcard: dict[str, Any] = field(default_factory=dict)
    vorlieben: dict[str, list[str]] = field(default_factory=dict)
    aufpreise: dict[str, str] = field(default_factory=dict)  # "Kategorie|Eintrag" -> "+50 €"
    preise: list[str] = field(default_factory=list)
    bilder: list[str] = field(default_factory=list)
    beschreibung: str | None = None
    kontakt: list[dict[str, str]] = field(default_factory=list)  # [{"art", "nummer", "url"}] (textutil.kontakte)
    unmapped: list[str] = field(default_factory=list)
    gone: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> Profile:
        if not data:
            return cls()
        known = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
        return cls(**known)

    def add(self, category: str, item: str, surcharge: str | None = None) -> None:
        category = canonical_category(category)
        items = self.vorlieben.setdefault(category, [])
        if item not in items:
            items.append(item)
        if surcharge:
            self.aufpreise[f"{category}|{item}"] = surcharge


def norm_value(key: str, value: Any) -> Any:
    """Normalise one sedcard value to canonical form."""
    kind = FIELDS.get(key, ("", "str"))[1]
    if value in (None, "", []):
        return None
    if kind == "int":
        from .textutil import to_int

        return to_int(value)
    if kind == "cup":
        from .textutil import cup_letter

        return cup_letter(str(value))
    if kind == "list":
        items = value if isinstance(value, list) else [value]
        out = []
        for it in items:
            it = str(it).strip()
            if not it:
                continue
            if key == "sprachen":
                it = LANGUAGES.get(it.lower(), it[:1].upper() + it[1:])
            elif key not in KEEP_CASE:
                it = it.lower()
            if it not in out:
                out.append(it)
        return out or None
    text = str(value).strip()
    if key == "geschlecht":
        return GENDER_CANON.get(text.lower(), text)
    if key not in KEEP_CASE:
        text = text.lower()
    return text
