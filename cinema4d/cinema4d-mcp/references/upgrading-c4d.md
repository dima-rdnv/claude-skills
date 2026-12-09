# After upgrading Cinema 4D (verified 2026.4 → 2027.0, Windows)

- The new version's adapter was not listening (nothing on 127.0.0.1:5556; macOS:
  `lsof -nP -iTCP:5556 -sTCP:LISTEN`). Check the port before trying tools; the user has to switch it on
  again in the new version.
- Preferences and plugins are per version (`Maxon Cinema 4D <year>_<id>`), and a path with the old year
  stops working once that version is removed: a plugin in the old folder doesn't come along.
- Renders can continue without MCP through the bundled command-line renderer, which runs next to the
  open GUI: `"C:/Program Files/Maxon Cinema 4D 2027/Commandline.exe" g_licenseModel=LICENSEMODEL::MAXONAPP
  -render "scene.c4d" -frame 48 242 -oimage "D:\out\Name_"` (stdin from /dev/null, log to a file,
  run in the background; on macOS the binary is `Commandline.app/Contents/MacOS/Commandline`, not run
  yet). It keeps the scene's format/alpha (RGBA float32 EXR) and names frames `Name_0048.exr`; the log
  ends each frame with "Rendering successful: N sec." Before continuing a sequence across versions,
  render one finished frame to a scratch folder and diff it: a Redshift line scene came out
  bit-identical in 2027.0 vs 2026.4. Also verified: `-frame 0 240 120` (start end step) renders
  three frames; `-oresolution 1920 1080` renders at that size (good for quick motion tests).
- **Check the output path within the first minute of a long render.** `-oimage "${Q}${N}\\${N}_"`
  written in the Bash tool reached Commandline as `…\Sequence-videos\03_X_v2${N}_` (the log's
  "Command line arguments" line shows it): `\\$` became `\$`, so the separator vanished and 243
  frames landed in the parent folder as `03_X_v2${N}_0000.exr` (moved afterwards with `mv`). Build
  the folder part with `"$(cygpath -w "$dir")\\Name_"` and spell the file prefix out, never `\\$var`.
  Commandline creates missing folders itself. (Hit again with `"$RT\\${P}_"` inside a loop over takes: every take
  wrote the same literal `rt${P}_0000.exr`, each overwriting the last.)
- **Commandline doesn't use the GUI's texture search paths** (verified 2027.0): Redshift texture nodes with
  `relative:///name.jpg`, whose files sit in a sub-folder (e.g. `Assets/tex`) that the GUI finds through
  Preferences → Files → Paths, rendered fine in the GUI but **untextured** from Commandline (a flat grey globe), and
  the log said nothing about it. For test renders, copy the scene into a scratch folder with the textures in a `tex/`
  folder beside it. Compare a Commandline frame with a GUI render before trusting its look.
  **Fix it in the scene** (verified 2027.0): `c4d.documents.GetAllAssetsNew(doc, False, "", c4d.ASSETDATA_FLAG_NONE, lst)`
  lists such a sampler twice, the bare name with `exists` False and the search-path match with True. That's also why
  the Asset Inspector shows it missing. Set the texture sampler's `…texturesampler.tex0` → `path` port to
  `maxon.Url("file:///" + abs_path.replace("\\", "/"))` in a graph transaction, with `doc.AddUndo(UNDOTYPE_CHANGE, mat)`
  first. Afterwards nothing was listed missing, and a copy in a folder without textures rendered textured from Commandline.
  Scenes merged from older files can hold two same-named materials, one with full paths and one with bare names.
- **"Rendering failed: Out of memory" from Commandline** (verified 2027.0) while the GUI was
  rendering a sequence with Redshift: the GUI held ~23 of 24 GB VRAM and the Commandline Redshift
  log said "199 MB was available for Redshift". The GUI's log is
  `C:\ProgramData\Redshift\Log\Log.Latest.0\log.html` (Application Path `Cinema 4D.exe`), the
  Commandline run gets its own `Log.Latest.N` (Application Path `Commandline.exe`). A new
  "Rendering blocks… (resolution …)" line every few seconds in the GUI log = the user is rendering:
  wait (watch the output folder fill), then retry — it worked as soon as their render ended.
- **Changing a scene with no MCP** (verified 2027.0): `c4dpy.exe g_licenseModel=LICENSEMODEL::MAXONAPP
  script.py …` can `LoadDocument(path, SCENEFILTER_OBJECTS | SCENEFILTER_MATERIALS)`, set a Python
  Generator's user data by name (`for did, bc in op.GetUserDataContainer(): bc[c4d.DESC_NAME]`),
  and `SaveDocument(doc, copy, SAVEDOCUMENTFLAGS_DONTADDTORECENTLIST, FORMAT_C4DEXPORT)` to a
  scratch copy; render settings and links survive, and a Commandline render of the copy matched the
  original pixel for pixel outside the changed elements. Don't save over a scene the user has open
  in the GUI — their next save silently overwrites it; give them the values to type instead.
  Which document is in front shows in the window title: `tasklist //V //FI "IMAGENAME eq Cinema 4D.exe"`
  → `Cinema 4D 2027.0.0 - [02 Satellite Data Flow.c4d] - Main`. `LoadDocument` returns None (no
  error) for a missing path — users rename scenes (here "Ship Data Flow.c4d" → "02 Ship Data
  Flow.c4d"), so list the folder first; a renamed scene also renames its `$prj` output folder.
