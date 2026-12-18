# Long unattended AE sessions on Windows (verified AE 2027 / 27.0, Dec 2026)

Traps from overnight sessions where the GUI stayed open between bridge scripts and aerender jobs.

## The GUI fills the disk cache while it sits idle
- With a 4K, 32 bpc project open and nobody touching it, the GUI kept caching frames to the **disk cache**
  (`%TEMP%/Adobe/After Effects/<ver>`): about 70 GB in one hour, 96 GB in all, until the system drive was nearly full.
  Two nights running it nearly stopped every render on the machine.
- Fix that worked: a bridge script that saves (or refuses if `app.project.dirty`), then
  `app.project.close(CloseOptions.DO_NOT_SAVE_CHANGES)` and `app.purge(PurgeTarget.ALL_CACHES)`. That also emptied the
  disk cache (96 GB → 1.3 MB).
- So in unattended work, **every script that opens the project closes it again at the end**, and the next script reopens
  it when `!app.project.file && app.project.numItems == 0`. Check `File.decode(app.project.file.name)` after opening.
- For aerender, switch the disk cache off in the prefs file for the run and back on afterwards:
  `%APPDATA%/Adobe/After Effects/<ver>/Adobe After Effects <ver> Prefs.txt`, section `["Disk Cache Controls"]`,
  line `\t"Enabled 2" = "1"` → `"0"` (`sed -i 's/^\t"Enabled 2" = "1"/\t"Enabled 2" = "0"/'`). aerender reads it at start
  (that it then leaves the disk cache alone is unverified: measure the cache folder after the run). Restore it in the same
  script, after aerender.

## "Crash Repair Options" after a forced quit
- Launching the GUI (`Start-Process "...\Support Files\AfterFX.exe"`) after AE was force-stopped shows a modal dialog
  (class `#32770`): Start in Safe Mode / Reset Preferences / Manage Plugins / **Continue** (the default button).
  **Continue** keeps the prefs and loads the bridge panel; Safe Mode does not load the panel.
- Answering it without a mouse: find the window with `EnumWindows` + `GetWindowThreadProcessId` = the AfterFX PID, look at
  it with `PrintWindow` (call `SetProcessDPIAware` first or the capture is cropped), then
  `PostMessage(h, WM_KEYDOWN 0x100, VK_RETURN 0x0D, 0x001C0001)` and `WM_KEYUP 0x101` (`0xC01C0001`) = Continue.

## Layer timing on stills
- **A still layer moved instead of being trimmed**: on a duplicated still layer at 22.3–26.8 s, setting
  `outPoint = 67.4` and then `inPoint = 58.4` gave 58.4–**103.5**. AE kept the 45.1 s duration and slid the layer.
  Setting `outPoint = 67.4` again afterwards trimmed it correctly. So, for stills, set `startTime`/`inPoint` first,
  then `outPoint`, and read both back. An image-sequence layer in the same script (`startTime`, `outPoint`, `inPoint`)
  came out right (seen once, cause unverified).

## aerender details
- `-i` (increment) must be 1–100; 150 is rejected.
- With `-i n` and a TIFF sequence output, files are numbered consecutively (680, 681, …), not by the comp frame they
  hold: keep a frame list to map them back.
