# A C4D field driving a Redshift material (verified C4D 2027.0 + RS, Windows, 8 Dec 2026)

Redshift has no node that samples a C4D field (the node templates hold only `vertexattributelookup` and
`node.mographdata` near it). The native route is a **Vertex Map tag filled by the field**, read in the material.

## Recipe: a growing ring that reveals a mesh, then hides it (beams of a Cloner made editable)
- **Field:** a Cylinder Field (`c4d.Fcylinder`) beside the mesh, world-aligned, `[1005]` Direction 2 (+Y) so its
  rings lie in the ground plane ("the plane of the ramp should point up"). Create it with
  `MSG_MENUPREPARE` (see `cinema4d-alembic`).
- **Two fronts from one field:** key `[1007]` Radius for the reveal front and `[1005007]` Inner Offset (0 → 1) for
  the front that follows. The value is 1 inside Inner Offset × Radius, falls linearly to 0 at Radius, 0 outside;
  so the visible band is Inner Offset × R … R, and Inner Offset held at 0 until the "after a while" moment
  delays the follower. A Radius track can be copied from another field
  (`InsertTrackSorted(track.GetClone())`); a track moved to another parameter takes
  `clone.SetDescriptionID(op, did)` with the DescID from `op.GetDescription()`, and its keys rescaled with
  `SetValue` / `SetValueLeft` / `SetValueRight` (radius 0..500 → offset 0..1 kept the user's easing).
- **Vertex Map:** `mesh.MakeVariableTag(c4d.Tvertexmap, mesh.GetPointCount(), pred)`,
  `[c4d.ID_TAGFIELD_ENABLE] = True`, `[c4d.ID_TAGFIELDS]` = a `FieldList` holding
  `mograph.FieldLayer(c4d.FLfield)` with `SetLinkedObject(field)`. It recomputes every frame; repeated
  `ExecutePasses` at one frame gave identical values (no lag).
- **Material:** `vertexattributelookup` (`attribute` = the tag's name, `outscalar`) → `rsramp.input` → the Ramp's
  `outcolor` multiplied into the opacity the material already had (`rsmathmulvector` `input1` / `input2` → `out`
  → `opacity_color`). Ramp knots black 0, white 0.05, white 0.95, black 0.98: outside the field and inside the
  follower are hidden, the band shows with soft edges the knots set. A Ramp starts with two knots (`_0` black at
  0, `_1` white at 1); **`ramp_port.AddPort(maxon.Id("_2"))` inside a transaction adds a knot** (it arrives white
  at 1), then set its `position` / `color` sub-ports.
- Points carry the value, so the mesh needs points where the ramp should change. Vertical beams with points only
  at their two ends were fine here: the ring is radial and each beam sits at one radius. A wall crossing the ring
  with no inner points would interpolate across it.
- **Check the map on a document clone before rendering:** `cl = doc.GetClone()`, `cl.SetTime`, `ExecutePasses`,
  `vm.GetAllHighlevelData()` against the expected radial model, and compare each beam's top and bottom points.
  `fieldlist.SampleListSimple(op, FieldInput(pts, n), FIELDSAMPLE_FLAG_VALUE)` samples the same list at any points.

## Trap: a Cylinder Field also fades along its axis
- With Clip to Shape off (`[1008]` 0, the default) the value is the **smaller of a radial and an axial falloff**.
  The axial one is 1 on the field's centre plane, **0.5 at a cap** and 0 at Height from the centre
  (measured: 0.512 / 0.523 / 0.570 at 40 / 80 / 240 cm inside a cap of a 3440 cm field, = 0.5 + distance / Height).
  With the field just taller than 3360 cm beams, every point within 84 cm of the axis read 0.512 at radius 171,
  and the beam ends differed from their middles.
- Make Height much larger than the shape it covers (100,000 cm here, centred on it): the axial value over the
  beams stays above 0.983, and once Inner Offset passes 1680 / 100,000 the beams sit on the axial plateau (1.0).
  Then put the ramp's last black knot at or below that (0.98), so the follower's core hides fully.
  After the change the map matched the radial model to 0.0000 at ten frames from 30 to 160.

## Render check
- Commandline renders of a scratch copy (only the group visible, an RS camera straight down in its own take,
  640×360, ~3 s a frame) showed the disc growing from the centre, a black core opening once Inner Offset rose,
  and the last beams at the far corners going out: Redshift re-reads the vertex map every frame.
- The shot's own take, old material against the new at a frame where the camera saw only band beams: mean
  difference 0.0004, p99 0.004, no pixel brighter. Multiplying the existing opacity keeps the look inside the band.
- Re-read the object's tags right before a bulk edit: the user removed all 442 Material and 232 selection tags
  between the inspection and the build, and the swap matched nothing.
- The shot's own take was a weak check: at that frame the camera saw only band beams. The user's side view at an
  early frame showed the faults below; render the user's own view (`bd.GetSceneCamera(doc)`, the editor camera's
  matrix and focal) and **cut a test down to a few pieces (3×3 beams)** when a fault's cause is unclear: there the
  reveal matched the original look exactly, which pointed away from the vertex map.

## The user's trick: one circular gradient over a whole group of pieces (verified 2027.0, 8 Dec 2026)
- On a mesh made from a Cloner (vertical 38 cm beams), **one Material tag with Flat projection, no restriction,
  projecting along the beams' length** (the tag's Z = the object's Z = the beams), gives every beam its place in the
  group's footprint as UV: the whole block shares one UV square seen from above.
- A Ramp with **`inputmapping` 4 reads that as a circular gradient** from the UV centre (0.5, 0.5): knots white at
  0, black at 0.751, wired straight into `opacity_color` with emission only (weight 10) = the soft glowing cylinder
  the user wanted. Other `inputmapping` values seen: 0 = the plain `input` port, 1 = UVs as projected.
- **Its size is `old_max`**: 0.3 / 0.9 / 1.5 gave a small disc, a wider one and the whole block (Commandline top
  views). A wired `rsuserdatascalar` into `old_max` is honoured.

## Recipe: two or three circular gradients breathing in and out, looping (verified 2027.0, 8 Dec 2026)
- **Keying a node port from Python works, on the node's own BaseList2D, not on the material** (corrected 8 Dec 2026):
  `CTrack(mat, did)` raised "the plugin 'c4d.CTrack' (ID 5350) is missing" (a `BaseException`), and the editor's port
  keys are not in `mat.GetCTracks()`. They live in the material's "Nodes" branch (`mat.GetBranchInfo()`), on a
  BaseList2D per node (type 300001078, named like the node, e.g. "RS Standard"), which exists only once the node was
  shown in the editor. `nimbus = mat.GetNimbusRef(space)`; `host = nimbus.FindOrCreateCorrespondingBaseList(node.GetPath())`
  creates it; `did = nimbus.GetDescID(port.GetPath())`; then `CTrack(host, did)` or a clone of an existing port track
  (`tr.SetDescriptionID(host, did)`, `host.InsertTrackSorted(tr)`). Nodes cloned from one material share ids, so the
  DescID matched across copies. Verified: a copied Radiance (emission weight) fade read 10 / 5 / 0 at frames 70 / 95 /
  120 and rendered fading.
- Before that was found, the sizes went to **user-data sliders on the rendered object** (still a good control surface), in a group ("Circular gradients": "Gradient 1–3
  size", real sliders 0–2, max 5), each keyed in the timeline and read by an `rsuserdatascalar` (`attribute` = the
  slider's name) wired into its Ramp's `old_max`. The Ramps (the user's plus copies with its knots and
  `inputmapping`) go into one Color Layer: base typed black, layers 1–3 wired, blend mode 2 (Add), mask = strength
  (0.70 / 0.50 / 0.45), checkbox = on/off, then `opacity_color`. Wired Ramps in Add mode behaved (no flat glow,
  unlike wired constants).
- **Seamless loop:** periods that divide the loop (240, 120, 80 frames at 30 fps) with staggered phases (0, 40, 20),
  keys alternating small/large every half period from one period before frame 0 to one after the loop end: frame 240
  read the same sizes as frame 0. `CCurve.AddKey` makes zero-length tangents (linear); call
  `curve.SetKeyDefault(doc, res["nidx"])` right after it, before `SetValue`, for eased keys.
- The user then wanted a ring, not breathing (next section). Breathing discs summed with Add read as one disc.

## Recipe: a soft ring radiating from the centre, from two circular gradients (verified 2027.0, 8 Dec 2026)
- The user's spec: gradient 1 reveals, totally black at frame 0 to totally white at 100; gradient 2 goes on top in
  **Multiply**, totally white at 60 to totally black at 160; "a lot of falloff, so transitions would be smooth".
- **The radial input (`inputmapping` 4) is 1 at the projection square's edge midpoints and ~1.41 at its corners, and
  the Ramp clamps it to 1 before the old range**, so the corners behave like the edges and a growing circle squares off
  at the end (a size where white reached 0.77 still left the corners lit). **Widen the Flat tag by √2**
  (`TEXTURETAG_SIZE` × 1.4142): the corners land on 1 and the circle stays round to them.
- **Scaling a gradient (`old_max` only) cannot give a soft edge that ends exactly white**: with knots white at 0 and
  black at 0.751 the size had to reach ~12, and the edge crossed the block in the first ~15 % of the move. A firm edge
  (white to 0.55, black at 0.751, size 0 → 1.85) worked but the user asked for softness.
- **Slide the soft edge instead:** old range = [front − softness, front], front = progress × (1 + softness), so
  progress 0 is exactly black (or white, inverted) and 1 exactly white, whatever the softness. Nodes: a shared
  `rsuserdatascalar` "Softness" → `rsmathadd` (input2 typed 1) = 1 + softness; per gradient its progress slider →
  `rsmathmul` (× that) → the Ramp's `old_max` and → `rsmathsub` (− softness) → `old_min`. Gradient 2's knots are
  inverted (black inside). Color Layer: base black, layer 1 = gradient 1 Normal, layer 2 = gradient 2 **blend mode 4
  (Multiply)**, masks 1, then `opacity_color`. Frames 0 and 160 rendered mean 0.0000.
- Color Layer `layerN_blend_mode` (the user's screenshot of the menu): 0 Normal, 1 Average, 2 Add, 3 Subtract,
  4 Multiply, 5 Difference, 6 Lighten, 7 Darken, 8 Screen, 9 Hardlight, 10 Softlight, 11 Burn, 12 Dodge, 13 Overlay,
  14 Exclusion, 15 Divide.
- **Emission 10 through stacked beams looks white from ~4 % opacity**, so a linear ramp's softness showed as a thin
  rim. Exponential knots spread it visibly: reveal 1 / 0.2 / 0.05 / 0.015 / 0.004 / 0 at 0 / 0.2 / 0.4 / 0.6 / 0.8 / 1,
  the hide ramp mirrored. Even so, with softness 1 the ring is visible about frames 95–135 of the 60–160 hide.
- **`port.Connect(inport)` does not replace a wire already in `inport`**: the Ramp's `old_max` kept its old wire from
  the slider and the new Multiply never arrived (the block glowed evenly from frame 0). `inport.RemoveConnections(
  maxon.PORT_DIR.INPUT, maxon.Wires.All())` first. Renamed user data keeps its tracks (same DescID), but the track
  keeps its old name until `track.SetName()`.

## Trap: hidden geometry still uses up the transparency trace depth (verified 2027.0, 8 Dec 2026)
- Opacity 0 does not take a face out of the trace: every face a camera ray crosses spends one step of the
  Redshift videopost's transparency depth, capped by Combined (`[5003]` Combined, `[5004]` Transparency, Advanced
  mode `[60000] = 1`; Combined stops at 63). At 8 / 16 a ray got through about four hidden 38 cm beams (two faces
  each) and died, so the revealed disc behind 6–8 hidden rows showed only along the 2 cm gaps between them: thin
  vertical **stripes**, the user's "stripes when looked from a side". 63 / 64 gave a solid cylinder and rendered in
  4.4 s where 16 / 16 took ~13 s. Before the reveal every face was ~80 % opaque, so the block was solid within a few
  faces and the low depth never showed: two other shots rendered identical at 8 / 16 and 63 / 64 (mean 0.0000 and
  0.0004, none off by 0.05), EUV 0.6 s slower. When opacity hides geometry, raise both depths and check another shot.

## Trap: a mesh made from a Cloner, its per-clone Flat projections and Redshift (verified 2027.0, 8 Dec 2026)
- Made editable, the Cloner left one Material tag pair per clone, each restricted to the clone's polygon selection
  with a Flat projection centred on it (442 tags, 221 selections). **Redshift gave UV (0, 0) to every clone but
  one** (UVs rendered as emission: black everywhere but a single beam). So the material's Ramp, whose
  `inputmapping` 1 reads UVs, sat at its first knot, a flat grey: that flat look was "the original" the user knew.
  On the live Cloner the same tags do project per clone (C4D's `c4d.utils.GenerateUVW` on each tag, baked into one
  UVW tag, matched the Cloner's render pixel for pixel), giving each beam a dark middle: a third look.
- One UVW tag instead fed the Ramp the Extrude's own UVs: dark stripes down each face and purple caps.
- **Matching the look:** the Ramp's `inputmapping` 0 (its plain `input`, 0 and unwired) reproduced the zero-UV look
  (mean difference 0.0017 at 1000 px) with one tag and no UV work. Check what a material actually reads before
  baking or restoring projections.
- **442 Flat-projection tags plus a Vertex Map tag on one mesh crashed Redshift** in Commandline: "ASSERT FAILED
  VtxFormat.cpp … Shader packed vertex attribute type not supported", reported as "Rendering failed: Out of memory",
  even with a material that never read the map; it rendered once and then failed every time. Without the vertex map
  the 442 tags rendered. So restoring such tags is no route for a field-driven material.
- Commandline output names: `-oimage "$W\\${t}_${v}_"` lost its backslash again (files landed beside the folder as
  `render2${t}_…`); `OUT=$(cygpath -w "$dir/${t}_${v}_")` worked.
