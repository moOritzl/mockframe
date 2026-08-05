---
name: mockframe
description: Renders an app screenshot into a perspective device mockup, ready to use as a product image. Use this skill when someone wants a hero image, product shot, mockup or store image for an iOS app, wants a screenshot placed "inside an iPhone", asks for app screenshots in a device frame, or wants screens captured straight from the iOS Simulator and rendered. NOT for App Store slides with a headline and a gradient background, finished tools exist for that, and NOT for general 3D rendering.
---

# Device mockup

Call the CLI. Do not work anything out yourself, do not build an HTML replica
of an iPhone, and do not generate the image with an image model. The tool is
deterministic and the result is reproducible.

## How to run it

1. Get a screenshot path. PNG is the normal case, JPEG works too. If there is
   none and the user is on macOS with Xcode and a booted Simulator, offer
   `capture`.
2. Call `uvx mockframe render <shot> --auto-device`. `--auto-device` derives
   the device from the resolution and is almost always right.
3. Report the output path back.

```bash
uvx mockframe devices
uvx mockframe render shot.png --auto-device --preset hero-left --bg light -o hero.png
uvx mockframe capture --screens today,history --render
```

Output paths are relative to the current working directory. The image lands in
the user's project, and uvx leaves nothing else behind there.

## First call

On the first run uvx downloads mockframe from PyPI along with numpy, Pillow
and scipy, 30 to 60 MB depending on the platform. That takes ten to thirty
seconds and is cached afterwards. Say so beforehand, otherwise the call looks
like it has hung.

If uv is missing, give the user the command and stop. Do not install it
yourself: `brew install uv` on macOS, otherwise the instructions at
docs.astral.sh/uv.

## Choosing a preset

`hero-left` is the default and suits website headers and blog images.
`hero-right` mirrors it, useful when the layout puts text on the left.
`flat` is head-on, for documentation and changelogs.
`tilt-hard` is a steeper angle. It looks more dynamic and shows more of the
side rail, but it visibly distorts the screen content. Do not pick it when
text in the screenshot is meant to be read.

Backgrounds: `light`, `dark`, `warm`, `none`. With `none` you get a PNG with
transparency, which is good for further compositing.

## Aspect ratio

If the screenshot does not match the device, the tool aborts. That is
deliberate. A stretched render looks almost right, and the mistake usually
surfaces only once the image has been published.

On an abort: try `--auto-device` first, then check whether the screenshot
really came from the device it claims. `--allow-stretch` exists but is rarely
the right answer. If you suggest it, say that it distorts the image.

## HDRI

Without `--hdri` the tool uses an analytic studio environment. It is clean, but
the reflection on the metal rail looks smooth. If an equirect map is available
in the project, pass it with `--hdri path.npy` — that looks considerably
better.

If there is none and the user wants better quality, point them at Poly Haven
(CC0). As a stopgap the tool generates a synthetic map itself:

```bash
uvx mockframe hdri-synth studio.npy
```

Say that the synthetic map gives the rail more contrast but also a harder
falloff. It is not automatically the better-looking choice.

## Multiple screens

Render them one after another, same preset and same background for all of
them, otherwise the set looks thrown together. One image takes a few seconds,
so past five screens say up front how long it will take.

## What this skill does not do

No headlines, no gradient tiles, no App Store slide ordering. If somebody asks
for complete App Store screenshots with text, say that this tool produces the
device renders and that the slides get assembled elsewhere.
