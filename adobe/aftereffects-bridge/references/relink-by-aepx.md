# Relinking many footage items to a new disk (verified AE 2027, Windows, Dec 2026)

Use this when a folder of renders moves to another disk: hundreds of EXR sequences, stills and movies spread over several project versions. The relink must leave every interpretation setting exactly as it was.

## What failed
For each item the script did: select it, Remember Interpretation, `item.replaceWithSequence(newFile, false)` (or `item.replace` for stills and movies), select it again, Apply Interpretation.

- 12 of 96 items in one project had **straight** alpha before and came back **premultiplied**. The interpretation was not carried over.
- The input colour space can't be read by script, so it may have been lost on the other items too, without the check seeing it.

A check before/after (width, height, frame count, fps, alpha mode) caught it, and the project was closed without saving. Keep such a check in any relink.

## What worked: rewrite the paths in the XML project
1. **Step A, in AE.** Open the .aep and record each affected item:
   - `id`, `name`, path, `width`, `height`, `duration`, `frameRate`, `pixelAspect`, `footageMissing`, `useProxy`;
   - from `mainSource`: `isStill`, `alphaMode`, `invertAlpha`, `premulColor`, `conformFrameRate`, `loop`, `fieldSeparationType`, `removePulldown`.

   Return the record as the script result (the bridge writes it to JSON). Then `project.save(new File(tmp + ".aepx"))`. The .aep stays untouched; the open project now is the .aepx. Close it.
2. **Step B, outside AE.** Python, plain text: replace `fullpath="<old prefix>` with `fullpath="<new prefix>`.
   - Paths are stored as `<fileReference fullpath="X:\…\Render\shot\pass" platform="Win" … target_is_folder="1"/>`. An image sequence stores its **folder**; a single file stores its file path.
   - Backslashes on Windows. Keep the file's newlines (`newline=""`).
   - Assert that the number of replacements equals the number of recorded items.
   - The other attributes can stay. `ascendcount_*` (relative path) and `server_volume_name` didn't get in the way: AE used `fullpath`.
3. **Step C, in AE.** Open the rewritten .aepx. Find each recorded item by `id` (ids survive the XML round trip). Check:
   - the path now starts with the new root;
   - every recorded value is unchanged;
   - the count of other footage items is unchanged.

   If everything matches, Save As over the original .aep. Otherwise close without saving. Keep a copy of the .aep files before step C.

Results on 7 projects of 10–18 MB each (96–168 relinked items per project):
- 0 differences; A took about 1 min and C about 1.5 min in total.
- aerender frames of the old and the relinked project were pixel-identical (max difference 0).
- Items that were already missing stay missing (their path is rewritten too). Report them separately so they aren't mistaken for relink failures.

## Notes
- Copy first (robocopy `/E /COPY:DAT /MT:16`), verify every file's size on the new disk, relink, prove with aerender frames, and only then delete the originals.
- The same rewrite can repoint any other root (audio, footage). Match the exact case of the stored prefix. Count case-insensitive matches too, to catch stragglers.
