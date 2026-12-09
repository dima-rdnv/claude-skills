# Deformers on MoGraph clones, and the Collision deformer, from Python (verified C4D 2027.0, Windows)

## Measure before you trust a deformer
- Compare the deformed object's `GetDeformCache()` points with the deformer's generator flag on and off. Step the time
  (`f-1` then `f`) before each read: toggling a deformer at the same frame did not re-evaluate a Cloner that only reads it
  through a link (a Python effector), so the "after" values were stale.
- Use a control deformer you know moves points (Wind, `5149`, moved a plane at once). A default Bulge moved nothing, so it is a
  bad control.

## Collision deformer (`1024544`)
- **Colliders list `[1000]`: insert with flags 3.** `InExcludeData.InsertObject(obj, 1)` (the usual "enabled") left the
  deformer doing nothing: no movement in script evaluation, in a live GUI document after `DrawViews`, or in c4dpy, with any
  solver. Flags 3 (or 255) made it work.
- Solver `[1008]`: 0 Intersect, 1 Inside, 2 Outside, 3 Outside (Volume), 4 Inside (Stretch). Restore Shape `[1007]` 1.0 = no
  memory between frames. Fall-off `[1009]` (3 None, 1 Distance) with distance `[1001]`: Distance made no measurable difference.
- On tube meshes passing through closed ellipsoid colliders: Intersect cleared every penetration with the smallest moves; Outside
  cleared them with moves twice as large; Outside (Volume) left many points inside (and moved nothing on an open plane).
- **Stateless solving pops in animation:** points deep inside a collider snap to whichever side is nearer and flip between frames
  as the object moves (frame-to-frame acceleration p99 ~25x the undeformed motion). Keep penetrations shallow (smaller collider,
  move the colliders a little first), or use the deformer's cache with Restore Shape < 100 % so frames carry over.
- A Cloner works as a collider; with instance mode "Instance" its cache holds real polygon objects. Cost: ~2.5 s per frame for
  ~21k points against 320 low-poly ellipsoids (92k polygons).
- Collider proxy that follows other clones exactly: a copy of the Cloner (same Object link, same effector list) cloning the proxy
  shape; identical matrices (offset 0.0). Bake any offset into the proxy's points, because with Fix Clone the child's own transform
  is ignored.

## Instances inside a Cloner
- An Instance object under a Cloner (Fix Clone on) rendered at the clone's scale; the Instance's own 0.1 scale was ignored, and so
  was the source object's position. Measure clone sizes from a render or the source geometry × clone matrix, not the Instance's
  matrix.

## Make clones ride a deformer without bending them (no Deformer effector in 2027)
- The MoGraph Deformer effector is not among 2027's object plugins; every effector's "Deformer" tab (Off / Object / Point /
  Polygon) is for using an effector AS a deformer.
- Python effector (Full Control): per evaluation, put the current clone centres (plus two probe points per clone for rotation)
  into a point object in a scratch `BaseDocument` (same fps and time), add a clone of the linked deformer
  (`COPYFLAGS_NO_HIERARCHY | COPYFLAGS_NO_ANIMATION`, `SetMg` = the original's global matrix), `MCOMMAND_CURRENTSTATETOOBJECT`, and
  move each clone by its centre's displacement. Its displacement matched the scene's deformer within ~10 % on the deformed mesh.
- Deformers stack top to bottom among siblings: the follow only matches when the followed deformer is the LAST one on the mesh;
  with another point deformer after it (e.g. a Shader effector in Point mode), the mesh motion near a clone differs from the
  deformer's own field.
- A deformer one hierarchy level up also deforms hidden "Clone to" objects, so the clones' base positions move too: the same
  deformer then acts twice on the clones.

## Deformers on splines (verified C4D 2027.0, Windows, Dec 2026)
- **Where the result is**: a deformed spline keeps its own points; the deformed points sit on its line cache,
  `spline.GetCache().GetDeformCache()` (a LineObject). `spline.GetDeformCache()` stays None, so a check that reads it
  wrongly reports "not deformed". The same holds for splines inside a Python Generator's cache, with the deformer either
  under the generator or beside it under a shared null.
- **Displacer**: Direction *Vertex normal* moves nothing (splines have no normals). *Planar* pushes along the
  deformer's **local X**, so Bank +90° (`SetRelRot(Vector(0, 0, pi/2))`) pushes straight up. The height comes from the
  **Shading** shader (e.g. a Noise shader with `SLA_NOISE_SPACE_WORLD`; `SLA_NOISE_LOW_CLIP` / `HIGH_CLIP` stretch it to
  0..1). The **Fields list only masks** that shader: fields alone with no shader moved nothing (plane test too), and a Box
  field masked the push to its inside. An inverted mask (box remap Min 1 / Max 0.2, Contour Quadratic for a smooth outer
  edge) keeps lines low under an object and lets them rise elsewhere. Displacement is evaluated on the line points, so
  the spline's Interpolation / Max Length set its resolution.
- **Plain effector as a point deformer** (`5201` Deformation = 2 Point, P active with an offset, a field in `FIELDS`)
  also moves spline points by the field's value.
- Effectors and fields made with `c4d.BaseObject()` need `op.Message(c4d.MSG_MENUPREPARE, doc)` right after inserting,
  before setting parameters, or (the Maxon adapter warns) they are inert after the file is saved and reopened, i.e. in
  Commandline / Render Queue renders.
- **Dots that ride on generated lines through a morph** (verified 2027.0, 9 Dec 2026): split the line generator's code
  into `gather()` (reads its controls, returns them plus its cache key) and `compute()` (per-line points, None for a line
  that has left). A second Python Generator beside it under the same null links it, `exec`s its OPYTHON_CODE into a
  namespace (set `ns["op"]` = the line generator, `ns["doc"]`), calls both, and pins each dot to a seeded line + spot +
  offset. The shared Displacer deforms both caches, so dots stayed a median 0.9 cm (their offset) from the deformed
  lines before the morph and 1.4 cm after it. Dots = 2-point segments, RS Capsules (`9000` 34, `9005` 2 Adaptive).
- **User-data names must be unique per object**: a group "Dots" and a count "Dots" made a name-based `ud()` lookup hit
  the group first, whose value read raises, so the generator silently used its fallback; setting it from a script
  raised "Parameter value not accessible". Name groups and fields differently.
- **The Maxon adapter's loop guard reaches into generators** (verified 2027.0, adapter 1.0.0.26, 9 Dec 2026): `exec_python`
  counts loop iterations (budget 10 M) in everything that runs during the call, including Python Generators that
  `doc.ExecutePasses` rebuilds; a heavy pass (12 frames of ~400 lines × 400 points) raised `LoopBudgetExceeded` inside a
  generator, which then showed red. Worse, a generator that `compile`s / `exec`s another generator's code and caches the
  namespace cached a copy instrumented by the guard: it kept failing in the GUI after the call ended (Commandline renders of
  a saved copy were fine). Fix: key such caches on `id(compile)` too and reload the generator's code (assigning
  OPYTHON_CODE resets its module state); for heavy passes pass `max_iterations: 0` or measure from Commandline/c4dpy.
