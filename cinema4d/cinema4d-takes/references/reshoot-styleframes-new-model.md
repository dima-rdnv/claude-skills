# Re-shooting old styleframes with a new product model (verified C4D 2027.0, headless c4dpy + Commandline, Dec 2026)

Task shape: old stills (rendered from older scenes with an older model) are placed in layouts with fixed crops;
the new model lives in another, animated scene with its own lighting. New renders must drop into the same image slots.

## Read the old shots without opening the GUI
- Per take: `t.GetEffectiveCamera(td)[0]` gives the camera, but the take document from `td.TakeToDocument(t)` holds
  copies: find the camera there by its full path (names repeat across shot groups, e.g. "2" for a group and a camera).
- Camera relative to the model = `inv(Instance.Mg) * Camera.Mg`. An Instance object replaces the master's own matrix,
  so measure the model's bounding box in the master's local frame. Old styleframe scenes may model at 10x
  (bbox 360 instead of 36 cm): divide positions by 10, keep focal and sensor.
- Old render settings tell the output size and format (e.g. 2400x1800 and 3840x3840 PNG with alpha); render the new
  images at the same size and aspect so an image fill swapped in a layout keeps its crop.

## Map the old camera onto the new model
- Bodies: translate by the difference of bounding-box centres (compare part bboxes first: front/back and up axes,
  where the handle and wheels sit).
- A sub-part both models share (same point count, e.g. a lock with 663,568 points) gives an exact frame even when it moved
  to another face: write the 3x3 that maps the old part's axes to the new part's axes (check that det = +1; a mirror
  means the third axis must flip), then `C_new = T(new_c) * R * T(-old_c) * C_old`. The part then lands at the same
  image position and size. Of the two candidate frames, render both: the one viewing the part with a lit neighbour beside
  it read better than the "correct" one.
- Features that moved (a centred logo instead of an off-centre one): project old anchors with the old camera
  (pinhole, horizontal gate 36 mm: `u = 0.5 + f/36 * x/z`, `v = 0.5 - f/36 * W/H * y/z`) and solve pan x/y, dolly and
  roll of the mapped camera so the new anchors project onto the same spots (`scipy.optimize.least_squares`, 4 params).

## Keep the new scene's hero lighting for every shot
- Close-ups: give each shot camera the HERO camera's orientation and place an Instance of the product so the camera sees
  it as the old camera saw the old model: `R_I = R_hero * inv(R_rel)`, instance centre at the hero subject's centre,
  camera `= I * C_rel`. Lights, dome and their targets stay untouched, so every close-up is lit like the hero shot.
- An Instance (mode 0) of a rigged product whose animated parent group is render-hidden in the take (901/902 = 1)
  renders fine, including its texture tags; hide the floor group in close-up takes.
- Shots where the product touches the floor need the real animated product at a chosen frame instead (camera relative to
  it); if the product lands at a different angle than in the old scene, the floor will not line up with the old
  layout - say so rather than forcing it.

## When the product lands in a different pose than in the old scene (product sinking into a soft floor)
- Copying the old camera relative to the product put the new floor at the wrong angle (a vertical band). Locking the floor's
  orientation in camera space instead forced a view of the product's BACK (it leant the other way). What the art director
  accepted: start from the new scene's hero camera (front, lit as approved), orbit it up a few degrees around the product
  so the floor reads as a surface, fit roll / pan / dolly to the old anchors (handle top, body centre, base), and then
  move the floor plane (take override of its position / rotation) into the old floor-to-product relation, so the floor
  meets the same corner at the old angle. The scene's Collision deformer re-folds it: no simulation.
- The Collision deformer scoops a pit around the whole collider, so from above nothing covers the buried part. For the
  "partly hidden by the fold" look, the product pass uses the undented floor as its holdout (deformer off in that take)
  and the floor pass keeps the dent. Raise the floor along its normal to bury more (1-2 cm steps matter).
- A satin floor with transmission showed the camera-invisible product through it (a ghost in the dent): in the floor
  pass set the product's RS Object tags to Visible in Refractions (2007) off as well as Primary (2000) off.
- Prop height: telescoping handles differ between models; change them with the rig's own controls (user data) per
  take rather than moving parts, and update the handle-top anchor of the fit to match.
- Python trap: a `walk(op)` helper that follows `GetNext()` also visits the op's siblings; `walk(group)` hit the floor's
  tags too (the floor went camera-invisible). Use `[group] + list(walk(group.GetDown()))`.

## A product reflection for a cut-out on a coloured layout background
- Asked for "a rendered reflection, properly composed, no white, the product standing on it": render the product on a
  black gloss floor (take: floor texture-tag material override) AND the same floor without the product (clean plate:
  product render visibility off). Difference matte on luminance: alpha = 1 - L(with) / L(plate), colour = (with -
  (1 - alpha) * plate) / alpha. The floor's own mirror image of the studio (near white) cancels out; what remains is the
  product's reflection and its contact shade. Fade it with distance below each column's own bottom edge (wheels and
  feet start their own reflection), counting only columns that reach the floor (side buckles end higher).
- Dead ends: a mirrored silhouette filled with floor pixels (read as a fake blob); Redshift matte with Reflection Scale
  (lost in straight-alpha PNG); lights' reflection contribution `[10034] = 0` (white gone, but the product's own reflection
  went black too).

## Workflow that kept iterations cheap
solve (numpy, writes camera matrices) -> c4dpy build (load the original, add cameras / instance / takes / render
settings, Save-As a new file) -> Commandline previews at ~420 px per take -> a side-by-side sheet with the old stills.
Each loop took ~5 min for six takes.
