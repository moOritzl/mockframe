# Transparent backgrounds and close-up renders

As of 2026-08-05. Design agreed, implementation open. Ships as 0.2.0.

## Starting point

Two features were proposed: a transparent background, and zoomed renders that
show part of the device close up.

The first turned out to be mostly built. `--bg none` already exists, already
produces an RGBA canvas, and already writes a PNG with alpha. The second does
not exist at all, but the architecture is unusually ready for it: every stage
downstream of the camera takes `cx`, `cy` and `focal` as arguments, so a
close-up is a camera change rather than a crop of a finished image.

Prototyping both against a real screenshot (iPhone 16 Pro Max, 1320x2868)
exposed three problems that a description-only design would have shipped: a
shadow artefact under zoom, a hairline seam between housing and glass, and a
crop rule that framed the phone off-centre. All three are specified below.

Everything in this spec was verified by rendering, not reasoned about. The
figures quoted — zoom factors, upscale ratios, padding sizes, changed-pixel
counts — are measurements from that screenshot.

## Feature 1 — transparent background

**The contact shadow stops depending on the background.** Today the shadow
block sits inside `if colors:` in `scene.py`, so choosing `--bg none` silently
also drops the shadow. The two are unrelated concerns that happen to share a
branch. Hoisting the shadow out makes it unconditional.

For `--bg light`, `dark` and `warm` this is the same code in the same order and
changes nothing. For `--bg none` the alpha channel now carries the shadow,
which is the difference between a cutout that sits on a surface and one that
floats above it. Black at 120 alpha is the correct neutral: it reads on light
surfaces and disappears on dark ones.

**The alpha-preserving save stops keying on a string.** `scene.py` currently
tests `bg == "none"` before deciding whether to keep the alpha channel. Calling
`render(..., bg=None)` from Python therefore produces a transparent canvas and
then flattens it to RGB. The test moves to the resolved `colors` value, so the
Python API and the CLI agree.

**`--bg none` with a non-PNG output aborts.** JPEG has no alpha, so the current
path composites onto black without saying so. One check in `cmd_render`, with a
message naming the fix.

**Deferred deliberately: no `--no-shadow` flag.** A baked shadow with a fixed
direction does fight a downstream scene lit differently, so this is a plausible
future request. It is not needed now, and recording the deferral keeps it a
decision rather than an oversight.

## Feature 2 — close-up renders

### The primitive

A crop rect, expressed as fractions of the device's **projected silhouette**:

    --crop x0,y0,x1,y1

Fractions of the projection rather than of the device's own height, because
under yaw and roll those differ, and the one that determines framing is the one
in image space. Values outside 0..1 are allowed and are how a rect asks for air
around the phone.

**The two axes are measured differently, and this is the important part.** The
`y` fractions select a band from the full silhouette. The `x` fractions are then
measured against the device's horizontal extent **within that band**, not
against the full bounding box.

Measuring `x` against the full bbox looks correct and is not: yaw and roll shift
the top of the phone away from the horizontal middle of the whole device, so a
full-width band crop leaves dead space on one side and clips tight on the other.
The first `top` preset had exactly that flaw. Measuring within the band centres
the phone on the part actually being shown.

`--crop` and `--zoom` are mutually exclusive: they are two spellings of the
same argument, and argparse rejects passing both rather than silently picking
one. Passing neither renders the full device, as today.

`crop_camera()` lives in `geometry.py`. It is pure camera math with no PIL
dependency, and it returns the canvas size plus `cx`, `cy`, `focal` and the
zoom factor `z`:

    z    = W / rect_width_px
    H    = round(rect_height_px * z)
    cx'  = (cx - x0) * z
    cy'  = (cy - y0) * z
    foc' = focal * z

### Named targets

`ZOOMS` goes in `scene.py` beside `PRESETS` and `BACKGROUNDS`, as another named
parameter set with no logic:

    ZOOMS = {
        "top":    (-0.05, -0.05, 1.05, 0.30),
        "bottom": (-0.05,  0.72, 1.05, 1.05),
    }

Both keep the full device width, so both land at native sharpness at the
existing default `--width` of 1400. There is no per-preset width: an earlier
draft gave each entry its own, which only existed to rescue a `corner` preset
that is no longer shipped.

**Each rect carries its own air.** An earlier prototype applied padding
automatically to whichever edges touched the device outline. That rule was
removed: it double-padded any rect that already included air. Explicit numbers,
no implicit adjustment.

### Two-pass camera

`render()` projects the chassis once at the base camera to obtain the
silhouette bbox, derives the zoom camera from the rect, then projects again and
rasterises. The extra pass is one matrix multiply over the vertices. It avoids
a circular dependency between "where is the device" and "where is the camera".

### Sizing

The rect sets the aspect ratio and `--width` sets the resolution; the height
follows.

If `--height` is passed explicitly alongside a zoom, the rect expands about its
centre until it matches that aspect — it never distorts, consistent with how
`check_aspect` treats stretching.

This requires `--width` and `--height` to default to `None`, so that an explicit
value is distinguishable from a default. Without a zoom the pair resolves to
today's `1400x1750`.

### Resolution of the glass texture

`ppm` is currently hardcoded at 9.0, which already puts the glass texture at
roughly 1:1 with the output at default framing. Any zoom therefore upscales the
screenshot. It becomes:

    native = shot.width / (dev["w"] - 2 * dev["bezel"])
    ppm    = min(9.0 * z, native)

The cap exists because allocating a texture larger than the screenshot can fill
wastes memory for no gain. **Nothing is printed and there is no flag.** An
earlier draft warned on stderr; that was dropped as premature for a project
with no users yet.

`ppm` stays an explicit override in the Python API.

The relationship worth knowing, and worth documenting in the skill:

    upscale = 9.0 * z / native              (1.0 = pixel-exact)
    z_max   = native / 9.0
    z       = W / (rect_width_fraction * 730)

The 730 is the device's projected width in pixels at zoom 1, which depends only
on `focal` and `cam_dist` and so is independent of `--width`. The device spans
about half a 1400 px frame at zoom 1, so framing the full device width is
already ~1.9x, which for this screenshot is essentially the native limit of
2.00x.

`top` and `bottom` measure 1.93x and 1.92x, for upscale factors of 1.01 and
1.00 — right at native, by construction rather than by luck, because both keep
the full device width.

A tighter `--crop` will exceed that. The lever is a smaller `--width`, not a
different rect: halving the width halves the zoom for the same framing. This is
the one non-obvious relationship in the feature and it belongs in the skill.

### Zoom-dependent constants

The shadow blur radius and offset are in canvas pixels and scale by `z`
(`34*z`, `22*z`, `30*z`).

The background gradient hotspot is positioned relative to the **canvas**
rather than to the camera's principal point, so the background stays framed
instead of swimming as the camera shifts. Feature 5 refines where on the canvas
it sits; the point here is only that it stops tracking `cx`, `cy`. Both changes
are identical to today's behaviour at zoom 1.

## Feature 3 — shadow padding (bug found while prototyping)

Blurring a silhouette that the canvas has clipped invents a straight edge,
which renders as a grey rectangle floating in the background. It cannot occur
at zoom 1, because the device is fully inside the frame; every close-up
triggers it.

The body is rasterised into a canvas padded by however far the silhouette
actually leaves the frame, capped at the blur's reach (`3 * blur_r`), and both
body and shadow are cropped back afterwards.

The padding is 0 whenever the silhouette is inside the frame, which is the case
at the default framing, so normal renders keep their cost and their output. It
is **not** keyed on zoom: the device projects to a fixed ~678x1357 px, so a
small custom `--width`/`--height` is also overflowed and also pads. That is
correct — the artefact depends on clipping, not on zooming — but it means the
test for it has to render at the default size, not at a fast small one.

## Feature 4 — housing/glass seam (bug found while prototyping)

The housing is rasterised and the glass is warped, so along their shared
boundary two independently antialiased edges meet and their coverage sums to
less than 1. The background leaks through as a dashed hairline.

This is pre-existing and not caused by zoom. At zoom 1 it is sub-pixel and
invisible; a close-up is simply the first thing that magnifies it.

The glass quad grows outward by `SEAM_PX = 1.0` **output pixels**, converted to
millimetres at the current scale rather than fixed in millimetres, so the
overlap stays about one pixel at any zoom and on any device. It hides under the
near-black bezel.

**Known consequence:** growing the quad resamples the whole glass area by a
sub-pixel offset. Measured against `main` on a real screenshot, 2.2% of the
frame changes by more than 8/255, about 5.4% of the device area, median delta
25. Visually identical, not byte-identical. The distribution spec of 2026-08-04
already
accepts that a release may change the appearance of previously generated images
on a re-run; this is an instance of that, and it gets a changelog line.

## Out of scope

**Corner and island zoom presets.** Prototyped, rendered, and dropped on
purpose. A corner shot shows the chassis and almost none of the screen, and
mockframe exists to present an app screenshot. A close-up that crops away the
app is a picture of a phone, which is not what the tool is for.

This is the governing rule for any future `ZOOMS` entry: a named zoom has to
show screen content worth reading. `--crop` remains available for anyone who
wants a corner anyway, and pairs with `--preset tilt-hard` for a steeper angle.

**Buttons on the rail.** `build_chassis` sweeps a single edge profile around
the ring with no cutouts, so there is no volume rocker and no action button.
This only becomes visible in a tight shot of the rail, which is exactly the
framing being dropped above, so nothing in scope depends on it. Adding them is
real geometry work — per-station profile modulation or separate meshes.

**`--finish`, `--style`, and a repositionable background hotspot.** A reference
image of a dramatic corner close-up prompted an earlier draft to propose a
`--style` axis bundling zoom, preset, background and finish, plus a coloured
finish override and an `ember` background. The reference turned out to be about
perspective rather than colour, which left a style bundling two existing flags —
not enough to justify a new concept in the CLI. With the corner framing dropped
too, none of it has a consumer.

**`--no-shadow`.** See Feature 1.

## Known characteristics

Centring is exact for a band's horizontal extremes, not optically perfect.
Because the phone is rotated, its leftmost and rightmost points within a band
occur at different heights. On `top` and `bottom` the residual measures 2 px on
a 1400 px frame, which does not read.

## Testing

`test_transparency.py`

- `--bg none` output has partial alpha above zero — the regression test for the
  shadow/background coupling.
- `--bg light` output is fully opaque everywhere.
- `render(bg=None)` preserves alpha.
- `--bg none` with a JPEG output aborts, and the message names the fix.

`test_zoom.py`

- `crop_camera` against hand-computed values, including a rect with negative
  coordinates.
- A known glass-quad vertex lands at the pixel the math predicts in a zoomed
  render.
- `ppm` clamps to native past the limit, and is exactly `9.0` at zoom 1.
- The shadow padding is 0 at zoom 1 and non-zero for every named zoom.
- Same arguments produce the same bytes.
- An explicit `--height` alongside a zoom expands the rect rather than
  distorting: the rendered device keeps its aspect ratio.
- `--crop` together with `--zoom` is rejected.
- The band rule: for a rect whose `x` spans `-0.05..1.05`, the rendered device
  is horizontally centred. Measured on `top` and `bottom`, the left and right
  margins differ by 2 px on a 1400 px frame, so assert within about 4 px. This
  is the regression test for the off-centre framing, and it must run under a
  camera with non-zero yaw and roll or it proves nothing.

  The test has to measure the **silhouette**, not non-background pixels: the
  contact shadow is blurred and offset, and including it reports a ~45 px
  imbalance where the device itself is off by 2. Render with the shadow
  suppressed, or threshold on the body alpha before compositing.

  The assertion only holds for rects that are symmetric in `x`. Both shipped
  presets are; an asymmetric `--crop` deliberately runs off one edge and is not
  a valid subject.

`test_convergence.py` gains a case at a zoom, since close range is where
silhouette faceting would appear if it ever did.

## Documentation

`README.md` and `skills/mockframe/SKILL.md` gain the zoom section. Two things
belong in the skill that a model driving the CLI cannot derive:

- `top` and `bottom` are sharp at the default width, and a tighter `--crop`
  wants a smaller `--width` to stay that way.
- What the named zooms are *for*. `top` shows a navigation bar or a header,
  `bottom` shows a tab bar or a primary action. If a request is really about the
  hardware rather than the screen, mockframe is the wrong tool — which is the
  same line the skill already draws around App Store slides.

`ARCHITECTURE.md`: the render flowchart gains the two-pass camera and
`crop_camera`. The module graph is unchanged, which is the point — `ZOOMS` is
data in `scene.py` and `crop_camera` is camera math in `geometry.py`.

`CHANGELOG.md`: 0.2.0, including the note that the seam fix perturbs existing
output sub-pixel.
