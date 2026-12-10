# A Redshift camera with depth of field + textured planes from C4D as an AE 3D setup (verified AE 2026 + C4D 2027, Dec 2026)

Case: a C4D scene where the UI was rendered as textures on stacked planes (UI, frosted glass, diagram, grid) under an
animated Redshift camera with depth of field. The designer wanted the live AE UI comps in AE instead of the render
passes. Result: corners of the AE layers landed on the C4D projection to 0.000 px at six frames, and the defocus
matched the Redshift pass after calibration.

## Bake (headless, the user's file untouched)
- c4dpy `LoadDocument`, then per frame `SetTime` + `ExecutePasses(None, True, True, False, BUILDFLAGS_NONE)` twice (caches
  off: heavy generators don't rebuild). Read the camera's `GetMg()`, focal length (RS camera `[500]`), sensor size
  (`[7002]` Vector, mm), shift (`[7012]`), f-number (`[1201]`), DOF on (`[7900]`), focus object (`[1130]`) or distance
  (`[1010]`). With a focus object, use its distance projected on the camera's forward axis (that's AE's focus distance).
- Check the bank: the right vector's Y component stays 0 → an AE camera with Point of Interest reproduces it.
- Planes: `GetMg()`, `PRIM_PLANE_WIDTH/HEIGHT`, `PRIM_AXIS`, the texture tag projection (6 = UVW). Animated user data on a
  plane (e.g. an Opacity that fades a static texture) is a track: `tr.GetValue(doc, BaseTime(f, fps), fps)`; check
  whether the AE comp already animates the same thing before keying it again.

## Map to AE
- World scale: pick s (px per cm) so the AE comps sit at 100 % on their planes: s = comp width / plane width.
  Position = `[W/2 + x·s, H/2 − y·s, z·s]`. Camera: `addCamera`, position mapped, POI = position + forward·focus (Y
  negated by the mapping), zoom = W · focal / sensor width.
- A +Y plane (lying flat) → 3D layer with anchor at the comp centre, X Rotation **−90°**: the image top then points to
  +Z (far side) and image right to +X, matching C4D's UVs (probed with `toWorld` on a temp layer: +90° flips it).
- Prove it: a temp layer with Point Controls `thisComp.layer("…").toComp([x, y, 0])` for the four image corners,
  read with `valueAtTime`, against the C4D pinhole projection of the plane corners from the baked matrices.

## Depth of field: AE's aperture is not the physical opening
- Calibrated in a temp comp (sharp square at known distance, camera with known zoom / focus / aperture, 10–90 % edge
  width of the render): AE's blur follows the pinhole formula `A·zoom·|d − df| / (d·df)` in shape (linear in A, same
  depth dependence in front of and behind focus) but its 10–90 % edge is only **0.121** (iris Fast Rectangle) or
  **0.085** (iris Pentagon, `ADBE Iris Shape` = 4) of a disk blur of that diameter.
- Redshift is a thin lens: its blur is the pinhole value × `df / (df − f)` (1.2–1.4 for a 300 mm lens focused at 1–1.6 m).
- So key the aperture per frame: `A = (f / N)·s · df / (df − f) / k`, all lengths in cm, k = 0.085 for Pentagon
  (≈ 3,500–4,000 px here; the naive `(f / N)·s` gave a nearly sharp image). Focus distance = projected focus · s.
  Matched the Redshift pass by eye at an in-focus and a strongly defocused frame.

## Building it in the comp
- Display-referred UI comps go **above** an OCIO Display Transform adjustment layer that converts the linear EXR
  passes, or they get transformed twice. Switch off the passes they replace (the user's "old layers off").
- Fake frosted glass (the user's recipe): the glass-mask comp as a 3D layer on the glass plane, `enabled = false`, used
  as the luma matte (`setTrackMatte(mask, TrackMatteType.LUMA)`) of a full-frame **shape layer** set as adjustment
  layer with Gaussian Blur (25 px, repeat edge pixels), stacked under the UI and above the layers behind it. The 3D
  matte is rendered through the camera, so it lands on the glass plane.

## A mask comp duplicated from a UI comp
A mask copy that turns off every layer but the backgrounds loses the glass whenever the UI swaps to a background
layer that is off in the copy (here an "accent" bar state for 13 frames: the C4D glass vanished and the render looked
glitchy). Compare the mask's coverage per frame with the UI's alpha per frame; a mask at 0 while the UI is visible is
the bug. Fix the mask copy's visibility expression (show the shape in every state), then re-export the texture.
