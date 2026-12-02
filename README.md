# P6 Companion

Home-Assistant-Integration, die gespeicherte Suchen auf Erotik-Anzeigenseiten beobachtet und die gefundenen
Models als Geräte mit Sedcard, Bildern und Filtern bereitstellt. Nur für Volljährige.

Unterstützte Seiten: **6profis.de** (auch Haus-Seiten auf 6profis-Basis), **kaufmich.com**, **kinky.nl**, **ladies.de** (Cookies einer Anmeldung nötig, sonst Cloudflare; alternativ FlareSolverr), **erobella.com** (Suchseiten und Häuser).

## Funktionen

- Suchen als Untereinträge („Suche hinzufügen“), Umkreis und Abrufabstände je Seite
- je Model ein Gerät (M0001 …) mit Sedcard, Bildern, Schaltern **Interessant** und **Besucht**, Datum des Besuchs
- Filter mit Pflicht-Schloss je Kriterium, Vorlieben, Figur-Stufen (BMI/Konfektion)
- Dashboard-Karte `custom:p6-companion-card` (wird von der Integration ausgeliefert, keine Ressource nötig)
- Telegram-Menü (Befehl einstellbar, Standard `/p6`) mit Listen aus `menue.yaml`
- optional: Frage nach einem Hausbesuch (Zone verlassen) mit Eintrag in eine Tagebuch-Tabelle (`.ods`)
- nicht gelistete Models werden nach einer Frist gelöscht, markierte bleiben

## Installation

HACS → Benutzerdefinierte Repositories → `https://github.com/Schimmelreiter/ha-p6-companion` (Integration),
dann „P6 Companion“ installieren und unter Einstellungen → Geräte & Dienste hinzufügen.

## Eigene Texte und Ersetzungen

Alle Texte haben neutrale Vorgaben (`custom_components/p6_companion/data/texte.yaml`). Eigene Wörter gehören in
den Ordner `<config>/p6_companion/`. Diese Dateien werden von der Integration **nie** verändert:

| Datei | Wirkung |
|---|---|
| `texte.yaml` | einzelne Schlüssel überschreiben, z. B. `name`, `status.besucht`, `telegram.befehl` |
| `ersetzungen.yaml` | Anzeige von Feldern, Werten und Vorlieben; wird abschnittsweise über die Vorgabe gelegt |
| `menue.yaml` | Listen des Telegram-Menüs und die Hausbesuch-Frage (ersetzt die Vorgabe ganz) |
| `gruppen.yaml`, `zuordnung_*.yaml` | Oberbegriffe und Zuordnungen (ersetzen die Vorgabe ganz; nur bei Bedarf) |

Nach dem Ändern: Dienst `p6_companion.reload_mappings` (Name und Telegram-Befehl erst nach einem Neuladen der Integration).

## Für Entwickler

```
pytest
python3 tools/check_local_texts.py <Ordner mit den eigenen Dateien>   # vor jedem Push
```

`check_local_texts.py` bricht ab, wenn ein Text aus den eigenen Dateien im Repository steht. Die Texte selbst gibt es
dabei nicht aus.
