"""Constants for P6 Companion."""

from __future__ import annotations

DOMAIN = "p6_companion"
NAME = "P6 Companion"
VERSION = "2.10.0"  # keep in line with manifest.json

SUBENTRY_SEARCH = "search"

# search subentry data
CONF_SITE = "site"
CONF_URL = "url"
CONF_MAX_KM = "max_km"
CONF_LAT = "latitude"
CONF_LON = "longitude"

# hub options
OPT_SCAN_INTERVAL = "scan_interval"
OPT_REFRESH = {"6profis": "refresh_6profis", "kaufmich": "refresh_kaufmich", "kinky": "refresh_kinky", "ladies": "refresh_ladies", "erobella": "refresh_erobella", "eronity": "refresh_eronity"}
OPT_GRACE = "loeschfrist_tage"  # days an unlisted model is kept after "Interessant"/"Besucht" was switched off
OPT_FLARESOLVERR = "flaresolverr_url"
OPT_HIDDEN_FIELDS = "hidden_fields"
OPT_HIDDEN_CATS = "hidden_categories"
OPT_HIDDEN_ITEMS = "hidden_items"  # ["Kategorie|Eintrag", ...]
OPT_GENDER = "geschlecht"
OPT_FIGUR = "figur_grenzen"
OPT_GEWICHTUNG = "gewichtung"  # 2.14: {"plus2"|"plus3"|"minus2"|"minus3": ["Kategorie|Eintrag" | "feld=Wert", ...]}
OPT_TG_ENTRY = "telegram_config_entry"  # Telegram bot of the menu (empty: the only one)
OPT_TG_CHAT = "telegram_chat_id"  # chat of the menu (0: no menu)
OPT_VORLIEBEN = "vorlieben_anzahl"  # number of Vorlieben filters (even, 2..20)  # {level: [bmi_from, bmi_to, konf_from, konf_to]}
OPT_USER_AGENT = "user_agent"  # of the browser the cookies come from (Cloudflare binds cf_clearance to it)
COOKIE_SITES = ("kaufmich", "kinky", "6profis", "ladies", "erobella", "eronity")  # sites whose login cookies can be entered
GENDERS = ["Girl", "Trans", "Boy", "Paar"]

DEFAULTS = {
    OPT_SCAN_INTERVAL: 30,  # minutes
    "refresh_6profis": 24,  # hours; 6profis: only once, 24 h after first appearance
    "refresh_kaufmich": 6,
    "refresh_kinky": 24,
    "refresh_ladies": 24,
    "refresh_erobella": 24,
    "refresh_eronity": 24,  # profiles and galleries of commercial members (2.12)
    OPT_GRACE: 3,  # days
    OPT_FLARESOLVERR: "",
    OPT_HIDDEN_FIELDS: [],
    OPT_HIDDEN_CATS: [],
    OPT_HIDDEN_ITEMS: [],
    OPT_GENDER: "Girl",
    OPT_FIGUR: {},
    OPT_GEWICHTUNG: {},
    OPT_VORLIEBEN: 10,
    OPT_TG_ENTRY: "",
    OPT_TG_CHAT: 0,
    OPT_USER_AGENT: "",
}

# every model of these sites is a "Hure", eroNity a "Hobbyhure" like on kaufmich (kaufmich: activities from the profile)
DEFAULT_KATEGORIE = {"6profis": ["Hure"], "kinky": ["Hure"], "ladies": ["Hure"], "erobella": ["Hure"], "eronity": ["Hobbyhure"]}
DEFAULT_MAX_KM = 50

SITES = ("6profis", "kaufmich", "kinky", "ladies", "erobella", "eronity")
SITE_NAMES = {"6profis": "6profis.de", "kaufmich": "kaufmich.com", "kinky": "kinky.nl", "ladies": "ladies.de", "erobella": "erobella.com", "eronity": "eroNity", "eigen": "eigene Angabe"}

# minimum seconds between two requests to the same site
REQUEST_DELAY = {"6profis": 4.0, "kaufmich": 3.0, "kinky": 20.0, "ladies": 6.0, "erobella": 5.0, "eronity": 8.0, "geo": 1.2}

EVENT_NEW = f"{DOMAIN}_neues_model"
SIGNAL_NEW_MODEL = f"{DOMAIN}_new_model_{{}}"

IMAGE_URL = "/api/p6_companion/bild/{uid}/{idx}"
OWN_IMAGES = "eigene_bilder"  # folder in config/p6_companion with own photos per model
OWN_PREFIX = "eigen:"

STATUS_LISTED = "gelistet"
STATUS_KEPT = "nicht_gelistet"
STATUS_PERMANENT = "dauerhaft"

# extra "fields" that can be marked as not relevant
EXTRA_HIDEABLE = {"preise": "Preise", "beschreibung": "Beschreibung"}

EXPORT_FILE = "werte_export.json"
