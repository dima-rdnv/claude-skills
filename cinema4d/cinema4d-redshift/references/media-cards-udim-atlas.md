# Many picture and video cards from one Cloner and one material (verified C4D 2026.4 + Redshift, Windows, Dec 2026)

Use when a Cloner should lay out hundreds of small cards, each wearing its own photo or clip and
each in the shape of its own picture, without one material per card.

## The idea
- Every photo is one UDIM tile of a single texture: `media.<UDIM>.jpg`. A card picks its photo by its
  UVs alone, so all cards share one material.
- Every clip is one cell of a single atlas image sequence (for example 4 x 4 cells, `atlas_0000.jpg` ...).
  The atlas sits on tile 1001, so photos start at a later tile (here 1011).
- A card is a 4-point polygon object under the Cloner, with user data "Ratio" and "Tile".

## Card UVs
```python
CORNERS = [(-.5, -.5, 0, 1), (-.5, .5, 0, 0), (.5, .5, 1, 0), (.5, -.5, 1, 1)]   # x, y, u, v
col, row = (tile - 1001) % 10, (tile - 1001) // 10
uv.SetSlow(0, *[c4d.Vector(u + col, v - row, 0) for x, y, u, v in CORNERS])      # photo: its UDIM tile
# clip: its atlas cell, a little in from the cell's edges so neighbours don't bleed
e = 0.004
uv.SetSlow(0, *[c4d.Vector((c + e + u * (1 - 2 * e)) / 4, (r + e + v * (1 - 2 * e)) / 4, 0) for x, y, u, v in CORNERS])
```
Read the corner order and UVs of a native Plane first (Current State to Object) and copy them, or the
pictures come out mirrored. Texture tag projection = UVW (6).

## The material (node ids, prefix `com.redshift3d.redshift4c4d.nodes.core.`)
- Two `texturesampler` nodes: photos with path `.../media.<UDIM>.jpg`, clips with the first atlas frame and
  `tex0` sub-ports `animation` 2, `timing` 0, `framestart`, `frameend`, `loops` 0, `startoffset` 0.
- Clip sampler: `wrapu` and `wrapv` off. Outside tile 1001 it then returns alpha 0, which is the mask.
- `texturesampler` has **no** `outalpha` output. Feed `outcolor` into an `rscolorsplitter` and use
  `rscolorsplitter.outa`.
- `rscolormix`: `input1` photos, `input2` clips, `mixamount` from the splitter's alpha.
- Into `standardmaterial.emission_color`, `emission_weight` to taste (1.5 here), `base_color_weight` 0,
  `refl_weight` 0: the cards show the pictures as they are, without lights.

## Card shapes
A Python tag on the Cloner sets each card's four points from its "Ratio" (same longer side, same area,
same height or same width, by a dropdown) and a "Sync" button adds a card for every new tile in the
folder (`MSG_DESCRIPTION_COMMAND` in `message()`). Reading a picture's size: `BaseBitmap.InitWith(path)`.
`c4d.DESC_DIRSELECT` does not exist; use a file-name field and take its folder.

## Dealing the pictures
- Cloner mode Random repeats neighbours. Mode Iterate with the children in a shuffled order is better:
  order them so the same subject is far apart, and keep the child count coprime with the grid's row
  length (187 children on rows of 5), or the same pictures line up in columns.
- Clone i wears child `i % count`, which makes the layout reproducible in another app.

## Checking
- Render three frames through `Commandline.exe` and look at them: right picture, not mirrored, right
  shape, clips in step with the timeline.
- A live Redshift preview in the open scene can hold most of the card's memory in bursts. Wait until
  `nvidia-smi` shows room before a Commandline test, or it fails with "Out of memory".
- A browser tab with a heavy WebGL or WebGPU page can hold several GB of video memory too; close it.
