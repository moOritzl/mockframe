# Changelog

## 0.1.0

Erster Stand. Prototyp aus der Chat-Session in Module zerlegt, Tests dazu.

Verteilung ueber PyPI und ein Claude-Code-Plugin. Der Skill ruft
`uvx mockframe`, im Projekt des Nutzers landet nur das gerenderte Bild.
`mockframe hdri-synth` ersetzt `tools/make_synthetic_hdri.py`, weil unter
uvx kein Repo auf der Platte liegt.

Behobene Fehler aus dem Prototyp, alle vier im Bild sichtbar gewesen:

- Backface-Culling war invertiert. Die Bild-y-Achse wird bei der Projektion
  gespiegelt, deshalb winden Vorderflaechen positiv. Gerendert wurde die
  Rueckseite.
- Barycentrische Gewichte waren um eine Position rotiert zugeordnet. w0 ist
  die Kantenfunktion fuer v0 nach v1 und damit das Gewicht von v2. Sichtbar
  als Leitermuster auf der Seitenschiene.
- Normalen wurden ueber Nachbarfacetten gemittelt statt analytisch berechnet.
- Der Blickvektor war als (0,0,-1) konstant angenommen. Bei endlicher
  Brennweite ist das falsch, und die schmale Schiene reagiert empfindlich.

Ausserdem: Kameradistanz von 620 auf 1150 mm, das nimmt die Trapezverzerrung
an der Oberkante. Ringaufloesung 320 auf 768, Supersampling 2x auf 3x.
