# Displacement and tessellation in Redshift (verified C4D 2027.0, Windows, Commandline renders, 1 Dec 2026)

## The material side
- Swap a bump for displacement in a node material: `displacement` node (`com.redshift3d.redshift4c4d.nodes.core.displacement`),
  inputs `texmap` (the height map sampler's `outcolor`), `scale` (scene units), `map_encoding` (2, height field, default),
  `space_type`, `oldrange_min/max`, `newrange_min/max`; output `out` → the Output node's `displacement` port (the Output's
  inputs: `displacement`, `surface`, `rs_uv_context`, `contour`, `light`, `environment`, `volume`, `viewport`, `materialid`).
- Set `oldrange_min` to the height map's lowest level so the lowest features sit on the surface and `scale` is the relief
  from lowest to highest (a stepped die height map started at 0.278).
- Copy the old bump node's `widgetDataBlackBox` onto the new node, then remove the bump: it lands where the bump was.

## The object side: RS Object tag (1036222), Geometry tab
- `[5999]` Override (the Geometry tab), Displacement group: `[5014]` Mode (0 Off, 1 Render Settings, 2 On), `[5015]` Type
  (0 Vertex Displacement, 1 Texture Displacement), `[5016]` Bake Resolution (0 = 64 … 6 = 4096, 8 = 16384), `[5017]` Smart
  Bake, `[5009]` Displacement Scale, `[5018]` Auto Displacement Max, `[5008]` Displacement Max, `[5019]` Edge Handling,
  `[5020]` Auto Bump (0 Off, 1 Displacement Only, 2 On).
- Tessellation group: `[5000]` Enabled, `[5001]` Subdivision Rule (0 Catmull-Clark + Loop, 1 Catmull-Clark Only), `[5002]`
  Screen Space Adaptive, `[5003]` Smooth Subdivision (off keeps a flat slab flat), `[5011]` UV Smoothing (0 Disabled),
  `[5004]` Minimum Edge Length, `[5005]` Maximum Subdivisions, `[5006]` / `[5012]` / `[5013]` out-of-frustum settings.
- Render settings (RS videopost): `[5801]` Global Displacement, `[5509]` Tessellation, `[5510]` Displacement; on by default.

## Traps
- **MoGraph clones in Render Instance or Multi-Instance mode are never tessellated**: the RS log's `Unique triangles pre
  tessellation` and `post tessellation` were equal (80,482) whether the tag sat on the cloned die or on the Cloner. With
  `MGCLONER_VOLUMEINSTANCES_MODE` = 0 (Instance) the same 57 dies tessellated (953,976 triangles) and displaced; a 480×270
  frame took 83 s instead of 8. Read those two log lines (`C:\ProgramData\Redshift\Log\Log.Latest.1\log.html` for the last
  Commandline run) before judging a displacement render: equal counts = nothing was displaced.
- With no tessellation, Auto Bump (`[5020]` 2, the default) still shades the height as bump, so the frame changes a little
  (mean 4.5 levels at 30 cm here): don't mistake that for displacement.
- **Texture Displacement (`[5015]` 1) hung Commandline** on the instanced dies: the RS log stopped at `Preparing Tesselation
  Free Displacement for rendering`, the process sat until `timeout` killed it (10 and 5 min, bake 4096 and 2048) and wrote
  no image. Always run such tests under `timeout`.
- Commandline frames slow down a lot while the open GUI holds the GPU: the RS log said `Available memory: 2574 MB out of
  24564 MB` and a 960×540 frame took 8 min 19 s; minutes later, with the memory free, the same scene took 24 s. Compare
  render times only from runs with similar free memory.

## Swapping the height map for another export of it (verified C4D 2026.4, Commandline renders, 17 Dec 2026)
Task: replace an 8-bit PNG ripple height map with a float EXR "of the same thing" and keep the ripple height.
- **Measure the relation before touching the scene**: the two maps are the same pixels in different encodings more often
  than not. A float EXR exported from After Effects (ProEXR, one channel named `Layer 1`, PIZ) held the PNG's values
  *linearised*: `exr ≈ png^2.4` (fit rms 0.013; the exact sRGB curve fitted worse, rms 0.023). Swapped in as-is (RAW),
  ripples came out at ~1/3 of their old height on average and uneven over the surface (0.2–1.3× by area).
- Fix in the graph, before anything that shapes the values (here an RS Ramp in "smoothknot" S-curve): `rsmathpow`
  (`base` ← sampler `outcolor`, `exponent` 1/2.4 = 0.4167, `out` → where the sampler went). Colour → float into `base`
  is the same implicit conversion the sampler → Ramp `input` link already did. Name it (e.g. "EXR to old PNG curve").
- Then compare **local** relief, not global stats: peak-to-trough (p5..p95) per 32 px tile inside the ripple area, new
  re-encoded vs old, gave a tight 0.90 (p25 0.885, p75 0.913) while the mean level matched exactly: the EXR export is
  slightly softer. Scale 0.1 → 0.11 compensated it: the rendered ripple shading (high-pass std inside the object) came
  out 0.988× the old, correlation 0.995. Another scene of the same production used the same idea at pow 0.426, scale
  0.1 — look in sibling scenes for a setup someone already made, and report differences.
- The EXR held ~3 % tiny negatives (≈ -1e-16). Pow straight on them rendered identical to a Clamp (`rsmathsaturate`)
  before it (difference = render-to-render noise, mean 3e-5, no NaN): no clamp node needed.
- A material can differ from its siblings: in one of four colour variants the sampler fed the Displacement node
  directly and the Ramp was a dead branch moved aside. Find consumers by wiring (every input port the sampler feeds),
  not by assuming the chain, and anchor new nodes on the node the displacement really reads.
- Reading such EXRs locally: `cv2` returned None and ffmpeg said "Missing red channel" (custom channel name). The
  `OpenEXR` pip wheel in a throwaway venv reads it: `with OpenEXR.File(p) as f: a = f.channels()["Layer 1"].pixels`.
  Header without libraries: parse attributes after the 8-byte magic/version (`name\0type\0size data`) — `chlist`,
  `compression` (4 = PIZ), `writer`.
- Reading an RS Ramp's knots: `rsramp.ramp` port → child ports `_0`, `_1`, … each with `position`, `color`,
  `interpolation` (e.g. `smoothknot`), `bias` (`GetPortValue` on each).
- A/B renders without touching the open scene: `c = doc.GetClone(c4d.COPYFLAGS_NONE)`, apply the edit to `c`, set every
  texture sampler's `relative:///name` to `maxon.Url("file:///" + abs_path)` (found in the scene folder or its `tex`),
  `SaveDocument(c, scratch_path, ...)`, then `Commandline.exe -render copy.c4d -take NAME -frame 0 0 -oresolution 1280
  1280 -oimage prefix`. A whole-document clone rendered at once (14–22 s per frame), unlike the hang with
  script-built render settings in `script-built-scenes.md`. Apply the same tested function to the live document after.
- C4D 2026's Redshift writes its logs under `%APPDATA%\Maxon\Maxon Cinema 4D 2026_<id>_x\Redshift\Log\` (GUI and
  Commandline); `C:\ProgramData\Redshift\Log` held only 2027's. "Texture file '…' conversion triggered" there confirms
  which map a render loaded.
