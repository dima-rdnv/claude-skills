# A full GPU: who holds the VRAM, and rendering on the CPU instead (verified C4D 2027.0 + Redshift, Windows, Dec 2026)

## Symptoms
- Commandline: `Rendering failed: Out of memory` after ~15 s; the Redshift log says `Can use up to 462 MB for materials,
  rays, textures`, `Failed to allocate necessary GPU recyclable memory. Aborting the render`, and at start-up
  `Available memory: 1677 MB out of 24564 MB`.
- Small frames still render but slowly: `Breakdown:: Geo: 0 MB` (geometry out of core) and `Succeeded to init OptiX RT
  ... but too little VRAM left. Will have to disable OptiX RT!`. A 480x360 test took 30-50 s, most of it the
  irradiance point cloud (24 s) and blocks fetched out of core.

## Find the holder (Windows / WDDM, where nvidia-smi shows no per-process memory)
```powershell
(Get-Counter '\GPU Process Memory(*)\Dedicated Usage').CounterSamples | ? CookedValue -gt 200MB |
  % { $id = [int]($_.InstanceName -replace '^pid_(\d+)_.*','$1'); [pscustomobject]@{PID=$id;
      Name=(Get-Process -Id $id -EA 0).ProcessName; GB=[math]::Round($_.CookedValue/1GB,2)} } | sort GB -desc
```
Seen: a design app's desktop client with a large image-heavy file open held 13.6 GB, a compositor 6 GB, the window
manager 4.8 GB, the C4D GUI 2.9 GB. Those are the user's apps: don't close them; ask, or render on the CPU.

## Render on the CPU from Commandline
- Redshift's device list is global (`C:\ProgramData\Redshift\preferences.xml`, `SelectedComputeDevices`, e.g.
  `0:NVIDIA GeForce RTX 4090,1:CPU AMD Ryzen ...`). Pick a device per run instead of editing it:
  `Commandline.exe g_licenseModel=LICENSEMODEL::MAXONAPP -redshift-gpu 1 -render scene.c4d -take T ...`
  with 1 = the CPU's index. The log then shows `Allocating memory for device 0 (CPU 0 ...); 61181 MB was available`,
  `Rendering time: 16.0s (2 device(s) used)`, and `OIDN: Using CPU Device`.
- Speed (16-core Ryzen 9950X, a 5M-triangle product scene, bucket, BF GI 2 bounces, samples 4/64, threshold 0.01, OIDN):
  480x360 in 16 s, i.e. faster than the memory-starved 4090 on the same frame.

## Related traps seen in the same session
- Redshift 2027 Progressive (`[21151] = 1`, logged as `[Live]`) spent ~110 s preparing before a 6 s, 64-pass render of a
  480x480 frame, and wrote alpha 1 everywhere. Bucket mode with low samples (4/32, threshold 0.03, OIDN) is the faster test
  and keeps the alpha.
- A matte floor (RS Object tag `4999` override, `4000` matte on, `4004` alpha 0) with `4005` Reflection Scale 1 does not
  carry the subject's reflection into a straight-alpha PNG (alpha 0 there drops the RGB). Render a beauty pass and
  composite the reflection instead (mirror the subject's alpha below its contact row, fade it, use it to mask the beauty floor).
- **The user's own RenderView IPR** holds GPU memory a Commandline test needs (9 Dec 2026: IPR 6.9 GB, Commandline got
  291 MB and failed with Out of memory). When the user agrees, stop it from a script with `c4d.CallCommand(1040207)`
  ("Stop RenderView IPR"; 1040206 starts it, 1040205 toggles; found with `c4d.plugins.FilterPluginList(PLUGINTYPE_COMMAND)`),
  then render on the GPU; they restart it themselves when they want to look.
