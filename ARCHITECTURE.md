# Architecture

A run is a straight chain: numbers become a mesh, the mesh becomes an image,
and the screenshot is composited over it separately. No state, no side effects,
no asset on disk. The same call yields the same image.

## Modules

```mermaid
graph TD
    CLI["cli.py<br/><i>argparse, error messages</i>"]
    SKILL["skills/mockframe/SKILL.md<br/><i>thin wrapper, not a second code path</i>"]
    SCENE["scene.py<br/><i>composition, PRESETS, BACKGROUNDS</i>"]
    DEV["devices.py<br/><i>device table, EDGE_PROFILE</i><br/>pure data"]
    GEO["geometry.py<br/><i>mesh, analytic normals, projection</i>"]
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
    F --> G["rasterise<br/>z-buffer, culling area &gt; 0,<br/>3x supersampling"]
    G --> H["shade_metal<br/>mirror with Fresnel"]
    H --> I{"env set?"}
    I -->|no| J["AnalyticStudio<br/>Gaussian lobes"]
    I -->|"--hdri"| K["HDRIEnvironment<br/>equirect, bilinear"]

    J --> L["housing RGBA"]
    K --> L
    D --> M["_gradient<br/>background"]
    L --> N["contact shadow<br/>from the silhouette"]
    M --> N
    N --> O["alpha_composite"]

    D --> P["check_aspect"]
    P -->|deviation &gt; 2%| Q["AspectMismatch<br/><i>abort, no image</i>"]
    P -->|matches| R["build_front_face<br/>bezel, mask, sheen"]
    R --> S["warp<br/>4-point perspective onto face_quad"]
    O --> T["alpha_composite"]
    S --> T
    T --> U["PNG"]
```

## Two deliberate decisions

**The glass plane is not rasterised with the rest.** It is planar, so the
four-point perspective warp is exact and sharper than interpolating a texture
across triangles. It runs as its own branch through `screen.py` and is
composited over the rasterised housing at the very end.

**Normals are analytic, not averaged.** The ring's 2D outward normal, scaled by
the radial component of the profile, plus a z component. That is why there is
no faceting on the side rail, and why the result must not depend on the
triangle count — which is exactly what `tests/test_convergence.py` checks.

## Points of substitution

`shading.py` defines an interface with one method: `sample(R)` takes normalised
reflection vectors and returns linear radiance. `AnalyticStudio` and
`HDRIEnvironment` both implement it. A new environment touches no other code
path.

The same holds for `PRESETS` and `BACKGROUNDS` in `scene.py`: named parameter
sets, no logic.
