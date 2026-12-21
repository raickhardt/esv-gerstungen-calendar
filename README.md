# ESV Gerstungen – Kalenderabo

Spielplan der 1. Herren des ESV Gerstungen als Kalenderabo (iPhone, Android, Outlook …).
Die Daten stammen von [fussball.de](https://www.fussball.de) (dort als „SG SV Grün-Weiß Gospenroda II“ geführt).
Eine GitHub Action ruft den Spielplan täglich ab, erzeugt eine `.ics`-Datei und veröffentlicht sie über GitHub Pages.

## Was steht im Kalender?

- **Titel:** `Heim : Gast` – genau wie auf fussball.de
- **Ort:** Spielstätte inkl. Adresse (sofern auf fussball.de hinterlegt)
- **Beschreibung:** Wettbewerb, Spielkennung, Link „Zum Spiel“
- **Dauer:** 2 Stunden (inkl. Pause und Nachspielzeit)
- **Hinweise:** 1 Tag vorher und am Spieltag um 9 Uhr (beginnt das Spiel vor 10 Uhr: 3 Stunden vorher)
- **Absetzungen:** `ABGESAGT: …`; Verlegungen aktualisieren den bestehenden Termin
- Nur Meisterschafts- (`ME`), Pokal- (`PO`) und Freundschaftsspiele (`FS`) der laufenden Saison; Turniere (`TU`) und Hallenturniere sind ausgeschlossen (`competition_types` in der Konfiguration)

## Einrichtung (einmalig)

1. Repo auf GitHub anlegen (**öffentlich**, sonst ist GitHub Pages im Gratis-Tarif nicht verfügbar) und diesen Ordner pushen (Branch `main`).
2. **Settings → Pages → Build and deployment → Source: „GitHub Actions“** wählen.
3. **Actions → „Kalender aktualisieren“ → Run workflow** (oder einfach pushen). Nach ca. 1 Minute ist die Seite online.
4. Abo-URL: `https://raickhardt.github.io/esv-gerstungen-calendar/matches.ics`

## Abonnieren

Es gibt zwei Adressen:

| Adresse                                                            | Wofür                                             |
| ------------------------------------------------------------------ | ------------------------------------------------- |
| `https://raickhardt.github.io/esv-gerstungen-calendar/`            | Webseite mit Abo-Button, im Browser öffnen        |
| `https://raickhardt.github.io/esv-gerstungen-calendar/matches.ics` | Kalender-URL, in Kalender-Einstellungen eintragen |

### iPhone / iPad (iOS)

**Variante A – per Button (am einfachsten):**

1. Die Webseite-Adresse in Safari öffnen.
2. „Kalender abonnieren“ tippen und mit „Abonnieren“ bestätigen.

**Variante B – manuell:**

1. **Einstellungen → Kalender → Accounts → Account hinzufügen → Andere → Kalenderabo hinzufügen**
   (ab iOS 18: **Einstellungen → Apps → Kalender → Kalenderaccounts → Account hinzufügen → Andere**).
2. Die Kalender-URL (`…/matches.ics`) eintragen, „Weiter“ und „Sichern“ tippen.

Der Kalender erscheint in der Kalender-App unter „Abonniert“. iOS lädt ihn selbst neu, meist alle paar Stunden bis einmal täglich.

**Wichtig für Hinweise:** iOS schaltet bei neuen Abos standardmäßig „Hinweise entfernen“ ein und ignoriert dann die Hinweise aus dem Kalender. Zum Aktivieren: in der Kalender-App unten auf **Kalender**, beim Kalender auf **ⓘ** tippen und **„Hinweise entfernen“ ausschalten**. „Anhänge entfernen“ kann an bleiben.

### Android

Android hat kein eigenes Kalender-Abo. Der Kalender wird im Google-Konto hinzugefügt und synchronisiert dann auf alle Geräte:

1. Am Computer (oder am Handy im Browser mit „Desktop-Version“) [calendar.google.com](https://calendar.google.com) öffnen, mit demselben Google-Konto wie am Handy.
2. Links bei „Weitere Kalender“ auf **+** → **Per URL**.
3. Die Kalender-URL (`…/matches.ics`) einfügen und „Kalender hinzufügen“ klicken. Die `https://`-Adresse verwenden, nicht `webcal://`.
4. In der Google-Kalender-App: Menü → ganz unten den neuen Kalender antippen und sicherstellen, dass er angehakt ist (bei Bedarf Synchronisierung aktivieren).

Google aktualisiert abonnierte Kalender nur etwa alle 12–24 Stunden und übernimmt Hinweise aus der Datei in der Regel nicht (es gelten die eigenen Standard-Benachrichtigungen des Kalenders). Als Alternative gibt es die kostenlose App **ICSx⁵** (Abo per URL, einstellbare Synchronisierung).

### Computer

- **Mac:** Kalender → Ablage → Neues Kalenderabo → Kalender-URL eintragen.
- **Outlook:** Kalender hinzufügen → Aus dem Internet abonnieren → Kalender-URL eintragen.

## Anpassen

Alles in [config.json](config.json): Team-ID, Kalendername, Dateiname, Spieldauer, Hinweise.
Die Team-ID steht in der fussball.de-URL der Mannschaft (`…/team-id/<ID>`).

## Entwicklung

```sh
PYTHONPATH=src python3 -m unittest discover -s tests   # Tests
PYTHONPATH=src python3 -m esv_calendar.build            # erzeugt site/matches.ics
```

Nur die Python-Standardbibliothek, keine Abhängigkeiten.

## Hinweise

- fussball.de bietet keine offizielle Schnittstelle. Ändert sich die Seite, schlägt die Action fehl (E-Mail von GitHub) und der zuletzt veröffentlichte Kalender bleibt online.
- Ergebnisse stehen nicht im Kalender, fussball.de verschleiert sie.
- Wird das Repo umbenannt, ändert sich die Abo-URL, und alle müssen neu abonnieren.
