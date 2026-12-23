# E-Paper-Kalender für Home Assistant

[![HACS](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)

Zeichnet die Termine aus deinen Home-Assistant-Kalendern als Schwarz-Weiß-Bild und speichert es als PNG.
Ein E-Paper-Display holt sich das Bild regelmäßig ab und zeigt es an. Fertige Vorlagen gibt es für das
**Elecrow CrowPanel ESP32 5,79"** (272 × 792 Pixel) mit ESPHome. Alles läuft lokal, ohne Cloud.

<img src="images/beispiel.png" width="200" alt="Beispielbild">

## Funktionen

- **Heute:** alle Termine des Tages, sortiert, mit Uhrzeit und Ort
- **Morgen:** Vorschau auf den nächsten Tag, z. B. Abfuhr und Familientermine
- **Demnächst:** füllt den restlichen Platz mit den nächsten Terminen, jeweils mit Datum
- **Geburtstage** (Titel beginnt mit „★“) fett in einer Zeile
- Kopf mit Wochentag, Datum und Uhrzeit der letzten Aktualisierung
- Größe, Schriftgröße und Drehung frei einstellbar, also auch für andere Displays geeignet

## 1. Installation

### Über HACS (empfohlen)

[![In HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=frifreu&repository=ha-epaper-kalender&category=integration)

Oder von Hand:

1. *HACS → ⋮ → Benutzerdefinierte Repositories*
2. `https://github.com/frifreu/ha-epaper-kalender` eintragen, Typ **Integration**, *Hinzufügen*
3. **E-Paper-Kalender** suchen und herunterladen
4. Home Assistant **neu starten**

### Manuell

Den Ordner `custom_components/epaper_kalender` nach `/config/custom_components/epaper_kalender`
kopieren und Home Assistant neu starten.

## 2. Einrichten

*Einstellungen → Geräte & Dienste → Integration hinzufügen → **E-Paper-Kalender*** und bestätigen.
Einstellungen gibt es keine. Danach steht die Aktion `epaper_kalender.render_image` zur Verfügung.

## 3. Bild erzeugen lassen

`examples/epaper_kalender.yaml` ist ein fertiges Package: Es zeichnet das Bild alle 15 Minuten neu und
sagt dem Display Bescheid. Kalendernamen und Dateinamen anpassen, nach `/config/packages/` legen und in
der `configuration.yaml` Packages einschalten, falls noch nicht geschehen:

```yaml
homeassistant:
  packages: !include_dir_named packages
```

Das Bild liegt danach unter `http://<home-assistant>:8123/local/<ordner>/kalender.png`.

> **Achtung:** Dateien unter `/config/www/` sind über `/local/…` **ohne Anmeldung** abrufbar, auch von
> außen, wenn Home Assistant aus dem Internet erreichbar ist. Deshalb einen schwer zu erratenden
> Ordnernamen verwenden, z. B. `/config/www/epaper-7f3k9q/kalender.png`.

### Die Aktion `epaper_kalender.render_image`

| Feld | Standard | Bedeutung |
|---|---|---|
| `entity_id` | – | Kalender für „Heute“ |
| `preview_entity_id` | – | Kalender für „Morgen“ |
| `preview_days` | 1 | Tage in der Vorschau; ab 2 heißt der Abschnitt „Demnächst“ |
| `upcoming_days` | 0 | Restlichen Platz mit Terminen ab übermorgen füllen, so viele Tage voraus (0 = aus) |
| `upcoming_entity_id` | wie `entity_id` | Kalender für „Demnächst“ |
| `path` | `/config/www/epaper_kalender/kalender.png` | Zieldatei |
| `width`, `height` | 272, 792 | Bildgröße in Pixeln (vor dem Drehen) |
| `font_scale` | 1.0 | Schriftgröße als Faktor |
| `rotate` | 0 | Bild um 90, 180 oder 270 Grad im Uhrzeigersinn drehen |
| `show_location` | true | Ort unter dem Termin anzeigen |
| `day_offset` | 0 | 0 = heute, 1 = morgen … |

## 4. Display (ESPHome)

Zwei Vorlagen für das CrowPanel 5,79", je nach Treiber. Beide laden das Bild, zeigen es an und laden es
auf Druck des Drehgebers sofort neu:

- `examples/crowpanel_579_espboards.yaml` mit dem Treiber von
  [ESPboards](https://github.com/ESPboards/esphome-lvgl-crowpanel-epaper-5.79-4.2) (empfohlen)
- `examples/crowpanel_579.yaml` mit dem Community-Treiber
  [samperk1/esphome-crowpanel-579](https://github.com/samperk1/esphome-crowpanel-579)

Die Vorlagen gehören ins **ESPHome-Dashboard**, nicht nach `/config/packages`. Nach dem ersten Flashen das
Panel unter *Einstellungen → Geräte & Dienste* als ESPHome-Gerät hinzufügen, damit Home Assistant die
Aktion zum Nachladen aufrufen kann.

> **CrowPanel mit dem ESPboards-Treiber:** Dessen `rotation:` dreht doppelt, gezeichnete Punkte landen
> außerhalb des Displays (nur `fill` wirkt). Deshalb im Panel **keine** `rotation` setzen und das Bild in
> Home Assistant mit `rotate: 90` (bzw. 270) drehen lassen. Die Vorlagen sind entsprechend eingestellt.
> Erscheint das Bild invertiert, in `it.image()` die beiden Farben tauschen.

## Umstieg von `phomemo_t02.render_image`

Die Bildfunktion war bis Version 1.5 Teil der Integration
[Phomemo T02](https://github.com/frifreu/ha-phomemo-t02). Dort läuft sie vorerst weiter, wird aber
entfernt. Zum Umstieg diese Integration installieren und in der Automation nur den Namen der Aktion
ändern: `phomemo_t02.render_image` → `epaper_kalender.render_image`. Alle Felder sind gleich.
Den Geburtstagskalender aus den iCloud-Kontakten liefert weiterhin die Phomemo-Integration.

## Danksagung und Lizenzen

- CrowPanel-Treiber: [ESPboards](https://github.com/ESPboards/esphome-lvgl-crowpanel-epaper-5.79-4.2),
  [samperk1](https://github.com/samperk1/esphome-crowpanel-579); Anregungen aus
  [pixelEDI/elecrow_epaper_5_79](https://github.com/pixelEDI/elecrow_epaper_5_79)
- Mitgelieferte Schrift: DejaVu Sans, freie Lizenz (siehe `custom_components/epaper_kalender/fonts/LICENSE-DejaVu.txt`)
- Lizenz: MIT (siehe `LICENSE`)
- Kein offizielles Produkt von Elecrow. Fehler und Wünsche bitte als
  [Issue](https://github.com/frifreu/ha-epaper-kalender/issues) melden.
