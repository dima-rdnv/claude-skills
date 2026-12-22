# Team Render left only GUID .tmp files: rescue the frames (verified C4D 2027.0, Windows)

Symptom: Render Queue with Team Render. The clients render every frame, the output folder fills with
`<GUID>.tmp` files (20–120 MB each at 4K), no image file is ever written, the job's `job.ini` keeps
`progress=0`, and later the GUI freezes for good (no CPU, no disk activity). The window's thread waits for the
Render Queue's thread, which waits inside Team Render's render service. The cause was not found.
The frames are not lost.

## What a .tmp file is
- A layered B3D picture (starts with `AC4DBody`, `BdTx`): a layer "Background" (RGB, 32-bit float, in the
  render colour space) and an alpha channel "Alpha".
- `BaseBitmap.InitWith(path)` loads the RGB (96 bit) in about 0.5 s, but **its alpha comes back empty**.
- The file holds no frame number.

## Converting one file to what the render would have saved
```python
from c4d.modules import bodypaint
bmp = c4d.bitmaps.BaseBitmap(); bmp.InitWith(src); ch = bmp.GetInternalChannel()
bc = c4d.BaseContainer(); bc.SetFilename(c4d.LOADTEXTURE_FILENAME, src); pdoc = c4d.documents.BaseDocument()
tex = bodypaint.SendPainterCommand(c4d.PAINTER_LOADTEXTURE, pdoc, None, bc)     # works in c4dpy
al = tex.GetAlphaFirst(); buf = bytearray(w * 4)
for y in range(h):
    al.GetPixelCnt(0, y, w, buf, c4d.COLORMODE_GRAYf, c4d.PIXELCNT_NONE)
    ch.SetPixelCnt(0, y, w, buf, 4, c4d.COLORMODE_GRAYf, c4d.PIXELCNT_NONE)
cb = c4d.BaseContainer(); cb.SetBool(c4d.PAINTER_FORCECLOSETEXTURE, True)
bodypaint.SendPainterCommand(c4d.PAINTER_CLOSETEXTURE, pdoc, tex, cb)          # answers False, but frees the memory
bmp.SetColorProfile(c4d.bitmaps.ColorProfile.GetDefaultLinearRGB())            # or Save converts the values
opts = rd.GetDataInstance().GetContainer(5702)                                 # the scene's saver options
bmp.Save(dst, c4d.FILTER_EXR, opts, c4d.SAVEBIT_ALPHA | c4d.SAVEBIT_32BITCHANNELS)
```
- Without `SetColorProfile`, `Save` converts render space (ACEScg) to linear sRGB and the values change.
- An empty options container wrote ZIP; container 5702 of the render data wrote the scene's own setting (DWAA).
- `tex.Remove()` instead of the close command leaked about 140 MB a frame.
- Check against a `Commandline.exe` render of the same frame from the job's scene copy
  (`<prefs>/teamrender/users/c4d/<job>/` with its `tex` folder): RGB and alpha were identical for a frame from a
  client with the same GPU model, the file size differed by one byte; a frame from another GPU model differed
  by 0.00005 on average.
- About 2 s a frame; four c4dpy processes side by side converted 801 frames in 7 minutes.

## Frame numbers
- `job.log` in the job folder lists, per client, "Rendering frame N" and "Rendering time" lines. Each client
  sends its frames in that order. A file is created about 1 s before its "Rendering time" line.
- Matching by time alone (two ordered lists against the files' creation times) placed 801 files with a spread
  of 0.3–0.5 s, but **mislabelled about 60**: where both clients finished within the same second, single
  files and runs of 2–4 files were swapped between the clients.
- Fix by picture continuity on small float thumbnails (192×108), pooled to 1/4, 1/12 and 1/27. Full-size
  differences are useless where things move fast. Swap files (and equal runs) of different clients that
  arrived together when that makes the sequence smoother; never break a client's own arrival order.
- Accept the result only when every frame lies between its two neighbours and there is no jump, and the
  frames with a known reference match.

## While doing this
- Convert to a local folder first; copy to the output folder under the final names only after the checks.
- Do not start a second Redshift `Commandline.exe` render on the same card: the running one went from 13 s
  to 149 s a frame.
- Where a frozen app is stuck, without a debugger: Python `ctypes` with `StackWalk64` gives module and offset
  for each thread; the text strings referenced near those offsets name the source files.

## What a healthy Team Render job looks like (same machine, same scene type, after a C4D restart)
- Final image files appear in the output folder **within seconds of each frame, out of order** (0021, 0422,
  0022 …). A `<GUID>.tmp` shows up for a moment and is gone again.
- `job.ini` in the job folder keeps `progress=0 framesrel=0 framesabs=0` in a healthy run too: it is not a
  sign of trouble. The job folder disappears when the job is done.
- So the failure above (hundreds of `.tmp`, no image file) is visible in the first minute. It happened in a
  session whose first queue starts had ended in "Error - Saving Image"; after a restart of Cinema 4D the
  same farm saved normally. Whether the failed starts caused it is not proven.
- Before a long job: create the `$prj_$take` output folder, run the asset check, then queue a copy of the
  scene with a 3-frame range (GUI-process `LoadDocument` + `SaveDocument` under another name, same folder),
  Team Render on, and wait for its three files. Only then queue the real job. Switch older rows off first
  (`EnableElement(i, False)`), or `BR_START` runs them too.
