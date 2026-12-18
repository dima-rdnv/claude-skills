# A field of rendered elements as 3D sprites with a camera pull-back (verified AE 2027, 32 bpc OCIO project, Dec 2026)

Use when one rendered element (a burning droplet, a particle, a cell) has to become a field of many copies at different stages,
in a continuous camera move, without a new 3D render. Built from a script, about 190 layers; the look held up at 4K.

## Build
- **Sprite comp:** the rendered RGBA sequence (premultiplied EXR) in a comp of its own size, frame 0 = the first source frame.
  If the render's framing cuts the element (flames past the top/bottom edge), add a rectangle mask inset from the cut edges
  with a feather only along that axis (`ADBE Mask Feather` = [0, 180]); the feather is centred on the path, so inset by half.
- **Field comp:** a one-node camera (`addCamera`, then `autoOrient = AutoOrientType.NO_AUTO_ORIENT`, which looks along +z),
  zoom set on `ADBE Camera Options Group` › `ADBE Camera Zoom`, and position keyed every frame with `setValuesAtTimes` from a
  precomputed table. A layer at z 0 and scale S with the camera at distance = zoom shows exactly as a 2D layer at scale S. So the
  hero element starts framed like the original shot, and a log-distance curve (ease in, then constant relative speed) reads as
  a smooth pull-back.
- **Each copy:** `layers.add(spriteComp)`, `threeDLayer = true`, then `timeRemapEnabled = true`. Write your keys with
  `setValueAtTime`, then remove every key that is not yours; enabling time remap adds keys at 0 and at the source end. Set all
  keys to LINEAR. Use holds (two keys with the same value) for "not started yet". Set `outPoint` then `inPoint`, and read both back.
  Copies only translate along x/y/z, so with a camera that doesn't rotate they always face the lens; add random Z rotation and
  `scale.x < 0` flips for variety.
- Two remap keys that round into the same frame merge into one; harmless, but a key-count check flags it.
- Layout and timing go in a script outside AE (JSON). Typical timing rules: positions outside the opening frame, and a frustum test
  per frame to find when each copy enters. Start each copy's stage relative to its entry time, so most copies are mid-action when
  they appear and some finish (disappear) during the shot. Print visible/active counts over time to tune density before building.

## Blur on HDR sprites: use Gaussian Blur (Legacy)
- In a 32 bpc project, **"Gaussian Blur" (`ADBE Gaussian Blur 2`) broke premultiplied HDR sprites** (values up to ~26, alpha ≤ 1):
  holes in a burning shell filled in white and the edges got cyan / dark-blue fringes. The source had no negative values and no
  zero-alpha emission. **"Gaussian Blur (Legacy)" (`ADBE Gaussian Blur`, still in AE 2027) blurred the same layers cleanly.** A
  Fast Box Blur test (`ADBE Box Blur2`, property 1 driven by an expression, 3 iterations) barely blurred; cause not checked.
- Focus-like blur by screen position: an expression on the blur amount, e.g. `p = toComp(anchorPoint)`,
  `q = toComp(anchorPoint + [100,0,0])`, screen scale `k = |q − p| / 100`, normalised distance from the comp centre → 0 inside
  ~60 %, rising to N px at the corners, divided by `k` (the effect works in layer pixels). On a 3D layer `toComp` gives the projected
  screen position.

## Speed
- Every sprite layer decodes its own source frame. With 186 layers on a 1920×1080 32-bit float EXR, the field took ~10 s per 4K
  frame. Tiered sprites fixed it. Make 960 and 480 px half-float copies (premultiplied RGBA resized with area filtering, so no
  fringes). Build one sprite comp per tier with the mask scaled. Give each layer the smallest tier that is upscaled ≤ 1.25× at its
  largest on-screen size, using width = source width × |scale| / 100 × zoom / (z − camera z) at its in point. Then
  `replaceSource`, set `anchorPoint` to the new comp centre and multiply the scale by the tier factor. Result: 160 of 186 at
  480 px, 19 at 960, 7 at full res, pixel-identical to the eye at 1:1 (mean 0.35 / 255). Single check frames dropped from ~10 to
  ~4–5 s, and a 1230-frame 4K aerender tail that held the 648-frame field took 12 min.
- Copy the colour interpretation of the original footage item to the new tiers: Remember / Apply Interpretation (see SKILL.md),
  then re-set `conformFrameRate` and `alphaMode`.

## aerender
- Re-rendering only the changed tail and splicing it onto the previous full render works when nothing before the cut changed:
  `ffmpeg -i old.mp4 -i tail_4K.mp4 -filter_complex "[0:v]trim=end_frame=N,setpts=PTS-STARTPTS[a];[1:v]scale=1920:1080:flags=lanczos,setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0,format=yuv420p[v]" -map "[v]" -map 0:a …`
  (render the tail from a cut point a few seconds before the first change; check frames on both sides of the splice).
- `-s 5487 -e 5547 -i 60` (two frames 60 apart) rendered nothing: the log stopped at "Adding specified comp to Render Queue",
  exit 0. Eleven frames with `-i 60` worked; single frames (`-s f -e f`) work.
