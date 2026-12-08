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
- A mesh made from a Cloner had a Material tag per clone with its own Flat projection. Swapping every tag to a
  copied material keeps those projections; one UVW tag on the mesh drops them. Both Ramps here used input source 2
  (the AO one wired to AO); whether the colour Ramp's source reads UVs was not tested. The comparison above had the
  old material on the same single UVW tag, so it says nothing about the projections.
- Re-read the object's tags right before a bulk edit: the user removed all 442 Material and 232 selection tags
  between the inspection and the build, and the swap matched nothing.
