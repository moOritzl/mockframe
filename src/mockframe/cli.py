"""Kommandozeile.

    mockframe render shot.png --device iphone-16-pro --preset hero-left -o hero.png
    mockframe render shot.png --auto-device --bg dark
    mockframe devices
    mockframe capture --scheme Klar --screens today,history   (nur macOS)
    mockframe hdri-synth studio.npy
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

from . import devices as dev_table
from . import hdri_synth
from .scene import render, PRESETS, BACKGROUNDS
from .screen import AspectMismatch
from .shading import HDRIEnvironment


def cmd_devices(args):
    for k in sorted(dev_table.DEVICES):
        d = dev_table.DEVICES[k]
        print("%-20s %-42s %4dx%-5d  %.1f x %.1f x %.2f mm"
              % (k, d["label"], d["screen"][0], d["screen"][1],
                 d["w"], d["h"], d["t"]))
        print("%-20s   Quelle: %s" % ("", d.get("source", "unbekannt")))


def cmd_hdri_synth(args):
    import numpy as np

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.save(out, hdri_synth.make())
    print(out)


def _pick_device(args, shot_size):
    if args.auto_device:
        hits = dev_table.match_by_resolution(shot_size)
        if not hits:
            sys.exit("Kein Geraet mit Aufloesung %dx%d. `mockframe devices` zeigt alle."
                     % shot_size)
        if len(hits) > 1 and args.device in hits:
            return args.device
        return hits[0]
    return args.device


def cmd_render(args):
    shot = Image.open(args.shot)
    device = _pick_device(args, shot.size)

    env = None
    if args.hdri:
        p = Path(args.hdri)
        env = (HDRIEnvironment.from_npy(p, yaw=args.hdri_yaw)
               if p.suffix == ".npy"
               else HDRIEnvironment.from_image(p, yaw=args.hdri_yaw))

    out = Path(args.out or (Path(args.shot).stem + "_%s.png" % args.preset))
    # Zielordner anlegen wie `capture` es tut. Ausgabepfade wie
    # marketing/hero.png sind der Normalfall, wenn das Werkzeug aus einem
    # fremden Projekt heraus aufgerufen wird.
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        render(shot, out, device=device, preset=args.preset,
               size=(args.width, args.height), bg=args.bg, env=env,
               ss=args.supersample, strict=not args.allow_stretch)
    except AspectMismatch as e:
        sys.exit("Abbruch: %s\nMit --allow-stretch trotzdem rendern, "
                 "oder --auto-device benutzen." % e)
    print(out)


def cmd_capture(args):
    if not shutil.which("xcrun"):
        sys.exit("xcrun nicht gefunden. `capture` braucht macOS mit Xcode.")
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    for name in args.screens.split(","):
        shot = outdir / ("%s.png" % name.strip())
        subprocess.run(["xcrun", "simctl", "io", "booted", "screenshot",
                        str(shot)], check=True)
        print("aufgenommen:", shot)
        if args.render:
            render(shot, outdir / ("%s_render.png" % name.strip()),
                   device=args.device, preset=args.preset, bg=args.bg)


def main(argv=None):
    p = argparse.ArgumentParser(prog="mockframe")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("render")
    r.add_argument("shot")
    r.add_argument("-o", "--out")
    r.add_argument("--device", default="iphone-16-pro",
                   choices=sorted(dev_table.DEVICES))
    r.add_argument("--auto-device", action="store_true",
                   help="Geraet aus der Screenshot-Aufloesung ableiten")
    r.add_argument("--preset", default="hero-left", choices=sorted(PRESETS))
    r.add_argument("--bg", default="light", choices=sorted(BACKGROUNDS))
    r.add_argument("--hdri", help="Equirect-Map (.npy linear oder .png/.jpg)")
    r.add_argument("--hdri-yaw", type=float, default=0.0)
    r.add_argument("--width", type=int, default=1400)
    r.add_argument("--height", type=int, default=1750)
    r.add_argument("--supersample", type=int, default=3)
    r.add_argument("--allow-stretch", action="store_true",
                   help="Seitenverhaeltnis-Pruefung uebergehen. Selten richtig.")
    r.set_defaults(func=cmd_render)

    d = sub.add_parser("devices")
    d.set_defaults(func=cmd_devices)

    hs = sub.add_parser("hdri-synth",
                        help="synthetische Equirect-Map als .npy erzeugen")
    hs.add_argument("out", nargs="?", default="studio.npy")
    hs.set_defaults(func=cmd_hdri_synth)

    c = sub.add_parser("capture")
    c.add_argument("--screens", required=True)
    c.add_argument("--outdir", default="shots")
    c.add_argument("--device", default="iphone-16-pro")
    c.add_argument("--preset", default="hero-left")
    c.add_argument("--bg", default="light")
    c.add_argument("--render", action="store_true")
    c.set_defaults(func=cmd_capture)

    a = p.parse_args(argv)
    a.func(a)


if __name__ == "__main__":
    main()
