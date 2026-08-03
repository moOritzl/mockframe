"""Geraetetabelle. Reine Daten, keine Logik.

Alle Laengen in Millimetern. `screen` ist die native Aufloesung in Pixeln und
dient der Seitenverhaeltnis-Pruefung in screen.py.

QUELLENLAGE: Breite, Hoehe und Dicke stammen aus Apples oeffentlichen
Tech-Specs. Eckradius und Bezelbreite sind NICHT offiziell dokumentiert,
sondern Naeherungen. Beim Ergaenzen eines Geraets die Quelle in `source`
eintragen, sonst weiss niemand mehr, welche Zahl geprueft ist.
"""

DEVICES = {
    "iphone-16-pro": dict(
        w=71.50, h=149.60, t=8.25, r=12.0, bezel=2.20,
        screen=(1206, 2622), island=True,
        finish=(0.76, 0.75, 0.73),
        label="iPhone 16 Pro (Natural Titanium)",
        source="Apple tech specs; r und bezel geschaetzt",
    ),
    "iphone-16-pro-max": dict(
        w=77.60, h=163.00, t=8.25, r=13.0, bezel=2.20,
        screen=(1320, 2868), island=True,
        finish=(0.34, 0.35, 0.38),
        label="iPhone 16 Pro Max (Black Titanium)",
        source="Apple tech specs; r und bezel geschaetzt",
    ),
    "iphone-15-pro": dict(
        w=70.60, h=146.60, t=8.25, r=12.0, bezel=2.65,
        screen=(1179, 2556), island=True,
        finish=(0.78, 0.77, 0.75),
        label="iPhone 15 Pro (Natural Titanium)",
        source="Apple tech specs; r und bezel geschaetzt",
    ),
    "iphone-15": dict(
        w=71.60, h=147.60, t=7.80, r=12.5, bezel=3.10,
        screen=(1179, 2556), island=True,
        finish=(0.86, 0.87, 0.88),
        label="iPhone 15 (Aluminium)",
        source="Apple tech specs; r und bezel geschaetzt",
    ),
    "iphone-14": dict(
        w=71.50, h=146.70, t=7.80, r=12.5, bezel=3.10,
        screen=(1170, 2532), island=False,
        finish=(0.30, 0.31, 0.34),
        label="iPhone 14 (Midnight, Notch)",
        source="Apple tech specs; r und bezel geschaetzt",
    ),
}

# Kantenprofil des Gehaeuses: (Einzug von der Nennkontur in mm, z als Anteil
# der Dicke, -0.5 vorne bis +0.5 hinten). Wird in geometry.py per PCHIP
# geglaettet. Die flache Mitte mit Einzug 0 ist die Seitenschiene.
EDGE_PROFILE = [
    (0.95, -0.500), (0.55, -0.470), (0.20, -0.425), (0.03, -0.350),
    (0.00, -0.230), (0.00, 0.230), (0.03, 0.350), (0.20, 0.425),
    (0.55, 0.470), (0.95, 0.500),
]

# Die Glasebene sitzt auf der vordersten Profilstation.
GLASS_INSET = EDGE_PROFILE[0][0]


def get(key):
    if key not in DEVICES:
        raise KeyError("Unbekanntes Geraet %r. Verfuegbar: %s"
                       % (key, ", ".join(sorted(DEVICES))))
    return DEVICES[key]


def match_by_resolution(size):
    """Geraete, deren native Aufloesung exakt passt. Fuer die Auto-Erkennung."""
    return [k for k, d in DEVICES.items() if tuple(d["screen"]) == tuple(size)]
