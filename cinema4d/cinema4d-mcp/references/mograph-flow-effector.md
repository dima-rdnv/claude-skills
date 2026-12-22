# Clones flying along spline streams into a cloner's layout, looped (verified C4D 2027.0, Windows)

Goal: objects come from outside the frame in pulsed batches, gather in a structure, vanish there, and the
whole thing loops. What worked: keep the Cloner's own layout (grid + the artist's effectors) as the
structure, and add ONE Python effector before the Target effector that only moves the clones that are
travelling or vanishing.

## What the native tools can and cannot do
- **Cloner, Object mode on a multi-segment spline**: `MG_SPLINE_PERSEG` gives Count per segment (clone
  order: segment by segment), clones sit at k/Count, `MG_SPLINE_OFFSET` shifts and wraps (1.3 = 0.3), clone
  identity moves with it. **`MG_SPLINE_OFFSETVAR` multiplies the offset per clone** (0 effect at offset 0):
  clones drift apart and a +1.0 cycle does not close, so it cannot give fixed per-clone offsets in a loop.
- An effector's **U Transform (1065) does not move clones along a spline** (Plain and Random tested).
- **Spline Effector** (1018774): Step mode puts clone i at i/count + Offset; Segment Mode *Random* keeps each
  clone on one segment and wraps the offset; *Even Spacing* lets clones migrate to the next segment as the
  offset grows. Relative mode maps the clone's own X, **normalised over all clones**, to the path position
  (so a Step effector's animated strength changes nothing). Falloff mode: field value = position (no field
  = all at the end).
- None of these gives batches with gaps, per-clone trips or a place to dock, hence the Python effector.

## Python effector (1025800) from a script
- **Set `OEPYTHON_MODE` (Full Control = 1) before `OEPYTHON_STRING`**: changing the mode resets the code.
- `md.SetArray(c4d.MODATA_MATRIX, ms, False)`. With `True` and no fields nothing is applied.
- `gen` is the cloner, `op` the effector, `doc` the document. It ran in c4dpy and in Commandline renders.
- Send `eff.Message(c4d.MSG_MENUPREPARE, doc)` after inserting it; doing it later kept mode, code and user data.
- A user-data **group and a parameter with the same name** make "set by name" hit the group
  ("__setitem__ got unexpected type 'float'"). Skip `DTYPE_GROUP`, or don't reuse the name.
- Streams: a Python Generator returns one `SplineObject` with a segment per stream; the effector reads
  `link.GetCache()`, samples each segment once with `SplineHelp.GetPosition(k/NS, seg, True, True)` (world
  space) and re-samples only when a checksum of the points changes. Rebuild the spline on every call:
  returning the generator's own `op.GetCache()` coincided with one black frame in a Commandline run.

## The motion
- Loop progress `A(t)`: with `tau = frame / loop * pulses`, `k = floor(tau)`, `x = tau - k`,
  `A = (k + 3*x**(2/3) - 2*x) / pulses`. The bracket is the "snappy" ease (out handle 0, in handle the whole
  interval, speed 0): the same curve as F-curve keys with `SetTimeRight(dt*0.0001)`, `SetTimeLeft(-dt)`,
  values 0, AUTO cleared, BREAK set. Keys built that way matched the formula to 0.1°, so keyed parts
  (a group turning one step per pulse) stay in step with the effector.
- Per clone: `u = (trips * (base + A)) % 1`, `base = (batch + jitter) / batches`, `trips` an integer
  (1, 2, 3 trips per loop = several speeds; integers keep the loop exact).
  `u < travel`: on its stream, `w = 1 - (1 - u/travel)**brake`, plus a bundle offset that fades into
  "its own place minus the stream's end" over the last part (dock). `u > 1 - vanish`: shrink in place.
  Otherwise leave the clone alone: it sits in the cloner's layout.
- A batch uses one stream, so clones travel as clusters and most of the frame stays empty.
- Effectors **before** the Python effector (size mask, noise push, Step) act on the places, so they stay
  stable; with field-driven effectors after it, sizes and pushes change as clones fly through the field.
- Checks: `GeGetMoData(cloner)` matrices at frame 0 and at the loop length must match (0.0000 cm here);
  count clones inside the camera frame; render a dozen small frames through Commandline.
- 2,500 clones: 7 ms evaluation a frame.

## Framing
- A 24 mm camera at the distance that keeps a 200 mm camera's framing makes the structure fill the frame.
  Empty space needs distance: the structure at about a fifth of the frame width, streams starting between
  "close to the lens" and "far behind the structure" (log-uniform depth), on a circle outside the frame's
  diagonal at that depth.

## Cards that face the camera and stay level (verified 2027.0)
- The Target effector's "Look At Camera" faces every clone exactly, but none of its Up Vector options
  (None, ±X, ±Y, ±Z) kept all cards level with a pitched wide-angle camera and a turning cloner: +X left a
  median tilt of 25–40°, ±Y turned cards a quarter turn, None had a median of 4° but single cards 80° off.
- Do it in the Python effector instead, for every clone, in cloner space:
  `z = normalize(eye - pos)`, `x = normalize(z * right.Dot(z) - right)`, `y = z.Cross(x)`, each times the
  old axis length, with `eye = to_local * cam_mg.off`, `right = to_local.MulV(cam_mg.v1)`.
  `x` is the camera's right axis pushed into the card's plane; adding a multiple of the view ray does not
  change where a direction points in the picture, so the card's top edge is exactly level in the frame
  (measured 0.000°) while the card still faces the camera's position. The sign (x against camera right)
  matches what the Target effector produced, so pictures are not mirrored.
- Camera: a link, or when empty `(doc.GetRenderBaseDraw() or doc.GetActiveBaseDraw()).GetSceneCamera(doc)`,
  and switch on `OEPYTHON_CAMERADEPENDENT`. Take the Target effector out of the list, or it overrides this.
- For batches that stay together in a steady flow: one speed (trips per loop) per batch, not per clone,
  small jitter (a quarter of the batch spacing), each batch on one stream.

## One control object for several effectors (verified 2027.0)
- Put every setting on a null (top groups per effector plus one shared group, sub-groups inside) and give
  each Python effector only a link to it and a "Set" choice. Read it as `{top group: {name: value}}` by
  walking `DESC_PARENTGROUP` (`pg[pg.GetDepth() - 1].id`, 0 for a top-level group), so the same setting
  name can exist in each group.
- Changing a setting on the null does not make the effectors update until the time changes. A Python tag
  on the null fixes it: in `main()` build a signature of the null's user data and, when it changed,
  `SetDirty(c4d.DIRTYFLAGS_DATA)` on the effectors. Each control then moved only its own cloner at once.
- **Don't recycle user data on an object.** After `RemoveUserData` on all entries, a new link entry got
  an old slot and `obj[did] = link` failed with "__setitem__ expected float, not c4d.BaseObject" (the old
  value's type stays behind). Make a fresh object and swap it in the cloner's effector list instead.
- Friendlier controls than "trips" and "fractions": Batches and Sends per loop (generation), Flight time
  in frames with a per-batch variation (speed; any value keeps the loop, because only the flying share of
  a cycle changes), Spread along as a share of the stream length (`delay = back * along * T` in cycle
  units), Width at start / end across it.
