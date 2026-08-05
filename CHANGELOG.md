# Changelog

## 0.1.1

The package, the skill and the documentation are now in English. The project
ships on PyPI and the plugin is aimed at strangers, so three things they
actually touch had to change: the abort message from the aspect ratio check,
the argparse help texts, and the source column of `mockframe devices`.

The skill's frontmatter description changed with it. That field is what a model
matches a request against, so it decides whether the plugin fires at all.

No behaviour changed.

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
