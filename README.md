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
| **eroNity** | Mitgliedersuche, z. B. `https://www.eronity.com/search.php?plz=52062&umkreis=50` | Anmelde-Cookies nötig; nur Mitglieder mit „kommerziell“ (`alle=1`: alle), `geld=1`: nur „Geld verdienen“. Profile und Galerien kommerzieller Mitglieder werden geladen (eroNity zeigt das als Besuch an); private Mitglieder (`alle=1`) nur mit `profile=1`. Vorlieben und „Empfang“ aus `zuordnung_eronity.yaml`. |

Dieselbe Frau erscheint nur einmal: auf mehreren Seiten (gleiche Telefonnummer, gleicher Vorname) oder unter einer
neuen Anzeige (gleicher Vorname und mindestens ein gleiches Bild – gleiche Datei oder fast gleiches Bild, auch mit
Wasserzeichen einer anderen Seite). Eine gemeinsame Telefonnummer allein reicht auf derselben Seite nicht (Hausnummer).
Gezeigt wird die markierte Anzeige mit ihren Markierungen, dem Kommentar und den eigenen Fotos; die übrigen Angaben
kommen aus der neuesten Anzeige, die Bilder aus allen (jedes nur einmal), dazu die Links aller Anzeigen. Von Hand:
Auswahl „Gleiches Model wie“ je Model (oder Dienst `p6_companion.gleiches_model`), „eigenständig“ trennt.
eroNity: Das Profilfoto schickt zusätzlich das Userscript, wenn Du das Profil selbst ansiehst.

### Funktionen

- Suchen als Untereinträge („Suche hinzufügen“), Umkreis und Abrufabstände je Seite
- je Model ein Gerät (M0001 …) mit Sedcard, Bildern, Kontakten, Schaltern **Interessant**, **Besucht** und **Uninteressant**, Datum des Besuchs
- die Auswahl (Suche) zeigt nur noch offene Models: interessante und besuchte haben eigene Listen, uninteressante erscheinen nirgends mehr (Filter „Auch uninteressante“ holt sie in die Suche zurück)
- Filter mit Pflicht-Schloss je Kriterium, Vorlieben, Figur-Stufen (BMI/Konfektion)
- Gewichtung (Optionen, Schritt „Gewichtung“): Merkmale, die doppelt oder dreifach zählen (+2/+3, wenn sie das Merkmal hat), und Merkmale mit doppeltem oder dreifachem Abzug (−2/−3, wenn es ihr fehlt). Merkmale sind Angebote aus den Vorlieben oder Werte der Sedcard (z. B. Körperbehaarung) sowie die Figur-Stufe. Die Reihenfolge der Suche bestimmen allein die Punkte; Pflichtkriterien schließen weiterhin aus. Die Karte zeigt gewichtete Treffer (⭐) und Fehlendes (➖).
- Dashboard-Karte `custom:p6-companion-card` und Icons `p6:…` (werden von der Integration ausgeliefert, keine Ressource nötig)
- Telegram-Menü (Befehl einstellbar, Standard `/p6`) mit Listen aus `menue.yaml`
- optional: Frage nach einem Hausbesuch (Zone verlassen) mit Eintrag in eine Tagebuch-Tabelle (`.ods`)
- nicht gelistete Models werden nach einer Frist gelöscht, markierte bleiben

### Installation

HACS → Benutzerdefinierte Repositories → `https://github.com/Schimmelreiter/ha-p6-companion` (Integration),
dann „P6 Companion“ installieren und unter Einstellungen → Geräte & Dienste hinzufügen. Anmelde-Cookies trägt man in
den Optionen ein (JSON-Export von „Edit Cookies“/„Cookie-Editor“, Cookie-Header oder cookies.txt); die Integration
erneuert sie selbst.

### Userscript

`userscripts/p6-companion.user.js` (Tampermonkey, [installieren](https://raw.githubusercontent.com/Schimmelreiter/ha-p6-companion/main/userscripts/p6-companion.user.js)):
auf Profilseiten von kaufmich, 6profis, kinky, ladies, erobella und eroNity ein Kasten mit **Interessant**, **Besucht …**
(Datum und Notiz), **Kommentar** und **Uninteressant**; auf Haus-Seiten (erobella `/bordell/…`, ladies Bordelle/Laufhäuser, 6profis-Haus-Seiten)
„Als Suche aufnehmen/entfernen“; auf Suchseiten von ladies.de (neben „Suche speichern“) und erobella
„In P6 Companion übernehmen“; 6profis-Suchergebnisse auch (links neben „Filter“), dort zeigt das Skript außerdem die Filter
der Adresse als Chips (durchgestrichen: Bereiche ohne `…_auswahl=1`, die 6profis deshalb nicht auswertet). Mit 6profis' Knopf
„Filter“ erscheinen zusätzlich Alter, Größe, Körbchen, Konfektion, Intimrasur und Hauttyp zum Einstellen; „Filter anwenden“ lädt die
neue Adresse (mit `…_auswahl=1`) und zieht eine gleichnamige P6-Suche mit um. Die Integration ergänzt `…_auswahl=1` bei 6profis-Suchen selbst.
- Das Skript meldet den User-Agent seines Browsers; ist in den Optionen keiner eingetragen, nutzt die Integration diesen
  (Cloudflare bindet seine Freigabe-Cookies an den Browser).

- Mit Home Assistant: Adresse aus den Optionen der Integration im Tampermonkey-Menü eintragen („Home-Assistant-Adresse …“).
  Alles geht verschlüsselt an die Integration; Texte (`texte.yaml`) und Ersetzungen kommen von dort.
- Ohne Home Assistant: die Markierungen bleiben im Browser; Texte und Ersetzungen lädt man über das Tampermonkey-Menü.
  Die zuletzt geladenen gelten: eine im Skript geladene Datei geht auch an Home Assistant (die alte Datei bleibt als `.sik`).
- Die Ersetzungen gelten auch auf den Seiten selbst (ganze Namen von Feldern, Werten, Kategorien und Einträgen;
  gestrichene Einträge und ausgeblendete Kategorien verschwinden).
- eroNity: der Kasten steht unter dem Fickliste-Kasten des Swinger Companion; von P6 markierte Profile sind dort im
  Opa-Schutz geschützt (Grund „P6“), und beim Markieren in einer Liste fragt das jeweils andere Skript, ob die Person
  aus seiner Liste soll.

### Eigene Texte und Ersetzungen

Alle Texte haben neutrale Vorgaben (`custom_components/p6_companion/data/texte.yaml`). Eigene Wörter gehören in
den Ordner `<config>/p6_companion/`. Die Integration verändert sie nur, wenn man im Userscript eine Datei lädt (die alte bleibt als `.sik`):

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
node tests/js/p6-userscript.test.mjs                                   # Userscript (braucht jsdom, js-yaml)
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
| **eroNity** | member search, e.g. `https://www.eronity.com/search.php?plz=52062&umkreis=50` | login cookies needed; only members marked "kommerziell" (`alle=1`: all), `geld=1`: only "Geld verdienen". profiles and galleries of commercial members are loaded (eroNity shows that as a visit); private members (`alle=1`) only with `profile=1`. Offers and reception from `zuordnung_eronity.yaml`. |

The same woman is shown once: on several sites (same phone number, same first name) or under a new ad (same first
name and at least one same picture – same file or nearly the same picture, also with another site's watermark). A shared
phone number alone does not count on the same site (house number). Shown is the marked ad with its marks, comment and own
photos; the other details come from the newest ad, the pictures from all of them (each once), plus the links of all ads.
By hand: the select "Same model as" per model (or the action `p6_companion.gleiches_model`), "eigenständig" keeps apart.
eroNity: the userscript also sends the profile photo while you look at the profile yourself.

### Features

- searches as sub-entries ("Add search"), radius and refresh intervals per site
- one device per model (M0001 …) with profile data, photos, contacts, switches **Interessant**, **Besucht** and **Uninteressant**, date of the visit
- the selection (search) only shows open models: interesting and visited ones have their own lists, "Uninteressant" ones are shown nowhere (filter "Auch uninteressante" brings them back into the search)
- filters with a "required" lock per criterion, preferences, body type levels (BMI/dress size)
- weighting (options, step "Weighting"): features that count double or triple (+2/+3 if she has the feature) and features with a double or triple penalty (−2/−3 if she lacks it). Features are offers from the preferences or profile values (e.g. body hair) and the body type level. The points alone decide the order of the search; required criteria still exclude. The card shows weighted hits (⭐) and what is missing (➖).
- dashboard card `custom:p6-companion-card` and icons `p6:…` (served by the integration, no resource needed)
- Telegram menu (command configurable, default `/p6`) with lists from `menue.yaml`
- optional: question about a visit (zone left) with an entry in a diary spreadsheet (`.ods`)
- models no longer listed are deleted after a grace period, marked ones are kept

### Installation

HACS → Custom repositories → `https://github.com/Schimmelreiter/ha-p6-companion` (Integration), then install
"P6 Companion" and add it under Settings → Devices & services. Login cookies go into the options (JSON export of
"Edit Cookies"/"Cookie-Editor", a cookie header or cookies.txt); the integration renews them itself.

### Userscript

`userscripts/p6-companion.user.js` (Tampermonkey, [install](https://raw.githubusercontent.com/Schimmelreiter/ha-p6-companion/main/userscripts/p6-companion.user.js)):
on profile pages of kaufmich, 6profis, kinky, ladies, erobella and eroNity a box with **Interessant**, **Besucht …**
(date and note), **Kommentar** and **Uninteressant**; on house pages (erobella `/bordell/…`, ladies brothels, 6profis house sites)
"add/remove as search"; on search pages of ladies.de (next to "Suche speichern") and erobella
"In P6 Companion übernehmen" (take the search over); 6profis search results too (left of "Filter"), where the script
also shows the filters of the address as chips (struck through: ranges without `…_auswahl=1`, which 6profis therefore ignores).
6profis' own "Filter" button also reveals controls for age, height, cup, dress size, shaving and skin type; "Filter anwenden" loads the
new address (with `…_auswahl=1`) and moves a P6 search of the old address along. The integration adds `…_auswahl=1` to 6profis searches itself.
- The script reports its browser's User-Agent; without one in the options the integration uses it
  (Cloudflare binds its clearance cookies to the browser).

- With Home Assistant: enter the address from the integration's options in the Tampermonkey menu ("Home-Assistant-Adresse …").
  Everything goes encrypted to the integration; texts (`texte.yaml`) and replacements come from there.
- Without Home Assistant: the marks stay in the browser; texts and replacements are loaded through the Tampermonkey menu.
  The last loaded ones win: a file loaded in the script is also passed to Home Assistant (the old file is kept as `.sik`).
- The replacements also apply on the pages themselves (whole names of fields, values, categories and entries;
  struck entries and hidden categories disappear).
- eroNity: the box sits below the Fickliste box of the Swinger Companion; profiles marked in P6 are protected there by the
  Opa-Schutz (reason "P6"), and when a person is marked in one list the other script asks whether to take her off its list.

### Own texts and replacements

All texts have neutral defaults (`custom_components/p6_companion/data/texte.yaml`). Own words go into the folder
`<config>/p6_companion/`. The integration changes them only when a file is loaded in the userscript (the old one is kept as `.sik`):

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
node tests/js/p6-userscript.test.mjs                              # userscript (needs jsdom, js-yaml)
```

`check_local_texts.py` fails when a text of the own files is in the repository. It never prints the texts themselves.
