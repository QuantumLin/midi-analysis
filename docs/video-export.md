# Video-Export

Jedes Overlay wird als eigenes Video mit transparentem Hintergrund gerendert, damit es sich im Schnittprogramm frei platzieren lässt.

## Einstellungen

| Einstellung | Optionen |
| --- | --- |
| Format | **ProRes 4444 `.mov`** mit Alpha-Kanal (Standard für Resolve) oder **PNG-Sequenz** als `.zip` |
| Auflösung | 1280×720 bis 3840×2160 |
| Bildrate | 24, 25, 30, 50, 60 fps |
| Designmodus | Global für alle Overlays oder individuell pro Overlaytyp; Farbe, Schriftart, Glow, Titel, Rahmen, Raster und Größe werden entsprechend angewendet |
| Neonfarbe | Vorlagen (Cyan, Magenta, Lime, Orange, Violett, Gelb) oder eine eigene Farbe |
| Titel | Feature-Titel standardmäßig ausgeblendet; optional einblendbar |
| Raster | Spektrum standardmäßig ohne Raster und Hz/dB-Beschriftung; optional einblendbar |
| Rahmen | Standardmäßig aus: nur der leuchtende Inhalt. Optional Glas-Panel mit Leuchtrahmen um Text- und Spiel-Overlays (Song Wrapped, Spektrum und Heatmap sind nicht betroffen) |
| Schriftart | Orbitron (Neon-Tech, Standard), Montserrat (modern), Bebas Neue (fett, YouTube-Look), Playfair Display (elegant, klassisch), Press Start 2P (Retro-Pixel), Caveat (Handschrift) |
| Leuchten | Dezent, Normal oder Stark: wie weit der Glow um Text, Pegel und Rahmen strahlt |
| Overlay-Größe | 25–100 %, Standard 50 % |

- **Einzeln oder alle:** Jede Videoart hat einen eigenen Button. „Alle erstellen“ rendert alle 9 Videos nacheinander.
- **Rendern:** Es läuft im Hintergrund mit Fortschrittsanzeige. Fertige Dateien werden nach 60 Minuten gelöscht (einstellbar, siehe [Entwicklung](development.md#konfiguration)).

## Gestaltung

- **Neon-Look:** Die Schrift ist wählbar (Standard: Orbitron). Unterschiedlich große Schriften werden angeglichen, damit jedes Panel ähnlich groß bleibt. Die Textfelder sind dunkle Glas-Panels mit leuchtendem Rahmen, darin großer Neon-Text mit Glow und eine Beschriftung in Großbuchstaben. Jedes Panel behält im ganzen Video seine Größe, damit nichts springt.
- **Effekte:**
  - **Akkordwechsel:** Das Akkord- und das Stufenfeld blitzen kurz auf.
  - **Noten/s:** Ein LED-Pegel zeigt die aktuelle Geschwindigkeit relativ zum Höchstwert des Stücks.
  - **Aktuelle Noten:** Die gerade gedrückten Noten erscheinen an festen Positionen, Oktavverdopplungen werden zusammengefasst.
  - **Rekord, Modulation, Akkordfolge:** Das Feld leuchtet 2–4 s lang stärker.
  - **Quintenzirkel:** Immer sichtbar. Ein neuer Akkord blitzt auf.
- **Song Wrapped:** Das einzige Video, das nicht so lang ist wie das Stück: Titel, dann eine Karte pro Sekunde, 4 s Standbild, Ausblenden.
- **Akkord bei Pausen:** Bei kurzen Pausen bleibt der letzte Akkord stehen, nach 2 s Stille verschwindet er.
- **Platzierung:** Alle Overlays liegen mittig im Bild, der Heatmap-Balken ist 90 % so breit wie das Bild. In Resolve lassen sie sich frei verschieben und skalieren.

## Richtwerte

Für ein 77-s-Stück in 1080p30 als ProRes:

| Video | Renderzeit | Größe |
| --- | --- | --- |
| Spektrum | ca. 55 s | ca. 0,9 GB |
| Heatmap | ca. 50 s | ca. 0,4 GB |
| Noten/s, Tonart, Akkord, Stufe | je ca. 50 s | je 0,25–0,4 GB |
| Quintenzirkel | ca. 50 s | ca. 0,8 GB |
| Song Wrapped (ca. 13 s Clip) | ca. 10 s | ca. 0,2 GB |

## In DaVinci Resolve

1. Die `.mov`-Datei auf eine Spur über dem Hintergrund legen. Die Transparenz wird automatisch erkannt.
2. Bei einer PNG-Sequenz das ZIP entpacken und den Ordner importieren. Resolve erkennt die Bilder als Sequenz.
