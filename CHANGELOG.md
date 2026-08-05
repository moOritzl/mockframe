# Changelog

## 0.2.1

New default framing. Every render comes out differently framed than in 0.2.0,
including calls that pass no flags at all.

**The default.** An iPhone 16 Pro at `hero-left` used to project to 683 px on a
1400 px frame: the device filled 49% of the width and the rest was gradient. It
now fills 76%, with an even margin all round.

The mechanism is the one `--crop` already had, used the other way. Values
outside `0..1` add air rather than cutting into the housing, so a rect can hold
the *whole* device with a controlled margin — `(-0.16, -0.08, 1.16, 1.08)`.
Earlier attempts at a tighter default all stayed inside `0..1` and could
therefore only crop the phone.

Output size follows the rect instead of being fixed at 1400 x 1750. At the
default width that is 1400 x 2415 at `hero-left` and `hero-right`, 2575 at
`flat`, 2608 at `tilt-hard`. It varies with the preset and the device now,
which is the price of an even margin.

The zoom factor rises to 1.554, and the glass texture density follows the zoom,
so the screenshot is resampled at 14 px/mm instead of being enlarged from 9.
The new default is a sharper render, not the old one blown up.

**The named zooms.** `top` was a third of the device and cut most headlines
mid-word. `top` and `bottom` are now the two halves, `(-0.10, -0.06, 1.10, 0.50)`
and `(-0.10, 0.50, 1.10, 1.06)`, tiling the device exactly and carrying the same
air. They are roughly square rather than the wide banners they were: 1400 x 1382
against 1400 x 980. For a banner, pass a shallower `--crop` or an explicit
`--height`, which grows the rect instead of squashing the render.

They also stopped hitting the native texture cap — 16.6 px/mm against 17.97 —
because a wider band means less magnification. Still no upscaling of the
screenshot, but the old claim that both zooms sit *at* native sharpness no
longer holds.

**One framing path.** A rect symmetric about the silhouette centres the device
by construction, and that is exactly what the default branch computed in 0.2.0
by measuring the outline and translating the principal point onto it. So the
branch is gone: `crop_camera` handles every framing, default included, and the
centring guarantee and its test both survive the deletion.

Two properties were checked rather than assumed, because a tighter frame could
have broken either. The shadow still falls off inside the margin, by about three
blur radii — border alpha at `--bg none` is 0 at the angled presets and 1/255 at
`flat`. And the device stays fully inside the frame, so the shadow padding path
still costs nothing at the default framing.

The new test is that the device fills at least 70% of the frame width. The
centring test did not catch the old framing, and could not have: a loosely
framed device can be perfectly centred, and was.

No deprecation warning and no flag to restore the old framing. Anyone who wants
it back can express it as a rect: `--crop -0.524,-0.154,1.524,1.154` puts the
device at the old 49% of the width and 76% of the height at every preset, and
lands within 5 px of the old 1750 at the two hero presets. Note that it is not
`--crop 0,0,1,1` with a `--height` — that fills 64% of the width, because an
explicit height grows the rect about its centre rather than padding it.

## 0.2.0

Two features, and two rendering bugs that only showed up once they existed.

**Close-ups.** `--zoom top` and `--zoom bottom` frame one end of the device;
`--crop x0,y0,x1,y1` takes a custom rect. A zoom scales the focal length and
shifts the principal point rather than cropping a finished image, so the
perspective, the reflections and the output resolution all stay right. The
crop rect sets the aspect ratio, so the result is a banner rather than a
portrait image.

The two axes of a rect are measured differently, which is not obvious: `y`
selects a band off the whole device, `x` against the device's width within that
band. Measuring `x` against the full outline looks equivalent and leaves the
phone visibly off-centre, because yaw and roll move the top of the device away
from the middle.

The glass texture density now follows the zoom, capped at what the screenshot
carries. Without that a close-up is soft; with it both named zooms are at
native sharpness. A tighter `--crop` past roughly 2x has no more source detail
to show, and the answer is a smaller `--width`.

There is no corner preset on purpose. It shows the chassis and almost none of
the app, and this tool exists to present a screenshot.

**Transparency.** `--bg none` now keeps the contact shadow in the alpha
channel. The shadow used to sit inside the background branch, so a transparent
render silently lost it and the cutout floated above whatever it was placed on.
Two smaller fixes alongside: the alpha-preserving save no longer keys on the
literal string `"none"`, so `render(bg=None)` from Python behaves like the CLI,
and `--bg none` into a JPEG aborts instead of filling the transparency with
black.

**Centring.** A plain render put the principal point at a fixed fraction of the
canvas, which centres the device's *origin* rather than its outline. Those are
not the same under perspective: the near end projects larger, so the silhouette
sat off to one side of the point it was centred on. An iPhone 16 Pro at
`hero-left` ended up 113 px high on a 1750 px frame.

The camera now measures the projected outline and translates onto it, which is
exact rather than a tuned constant — shifting the principal point is a pure
translation in image space, so the silhouette moves without changing shape. All
five devices, all four presets and off-default canvas sizes land within a pixel
of centre, and there is a test per preset. Close-ups are unaffected, since a
crop rect defines its own framing.

**Shadow at the frame edge.** Blurring a silhouette the canvas has clipped
invents a straight edge, which reads as a grey rectangle in the background. The
housing is now rasterised into a padded canvas and cropped back. The padding is
zero at the default framing, so ordinary renders are unaffected.

**Housing/glass seam.** The housing is rasterised and the glass is warped, so
along their border two independently antialiased edges met and their coverage
summed to less than 1 — the background leaked through as a dashed hairline.
Pre-existing and sub-pixel until a close-up magnified it. The glass quad now
grows outward by about one output pixel.

Two of these change what an existing call produces. The centring fix moves the
device down by about 56 px on a 1750 px frame — small, but the one difference
here you can see without looking for it. The seam fix resamples the glass area
by a sub-pixel offset on top of that: on its own, roughly 2% of the frame
changing by more than 8/255 against 0.1.0, median delta 25.

Re-running a call from 0.1.0 therefore gives a differently framed image, not
just a differently encoded one. Deliberate: the old framing was wrong.

## 0.1.1 — never released

The package, the skill and the documentation are now in English. The project
ships on PyPI and the plugin is aimed at strangers, so three things they
actually touch had to change: the abort message from the aspect ratio check,
the argparse help texts, and the source column of `mockframe devices`.

The skill's frontmatter description changed with it. That field is what a model
matches a request against, so it decides whether the plugin fires at all.

No behaviour changed.

This version was built but never uploaded. PyPI goes 0.1.0 straight to 0.2.0,
which carries the translation along with it. The entry stays because the
translation is its own piece of work, and because the 0.1.0 project page —
German summary, German README — is what a new upload was needed to replace.

## 0.1.0

First release. The prototype from the chat session, split into modules, with
tests.

Distribution over PyPI and a Claude Code plugin. The skill calls
`uvx mockframe`, and nothing but the rendered image lands in the user's
project. `mockframe hdri-synth` replaces the old generator script, because
under uvx there is no repo on disk.

Bugs fixed from the prototype, all four of them visible in the image:

- Backface culling was inverted. The image y axis is mirrored during
  projection, so front faces wind positively. The back was being rendered.
- Barycentric weights were mapped one position out. w0 is the edge function
  for v0 to v1 and therefore the weight of v2. Visible as a ladder pattern on
  the side rail.
- Normals were averaged from neighbouring facets instead of computed
  analytically.
- The view vector was assumed constant at (0,0,-1). At any finite focal length
  that is wrong, and the narrow rail is sensitive to it.

Also: camera distance from 620 to 1150 mm, which takes the keystoning out of
the top edge. Ring resolution 320 to 768, supersampling 2x to 3x.
