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

## A seed that re-deals the pictures and keeps the spacing
- A random re-deal breaks the "same subject far apart" rule: a greedy random deal with the rule failed on
  every one of 999 seeds when one subject had 7 cards among 187. Keep the pattern of a hand-tuned order instead:
  subjects with as many photos and clips trade places, a subject's own cards trade places, and the whole order
  turns round the loop and may reverse. Every seed is then valid by construction (1,000 seeds gave 1,000 orders,
  all at cost 0), and it takes 0.2 ms.
- Use a small integer generator that is exact in doubles, `x = x * 48271 % 2147483647`, and the same steps run
  identically in Python and JavaScript, so another app can show the same deal for the same seed.
- In the tag: cards carry "Order" (place in the base order) and "Subject" user data; `message()` re-orders the
  children on `MSG_DESCRIPTION_POSTSETPARAMETER` for the seed (`data["descid"]`, main thread only), with
  `AddUndo(UNDOTYPE_HIERARCHY_PSR, card)` before each move. Setting the user data from a script fires it too,
  so a test on `doc.GetClone(COPYFLAGS_DOCUMENT)` proves the path. It changes the object order, so it is not
  per take and not keyable.

## Team Render: two asset traps (verified C4D 2027.0, Windows, Dec 2026)
A Render Queue job with Team on failed twice with "Error - Saving Image" after 0 seconds, before any frame, and
its job folder under `<prefs>/teamrender/users/<user>/` was created and removed at once. Creating the output
folders did not help. `c4d.documents.GetAllAssetsNew(doc, False, "", c4d.ASSETDATA_FLAG_NONE, out)` showed why:
- **A Filename user-data field that holds a folder is listed as a missing asset** (result
  `GETALLASSETSRESULT_MISSING`, `exists` False, `owner` = the tag). Keep a folder in a String field instead.
  To change the type and keep the id and the place in the panel: remove the field and the ones after it, then
  `SetUserDataContainer(DescID(DescLevel(ID_USERDATA, DTYPE_SUBCONTAINER), DescLevel(id, DTYPE_STRING)), bc)`
  and put the later ones back.
- **Only UDIM tiles 1001 to 1100 are listed as assets.** With 172 tiles, 81 were not listed, so Team Render
  would not send them to the clients. Name each later tile in a hidden Filename user-data field
  (`bc[c4d.DESC_HIDE] = True`, id = the tile number): hidden fields are listed as assets too.
After both fixes the asset result was `GETALLASSETSRESULT_OK` (1; FAILED is 0, MISSING is 2), all tiles were
listed, and the same queue job started. Run the asset check before any farm render of a script-built scene.

## Checking
- Render three frames through `Commandline.exe` and look at them: right picture, not mirrored, right
  shape, clips in step with the timeline.
- A live Redshift preview in the open scene can hold most of the card's memory in bursts. Wait until
  `nvidia-smi` shows room before a Commandline test, or it fails with "Out of memory".
- A browser tab with a heavy WebGL or WebGPU page can hold several GB of video memory too; close it.
