# Architecture

A run is a straight chain: numbers become a mesh, the mesh becomes an image,
and the screenshot is composited over it separately. No state, no side effects,
no asset on disk. The same call yields the same image.

## Modules

```mermaid
graph TD
    CLI["cli.py<br/><i>argparse, error messages</i>"]
    SKILL["skills/mockframe/SKILL.md<br/><i>thin wrapper, not a second code path</i>"]
    SCENE["scene.py<br/><i>composition, PRESETS, BACKGROUNDS, ZOOMS</i>"]
    DEV["devices.py<br/><i>device table, EDGE_PROFILE</i><br/>pure data"]
    GEO["geometry.py<br/><i>mesh, analytic normals, projection, crop_camera</i>"]
    RAST["raster.py<br/><i>z-buffer, backface culling, supersampling</i>"]
    SHADE["shading.py<br/><i>shade_metal, environments</i>"]
    SCR["screen.py<br/><i>4-point warp, aspect check</i>"]

    SKILL -.->|calls the CLI| CLI
    CLI --> SCENE
    SCENE --> DEV
    SCENE --> GEO
    SCENE --> RAST
    SCENE --> SCR
    GEO --> DEV
    SCR --> DEV
    RAST --> SHADE
```

`devices.py` depends on nothing. Everything else depends on `devices.py`. That
is why a new device is a table entry and not a code change.

## What happens during a render

```mermaid
flowchart TD
    A["screenshot + --device / --auto-device"] --> B{"resolution known?"}
    B -->|"--auto-device"| C["match_by_resolution"]
    B -->|explicit| D["devices.get"]
    C --> D

    D --> E["build_chassis<br/>EDGE_PROFILE via PCHIP onto 40 stations,<br/>768 ring points each, normals analytic"]
    E --> F["project<br/>pinhole camera, image y mirrored"]
    F --> Z["crop rect<br/>DEFAULT_CROP, ZOOMS[name] or --crop"]
    Z --> CC["crop_camera<br/>y selects a band, x measured within it,<br/>focal *= z, principal point shifts"]
    CC --> PAD["pad canvas by the silhouette's<br/>overflow, capped at the blur reach"]
    PAD --> G["rasterise<br/>z-buffer, culling area &gt; 0,<br/>3x supersampling"]
    G --> H["shade_metal<br/>mirror with Fresnel"]
    H --> I{"env set?"}
    I -->|no| J["AnalyticStudio<br/>Gaussian lobes"]
    I -->|"--hdri"| K["HDRIEnvironment<br/>equirect, bilinear"]

    J --> L["housing RGBA"]
    K --> L
    D --> M{"bg?"}
    M -->|named| MG["_gradient<br/>hotspot fixed to the canvas"]
    M -->|none| MT["transparent canvas"]
    L --> N["contact shadow<br/>from the silhouette,<br/>blur and offset scaled by z"]
    MG --> N
    MT --> N
    N --> O["alpha_composite"]

    D --> P["check_aspect"]
    P -->|deviation &gt; 2%| Q["AspectMismatch<br/><i>abort, no image</i>"]
    P -->|matches| R["build_front_face<br/>bezel, mask, sheen,<br/>ppm = min(9z, native)"]
    R --> S["warp<br/>4-point perspective onto face_quad,<br/>grown 1 px to close the seam"]
    O --> T["alpha_composite"]
    S --> T
    T --> V["crop off the padding"]
    V --> U["PNG"]
```

## Four deliberate decisions

**The glass plane is not rasterised with the rest.** It is planar, so the
four-point perspective warp is exact and sharper than interpolating a texture
across triangles. It runs as its own branch through `screen.py` and is
composited over the rasterised housing at the very end.

The cost of that split is one seam: two independently antialiased edges meet
along the housing outline and their coverage sums to less than 1, so the
background leaks through as a dashed hairline. The glass quad is grown outward
by about one output pixel, which hides it under the near-black bezel.

**Normals are analytic, not averaged.** The ring's 2D outward normal, scaled by
the radial component of the profile, plus a z component. That is why there is
no faceting on the side rail, and why the result must not depend on the
triangle count — which is exactly what `tests/test_convergence.py` checks.

**A close-up is a camera change, not a crop.** `crop_camera` scales the focal
length and shifts the principal point, so a zoom keeps the full output
resolution and gets its perspective and view vectors right. Cropping a finished
render would do neither.

Two things follow that are easy to miss. The glass texture density has to scale
with the zoom, capped at what the screenshot actually carries, or the close-up
is soft. And the canvas has to be padded before rasterising, because blurring a
silhouette the frame has clipped invents a straight edge where the shadow
should fade out.

**Every framing is a crop rect, including the default.** A rect's values may sit
outside `0..1`, where they add air instead of cutting into the housing, so the
default framing is just the rect that holds the whole device with an even
margin. There is no separate default path, and there is no code that centres the
device: a rect symmetric about the silhouette centres it by construction, which
is what an earlier version computed by measuring the outline and translating the
principal point onto it.

The consequence is that no output size is a constant. `DEFAULT_SIZE[1]` survives
only as the nominal frame the base camera projects into, and it cancels out of
`crop_camera`'s result.

## Points of substitution

`shading.py` defines an interface with one method: `sample(R)` takes normalised
reflection vectors and returns linear radiance. `AnalyticStudio` and
`HDRIEnvironment` both implement it. A new environment touches no other code
path.

The same holds for `PRESETS`, `BACKGROUNDS` and `ZOOMS` in `scene.py`: named
parameter sets, no logic.

`ZOOMS` has one rule beyond that. A named zoom has to show screen content worth
reading — this tool presents a screenshot, so a framing that crops the app away
in favour of the chassis does not earn a name. `--crop` is there for the rest.
