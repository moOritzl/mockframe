---
name: device-mockframe
description: Rendert aus einem App-Screenshot ein perspektivisches Geraetemockup als Produktbild. Nutze diesen Skill, wenn jemand ein Hero-Bild, Produktbild, Mockup oder Store-Bild fuer eine iOS-App will, einen Screenshot "in ein iPhone" setzen moechte, nach App-Screenshots im Geraeterahmen fragt, oder Screens direkt aus dem iOS-Simulator aufnehmen und rendern lassen will. NICHT fuer App-Store-Slides mit Headline und Farbverlauf, dafuer gibt es fertige Werkzeuge, und NICHT fuer allgemeines 3D-Rendering.
---

# Geraetemockup

Ruft die CLI auf. Rechne nichts selbst nach, baue keine HTML-Nachbildung eines
iPhones, und generiere kein Bild mit einem Bildmodell. Das Werkzeug ist
deterministisch, das Ergebnis reproduzierbar.

## Ablauf

1. Screenshot-Pfad besorgen. Liegt keiner vor und der Nutzer ist auf macOS mit
   laufendem Simulator, `mockframe capture` anbieten.
2. `mockframe render <shot> --auto-device` aufrufen. `--auto-device` leitet das
   Geraet aus der Aufloesung ab und ist fast immer richtig.
3. Ausgabepfad zurueckmelden.

```bash
.venv/bin/mockframe devices
.venv/bin/mockframe render shot.png --auto-device --preset hero-left --bg light -o hero.png
.venv/bin/mockframe capture --screens today,history --render
```

Das Werkzeug liegt in einer venv im Projektordner, nicht im System-Python.
Fehlt `.venv/`, einmalig anlegen:

```bash
python3 -m venv .venv && .venv/bin/pip install -e .
```

Ist die venv aktiviert, reicht `mockframe ...`. Ohne Installation funktioniert
auch `PYTHONPATH=src python3 -m mockframe.cli ...`, sofern numpy, Pillow und
scipy im benutzten Interpreter liegen.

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
(CC0) und `tools/make_synthetic_hdri.py` als Zwischenloesung nennen.

## Mehrere Screens

Nacheinander rendern, gleiches Preset und gleicher Hintergrund fuer alle,
sonst wirkt der Satz zusammengewuerfelt. Ein Bild dauert einige Sekunden,
also bei mehr als fuenf Screens vorher ansagen, wie lange es dauert.

## Was dieser Skill nicht macht

Keine Headlines, keine Farbverlaufskacheln, keine Store-Slide-Reihenfolge.
Fragt jemand nach kompletten App-Store-Screenshots mit Text, sag, dass dieses
Werkzeug die Geraeterenderings liefert und die Slides woanders zusammengebaut
werden.
