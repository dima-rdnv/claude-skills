# Cleaning up and animating a Figma HUD imported with Overlord (verified AE 26.5, Windows, 6 Nov 2026)

## What the import looks like
- Each Figma frame/group becomes a **guide shape layer** used only as a parent; the board's root group
  sits at the comp centre with scale 200 % when the comp is 2× the Figma frame. Children keep Figma
  units in their parent's space. Names repeat ("micro", "( )", "Image", "Caption") — rename by text
  content / parent, not by index.
- Image fills arrive as PNG footage (in an `Overlord/` folder) with a child rectangle shape as alpha
  track matte (`<name>_mask`, off). They come in **Normal**; a Figma image that read as blended needed
  `BlendingMode.SCREEN`. A FILL-cropped image can arrive fitted instead (box not covered): set
  scale `s = max(boxW/srcW, boxH/srcH)·100` and its matte child to `10000/s`.
- **Open L-paths each followed by Merge Paths** (corner brackets, reticles) render as closed triangles.
  Disabling the `ADBE Vector Filter - Merge` entries restored the L shapes.
- **Rotated text lands far off** (here 1100–3000 px, incl. a ±1.6° one); unrotated text was exact.

## Putting labels back where Figma has them
- Measure comp-space bounds without touching the layer: add a Point Control, re-fetch it by
  `propertyIndex`, expression `var r = sourceRectAtTime(t, false); toComp([r.left, r.top])` (and the
  opposite corner), read `valueAtTime(t, false)`, remove it. A script that throws between add and
  remove leaves the effect behind — clean it up in the next run.
- Move by the centre difference ÷ parent scale (0.5 under a 200 % root), re-measure, repeat ≤ 3×:
  error 0 px.
- Figma MCP `get_metadata` for a **rotated** node: `width/height` are the axis-aligned box, but `x/y`
  is the node's own origin (its rotated top-left corner), not the box corner. Centre = `(x, y) +
  R(θ)·(w/2, h/2)` with θ = AE rotation (clockwise, y down) and w, h the unrotated size, solved from
  the box: `W = w|cos| + h|sin|, H = w|sin| + h|cos|` (±90°: w = H, h = W). Using the box centre
  instead left them 10–45 Figma px off.

## Precomposing parts (box + label) without moving them
- `comp.layers.precompose(indices, name, true)` keeps parenting and track mattes when parents and
  mattes are in the selection. For a parent outside the selection, first `layer.parent = null`: AE
  keeps the layer where it is (measured drift 0). The new comp has the old comp's size.
- Crop: set `nc.width/height`, shift the unparented layers by `−x0, −y0`, then on the precomp layer
  anchor `[W/2, H/2]`, position `[x0 + W/2, y0 + H/2]` — box corners identical before/after.
- Expressions that read `thisComp.layer("HUD Controls")` break inside the new comp: replace with
  `comp("<parent comp>").layer("HUD Controls")` (precomp time = parent time with startTime 0).
  Even when the replacement runs in the same script, AE's banner kept "expression errors: 1 of 3"
  (one per new precomp) while every expression evaluated fine at every frame from script.
  Re-applying them (`q.expression = ""; q.expression = ex;`) cleared the banner.
- Screen-blended layers inside a precomp only blend with what is inside it; set the precomp layer to
  Screen too so dark feed pixels don't cover what's behind.

## Build-on rig that stays editable
- One null "HUD Controls" (Build Start (s), Build Speed, Data Flow, Flow Speed, Idle Motion); every
  property expression starts with `t = (time − Build Start)·Build Speed` and carries its own delay
  and duration as constants, so the whole build retimes from two sliders. 266 expressions on ~180
  layers evaluated without errors and AE stayed responsive.
- Draw-on: `L.property("ADBE Root Vectors Group").addProperty("ADBE Vector Filter - Trim")` at the root
  (applies to all groups above it); expression on Trim End (or Trim Start 100→0 to draw from the end).
- Type-on: add `"ADBE Text Animator"`, re-fetch by index, add `"ADBE Text Opacity"` (set 0), add a
  `"ADBE Text Selector"` if the animator has none, expression on `"ADBE Text Percent Start"` 0→100.
- Decode/scramble: a Source Text expression using `String(value)` returns the layer's text in 26.5
  (line breaks kept, style kept); build the string with charAt/indexOf — no regex, no backslashes
  (the bridge mangles them). Check with `sourceText.valueAtTime(t, false).text`.
- Packets travelling along a line: `duplicate()` the line **before** adding its build expressions,
  thicker round-capped stroke, Trim Start/End = a 9 % window sliding with `(t − T0)/period + phase`.
- Rotating an arc around another element: set its anchor to `anchor + (pivot − position)` and its
  position to the pivot (same parent, scale 100) — the render doesn't change. For a pivot given in
  comp space use `fromComp([x, y])` (via the Point Control probe) as the new anchor and move the
  position by `R(rotation)·S·Δanchor` — also exact for layers that are rotated in the design.
  A marker "orbiting" along a Figma arc: circle centre from three `toComp(path.pointOnPath(u))`
  points (circumcentre; deviation at u = .25/.75 was 0), then rotate the marker about it.

## Idle-only HUD (no build-on) that stays alive
- Ticking readouts: a Source Text expression that finds a number token in `String(value)` and
  replaces it with `base ± n·step`, padded to the token length, changing every P seconds.
  **`seedRandom(seed, true)` does not sync across layers**: AE mixes the layer and property in, so
  two labels showing the same reading (e.g. "HDG 278" in a caption and in a micro label) drifted
  apart. A hash instead, `x = Math.sin((seed·1013 + floor(T/P))·12.9898)·43758.5453; r = x − floor(x)`,
  gave identical values on every layer.
- Eased step rotations read as HUD-like: `k = floor(x/P); f = x − k·P; e = f < d ? ease(f, 0, d, 0, 1) : 1;
  value + 45·(k + e − 1)` (the −1 makes frame 0 the design pose); 45° for square reticles, 120° for
  a triad. Plus scanner sweeps (`sin`), a slow orbit of ±3°, packets, pulses, occasional blinks — one
  "Motion Speed" slider scales T = time·speed for all of them.

## Flattening an import into cropped nested comps (verified AE 26, 10 Dec 2026, 153 layers -> 10 precomps)
- Rename the generic leaves first, while the parent links still say what belongs together. Overlord makes a data row a
  guide group > (stroke shape, guide group > `Label`, `Value`), so name them `<label text> | label / value / line`.
- Per block: set the block's top layers' `parent = null` (AE keeps the world transform; the ×2 root's scale is baked in as
  200 %), `precompose(top + descendant indices, name, true)`. Inside the new comp, `parent = null` on every layer, then
  remove the guide layers. Then crop: `nc.width/height` = the block's box, shift every layer by −(x0, y0), and on the
  precomp layer set anchor [w/2, h/2] and position [x0 + w/2, y0 + h/2]. Box = the Figma frame bounds ×2 plus a margin.
- For anything that will be tracked (a reticle, a tag), crop the box centred on its crosshair, so the precomp layer's
  anchor is the crosshair and its position can simply be the track point.
- Removing the Overlord root guides (`NULL`, `Data overlay`) last is safe once every child is unparented.
- A script that throws midway keeps the blocks it already nested (one undo step for all of it): list the comp and
  continue with the rest instead of rerunning.

## HUD that follows rendered objects, frame by frame
- Bake the objects' screen positions per render frame outside AE (e.g. from the 3D scene), then drive each precomp
  layer's position with an expression holding the arrays:
  `var o = thisComp.layer('CONTROLS').effect('Frame Offset')('Slider'); var f = Math.max(0, Math.min(N-1, Math.round(time*fps + o))); [X[f], Y[f]]`.
  300 frames × 2 arrays of 2-decimal numbers per layer evaluated without errors and AE stayed responsive. One
  Frame Offset slider on a CONTROLS shape layer retimes everything if the render is moved.
- Live readouts the same way: arrays of real values per frame in Source Text expressions (`th()` thousands spaces,
  `String.fromCharCode(176)` for °, since the bridge mangles backslashes). Patch only the changing part of fixed-format
  text with `newPart + String(value).substr(k)`. Nested comps read the slider through `comp('<parent>').layer('CONTROLS')`.
- A leader line from a moving reticle to a fixed panel: a shape layer with anchor, position = 0 and scale 100 (so its
  path is in comp space), with `createPath([start, elbow, end], [], [], false)` computed from the reticle's position.
  When moving it off a ×2 parent, multiply its stroke width by the old scale.
- Check against the render: render the HUD comp alone with aerender (TIFF with alpha) and take the alpha centroid around
  each track point. Compare it with the bright centroid at the same spot in the render. Crosshairs and beads agreed
  within 0.4 px over the shot; one 1.8 px outlier was a line next to the bead pulling its centroid.
- aerender `-comp` with a non-ASCII name (`·`) works when the shell passes UTF-8 bytes (`printf 'A Â· B'`).

