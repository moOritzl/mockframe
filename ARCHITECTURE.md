# Architektur

Ein Lauf ist eine gerade Kette: aus Zahlen wird ein Mesh, aus dem Mesh ein
Bild, und darüber wird der Screenshot separat komponiert. Kein Zustand, keine
Nebenwirkungen, kein Asset auf der Platte. Derselbe Aufruf ergibt dasselbe Bild.

## Module

```mermaid
graph TD
    CLI["cli.py<br/><i>argparse, Fehlermeldungen</i>"]
    SKILL["skills/mockframe/SKILL.md<br/><i>duenner Wrapper, kein zweiter Codepfad</i>"]
    SCENE["scene.py<br/><i>Komposition, PRESETS, BACKGROUNDS</i>"]
    DEV["devices.py<br/><i>Geraetetabelle, EDGE_PROFILE</i><br/>reine Daten"]
    GEO["geometry.py<br/><i>Mesh, analytische Normalen, Projektion</i>"]
    RAST["raster.py<br/><i>Z-Buffer, Backface-Culling, Supersampling</i>"]
    SHADE["shading.py<br/><i>shade_metal, Umgebungen</i>"]
    SCR["screen.py<br/><i>4-Punkt-Warp, Aspect-Pruefung</i>"]

    SKILL -.->|ruft CLI auf| CLI
    CLI --> SCENE
    SCENE --> DEV
    SCENE --> GEO
    SCENE --> RAST
    SCENE --> SCR
    GEO --> DEV
    SCR --> DEV
    RAST --> SHADE
```

`devices.py` hängt an nichts. Alles andere hängt an `devices.py`. Ein neues
Gerät ist deshalb ein Tabelleneintrag, keine Codeänderung.

## Ablauf eines Renderings

```mermaid
flowchart TD
    A["Screenshot + --device / --auto-device"] --> B{"Aufloesung bekannt?"}
    B -->|"--auto-device"| C["match_by_resolution"]
    B -->|explizit| D["devices.get"]
    C --> D

    D --> E["build_chassis<br/>EDGE_PROFILE per PCHIP auf 40 Stationen,<br/>je 768 Ringpunkte, Normalen analytisch"]
    E --> F["project<br/>Lochkamera, Bild-y gespiegelt"]
    F --> G["rasterise<br/>Z-Buffer, Culling area &gt; 0,<br/>3x Supersampling"]
    G --> H["shade_metal<br/>Spiegel mit Fresnel"]
    H --> I{"env gesetzt?"}
    I -->|nein| J["AnalyticStudio<br/>Gausskeulen"]
    I -->|"--hdri"| K["HDRIEnvironment<br/>Equirect, bilinear"]

    J --> L["Gehaeuse RGBA"]
    K --> L
    D --> M["_gradient<br/>Hintergrund"]
    L --> N["Kontaktschatten<br/>aus der Silhouette"]
    M --> N
    N --> O["alpha_composite"]

    D --> P["check_aspect"]
    P -->|Abweichung &gt; 2%| Q["AspectMismatch<br/><i>Abbruch, kein Bild</i>"]
    P -->|passt| R["build_front_face<br/>Bezel, Maske, Sheen"]
    R --> S["warp<br/>4-Punkt-Perspektive auf face_quad"]
    O --> T["alpha_composite"]
    S --> T
    T --> U["PNG"]
```

## Zwei bewusste Entscheidungen

**Die Glasebene wird nicht mitrasterisiert.** Sie ist planar, deshalb ist der
Vier-Punkt-Perspektivwarp exakt und schärfer als eine Texturinterpolation über
Dreiecke. Sie läuft als eigener Zweig durch `screen.py` und wird erst am Ende
über das gerasterte Gehäuse komponiert.

**Normalen sind analytisch, nicht gemittelt.** Die 2D-Außennormale des Rings,
skaliert mit der radialen Komponente des Profils, plus z-Komponente. Deshalb
gibt es keine Facettenspuren auf der Seitenschiene, und deshalb darf das
Ergebnis nicht von der Dreieckszahl abhängen — was `tests/test_convergence.py`
genau prüft.

## Austauschpunkte

`shading.py` definiert eine Schnittstelle mit einer Methode: `sample(R)` nimmt
normierte Reflexionsvektoren und liefert lineare Radianz. `AnalyticStudio` und
`HDRIEnvironment` implementieren sie beide. Eine neue Umgebung berührt keinen
anderen Codepfad.

Dasselbe gilt für `PRESETS` und `BACKGROUNDS` in `scene.py`: benannte
Parametersätze, keine Logik.
