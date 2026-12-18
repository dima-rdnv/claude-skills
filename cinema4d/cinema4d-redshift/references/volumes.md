# Volumes: RS Volume object and volume material (moved from SKILL.md, verified C4D 2026-2027)
- RS Volume = object type **1038655**. Its file (param 10000) is a Redshift file custom type; set the
  path through the **sub-ID**: `v[c4d.REDSHIFT_VOLUME_FILE, c4d.REDSHIFT_FILE_PATH] = "D:/x/a.0100.vdb"`
  (reads back as `file:///...`). DEAD END: `SetParameter(DescID(DescLevel(10000, DTYPE_FILENAME...)))`
  only stores a str — the render log says `Volume grids: 0`. The native Volume Loader (1039866) loads
  in C4D but Redshift ignores it too (0 grids).
- Sequences: `####` is NOT a token ("Could not resolve ...t.####50.vdb"). Give one numbered file and
  `[F, REDSHIFT_FILE_ANIMATION_MODE] = ..._MODE_SIMPLE`, `TIMING_MODE = ..._TIMING_MODE_TIME`,
  `FRAME_RATE = 30`, `FRAME_START = first`, `FRAME_END = last`, **`FRAME_OFFSET = -first`**: it loads
  number `start + offset + floor(30 t)` = the 30 fps frame in a 60 fps document (without the offset
  frame 3100 loaded start + 3100 → clamped to the last file). Defaults clamp to the file you gave.
  The volume lists every frame of start..end as a scene asset (`GetAllAssetsNew`), so Team Render sees it.
- Velocity grids 12000–12002, velocity scale 12003; `13000 Channels` stays empty in c4dpy.
- Check the render log (`C:\ProgramData\Redshift\Log\Log.Latest.N\log.html`): `Loading: ...vdb` and
  `Volume grids: N`.
- **A volume whose only loaded grid is all zeros crashes Redshift** ("ASSERT FAILED Scene.cpp:1919
  RSScene is locked", Redshift disabled, every machine, same frame): a pure-emission fire after the
  burn (temperature/flame all 0 → pruned to one empty tile, log "Num voxels total: 64"). Fix: let the
  material also read a grid that is never empty (`density_name = density`, `density = 0`) — look
  unchanged (pixel-identical), crash gone (2 grids loaded).
- **Pure-emission volumes need `density` = 0**: with no `density_name` the default density 1 fills the
  whole VDB bounding box (a black, alpha-1 box). Emission from a channel is strong — on a ×10 (cm)
  VDB, temperature × 0.6–1.0 / flame × 0.05 gave a fire about as bright as a Houdini GL glow of
  emitscale 2–5. Colour by channel: `volumescalarattribute` (channel, old_min/max) → `rscolormix`
  `.mixamount` → `standardvolume.emission_tint` works (2-key ramp; `rsramp` gradient not settable).
- Emission from `density` for white haze blows out (peak 36 where alpha saturates) — light it instead:
  a white RS dome (camera contribution `[10042] = 0`) enabled only in the smoke takes; scatter white
  for white haze, dark scatter for black smoke. Density per cm: ~0.3–0.35 matched GL opacity of a
  Houdini densityscale 1.5–3 volume scaled ×10.
- Volume material: node `standardvolume` → output port `com.redshift3d.redshift4c4d.node.output.volume`
  (output ports: displacement, surface, rs_uv_context, contour, light, environment, volume, viewport,
  materialid). Inputs: `density_name`, `density`, `scatter_color`, `scatter_scale`, `anisotropy_mode`,
  `anisotropy`, `diameter`, `transmittance_color`, `depth`, `emission_name`, `blackbody_mode`,
  `emission_tint`, `blackbody_temperature`, `blackbody_offset`, `emission_scale`,
  `shadow_density_scale`, `extinction_falloff`, … The older `volume` node has scatter / absorption /
  emission ramps and `*_old/new_min/max` remaps; channel readers `volumescalarattribute`
  (`channel_name`, `old/new_min/max`) and `volumecolorattribute`.
- RS Object tag **matte / holdout**: 4999 override, 4000 enabled, 4004 alpha, 4001 show background,
  4002 apply to secondary rays; shadow matte 4008–4010. Verified: one tag on the **parent null** of a
  53-mesh CAD model, overridden per take (4999/4000 on, 4004 = 0, 4001 off), cut the volumes and left
  alpha 0 — no tag per mesh needed.
- Scene lights: check that a take really has light before judging a lit material — a production RS
  take had every light disabled (its X-ray Fresnel engine material is unlit), so particles with a lit
  material rendered black. Use the emission-only "lit" recipe above for them.
- RS camera `[13000]` Background: 0 (the default) rendered the whole background white in a scene built from a
  new project with a camera-invisible dome (verified 2027.0, Commandline); 1 (Off) rendered it black.
- RS camera `[13000]` Background 2 = Override (colour) writes that colour into RGB where alpha is 0
  (grey 0.62 over a premultiplied EXR) — set 1 (Off) in pass takes.
- Commandline renders (outside the GUI, the safe way to test): `Commandline.exe
  g_licenseModel=LICENSEMODEL::MAXONAPP -render scene.c4d -take <name> -frame 456 456 -oimage <path>`.
  Two Redshift renders on one GPU at once → "Rendering failed: Out of memory"; run them one by one.
  **Not of a scene the GUI has open** (30 Nov 2026): five Commandline renders of the scene open in the GUI,
  from the same file and textures, were followed a minute later by the GUI freezing for good (main thread
  waiting, no CPU); one of them had stalled at 40 % before. Not proven to be the cause, but the user and the
  timeline both point there. Render a copy saved to scratch with its textures beside it
  (`doc.GetClone(c4d.COPYFLAGS_DOCUMENT)` + `SaveDocument`), or ask the user to close the scene first, and ping
  the GUI after the renders (`references` in `cinema4d-mcp`: is-c4d-stalled.md).
  **`-frame a b` counts DOCUMENT frames**: in a 60 fps scene rendered at 30 fps (render setting frame rate 30) `-frame 711 778`
  rendered 30 fps frames 355–389 (named 0355…); pass `-frame 2a 2b` (verified 8 Nov 2026, C4D 2027). In a sequence, Commandline
  loads the scene once: frames took 2–10 s where single-frame tests reported 7–30 s.
  **Measuring time per frame** (verified 2027.0, Dec 2026, a 64 MB engine scene with VDB and Alembic passes): a one-frame
  Commandline run reports `Rendering successful: 18–29 s` for every pass, growing with the frame number, while Redshift itself
  rendered 1–2 s: the rest is scene evaluation before the frame (the Redshift log shows ~22 s between licence checkout and
  `Frame N: Update Start`). Render 3 consecutive frames per pass at the final size and read the Redshift log: each frame has a
  `Summary: Profile: ... Total:mm:ss.sss` line; frames 2..n are the steady per-frame cost (here 1–8.5 s at 1920), and the
  'Rendering frame' timestamps confirmed no extra C4D time between frames. Estimate = frames × steady time + ~30 s per job.
  **Redshift keeps only about the 10 newest log folders** (`Log.<yyyymmdd>_<hhmm>.<n>`, plus `Log.Latest.0` for the running
  one): parse them right after the runs, and match folders to runs by the rendered frame numbers, not by order (other jobs
  on the GPU add folders).
  Bash: build the `-oimage` path with `cygpath -w "$dir/$name"` in one piece — `"...\${var}"` inside double quotes left the
  variable unexpanded ("Files cannot be written - please check output paths!"). The same message came from a new render setting
  with multi-pass saving left on and no path (`RDATA_MULTIPASS_ENABLE` / `_SAVEIMAGE` = False).
- **Glossy liquid particles in an unlit (all lights off) take** (verified 8 Nov 2026): RS Standard (IOR 1.47, roughness 0.04,
  transmission 0.8 golden) lit by a studio-HDRI dome that is on only in those takes (camera contribution 0). A matte holdout on
  the surrounding geometry still shadows the dome and shows black in reflections/refractions (the droplets came out brown):
  in those takes override the holdout's RS Object tag visibility 2002 casts shadows, 2005 AO, 2006 reflections, 2007
  refractions, 2010 GI = False — it stays a matte for the camera.
- An RS Volume scaled ×100 (Houdini metres → cm) adds emission up ×100 along the ray: scale the material's emission down by the
  same factor. Six RS point lights at intensity 60 000 around a 1 m object gave values ~50; 4 was right.

- **Render instances of a hierarchy that contains an RS Volume render the volume on one instance only** (Commandline 2027.0, 10 instances
  of a droplet rig: flames on one, RS summary `Volumes: 2`; the instances' meshes and a static-file volume showed). Give every copy its
  own RS Volume object; Redshift loads each file once (`Volume grids: 34 (19 unique)`). Details: `cinema4d-mcp/references/retiming-a-scene.md`.
- **Depth of field over many volumes is the expensive part** (bucket, unified 2-16, threshold 0.1, OIDN): out-of-focus flames drive the
  adaptive sampling to its maximum; a 960x540 frame took 149 s with bokeh, 35 s without. Unified max 8 / threshold 0.2 brought the bokeh
  frame to 37 s with the same look (mean diff 1.4/255), but at 1920x1080 it saved only 25 % (251 -> 186 s).
- **Matching a comp's depth blur with real DOF**: thin-lens blur in px = (f / N) f |d - F| / (d (F - f)) x W_px / gate. To get
  K px x |d - F| / d on every frame of a dolly (focus F(t) = distance to the focus plane), key the f-number N(t) = f^2 W_px / gate /
  (K (F(t) - f)) (cm units: f 15 cm, gate 3.6 cm). RS took f/0.16 without complaint.
