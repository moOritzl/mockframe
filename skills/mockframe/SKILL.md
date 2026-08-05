---
name: mockframe
description: Rendert aus einem App-Screenshot ein perspektivisches Geraetemockup als Produktbild. Nutze diesen Skill, wenn jemand ein Hero-Bild, Produktbild, Mockup oder Store-Bild fuer eine iOS-App will, einen Screenshot "in ein iPhone" setzen moechte, nach App-Screenshots im Geraeterahmen fragt, oder Screens direkt aus dem iOS-Simulator aufnehmen und rendern lassen will. NICHT fuer App-Store-Slides mit Headline und Farbverlauf, dafuer gibt es fertige Werkzeuge, und NICHT fuer allgemeines 3D-Rendering.
---

# Geraetemockup

Ruft die CLI auf. Rechne nichts selbst nach, baue keine HTML-Nachbildung eines
iPhones, und generiere kein Bild mit einem Bildmodell. Das Werkzeug ist
deterministisch, das Ergebnis reproduzierbar.

## Ablauf

1. Screenshot-Pfad besorgen. PNG ist der Normalfall, JPEG geht genauso. Liegt
   keiner vor und der Nutzer ist auf macOS mit Xcode und laufendem Simulator,
   `capture` anbieten.
2. `uvx mockframe render <shot> --auto-device` aufrufen. `--auto-device`
   leitet das Geraet aus der Aufloesung ab und ist fast immer richtig.
3. Ausgabepfad zurueckmelden.

```bash
uvx mockframe devices
uvx mockframe render shot.png --auto-device --preset hero-left --bg light -o hero.png
uvx mockframe capture --screens today,history --render
```

Ausgabepfade sind relativ zum aktuellen Arbeitsverzeichnis. Das Bild landet im
Projekt des Nutzers, und uvx legt dort sonst nichts ab.

## Erster Aufruf

uvx laedt mockframe beim ersten Mal aus PyPI, mit numpy, Pillow und scipy
zusammen 30 bis 60 MB je nach Plattform. Das dauert zehn bis dreissig Sekunden
und ist danach gecached. Sag es vorher an, sonst wirkt der Aufruf wie ein
Haenger.

Fehlt uv, nenne dem Nutzer den Befehl und hoere auf. Installiere es nicht
selbst: auf macOS `brew install uv`, sonst die Anleitung auf docs.astral.sh/uv.

## Preset waehlen

`hero-left` ist der Standard und passt fuer Website-Header und Blogbilder.
`hero-right` spiegelt das, sinnvoll wenn im Layout links Text steht.
`flat` ist frontal, fuer Dokumentation und Changelogs.
`tilt-hard` ist ein staerkerer Winkel, wirkt dynamischer und zeigt mehr
Seitenschiene, verzerrt den Screeninhalt aber sichtbar. Nicht nehmen, wenn im
Screenshot Text gelesen werden soll.

Hintergruende: `light`, `dark`, `warm`, `none`. Bei `none` kommt PNG mit
Transparenz, gut zum Weiterverarbeiten.

## Seitenverhaeltnis

Passt der Screenshot nicht zum Geraet, bricht das Werkzeug ab. Das ist
Absicht. Ein gestrecktes Rendering sieht fast richtig aus, und der Fehler
faellt oft erst auf, wenn das Bild schon veroeffentlicht ist.

Bei einem Abbruch: erst `--auto-device` versuchen, dann pruefen, ob der
Screenshot wirklich vom behaupteten Geraet stammt. `--allow-stretch` gibt es,
ist aber selten die richtige Antwort. Wenn du es vorschlaegst, sag dazu, dass
das Bild dadurch verzerrt wird.

## HDRI

Ohne `--hdri` wird eine analytische Studioumgebung benutzt. Die ist sauber,
aber die Reflexion auf der Metallschiene wirkt glatt. Liegt eine Equirect-Map
im Projekt, mit `--hdri pfad.npy` nehmen, das sieht deutlich besser aus.

Ist keine da und der Nutzer will bessere Qualitaet: auf Poly Haven hinweisen
(CC0). Als Zwischenloesung erzeugt das Werkzeug selbst eine synthetische Map:

```bash
uvx mockframe hdri-synth studio.npy
```

Sag dazu, dass die synthetische Map die Schiene kontrastreicher, aber auch
haerter macht. Sie ist nicht automatisch die schoenere Wahl.

## Mehrere Screens

Nacheinander rendern, gleiches Preset und gleicher Hintergrund fuer alle,
sonst wirkt der Satz zusammengewuerfelt. Ein Bild dauert einige Sekunden,
also bei mehr als fuenf Screens vorher ansagen, wie lange es dauert.

## Was dieser Skill nicht macht

Keine Headlines, keine Farbverlaufskacheln, keine Store-Slide-Reihenfolge.
Fragt jemand nach kompletten App-Store-Screenshots mit Text, sag, dass dieses
Werkzeug die Geraeterenderings liefert und die Slides woanders zusammengebaut
werden.
