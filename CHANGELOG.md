# Changelog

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
