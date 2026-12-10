# Claude skills for 3D and motion design

**Production-tested know-how that lets Claude work in Houdini, Cinema 4D, Unreal Engine, After
Effects, Premiere Pro and Figma.**

Through MCP, Claude can already call an app's Python API. What it lacks is the knowledge you only
get by doing the work: which parameter ID does the job, which call crashes the editor, which setup
looked right and did nothing. These 31 [Agent Skills](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview)
hold that knowledge. Each one was written during real production work and grows with every session.

- **Verified or labelled.** A recipe goes in only after it worked in a real scene, with the version
  and OS it was tested on. Anything else is marked *(unverified)*.
- **Dead ends included.** Approaches that failed are written down with the reason, so Claude doesn't
  try them again.

### Hand-offs between apps

The skills also cover the hand-offs between apps:

```mermaid
flowchart TB
  H["Houdini"] -- "Alembic, VDB" --> C4D["Cinema 4D + Redshift"]
  C4D -- "camera" --> H
  C4D -- "LED wall rig" --> UE["Unreal Engine"]
  C4D -- "renders, 3D camera and nulls" --> AE["After Effects"]
  H -- "GL passes" --> AE
  VO["Voice-over"] -- "word timings in frames" --> AE
```

## The skills

The skills sit in one folder per app: [`houdini/`](houdini), [`cinema4d/`](cinema4d),
[`unreal/`](unreal), [`adobe/`](adobe), [`figma/`](figma) and [`general/`](general). Each app folder is a plugin,
with its skills under `skills/`. Each app has a **core** skill
that Claude loads every time it touches that app. The core skill tells Claude which of the others
to load for the task.

### Houdini

Connects through [capoomgit/houdini-mcp](https://github.com/capoomgit/houdini-mcp) and headless `hython`.

| Skill | What it's for |
|---|---|
| [houdini-mcp](houdini/skills/houdini-mcp/SKILL.md) | **Core: start here.** Installing the bridge on Windows and macOS, call timeouts, parking the display flag so sims don't cook on every call, `hou` API traps, keys from Python, caching long sims in the background, moving a project to another machine, FBX and Alembic import. |
| [houdini-pop-particles](houdini/skills/houdini-pop-particles/SKILL.md) | **Particle sims that behave.** Collisions that really contain and bounce particles (and the setups that failed), sources and bursts, physics-based spray slow-down, following a moving piston, clumping, speed ramps, how to measure a sim. |
| [houdini-pyro-smoke](houdini/skills/houdini-pyro-smoke/SKILL.md) | **Smoke and fire in a closed, moving container.** CAD colliders with velocity, a chamber that expands and then exhausts through a valve, sources that follow a moving volume, a flame envelope around an object, dissipation in real units, caching. |
| [houdini-vdb-surfacing](houdini/skills/houdini-vdb-surfacing/SKILL.md) | **Particles into liquid-like blobs.** VDB from particles, smoothed SDF, mesh with the colour transferred back, settings that work, blob-count checks, rescaling when the particle count changes. |
| [houdini-flipbook](houdini/skills/houdini-flipbook/SKILL.md) | **Previews and comp passes.** Viewport flipbooks to image sequences, OpenGL ROP passes with real alpha from `hython`, a camera copied from Cinema 4D, volume display for smoke and fire passes. |
| [houdini-network-layout](houdini/skills/houdini-network-layout/SKILL.md) | **Networks other people can read.** Numbered network boxes, sticky notes, node comments, grid layout with overlap checks, and a safe way to delete "unused" nodes. |
| [houdini-to-cinema4d](houdini/skills/houdini-to-cinema4d/SKILL.md) | **Sims out to Cinema 4D and Redshift.** The Alembic export chain that works (attribute clean-up, scale, `width` instead of `pscale`), particles for RS Particle Groups, VDBs for RS Volume, meshes with point attributes for vertex maps, one-frame test exports, re-exports without re-simulating. |

### Cinema 4D

Connects through Maxon's built-in MCP server (C4D 2026.4 and later) or the community
[ttiimmaacc/cinema4d-mcp](https://github.com/ttiimmaacc/cinema4d-mcp) plugin, plus headless `c4dpy`.
Step-by-step setup: [cinema4d-mcp/SETUP.md](cinema4d/skills/cinema4d-mcp/SETUP.md).

| Skill | What it's for |
|---|---|
| [cinema4d-mcp](cinema4d/skills/cinema4d-mcp/SKILL.md) | **Core: start here.** Telling the two servers apart and setting them up, `exec_python` rules, headless `c4dpy` for long jobs, what changes after a C4D upgrade, Render Queue traps, keys from Python, testing in throwaway documents. Scripts for a scene inventory, camera visibility and clean asset extraction. |
| [cinema4d-redshift](cinema4d/skills/cinema4d-redshift/SKILL.md) | **Redshift materials and renders.** Node materials through the maxon graph API with node and port IDs, look recipes (emission-only gold, atmosphere rim, gradient sky, liquids and glass), RS volumes, fast render settings, image sequences on textures, rendering a take from a script, and dead ends. |
| [cinema4d-particles](cinema4d/skills/cinema4d-particles/SKILL.md) | **Native particles (2024 and later).** Object IDs, emitters and groups, Data Mapper, Math, Condition and Reproduce, per-group drag, measured forces, Cloner on particles, Redshift, plus recipes for a travelling trail and delayed 360° bursts. |
| [cinema4d-alembic](cinema4d/skills/cinema4d-alembic/SKILL.md) | **Alembic in.** Importer options from Python, frame mapping, checking an import against the scene, particle channels, mesh point attributes as animated vertex maps driving MoGraph (tested with 500k clones), coloured sim previews in the Viewport Renderer. |
| [cinema4d-rigging](cinema4d/skills/cinema4d-rigging/SKILL.md) | **Control rigs.** User data and keyed controls, Python tag drivers, dropdowns that follow a folder, even-speed travel along a spline, a live slider-crank piston, Python generators, the one-frame lag between tags, retiming cycle controls, HUD. |
| [cinema4d-takes](cinema4d/skills/cinema4d-takes/SKILL.md) | **Variants as takes.** Reading and adding overrides (user data included), override groups, per-take cameras and render settings, splitting an edit camera into shot takes, promoting a take to Main, rendering many takes through the Render Queue, splitting a shot into passes. |
| [cinema4d-render-preview](cinema4d/skills/cinema4d-render-preview/SKILL.md) | **Letting Claude see the render.** Small renders returned as base64 JPEG, crops and contact sheets, isolating one effect, cheap numeric checks, comparing against reference footage, viewport screenshots. |
| [cinema4d-motion-tracker](cinema4d/skills/cinema4d-motion-tracker/SKILL.md) | **Camera tracking from Python.** Reading tracks and the 3D solve, why a solve stops, tracking new and AI-generated footage, extending a solve past an occlusion (PnP, triangulation, bundle adjustment), de-jittering, object tracks, real-world scale, baking a clean camera. Includes six scripts. |

### Unreal Engine

Connects through Epic's built-in Unreal MCP plugin (UE 5.8, experimental) and Python remote
execution. No third-party server.

| Skill | What it's for |
|---|---|
| [unreal-mcp](unreal/skills/unreal-mcp/SKILL.md) | **Core: start here.** Enabling and auto-starting the MCP plugin, using its toolsets, Python remote execution with [ue_exec.py](unreal/skills/unreal-mcp/scripts/ue_exec.py), viewport captures Claude can look at, calls that crash the editor, where the logs are. |
| [unreal-materials-python](unreal/skills/unreal-materials-python/SKILL.md) | **Materials from code.** Materials, material functions and parameter collections from Python, Custom HLSL nodes, injecting a function into existing materials (Substrate too) and finding every master a level uses, keeping emissive out of Lumen GI, post-process overlays, data textures, compile errors. |
| [unreal-sequencer-python](unreal/skills/unreal-sequencer-python/SKILL.md) | **Sequences and renders.** Level Sequences with a keyed cine camera or a camera on a movable rail, camera cuts, animated parameter collections, auto-play on Play, Movie Render Queue jobs and presets, checking the result in Play-In-Editor. |
| [unreal-led-volume-rig](unreal/skills/unreal-led-volume-rig/SKILL.md) | **Multi-screen LED rooms and CAVEs.** Reading an existing Cinema 4D rig headless, converting film offsets to sensor offsets, screens that meet edge to edge, keeping the rig level on a rail, one sequence and render preset per screen. |
| [unreal-editor-tools](unreal/skills/unreal-editor-tools/SKILL.md) | **Buttons for the artist.** A custom menu registered at every editor start, undoable actions, progress and message dialogs, piloting actors, reading and setting the viewport camera, Game View. |
| [unreal-content-management](unreal/skills/unreal-content-management/SKILL.md) | **Reorganising content without breaking it.** Batch moves and redirectors, tidying the Outliner, moving maps (and the crash to avoid), World Partition and one-file-per-actor levels, what adding a sample does to config, backups, folder colours. |
| [unreal-ultra-dynamic-sky](unreal/skills/unreal-ultra-dynamic-sky/SKILL.md) | **Ultra Dynamic Sky.** Replacing a template sky with it, reading and setting its ~1000 Blueprint variables through MCP, locking exposure for renders. |

### After Effects and Premiere Pro

There is no MCP server for either app. Each bridge is a small CEP panel included here: Claude drops
a script into an inbox folder and the panel writes the result back as JSON.

| Skill | What it's for |
|---|---|
| [aftereffects-bridge](adobe/skills/aftereffects-bridge/SKILL.md) | **After Effects, Windows and macOS.** A [panel](adobe/skills/aftereffects-bridge/panel) that runs only signed scripts, installers for both systems, inspecting comps, preview frames, render-queue exports, swapping renders in an OCIO project, Cinema 4D camera and nulls matched to 0.04 px, retiming keys to a voice-over, HUD and UI layers. |
| [aftereffects-scripting](adobe/skills/aftereffects-scripting/SKILL.md) | **After Effects from a macOS shell, no panel.** AppleScript plus ExtendScript for reading comps and markers, shot tables, review comps, one layer per shot, compositing passes from other apps, time-remap holds, split screens, render-queue frame checks. |
| [aftereffects-expression-rigs](adobe/skills/aftereffects-expression-rigs/SKILL.md) | **After Effects expression rigs, through the bridge.** One CONTROLLER null with sliders, layers indexed by name, seamless loops, shuffles, a looping 3D spiral flythrough with a real camera and focal length, depth fog with Fill + CC Composite, a guide layer for the paths, and offline checks. |
| [aftereffects-look-matching](adobe/skills/aftereffects-look-matching/SKILL.md) | **Matching a reference clip's look with an adjustment layer, through the bridge.** Exact display values with `sampleImage` (PNG frames are unusable in a 32 bpc OCIO project), a composition-independent look signature for a different cut, a closed-loop pattern-search optimiser on a sandbox duplicate, Lumetri and Color Balance property ids, a starting recipe. |
| [premiere-bridge](adobe/skills/premiere-bridge/SKILL.md) | **Premiere Pro, Windows.** A self-signed [panel](adobe/skills/premiere-bridge/panel) (CEP 12 ignores debug mode), inspecting sequences and bins, frame export, relinking to transcoded media with before-and-after proof, transcode settings that keep the picture identical. |

### Figma

Connects through Figma's MCP server (`use_figma`, `upload_assets`, `get_screenshot`). Load it with
Figma's own `figma-use` skill, which covers the Plugin API itself.

| Skill | What it's for |
|---|---|
| [figma-mcp](figma/skills/figma-mcp/SKILL.md) | **Core: start here.** House rules (crop images in Figma, never pre-crop; re-read the designer's live edits before restructuring; name frames by position), uploading local files into existing layers and reusing one upload in many, boards of Instagram posts and stories, finding the source file of an image the user shows, screenshots of very large boards, traps (auto-layout white fills, constraints on resize, local fonts). |

### General

| Skill | What it's for |
|---|---|
| [vo-timing](general/skills/vo-timing/SKILL.md) | **Animation keyed to the voice-over.** Word-level timings from an mp3 or wav with faster-whisper, converted to frames at the project frame rate. |
| [project-notes](general/skills/project-notes/SKILL.md) | **Memory between sessions.** One private `NOTES.md` per production (brief, beats, VO timings, file map, verified state, open tasks), read at the start of a task and updated at the end. |

## Requirements

| App | How Claude connects | Tested on |
|---|---|---|
| Houdini | [capoomgit/houdini-mcp](https://github.com/capoomgit/houdini-mcp) | Houdini 21–22 Indie, Windows and macOS |
| Cinema 4D | Maxon's built-in MCP server (2026.4+) or [ttiimmaacc/cinema4d-mcp](https://github.com/ttiimmaacc/cinema4d-mcp) | Cinema 4D 2026–2027 with Redshift, Windows and macOS |
| Unreal Engine | Epic's Unreal MCP plugin + Python remote execution | UE 5.8, Windows |
| After Effects | Included panel, [install.ps1](adobe/skills/aftereffects-bridge/scripts/install.ps1) or [install.sh](adobe/skills/aftereffects-bridge/scripts/install.sh) | AE 2026, Windows and macOS |
| Premiere Pro | Included panel, [install.ps1](adobe/skills/premiere-bridge/scripts/install.ps1) | Premiere 2026, Windows |
| Figma | Figma's MCP server (`use_figma`, `upload_assets`), plus Figma in Chrome for local fonts | Figma, December 2026, Windows |

Setup notes, including the problems we ran into, are in each app's core or bridge skill.

## Installation

**Claude Code, by app.** Add this repo as a plugin marketplace and install the apps you use:

```bash
claude plugin marketplace add dima-rdnv/claude-skills
```

```bash
claude plugin install cinema4d@dima-rdnv
```

The plugins match the folders: `houdini`, `cinema4d`, `unreal`, `adobe`, `figma` and `general`. To get new findings
later, run `claude plugin marketplace update dima-rdnv` and then `claude plugin update
cinema4d@dima-rdnv`. Skills installed this way are named with the plugin first, for example
`cinema4d:cinema4d-redshift`.

**Claude Code, as a git clone.** Use this if you want Claude to add its own findings back into the
skills. Claude Code only looks one folder deep in `~/.claude/skills`, so clone the repo next to it
and link the skills in:

```bash
git clone https://github.com/dima-rdnv/claude-skills.git ~/.claude/claude-skills
```

```bash
~/.claude/claude-skills/link-skills.sh
```

On Windows, run the PowerShell version instead. It makes junctions, so it needs no admin rights:

```powershell
powershell -ExecutionPolicy Bypass -File "$HOME\.claude\claude-skills\link-skills.ps1"
```

Run the script again after a pull that adds, moves or renames a skill. If you linked the skills
before they moved into each app's `skills/` folder, run it again now: it removes the old links. Edits Claude makes through
the links land in the clone, ready to commit.

**Claude apps (claude.ai, Desktop, Cowork).** Add this repo under **Customize > Plugins > Add >
Add marketplace**, or zip one app folder (it holds `.claude-plugin/plugin.json`) and upload it with
**Upload plugin**. A single skill folder can still be zipped and uploaded as a skill. On a Team or
Enterprise plan, an Owner can sync a private copy of this repo for the whole organization.

## How the skills stay current

Each skill ends with a short *Keeping this skill current* section. After a session, Claude writes
down what it learned: verified facts only, fixes to entries that turned out wrong, and each finding
in the skill it belongs to. Anything about one production goes into that production's notes, never
into a skill.

## Contributing

Issues and pull requests are welcome, especially recipes verified on other versions or platforms.
Follow the same rule: say what you tested it on, and mark anything untested *(unverified)*.

## License

[MIT](LICENSE)
