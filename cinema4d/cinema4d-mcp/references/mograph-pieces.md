# Loose pieces of a mesh as MoGraph clones, visibility by fields (verified 2027.0, macOS)

Task: a scene of merged meshes (each holding thousands of loose pieces) should have every piece
driven by fields. Splitting into separate objects under a Cloner means tens of thousands of objects;
the **Fracture object in Explode Segments mode** does the split itself and stays one object per mesh.

- Count the pieces first: union-find over `GetAllPolygons()` point indices (31,715 pieces in 53 meshes,
  ~1M polygons, took 1.5 s inside `exec_python`).
- Wrap each mesh: `fr = c4d.BaseObject(c4d.Omgfracture)` (not `Ofracture`),
  `fr[c4d.MGFRACTUREOBJECT_MODE] = c4d.MGFRACTUREOBJECT_MODE_EXPLODE`, insert it where the mesh was
  (`parent=op.GetUp(), pred=op.GetPred()`), then the mesh under it. Each clone's matrix sits at its
  piece's centre; the pieces keep the mesh's Material and Phong tags (seen in `fr.GetCache()`).
- One Plain effector shared by every Fracture: `ID_MG_BASEEFFECTOR_POSITION_ACTIVE = False`,
  `ID_MG_BASEEFFECTOR_VISIBILITY = True`, a `FieldList` with a `FieldLayer(c4d.FLfield)` linking the
  field object, the effector in each `ID_MG_MOTIONGENERATOR_EFFECTORLIST` (InExcludeData, flag 1).
- **Send `eff.Message(c4d.MSG_MENUPREPARE, doc)` right after `c4d.BaseObject(c4d.Omgplain)`, before
  setting parameters.** Without it the 2027 adapter warns that the effector's field state was never
  initialised and it goes inert after save + load (Render Queue renders a saved copy). With it, a
  saved and reloaded test kept its hidden clones.
- Linear field (`c4d.Flinear`): Direction is param `1005` (0 +X, 1 −X, 2 +Y, 3 −Y …), default **+X**,
  so moving it in Y does nothing until the direction is set. With direction −Y and the effector's
  Visibility on, pieces whose centre is below the field show and pieces above it hide: raising the
  field reveals a stack bottom to top. Each piece flips at the field's plane.
- Check by numbers: after `ExecutePasses`, `mograph.GeGetMoData(fr).GetArray(c4d.MODATA_FLAGS)` and
  count `& c4d.MOGENFLAG_CLONE_ON`, at several field positions; restore the field position after.

## Rebuilt as instances (verified 2027.0, macOS)
Fracture copies geometry per piece. To instance: group pieces by exact shape (key = sorted polygons as
point offsets from the piece's bbox centre on a 0.001 cm grid), one prototype per shape (centred,
Material + Phong tags copied), most-used first. 31,715 pieces → 1,556 prototypes, 800,913 → 45,020
stored polygons. Lines with rounded ends can't be one stretched box: the caps would stretch.
- One Cloner per mesh: Object mode (`MG_POLY_MODE_` = `MG_POLY_MODE_VERTEX`, `MG_OBJECT_ALIGN` off,
  Iterate), Instance Mode param `1025` = 2 (Multi-Instance), `MG_OBJECT_LINK` = a points-only
  `PolygonObject(n, 0)` of piece centres (hidden with `c4d.MODE_OFF`; it still distributes).
- No native per-clone child pick from data, so the cloud carries a vertex map "shape" = (k+0.5)/n and
  one shared Python effector (`c4d.Omgpython`, `OEPYTHON_MODE_FULLCONTROL`, code in `OEPYTHON_STRING`)
  copies it: `md.SetArray(c4d.MODATA_CLONE, gen[c4d.MG_OBJECT_LINK].GetTag(c4d.Tvertexmap).GetAllHighlevelData(), False)`.
  The cloner maps clone value v to child int(v·n). First in the effector list, Visibility after it.
  Verified per clone (positions exact, every prototype right), after save + load, and in the viewport.
- Insert children with `doc.InsertObject(child, parent=cloner, pred=prev)` after the cloner is in the doc.
- 2027 adapter: `exec_python` stops a script past 10M loop iterations (`LoopBudgetExceeded`), leaving
  earlier edits in place — pass `max_iterations` for big geometry jobs and write scripts that can resume.
- Comparing shapes on a rounding grid can flag identical pieces (507 vs 508); measure the point gap.

## A fixed build order from a Python effector (verified 2027.0, macOS)
A Full Control Python effector, last in every Cloner's list, hides clones by a fixed order: user
data Build (percent, 0..1), Order in a layer (cycle), Layer overlap. Layers = Cloners whose
effector list holds this effector, in Object Manager order (`ie.ObjectFromIndex(doc, i) == op`;
use `==` on wrapped objects). Piece order is sorted from the Cloner's point cloud (modelled
centres), cached in a module global keyed by `gen.GetGUID()`, count, mode and the cloud's
`GetDirty(c4d.DIRTYFLAGS_DATA)`. It only clears `MOGENFLAG_CLONE_ON`, so it combines with other
hiding effectors. User data read by name with `op.GetUserDataContainer()`. 53 Cloners, 31,715
clones: 56–141 ms per evaluation; counts matched the formula at every Build value tested, and
user data and code survived save + load. Equal time per layer means sparse top layers take half the
slider — offer time by piece count if that matters.
- Box field (`c4d.Fbox`) on the Plain Visibility effector: Size (param `1000`) is a **half** size
  (100 spans ±100 cm). Inner Offset (`1005007`) defaults to 50 %, so with the 50 % visibility threshold
  the region shrinks to ~¾ of the box; set it to 1.0 for a hard edge (a clone shows when its centre is
  inside — 8,878 of 8,878 matched). Invert (`1005014`) hides the inside instead. `FieldList.InsertLayer`
  puts the new layer on top (Normal blend overrides what's below); switch a layer off with
  `L.SetLayerFlags(L.GetLayerFlags() | c4d.FIELDLAYER_FLAG_SKIP)` on a copy of `eff[c4d.FIELDS]`, then
  assign it back. The visibility effector and a hide-only Python effector combine as AND.
- Capping open prototypes (verified 2027.0): boundary edges = edges used by one polygon, chained
  along their direction in that polygon into loops. One centre point per loop and a triangle fan
  that runs each boundary edge backwards keeps the cap's winding consistent with the sides. Check
  each fan triangle's normal against the cap's outward axis, dry-run on `GetClone()` copies, then
  `ResizeObject` + `SetPoint/SetPolygon` + `MSG_UPDATE` with `add_undo_change` first. Editing one
  prototype updates every Multi-Instance clone of it. Loops whose corners come in coincident pairs
  are zero-width unwelded seams, not holes — leave them.

## Clones that grow out of each other from a centre: a Python Effector (verified C4D 2027.0 + Redshift, 8 Dec 2026)
- The user's brief: dies of a wafer appear generation by generation from the centre, each new generation on top of
  the previous one, sliding out to its own die while fading in, full at frame 160; then fading out from the centre,
  staggered, gone at 240. C4D has no native piece for "start on your parent and slide out", so: a copy of the Grid
  cloner (17 × 17, 40 cm pitch, Multi-Instance `[1025] = 2`) plus a **Python Effector** (`c4d.BaseObject(1025800)`,
  `MSG_MENUPREPARE`, `[1102] = 1` Full Control, `[1104] = True` Time Dependent, code in `[c4d.OEPYTHON_STRING]`) with
  its timing as user data ("Wafer growth": Wafer radius, Grow end, Fade-out start / end, Fade length, Fade curve).
  The code is `scripts/c4d_wafer_growth_effector.py`.
- In the effector: dies whose square lies fully inside the wafer radius are kept; parent = the nearest die one ring
  in. **Ring shape**: Round = distance to the centre die in pitches, rounded (a disc grows, but a die sitting
  diagonally inward belongs to the next ring); Square = the larger of the two grid offsets (every die touches the ring
  inside it: closed square rings, cut by the wafer's edge). Each ring gets an equal slice of 0–Grow end: it appears on
  its parents and eases out (`smoothstep`) while it fades in; the fade-out gives each ring its own slice of the
  fade-out window (Fade length 0). The fade goes out as `MODATA_COLOR`, and the material multiplies its opacity by a
  Color User Data `RSMGColor` (default white). 185 of 289 dies on a 330 cm wafer, 9 round or 8 square rings.
- **Hide clones by scaling them (1/1000) with colour 0, not by clearing `MOGENFLAG_CLONE_ON`**: Redshift reads
  `RSMGColor` by clone index while switched-off clones drop out of the instance list, so every colour after a hidden
  clone lands on the wrong die. The user saw it as gaps, and a far top view showed rows going dark even at the frame
  where every die was opaque.
- **Instance Mode must be Instance (`[1025] = 0`) when an effector animates the clone colour**: with Render Instance
  or Multi-Instance, Commandline kept the first rendered frame's colours for the rest of a sequence (frames 100 and 160
  rendered alike; a run from frame 0 stayed black), while frame 160 rendered alone was right. A changing clone count
  (clones switched off) forces a fresh export, which is why the first version animated at all.
- **Growth curve** ("first steps slow and gentle, later rings fast"): ring slots shrink geometrically, slot_g = first ·
  r^g with r = (1 / curve)^(1 / (n − 1)) and first = Grow end · (1 − r) / (1 − r^n), so the control reads as "the first
  ring takes this many times longer than the last" (1 = even; 4 gave 32 → 8 frames over 9 rings ending at 160) and
  the last ring still lands on Grow end. Each ring's slide and fade-in run over its own slot.
- **Start size** (a die "grows a bit in the floor plane while it animates to its position"): the effector scales the
  clone matrix's v1 and v2 (the cloner's floor plane; v3, the beam, keeps its length) from Start size to 1 with the
  slide's progress. A clone scales about its own origin, and the beam's profile Rectangle sat 82.5 cm off it inside the
  Extrude, so it would have drifted while growing: zero the profile's offset and move the cloner by the same world
  vector (`cloner.Mg.MulV(extrude.Ml.MulV(rect.Ml.off))`). Checked by the centres of the full-size dies at one frame,
  identical before and after (bounds that include clones scaled to 1/1000 are useless: their offset shrinks too).
- **Start height** ("the new copies start high and end on the level"): a die born on its parent sat with its caps
  coplanar with the parent's while both were half transparent, and the render flickered there. The effector lifts
  each new die along its clone's v3 (the beam) by Start height · (1 − u), u the slide's eased progress, so it
  appears 300 cm up and lands on the level; caps are never coplanar. A test render of frames 100–104 came out clean.
- A test take must hang under the take that shows the object: the user's Main take had started hiding the AI group, so
  scratch takes under Main rendered black; under the "AI" take they showed it.
- **Rebuilding user-data controls keeps every value the user set.** A migration that reset values equal to an old
  default overwrote a Fade curve the user had deliberately set back to that value. Migrate once, then never again.
- **Judge a clone layout from far above on a long lens** (60,000 cm up, 900 mm): from 9,000 cm the 33 m beams streaked
  into a pinwheel and hid both faults above.
- **`md.SetArray(id, arr, True)` changed nothing**: the third argument blends the new values by the effector's
  field weights, which are 0 when its Fields list is empty. Pass `op[c4d.FIELDS].HasContent()` as Maxon's template
  does.
- **Debugging an effector from MCP:** its console output is not visible, so wrap `main` in a version that writes the
  traceback, or the values it computed, to a file, run `ExecutePasses` on a document clone, and read the file.
- `GeGetMoData(cloner)` after `ExecutePasses` on a clone reads the effectors' result (visible flags, colours): a
  quick per-frame check before rendering.
- With emission 10 a die looks bright from a few per cent opacity, so the effector writes
  `opacity = (e^(k·a) − 1) / (e^k − 1)` (Fade curve k = 3; 6 left a sliding ring nearly invisible) instead of the fade progress a.

## Clones that ride on simulated particles by id: a Python effector reading per-frame matrices (verified C4D 2027.0 + Redshift, Dec 2026)
- Task: an RS proxy (a ~1.9 M poly molecule) inside every larger droplet of an Alembic particle spray, travelling, shrinking and
  tumbling with its droplet. A Cloner in Object mode on the Particle Group would need the importer to carry a per-particle
  rotation and has no per-id control, so the sim writes the clone matrices itself: one binary file, header `<4siiii`
  (magic, version, frames, doc frame of sample 0, max count), `frames + 1` int32 offsets, then 13 float32 per clone
  (particle id, v1, v2, v3 already scaled, offset) in C4D coordinates (mirror Houdini z: `v1' = F v1, v2' = F v2,
  v3' = -F v3, off' = F off`, `F = diag(1, 1, -1)` keeps it a proper rotation).
- Cloner: Linear mode, count = max count + 5 %, `MG_LINEAR_OBJECT_POSITION` 0, placed at the world origin; Python effector
  (`1025800`, `MSG_MENUPREPARE`, `[1102] = 1` Full Control, `[1104] = True` Time Dependent) with user data "Carrier file"
  (Filename) and a size multiplier. The code reads the file once into a module global keyed by (path, mtime, size),
  unpacks the current frame with `struct.unpack_from`, writes `MODATA_MATRIX` for clone i < count and shrinks the rest to
  1e-6 far away (constant clone count), `SetArray(..., op[c4d.FIELDS].HasContent())`.
- Verified in c4dpy on the take document at 3 frames: MoData offsets == file offsets (0 distance), file offsets == the
  Particle Group's particle with the same id (`GetParticleUniqueIdsR`, 0 distance), spare clones hidden.
- **Instance mode `[1025] = 0` with an RS proxy child stalled Commandline**: 1391 clones sat 15 min in the Redshift log's
  `Status: Extracting Geometry` with ~10 % of one core and slowly growing memory (likely each clone exported as its own proxy) —
  timeout. **Render Instance `[1025] = 1`** rendered the same frame in 12.5 s (960×540, ~70 s scene load). Use Render
  Instance (or Multi-Instance) for proxy clones; the Instance-mode rule above is only for effector-animated clone colours.
