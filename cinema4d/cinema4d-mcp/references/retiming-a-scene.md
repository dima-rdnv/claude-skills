# Retiming a finished C4D animation to a new voice-over, without re-simulating (verified C4D 2027.0 + Redshift, Windows, Dec 2026)

A shot built from caches (VDB fire/smoke in RS Volumes, Alembic meshes) plus keyframes had to play at a new pace:
new doc frame N shows old frame F(N). Everything below was done in c4dpy on a Save-As copy and checked per frame.

## The curve
- Monotone cubic through the beats (`scipy.interpolate.PchipInterpolator`, or `CubicHermiteSpline` with chosen slopes when
  PCHIP dips). Print the speed F'(N) per second of the shot.
- **Cached volumes and meshes can only show whole frames** (round(F)). Where the speed drops below 1, a frame repeats and fire
  visibly stutters. Keep F' >= 1 wherever caches play; put slow-downs where only keyframes move (those are sampled at the
  fractional F and stay smooth). If two beats force a slow cached stretch, drive the event in that stretch with its own keys in
  new time instead of through the remap.
- PCHIP between secant speeds 1.26 and 2.7 reached 3.07 inside a segment and 1.02 at its slowest: check min / max, not only
  the knots.

## Keep the old setup working
- Clone the animated objects into a new group per shot (group hidden in Main and in every existing take, shown by the shot's
  take) and retime only the clones; the original takes / stills keep their timing.
- **One `AliasTrans` cannot clone the same source twice**: the second `src.GetClone(COPYFLAGS_NONE, trans)` returned the
  first copy (both Python wrappers named by the last `SetName`; the second `InsertObject` moved that one object). Clone repeated
  sources (two shots' copies of one volume, two cameras) with a plain `GetClone()`.
- Heavy static children (a 1.9 M-poly baked hierarchy, 145 MB per copy in the file): delete them from the clone and use
  **render instances** (`Oinstance`, `INSTANCEOBJECT_RENDERINSTANCE_MODE = 1`, `SetMl(ref.GetMl())`) under the clone. They
  rendered while the reference sat under a hidden parent, once the take set the reference's OWN render/editor visibility to
  default (2); with its own flag off (1) nothing rendered. Scale keys on the instance work (grow / shrink).

## Keyframes
- Per track: `vals = [tr.GetValue(doc, c4d.BaseTime(F[N] / fps), fps) for N in shot]`, write linear keys only for the frames
  whose F lies inside the old key range (plus one each side); outside, the boundary value holds.
- **LONG / BOOL tracks (visibility) hold GeData keys**: `CKey.GetValue()` reads 0.0 there and `SetValue` is ignored (the
  object stayed visible). Read `key.GetGeData()`, write `key.SetGeData(curve, 1)` (1 off, 2 default, 0 on), step interpolation.

## Alembic generators
- Key the generator's **Offset (1005, BaseTime)** per new frame: `Offset(N) = N - round(F(N)) + original_offset` (the cache
  plays local time doc - Offset; see `cinema4d-alembic`). **Write BaseTime GeData keys**:
  `key.SetGeData(curve, c4d.BaseTime(seconds))`, step interpolation. Float keys (`SetValue(seconds)`) evaluated in the track
  (`tr.GetValue` gave the seconds) but the parameter stayed at its old value - the cache never moved.
- Check: point count + point sum of the clone at N equal the original's at round(F(N)) (5/5 frames per shot, two Alembics).
  Mode (1032) is Play / Loop / Ping Pong; the "Frame" field (1031) is a read-out.

## RS Volume sequences
- One hard-link folder per shot: `name.<N>.vdb` -> old `name.<round(F(N))>.vdb` (clamped to the old first file the volume
  object started at), then the volume reads the folder with start / end = the new range and offset = -start
  (`cinema4d-redshift/references/volumes.md`). No extra disk; `os.path.samefile` to re-check an existing link.

## Cuts that become continuous
- A swap the old edit hid behind a cut (liquid sphere -> crust mesh at one frame) popped in one continuous shot. Dissolve it:
  clone the crust material, wire `rscolormix` (input1 black, input2 white) into `opacity_color` and key its `mixamount` 0 -> 1
  over ~20-30 frames on the node's own BaseList2D (`nimbus.FindOrCreateCorrespondingBaseList(node.GetPath())`,
  `nimbus.GetDescID(port.GetPath())`, see `cinema4d-redshift/references/fields-in-materials.md`); show the crust from the start
  of the fade, shrink the sphere inside it over the same frames (to the crust's minimum radius) and hide it after. The meshes
  held their first sample before their range, so the fade could start before the crust's first cached frame. Rendered: reads as
  a crust forming over the liquid.

## Rendering the retimed shot
- Doc frames = new frames, so Commandline `-frame a b` and the file numbers are the edit's frames.
- Redshift cost was in the refractive mesh with volumes inside, not in sampling: unified threshold 0.05 -> 0.1 / max 32 -> 16
  / brute-force rays 256 -> 64 changed a soot frame only 21.8 -> 20.4 s (same look after OIDN); refraction trace depth
  5 -> 3 took a refractive crust frame from 34 to 18 s at 1920 x 1080, with fewer cracks visible through the back; depth 4 gave
  the depth-5 image (mean linear diff 0.0001-0.0015) at 30 s there and 13.7 s on the soot frame. Measure depth 4 before 3.
- A resumable chunk runner that treats small EXRs as failed must allow empty frames: a 1920 x 1080 RGBA float EXR of an empty
  end-of-shot frame was ~80 KB, and a 1 MB threshold re-rendered 19 valid frames one by one (a full scene load each).
- A 340 MB scene took 35 s to load per Commandline run, the same scene with an 800-object hierarchy behind render instances
  2.7 min: render in chunks of ~80 frames, not frame by frame.
