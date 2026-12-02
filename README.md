# P6 Companion

[Deutsch](#deutsch) · [English](#english)

## Deutsch

Home-Assistant-Integration, die gespeicherte Suchen auf Erotik-Anzeigenseiten beobachtet und die gefundenen
Models als Geräte mit Sedcard, Bildern und Filtern bereitstellt. Nur für Volljährige.

### Unterstützte Seiten

| Seite | Suche | Hinweis |
|---|---|---|
| **6profis.de** | Suchseiten, Haus-Seiten auf 6profis-Basis | |
| **kaufmich.com** | Suchseiten | mit Anmelde-Cookies die ganze Galerie |
| **kinky.nl** | Suchseiten | |
| **ladies.de** | Listen (z. B. `/aachen/sex-anzeigen/huren-hostessen`) | Anmelde-Cookies nötig (sonst Cloudflare) oder FlareSolverr |
| **erobella.com** | Suchseiten, Häuser (`/bordell/…`) | |
| **eroNity** | Mitgliedersuche, z. B. `https://www.eronity.com/search.php?plz=52062&umkreis=50` | Anmelde-Cookies nötig; nur Mitglieder mit „kommerziell“ (`alle=1`: alle), `geld=1`: nur „Geld verdienen“. Profile werden **nicht** geöffnet, weil eroNity Besuche anzeigt; mit `profile=1` doch (jeder Abruf ist dann ein Besuch). |

Dieselbe Frau auf mehreren Seiten (gleiche Telefonnummer, gleicher Vorname) erscheint nur einmal, mit den Links
aller Seiten.

### Funktionen

- Suchen als Untereinträge („Suche hinzufügen“), Umkreis und Abrufabstände je Seite
- je Model ein Gerät (M0001 …) mit Sedcard, Bildern, Kontakten, Schaltern **Interessant** und **Besucht**, Datum des Besuchs
- Filter mit Pflicht-Schloss je Kriterium, Vorlieben, Figur-Stufen (BMI/Konfektion)
- Dashboard-Karte `custom:p6-companion-card` und Icons `p6:…` (werden von der Integration ausgeliefert, keine Ressource nötig)
- Telegram-Menü (Befehl einstellbar, Standard `/p6`) mit Listen aus `menue.yaml`
- optional: Frage nach einem Hausbesuch (Zone verlassen) mit Eintrag in eine Tagebuch-Tabelle (`.ods`)
- nicht gelistete Models werden nach einer Frist gelöscht, markierte bleiben

### Installation

HACS → Benutzerdefinierte Repositories → `https://github.com/Schimmelreiter/ha-p6-companion` (Integration),
dann „P6 Companion“ installieren und unter Einstellungen → Geräte & Dienste hinzufügen. Anmelde-Cookies trägt man in
den Optionen ein (JSON-Export von „Edit Cookies“/„Cookie-Editor“, Cookie-Header oder cookies.txt); die Integration
erneuert sie selbst.

### Eigene Texte und Ersetzungen

Alle Texte haben neutrale Vorgaben (`custom_components/p6_companion/data/texte.yaml`). Eigene Wörter gehören in
den Ordner `<config>/p6_companion/`. Diese Dateien werden von der Integration **nie** verändert:

| Datei | Wirkung |
|---|---|
| `texte.yaml` | einzelne Schlüssel überschreiben, z. B. `name`, `status.besucht`, `telegram.befehl` |
| `ersetzungen.yaml` | Anzeige von Feldern, Werten und Vorlieben; wird abschnittsweise über die Vorgabe gelegt |
| `menue.yaml` | Listen des Telegram-Menüs und die Hausbesuch-Frage (ersetzt die Vorgabe ganz) |
| `gruppen.yaml`, `zuordnung_*.yaml` | Oberbegriffe und Zuordnungen (ersetzen die Vorgabe ganz; nur bei Bedarf) |

Nach dem Ändern: Dienst `p6_companion.reload_mappings` (Name und Telegram-Befehl erst nach einem Neuladen der Integration).

### Für Entwickler

```
pytest
python3 tools/check_local_texts.py <Ordner mit den eigenen Dateien>   # vor jedem Push
python3 tools/icons/gen_icons.py --write [<Pfad zu sc-icons.js>]       # Icons neu erzeugen
```

`check_local_texts.py` bricht ab, wenn ein Text aus den eigenen Dateien im Repository steht. Die Texte selbst gibt es
dabei nicht aus.

## English

Home Assistant integration that watches saved searches on adult classified sites and provides the models found
as devices with profile data, photos and filters. Adults only.

### Supported sites

| Site | Search | Note |
|---|---|---|
| **6profis.de** | search pages, house pages built on 6profis | |
| **kaufmich.com** | search pages | the whole gallery with login cookies |
| **kinky.nl** | search pages | |
| **ladies.de** | lists (e.g. `/aachen/sex-anzeigen/huren-hostessen`) | login cookies needed (Cloudflare otherwise) or FlareSolverr |
| **erobella.com** | search pages, houses (`/bordell/…`) | |
| **eroNity** | member search, e.g. `https://www.eronity.com/search.php?plz=52062&umkreis=50` | login cookies needed; only members marked "kommerziell" (`alle=1`: all), `geld=1`: only "Geld verdienen". Profiles are **not** opened because eroNity shows visits; `profile=1` opens them anyway (every load is a visit). |

The same woman on several sites (same phone number, same first name) is shown once, with the links of all sites.

### Features

- searches as sub-entries ("Add search"), radius and refresh intervals per site
- one device per model (M0001 …) with profile data, photos, contacts, switches **Interessant** and **Besucht**, date of the visit
- filters with a "required" lock per criterion, preferences, body type levels (BMI/dress size)
- dashboard card `custom:p6-companion-card` and icons `p6:…` (served by the integration, no resource needed)
- Telegram menu (command configurable, default `/p6`) with lists from `menue.yaml`
- optional: question about a visit (zone left) with an entry in a diary spreadsheet (`.ods`)
- models no longer listed are deleted after a grace period, marked ones are kept

### Installation

HACS → Custom repositories → `https://github.com/Schimmelreiter/ha-p6-companion` (Integration), then install
"P6 Companion" and add it under Settings → Devices & services. Login cookies go into the options (JSON export of
"Edit Cookies"/"Cookie-Editor", a cookie header or cookies.txt); the integration renews them itself.

### Own texts and replacements

All texts have neutral defaults (`custom_components/p6_companion/data/texte.yaml`). Own words go into the folder
`<config>/p6_companion/`. The integration **never** changes these files:

| File | Effect |
|---|---|
| `texte.yaml` | override single keys, e.g. `name`, `status.besucht`, `telegram.befehl` |
| `ersetzungen.yaml` | display of fields, values and preferences; laid over the default section by section |
| `menue.yaml` | lists of the Telegram menu and the visit question (replaces the default completely) |
| `gruppen.yaml`, `zuordnung_*.yaml` | groups and mappings (replace the default completely; only if needed) |

After a change: service `p6_companion.reload_mappings` (name and Telegram command only after reloading the integration).

### For developers

```
pytest
python3 tools/check_local_texts.py <folder with the own files>   # before every push
python3 tools/icons/gen_icons.py --write [<path to sc-icons.js>]  # rebuild the icons
```

`check_local_texts.py` fails when a text of the own files is in the repository. It never prints the texts themselves.
