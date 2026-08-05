"""Command line.

    mockframe render shot.png --device iphone-16-pro --preset hero-left -o hero.png
    mockframe render shot.png --auto-device --bg dark
    mockframe devices
    mockframe capture --screens today,history   (macOS only)
    mockframe hdri-synth studio.npy
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from . import devices as dev_table
from . import hdri_synth
from .scene import render, PRESETS, BACKGROUNDS, ZOOMS
from .screen import AspectMismatch
from .shading import HDRIEnvironment


def _crop(text):
    """Parse --crop x0,y0,x1,y1 into a rect of fractions."""
    try:
        parts = [float(v) for v in text.split(",")]
    except ValueError:
        raise argparse.ArgumentTypeError(
            "--crop wants four numbers, got %r" % text)
    if len(parts) != 4:
        raise argparse.ArgumentTypeError(
            "--crop wants four numbers x0,y0,x1,y1, got %d" % len(parts))
    if parts[0] >= parts[2] or parts[1] >= parts[3]:
        raise argparse.ArgumentTypeError(
            "--crop needs x0 < x1 and y0 < y1, got %s" % text)
    return tuple(parts)


def cmd_devices(args):
    for k in sorted(dev_table.DEVICES):
        d = dev_table.DEVICES[k]
        print("%-20s %-42s %4dx%-5d  %.1f x %.1f x %.2f mm"
              % (k, d["label"], d["screen"][0], d["screen"][1],
                 d["w"], d["h"], d["t"]))
        print("%-20s   Source: %s" % ("", d.get("source", "unknown")))


def cmd_hdri_synth(args):
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.save(out, hdri_synth.make())
    print(out)


def _pick_device(args, shot_size):
    if args.auto_device:
        hits = dev_table.match_by_resolution(shot_size)
        if not hits:
            sys.exit("No device has resolution %dx%d. Run `mockframe devices` "
                     "to see them all." % shot_size)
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

    suffix = args.zoom or ("crop" if args.crop else args.preset)
    out = Path(args.out or (Path(args.shot).stem + "_%s.png" % suffix))
    if args.bg == "none" and out.suffix.lower() != ".png":
        sys.exit("--bg none keeps transparency, which %s cannot store. Write a "
                 "PNG (-o %s.png), or pick a background."
                 % (out.suffix.lower() or "that format", out.stem))

    try:
        render(shot, out, device=device, preset=args.preset,
               size=(args.width, args.height), bg=args.bg, env=env,
               ss=args.supersample, strict=not args.allow_stretch,
               zoom=args.crop or args.zoom)
    except AspectMismatch as e:
        sys.exit("Aborted: %s\nRender it anyway with --allow-stretch, or use "
                 "--auto-device." % e)
    print(out)


def cmd_capture(args):
    if not shutil.which("xcrun"):
        sys.exit("xcrun not found. `capture` needs macOS with Xcode.")
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    for name in args.screens.split(","):
        shot = outdir / ("%s.png" % name.strip())
        subprocess.run(["xcrun", "simctl", "io", "booted", "screenshot",
                        str(shot)], check=True)
        print("captured:", shot)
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
                   help="derive the device from the screenshot resolution")
    r.add_argument("--preset", default="hero-left", choices=sorted(PRESETS))
    r.add_argument("--bg", default="light", choices=sorted(BACKGROUNDS))
    r.add_argument("--hdri", help="equirect map (.npy linear, or .png/.jpg)")
    r.add_argument("--hdri-yaw", type=float, default=0.0)

    # Two spellings of one argument, so passing both is an error rather than a
    # silent pick.
    g = r.add_mutually_exclusive_group()
    g.add_argument("--zoom", choices=sorted(ZOOMS),
                   help="close up on part of the device")
    g.add_argument("--crop", type=_crop, metavar="X0,Y0,X1,Y1",
                   help="close up on a custom rect, as fractions of the "
                        "device. Outside 0..1 adds air around it.")

    # None so that an explicit value is distinguishable from a default: the
    # height always follows from the crop rect unless one is given, so it
    # depends on the preset and the device rather than being a constant.
    r.add_argument("--width", type=int, default=None)
    r.add_argument("--height", type=int, default=None)
    r.add_argument("--supersample", type=int, default=3)
    r.add_argument("--allow-stretch", action="store_true",
                   help="skip the aspect ratio check. Rarely the right answer.")
    r.set_defaults(func=cmd_render)

    d = sub.add_parser("devices")
    d.set_defaults(func=cmd_devices)

    hs = sub.add_parser("hdri-synth",
                        help="write a synthetic equirect map as .npy")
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
