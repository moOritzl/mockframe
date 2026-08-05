# Default framing, 0.2.1

## Problem

The default render leaves too much air. An iPhone 16 Pro at `hero-left` projects
to 683 px wide on a 1400 px frame, so the device fills 49% of the width and the
rest is gradient. The screenshot is the subject and it arrives small.

`--zoom top` has the opposite fault. It stops at y 0.30, which on most screens
cuts the headline mid-word: enough of the app to see that there is text, not
enough to read it.

Both were fixed by hand with `--crop`, and the two rects that came out are the
subject of this spec. The finding behind them is that a crop rect is not only a
tightening tool: values outside `0..1` *add* air, so a rect can frame the whole
device with a controlled margin. Every earlier attempt at a tighter default
stayed inside `0..1` and could therefore only cut the housing.

## The rects

    DEFAULT_CROP = (-0.16, -0.08, 1.16, 1.08)      # no flag
    ZOOMS = {"top":    (-0.10, -0.06, 1.10, 0.50),
             "bottom": (-0.10,  0.50, 1.10, 1.06)}

`top` and `bottom` tile the device: `top[3] == bottom[1] == 0.50`, and both
carry the same 0.10 of side air and 0.06 past their outer end. The old pair had
neither property — 0.05 of air, bands of 0.30 and 0.33 with a gap between them.

The bands are deliberately half the device each, not a third. A named zoom has
to show screen content worth reading; that rule already governs the ZOOMS table
and is why there is no corner preset.

## One framing path instead of two

`render()` branches today. Without a zoom it takes a fixed 1400x1750 canvas,
projects once, measures the silhouette's bounding box and translates the
principal point onto it. With a zoom it calls `crop_camera`.

The default rect makes the first branch redundant. It is symmetric about the
silhouette in both axes — x at -0.16/+1.16 of the band width, y at -0.08/+1.08
of the silhouette height — and `crop_camera` measures the rect against the
silhouette, so a symmetric rect centres the device *by construction*. That is
the same quantity the translation step computed. Measured at `hero-left`:
170 px of margin left and right, 167 px top and bottom.

So the branch goes, `crop_camera` handles every framing, and the centring code
from 1370a38 is deleted while its guarantee and its test both stay.

One subtlety this relies on: the x axis of a rect is measured against the
device's width *within the selected band*. For the default rect the band is the
whole device, so the band bbox and the full bbox coincide and symmetry in x
means symmetry about the full outline. For `top` and `bottom` they do not
coincide, which is exactly the band rule that keeps a zoom centred under yaw.

`DEFAULT_SIZE` stays, but only as the nominal frame the base camera projects
into before `crop_camera` measures it. Its height no longer sets an output size.
`crop_camera`'s result is invariant to the `cx`/`cy` passed in, so the constant
is arbitrary; it is kept at `(1400, 1750)` so that `DEFAULT_SIZE[0]` remains the
default `--width`.

## What the output does

| | 0.2.0 | 0.2.1 |
|---|---|---|
| default size | 1400x1750, fixed | 1400x2415 hero-left/right, 1400x2575 flat, 1400x2608 tilt-hard |
| device fills | 49% of the width | 76% |
| glass texture | 9.0 px/mm | 14.0 px/mm, native cap 17.97 |
| `--zoom top` | y 0→0.30, 1400x977 | y 0→0.50, 1400x1378 |
| `--zoom bottom` | y 0.72→1.05, 1400x918 | y 0.50→1.06, 1400x1370 |

Output height now depends on the preset and the device rather than being a
constant, because it follows the rect. That is the price of an even margin and
it is intended.

The new default is not the old image magnified. The zoom factor rises to 1.554,
and `ppm` follows the zoom, so the glass texture is resampled at 14 px/mm
instead of being enlarged from 9. Everything geometric scales with `z` — blur
radius `34z`, shadow offset `22z`/`30z` — so the shadow is unchanged relative to
the phone even though it is larger in pixels.

Two properties were checked because a tighter frame could plausibly have broken
them:

- **The shadow does not clip.** With `--bg none` the maximum alpha on the border
  ring of the default render is 0 at the three angled presets and 1 at `flat`,
  which puts the widest silhouette in the narrowest margin. The shadow falls off
  inside the margin, by roughly three blur radii.
- **The padding path stays free.** The device is fully inside the frame at the
  default rect, so `over <= 0`, `m == 0`, and the rasterised canvas is the
  output size. Padding still costs nothing at the default framing.

`top` and `bottom` no longer reach the native ppm cap: 16.5 px/mm against a cap
of 17.97, because the wider band means less magnification. There is still no
upscaling, but the README claim that both named zooms sit *at* native sharpness
becomes imprecise and has to be reworded.

## Tests

Changed:

- `test_shadow_padding_only_happens_when_the_device_leaves_the_frame` asserts
  the rasterised size is `(1400, 1750)` at the default. It becomes the derived
  default size. The guarantee under test — no padding when the device is inside
  the frame — is unaffected and stays asserted.
- `test_ppm_is_untouched_at_zoom_one_and_capped_past_native` passes unchanged as
  arithmetic over constants, but its name claims the default render is zoom 1,
  which stops being true. Renamed to describe the cap.

Unchanged, and verified to still pass against the new rects:

- `test_full_render_centres_the_device`, all four presets.
- `test_named_zooms_are_horizontally_centred`, both zooms. Worst case is 7 px of
  imbalance at 1400 px wide, which is ~3 px at the test's width of 600, inside
  the existing 6 px tolerance.
- `test_cli.py`, `test_aspect.py`. Only `test_cli.py:31` pins an output size and
  it passes both width and height explicitly.

New:

- **The default framing leaves no dead space.** The device spans at least 70% of
  the frame width. This is the guard that was missing: the framing was loose in
  0.2.0 and the centring test passed anyway, because a badly framed device can
  still be perfectly centred.
- **`top` and `bottom` tile the device.** `ZOOMS["top"][3] == ZOOMS["bottom"][1]`
  and the side air matches, so the pair cannot drift apart under later edits.
- **The default framing does not clip the shadow.** Border alpha stays at or
  below 2/255 at `--bg none`, against the hard grey edge a clipped shadow draws.
  Shares a render with the dead-space check, since both measure the margin.

## Documentation

- `CHANGELOG.md`: a 0.2.1 entry saying plainly that renders from 0.2.0 come out
  differently framed and larger, and why.
- `pyproject.toml`: 0.2.0 → 0.2.1.
- `README.md`: the version line and test count, the "1400 x 1750 image takes
  three to four seconds" timing re-measured against the new default, the
  close-up section for the new bands, and the sharpness sentence. The hero is
  embedded at `width="420"`, which on a 2415 px tall image renders 724 px tall;
  reduced to about 340.
- `skills/mockframe/SKILL.md`: the close-up paragraph.
- Examples re-rendered: `hero_light.png`, `hero_hdri.png`, `hero_transparent.png`,
  `zoom_top.png`. `hero_transparent.png` is untracked today and gets committed
  with this change.

## Not doing

**A flag to restore the old framing.** The old framing is `--crop 0,0,1,1` with
`--height`, and nobody asked for it. A compatibility switch would need to be
carried and tested forever to serve a case that has not appeared.

**A deprecation warning on the changed defaults.** Explicitly rejected. The
project is pre-1.0, the changelog carries the change, and a warning on every
render would cost more than it tells anyone.

**Renaming `top`/`bottom`.** They still describe what they frame. `half-top`
would be more precise and less usable.
