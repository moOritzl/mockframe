"""Device table. Pure data, no logic.

All lengths in millimetres. `screen` is the native resolution in pixels and
feeds the aspect ratio check in screen.py.

ON SOURCES: width, height and thickness come from Apple's public tech specs.
Corner radius and bezel width are NOT officially documented, they are
estimates. When adding a device, record where its numbers came from in
`source` — otherwise nobody can tell later which figure was verified and
which one was guessed.
"""

DEVICES = {
    "iphone-16-pro": dict(
        w=71.50, h=149.60, t=8.25, r=12.0, bezel=2.20,
        screen=(1206, 2622), island=True,
        finish=(0.76, 0.75, 0.73),
        label="iPhone 16 Pro (Natural Titanium)",
        source="Apple tech specs; r and bezel estimated",
    ),
    "iphone-16-pro-max": dict(
        w=77.60, h=163.00, t=8.25, r=13.0, bezel=2.20,
        screen=(1320, 2868), island=True,
        finish=(0.34, 0.35, 0.38),
        label="iPhone 16 Pro Max (Black Titanium)",
        source="Apple tech specs; r and bezel estimated",
    ),
    "iphone-15-pro": dict(
        w=70.60, h=146.60, t=8.25, r=12.0, bezel=2.65,
        screen=(1179, 2556), island=True,
        finish=(0.78, 0.77, 0.75),
        label="iPhone 15 Pro (Natural Titanium)",
        source="Apple tech specs; r and bezel estimated",
    ),
    "iphone-15": dict(
        w=71.60, h=147.60, t=7.80, r=12.5, bezel=3.10,
        screen=(1179, 2556), island=True,
        finish=(0.86, 0.87, 0.88),
        label="iPhone 15 (Aluminium)",
        source="Apple tech specs; r and bezel estimated",
    ),
    "iphone-14": dict(
        w=71.50, h=146.70, t=7.80, r=12.5, bezel=3.10,
        screen=(1170, 2532), island=False,
        finish=(0.30, 0.31, 0.34),
        label="iPhone 14 (Midnight, Notch)",
        source="Apple tech specs; r and bezel estimated",
    ),
}

# Edge profile of the housing: (inset from the nominal outline in mm, z as a
# fraction of thickness, -0.5 front to +0.5 back). geometry.py smooths it with
# PCHIP. The flat middle at inset 0 is the side rail.
EDGE_PROFILE = [
    (0.95, -0.500), (0.55, -0.470), (0.20, -0.425), (0.03, -0.350),
    (0.00, -0.230), (0.00, 0.230), (0.03, 0.350), (0.20, 0.425),
    (0.55, 0.470), (0.95, 0.500),
]

# The glass plane sits on the frontmost profile station.
GLASS_INSET = EDGE_PROFILE[0][0]


def get(key):
    if key not in DEVICES:
        raise KeyError("Unknown device %r. Available: %s"
                       % (key, ", ".join(sorted(DEVICES))))
    return DEVICES[key]


def match_by_resolution(size):
    """Devices whose native resolution matches exactly. For auto-detection."""
    return [k for k, d in DEVICES.items() if tuple(d["screen"]) == tuple(size)]
