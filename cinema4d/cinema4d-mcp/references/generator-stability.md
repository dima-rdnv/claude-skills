# Python Generators that pop at one frame (verified C4D 2027.0, Dec 2026)

Case: a line-field generator culled to an animated camera ("only lay out lines inside the camera's view band"), whose
lines morph into terrain contours, plus a second generator that pins ~3,000 dots to those lines (seeded: dot k →
line index i, fraction t along its points). The dots jumped at one frame (up to 1.7 m) and again later; the lines
looked fine.

## Causes found
- **Decisions re-made every frame on a moving layout.** "The K lines nearest the island get the contours" and "split
  the other lines south / north in proportion to the space either side" (`round(extra · south / (south + north))`)
  were recomputed each frame from a layout that follows the camera. Both tick over now and then: one line leaves the
  nearest set, or the split moves one line from north to south (which also redraws every bundle line from the RNG).
- **Attachments by sorted index.** The pinned dots used the line's index in depth order, so one extra line on the
  south side shifted every later line by one index: the dots hopped to the neighbouring contour, while the set of
  contours (the lines) looked identical.

## Fix pattern
- Decide such things once, at a reference time, and keep them by identity: here the morph's start (the first key
  where the "Transform" user data rises above 0, read from its CTrack curve). Carry a generation id through the
  layout (`ids = sorted(range(n), key=lambda i: lines[i])`) and map the reference choice to the current layout by id.
- Hand attached elements their parent elements in a fixed order (here the depth order at the reference time), not the
  current sort order. Choosing that order also keeps every frame before the first glitch identical to the old
  render, so only the frames after it need re-rendering.
- Evaluate an object's matrix at another time without touching the document time: rebuild the local matrices of the
  object and its parents from their position / rotation / scale CTracks (`tr.GetValue(doc, t, fps)` per component,
  then a temporary null with the same rotation order, frozen values and `SetRelPos/Rot/Scale` → `GetMl()`), multiply
  down the chain. Matched `GetMg()` exactly for a PSR-animated camera (no expressions or constraints in the chain).

## Finding and proving it headless
- In c4dpy, `exec` the generator's own `OPYTHON_CODE` into a namespace, set `op` / `doc`, then per frame
  `SetTime` + `ExecutePasses(None, True, True, False, …)` twice and call its functions (the dots generator's sampling
  replicated with the same seed). Per element: frame-to-frame distance. A pop = many elements moving far more than the
  normal per-frame motion (here > 5 dots over 10 cm, against 8 cm max for real motion).
- Run the old code (from the backup) and the new code side by side over the whole timeline: pops per version, and the
  frames where new ≠ old (to know which frames to re-render).
- Also print the frame where it happens one frame early: the user reported the frame where they *saw* it (the
  first frame showing the new state).

## Saving the scene from c4dpy afterwards
- `LoadDocument(OBJECTS | MATERIALS)`, replace the code, build once (`ExecutePasses` with caches) to see both
  generators produce output, `SaveDocument` to the same path (backup first, C4D closed).
- Deep-compare backup and result: takes, overrides, render data + video posts, layers, per-object tags / user data /
  tracks were identical. The file came out ~5 % smaller (the GUI's material previews and thumbnail are not written)
  and node materials' containers gained default entries; their Redshift node graphs (nodes, texture paths) were
  identical.
