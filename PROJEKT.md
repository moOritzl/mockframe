# Gerätemockframe

Ein Kommandozeilenwerkzeug, das aus einem App-Screenshot ein perspektivisch gerendertes Gerätebild macht. Kein Browser, keine gekauften 3D-Modelle, keine GPU. Das Gehäuse wird prozedural als Mesh erzeugt und mit einem eigenen Software-Rasterizer schattiert.

Der Prototyp läuft. Ein Bild in 1400 x 1750 braucht rund 13 Sekunden, das Shading ist tessellierungsunabhängig verifiziert.

## Warum nicht ein fertiges Modell

Drei Gründe, in dieser Reihenfolge.

Lizenz. Modelle von Sketchfab, TurboSquid oder CGTrader sind überwiegend "editorial use only" oder verbieten die Weitergabe im Produkt. Ein Modell in ein Repo zu legen, das andere klonen, ist eine andere Rechtslage als ein Bild damit zu rendern. Dazu kommt Apples Trade Dress. Prozedurale Geometrie aus öffentlich bekannten Maßen umgeht das Problem, statt es zu verwalten.

Geometrie. Ein Telefongehäuse ist ein Rounded Rect, extrudiert entlang eines gekrümmten Kantenprofils. Das sind vierzig Zeilen Code. Ein importiertes Modell bringt Material-Setups, Skalierungsfragen und Dreiecksmüll mit, ohne etwas zu lösen, was hier schwer wäre.

Gerätewahl. Wenn die Geometrie aus Zahlen entsteht, ist ein neues Modell ein Tabelleneintrag mit sieben Werten. Bei importierten Meshes ist es eine neue Datei, ein neues Material und ein neuer Kalibrierungslauf.

## Nicht-Ziele

Kein Store-Screenshot-Generator mit Headlines, Gradients und Slide-Ordering. Dafür gibt es fertige Werkzeuge, und die Anforderungen kollidieren: ein Hero-Bild will Winkel und Reflexion, ein Store-Slide will flache Frontalansicht und Textplatz.

Kein allgemeiner 3D-Renderer. Der Rasterizer kann genau eine Klasse von Objekten.

Kein Figma- oder Sketch-Plugin.

Keine Videos oder Turntables in Version 1.

## Aufbau

Sechs Module, klar getrennt, damit einzelne Teile ohne den Rest testbar bleiben.

`devices.py` hält die Gerätetabelle. Pro Eintrag: Breite, Höhe, Dicke, Eckradius, Bezelbreite, native Auflösung, Finish-Grundfarbe, Displayform (Island oder Notch). Alle Längen in Millimetern. Das ist reine Daten, keine Logik.

`geometry.py` baut daraus das Mesh. Das Kantenprofil liegt als Stützpunktliste vor und wird per PCHIP auf etwa vierzig Stationen interpoliert. Jede Station ergibt einen Ring aus 768 Punkten entlang des Rounded Rect. Die Normalen werden analytisch berechnet, nicht über Nachbarfacetten gemittelt: die 2D-Außennormale des Rings, skaliert mit der radialen Komponente des Profils, plus die z-Komponente. Das ist der Grund, warum keine Facettenspuren auftreten.

`shading.py` bewertet das Material. Aktuell eine analytische Studio-Umgebung aus Gauß-Keulen. Der Umbau auf echte HDRIs ersetzt genau diese eine Funktion: Reflexionsvektor nach Kugelkoordinaten, bilinear in eine Equirect-Textur. Die Schnittstelle bleibt gleich.

`raster.py` ist der Rasterizer. Z-Buffer, Backface-Culling im Bildraum, barycentrische Interpolation der Normalen, Supersampling mit Faktor drei. Der Blickvektor wird pro Pixel aus der Kamerabrennweite gerechnet, nicht als Konstante angenommen.

`screen.py` legt den Screenshot auf die Glasebene. Vier-Punkt-Perspektivwarp, abgerundete Maske mit dem Displayradius, Bezel, Sheen. Hier gehört auch die Prüfung hin, ob das Seitenverhältnis des Screenshots zum gewählten Gerät passt.

`scene.py` komponiert: Hintergrund, Kontaktschatten, später Bodenreflexion, und die Presets für Kamerawinkel und Mehrgeräteanordnungen.

## Gerätetabelle

Ein Eintrag sieht so aus:

```python
"iphone-16-pro": dict(
    w=71.50, h=149.60, t=8.25,   # mm
    r=12.0,                       # Eckradius außen, mm
    bezel=2.20,                   # mm
    screen=(1206, 2622),          # native px
    island=True,
    finish=(0.76, 0.75, 0.73),
    label="iPhone 16 Pro (Natural Titanium)",
)
```

Wichtig ist `screen`. Daraus leitet sich die Prüfung ab, ob ein übergebener Screenshot überhaupt zum Gerät gehört. Ein 19,5:9-Bild auf einem 16:9-Display gestreckt zu rendern ist ein Fehler, den das Werkzeug melden muss, statt ihn stillschweigend zu produzieren. Bei exakter Übereinstimmung der Pixelmaße kann es umgekehrt das Gerät sogar vorschlagen.

## Ablauf

Mesh bauen, projizieren, Hintergrund zeichnen, Gehäuse rastern, Schatten aus der Silhouette ableiten, Glasebene warpen und darüberlegen, speichern. Die Glasebene wird bewusst nicht mit rasterisiert, sondern separat komponiert, weil sie planar ist und der Perspektivwarp dort exakt und schärfer ist als eine Texturinterpolation über Dreiecke.

## Kommandozeile

```
mockframe render shot.png --device iphone-16-pro --preset hero-left --out hero.png
mockframe render shot.png --preset duo-float --bg light
mockframe devices
mockframe capture --scheme Klar --screens today,history --preset hero-left
```

`devices` listet die Tabelle. `capture` ist der lokale Teil: es ruft `xcrun simctl io booted screenshot` auf, fährt die angegebenen Screens ab und rendert direkt weiter. Das funktioniert nur mit macOS und Xcode, deshalb prüft das Werkzeug zur Laufzeit und meldet sauber, wenn es fehlt.

Presets sind benannte Parametersätze für Gierung, Neigung, Rollen, Kameradistanz und Brennweite. Anfangsbestand: `hero-left`, `hero-right`, `flat`, `duo-float`.

## Skill-Anbindung

Die SKILL.md ist ein dünner Wrapper über die CLI, kein zweiter Codepfad. Sie beschreibt, wann welches Preset passt, wie mit einem Seitenverhältnis-Mismatch umzugehen ist und wie mehrere Screens in einem Lauf verarbeitet werden. Der Agent ruft Kommandos auf und interpretiert Fehlermeldungen. Er berechnet nichts selbst.

So läuft dasselbe Werkzeug in Claude Code, in Cowork und im Chat. Nur `capture` und der HDRI-Cache sind lokal.

## Tests

Der wichtigste Test ist der Konvergenztest, und er gehört in CI. Dasselbe Bild wird mit 30.000 und mit 120.000 Dreiecken gerendert. Weicht das Ergebnis über der Silhouette um mehr als 0,1 von 255 ab, ist etwas an der Interpolation kaputt. Genau dieser Test hätte den Barycentrics-Bug sofort gefangen, den Metriken wie Hochfrequenzenergie fast nicht angezeigt haben.

Dazu drei kleinere:

Golden Images pro Preset und Gerät, mit Toleranz statt Bitgleichheit, damit Rundungsunterschiede zwischen Plattformen nicht dauernd rot werden.

Validierung der Gerätetabelle: Bezel kleiner als Eckradius, Displayseitenverhältnis passt zur nativen Auflösung, keine doppelten Schlüssel.

Ein Test, der bei absichtlich falschem Seitenverhältnis den erwarteten Fehler bekommt statt eines Bildes.

## Reihenfolge

Zuerst das, was am meisten am Ergebnis ändert.

HDRI-Sampling. Der größte Qualitätssprung pro Zeile Code. Poly Haven hat Studio-Umgebungen unter CC0, damit ist die Lizenzfrage geklärt. Ohne echte Environment Map bleibt die Reflexion glatt und tot, egal wie gut die Geometrie ist.

Danach Bodenreflexion und das Duo-Preset. Für das Duo braucht es den Kamerabuckel auf der Rückseite, weil dort ein Gerät angeschnitten sichtbar ist.

Danach Performance. Der Rasterizer ist eine Python-Schleife über Dreiecke, deshalb die 13 Sekunden. Vektorisierung über Kacheln oder Numba bringt das in den Bereich von zwei Sekunden. Das ist Komfort, kein Blocker, und deshalb kommt es nach der Bildqualität.

Zuletzt optional Blender als zweites Backend über dasselbe prozedurale Mesh, für echte Glasrefraktion und Tiefenschärfe. Ein Gigabyte Abhängigkeit für den letzten Prozentsatz. Erst anfassen, wenn der eigene Rasterizer nachweislich an eine Grenze stößt.

## Risiken

Markenrecht. Das Repo enthält Gerätemaße und erzeugt Bilder, die Apple-Produktdesign zeigen. Ich bin kein Jurist, aber zwei Dinge sind billig und vernünftig: ein neutraler Projektname ohne Apple-Marken, und eine NOTICE-Datei, die festhält, dass Marken und Produktdesign ihren Inhabern gehören und das Projekt nicht mit Apple verbunden ist. Für Bilder, die in den App Store gehen, gelten zusätzlich Apples eigene Marketingvorgaben.

Genauigkeit der Maße. Dicke und Eckradius sind bei einigen Modellen nicht offiziell dokumentiert und stammen aus Messungen Dritter. Bei jedem Eintrag sollte stehen, woher die Zahlen kommen.

Namensvorschläge ohne Markenbezug: `slab`, `chassis`, `framecast`, `mockcast`.

## Erste Schritte

Repo zunächst privat. Der erste Commit ist der laufende Prototyp plus der Konvergenztest, nicht ein leeres Gerüst mit Ordnern für Dinge, die es noch nicht gibt. Danach die Module aus dem Prototyp herausschneiden, in der oben genannten Reihenfolge, mit dem Test als Sicherung.

```
src/mockframe/{devices,geometry,shading,raster,screen,scene,cli}.py
tests/{test_convergence,test_devices,test_aspect}.py
presets/*.toml
skills/mockframe/SKILL.md
NOTICE
```

Python 3.11, Abhängigkeiten sind numpy, Pillow und scipy. Öffentlich schalten, sobald HDRI-Sampling und mindestens zwei Presets stehen.
