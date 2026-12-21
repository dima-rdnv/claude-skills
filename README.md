<div align="center">

# Claude skills for 3D and motion design

**Production-tested know-how that lets Claude work in Houdini, Cinema 4D, Unreal Engine,<br>
After Effects, Premiere Pro and Figma.**

[![Houdini](https://img.shields.io/badge/Houdini-7_skills-FF4713?logo=houdini&logoColor=white)](#houdini)
[![Cinema 4D](https://img.shields.io/badge/Cinema_4D-8_skills-011A6A?logo=cinema4d&logoColor=white)](#cinema-4d)
[![Unreal Engine](https://img.shields.io/badge/Unreal_Engine-8_skills-313131?logo=unrealengine&logoColor=white)](#unreal-engine)
[![After Effects](https://img.shields.io/badge/After_Effects-4_skills-9999FF?labelColor=00005B)](#after-effects-and-premiere-pro)
[![Premiere Pro](https://img.shields.io/badge/Premiere_Pro-1_skill-9999FF?labelColor=00005B)](#after-effects-and-premiere-pro)
[![Figma](https://img.shields.io/badge/Figma-1_skill-F24E1E?logo=figma&logoColor=white)](#figma)
[![General](https://img.shields.io/badge/General-3_skills-6e7781)](#general)

[![Install in Claude Code](https://img.shields.io/badge/Install_in_Claude_Code-D97757?style=for-the-badge&logo=claude&logoColor=white)](#installation)
[![After Effects bridge](https://img.shields.io/badge/After_Effects_bridge-download-9999FF?style=for-the-badge&labelColor=00005B)](adobe/aftereffects-bridge#readme)

![32 skills](https://img.shields.io/badge/skills-32-blue)
![Windows | macOS](https://img.shields.io/badge/Windows_%7C_macOS-tested-2ea44f)
[![MIT license](https://img.shields.io/badge/license-MIT-lightgrey)](LICENSE)

</div>

Through MCP, Claude can already call an app's Python API. What it lacks is the knowledge you only
get by doing the work: which parameter ID does the job, which call crashes the editor, which setup
looked right and did nothing. These [Agent Skills](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview)
hold that knowledge. Each one was written during real production work and grows with every session.

- **Verified or labelled.** A recipe goes in only after it worked in a real scene, with the version
  and OS it was tested on. Anything else is marked *(unverified)*.
- **Dead ends included.** Approaches that failed are written down with the reason, so Claude doesn't
  try them again.
- **One core skill per app.** Claude loads it every time it touches that app, and it says which of
  the other skills to load for the task.

## At a glance

| App | Skills | How Claude connects | Tested on |
|---|:-:|---|---|
| [**Houdini**](#houdini) | 7 | [capoomgit/houdini-mcp](https://github.com/capoomgit/houdini-mcp), headless `hython` | Houdini 21–22 Indie · Windows, macOS |
| [**Cinema 4D**](#cinema-4d) | 8 | Maxon's built-in MCP server (2026.4+) or [ttiimmaacc/cinema4d-mcp](https://github.com/ttiimmaacc/cinema4d-mcp), headless `c4dpy` | C4D 2026–2027 + Redshift · Windows, macOS |
| [**Unreal Engine**](#unreal-engine) | 8 | Epic's Unreal MCP plugin, Python remote execution | UE 5.8 · Windows |
| [**After Effects**](#after-effects-and-premiere-pro) | 4 | [Claude Bridge panel](adobe/aftereffects-bridge#readme) (included) | AE 2026 · Windows, macOS |
| [**Premiere Pro**](#after-effects-and-premiere-pro) | 1 | [Bridge panel](adobe/premiere-bridge/SKILL.md#installing-and-finding-it-verified) (included) | Premiere 2026–2027 · Windows |
| [**Figma**](#figma) | 1 | Figma's MCP server, Figma in Chrome for local fonts | Figma, Dec 2026 · Windows |
| [**General**](#general) | 3 | No app needed | Python, ffmpeg |

## How it fits together

How Claude reaches each app:

```mermaid
flowchart LR
  CC(["Claude Code<br/>+ these skills"])
  CC -- "MCP" --> H["Houdini"]
  CC -- "MCP · c4dpy" --> C["Cinema 4D"]
  CC -- "MCP · Python" --> U["Unreal Engine"]
  CC -- "MCP" --> F["Figma"]
  CC -- "signed scripts<br/>via a folder" --> P{{"Bridge panel"}}
  P --> AE["After Effects"]
  P --> PR["Premiere Pro"]
```

And the hand-offs between apps that the skills cover:

```mermaid
flowchart LR
  H["Houdini"] -- "Alembic, VDB" --> C4D["Cinema 4D<br/>+ Redshift"]
  C4D -- "camera" --> H
  C4D -- "FBX, Alembic,<br/>materials" --> UE["Unreal Engine<br/>Path Tracer"]
  C4D -- "renders, 3D camera,<br/>nulls" --> AE["After Effects"]
  H -- "GL passes" --> AE
  VO["Voice-over"] -- "word timings<br/>in frames" --> AE
  M["Music"] -- "beat grid,<br/>cut list" --> PR["Premiere Pro"]
```

## The skills

The skills sit in one folder per app: [`houdini/`](houdini), [`cinema4d/`](cinema4d),
[`unreal/`](unreal), [`adobe/`](adobe), [`figma/`](figma) and [`general/`](general).
**Core** marks the skill to start with.

### Houdini

| Skill | Use it for |
|---|---|
| [houdini-mcp](houdini/houdini-mcp/SKILL.md) | **Core.** Setup on Windows and macOS, call timeouts, keeping sims from cooking on every call, `hou` API traps, caching long sims in the background. |
| [houdini-pop-particles](houdini/houdini-pop-particles/SKILL.md) | **Particle sims that behave.** Collisions that really contain particles, bursts, spray slow-down, following a moving piston, clumping, speed ramps. |
| [houdini-pyro-smoke](houdini/houdini-pyro-smoke/SKILL.md) | **Smoke and fire in a moving container.** CAD colliders with velocity, exhaust through a valve, dissipation in real units, caching. |
| [houdini-vdb-surfacing](houdini/houdini-vdb-surfacing/SKILL.md) | **Particles into liquid blobs.** VDB from particles, smoothed SDF, mesh with the colour transferred back, blob-count checks. |
| [houdini-flipbook](houdini/houdini-flipbook/SKILL.md) | **Previews and comp passes.** Flipbooks to image sequences, OpenGL passes with real alpha, a camera copied from Cinema 4D. |
| [houdini-network-layout](houdini/houdini-network-layout/SKILL.md) | **Networks people can read.** Numbered boxes, sticky notes, grid layout, and a safe way to delete "unused" nodes. |
| [houdini-to-cinema4d](houdini/houdini-to-cinema4d/SKILL.md) | **Sims out to Cinema 4D.** The Alembic export chain that works (`width`, not `pscale`), VDBs for RS Volume, one-frame test exports. |

### Cinema 4D

Step-by-step setup: [cinema4d-mcp/SETUP.md](cinema4d/cinema4d-mcp/SETUP.md).

| Skill | Use it for |
|---|---|
| [cinema4d-mcp](cinema4d/cinema4d-mcp/SKILL.md) | **Core.** Both MCP servers and their setup, `exec_python` rules, headless `c4dpy` for long jobs, Render Queue traps, what changes after an upgrade. |
| [cinema4d-redshift](cinema4d/cinema4d-redshift/SKILL.md) | **Redshift materials and renders.** Node materials by script with node and port IDs, look recipes, fast render settings, dead ends. |
| [cinema4d-particles](cinema4d/cinema4d-particles/SKILL.md) | **Native particles (2024+).** Emitters and groups, Data Mapper, Condition and Reproduce, measured forces, Cloner on particles. |
| [cinema4d-alembic](cinema4d/cinema4d-alembic/SKILL.md) | **Alembic in.** Importer options, frame mapping, particle channels, point attributes as vertex maps driving MoGraph. |
| [cinema4d-rigging](cinema4d/cinema4d-rigging/SKILL.md) | **Control rigs.** User data, Python tag drivers, even-speed travel along a spline, a slider-crank piston, the one-frame tag lag. |
| [cinema4d-takes](cinema4d/cinema4d-takes/SKILL.md) | **Variants as takes.** Overrides, per-take cameras and render settings, shot takes from an edit camera, rendering many takes. |
| [cinema4d-render-preview](cinema4d/cinema4d-render-preview/SKILL.md) | **Letting Claude see the render.** Small renders as base64 JPEG, crops and contact sheets, numeric checks, reference comparisons. |
| [cinema4d-motion-tracker](cinema4d/cinema4d-motion-tracker/SKILL.md) | **Camera tracking from Python.** Reading solves and why they stop, extending past an occlusion, de-jittering, real-world scale. |

### Unreal Engine

| Skill | Use it for |
|---|---|
| [unreal-mcp](unreal/unreal-mcp/SKILL.md) | **Core.** Enabling the MCP plugin, Python remote execution with [ue_exec.py](unreal/unreal-mcp/scripts/ue_exec.py), viewport captures, calls that crash the editor. |
| [unreal-materials-python](unreal/unreal-materials-python/SKILL.md) | **Materials from code.** Materials, functions and parameter collections, Custom HLSL, injecting a function into existing materials. |
| [unreal-sequencer-python](unreal/unreal-sequencer-python/SKILL.md) | **Sequences and renders.** Keyed cine cameras and camera rails, camera cuts, Movie Render Queue jobs and presets. |
| [cinema4d-to-unreal](unreal/cinema4d-to-unreal/SKILL.md) | **Cinema 4D scenes into Unreal.** FBX with material slots, Redshift graphs turned into material instances, MoGraph as Alembic, the look matched to a Redshift frame. |
| [unreal-led-volume-rig](unreal/unreal-led-volume-rig/SKILL.md) | **LED rooms and CAVEs.** A Cinema 4D rig read headless, screens that meet edge to edge, one render per screen. |
| [unreal-editor-tools](unreal/unreal-editor-tools/SKILL.md) | **Buttons for the artist.** A custom menu at every editor start, undoable actions, dialogs, the viewport camera. |
| [unreal-content-management](unreal/unreal-content-management/SKILL.md) | **Reorganising without breaking.** Batch moves and redirectors, moving maps safely, World Partition levels, backups. |
| [unreal-ultra-dynamic-sky](unreal/unreal-ultra-dynamic-sky/SKILL.md) | **Ultra Dynamic Sky.** Swapping it in, its ~1000 Blueprint variables through MCP, exposure locked for renders. |

### After Effects and Premiere Pro

Neither app has an MCP server, so each gets a small panel, included here. Claude drops a script
into a folder (After Effects runs only Claude's signed ones), the panel runs it and writes the
result back.

<table>
<tr>
<td width="55%"><img src="docs/images/ae-bridge-panel.png" alt="The Claude Bridge panel in After Effects: a Stop button, the inbox it watches, and a log of the scripts it ran"></td>
<td>
<b>Claude Bridge for After Effects</b><br>
Windows and macOS. Every script is one undo step, only Claude's signed scripts run, and open
dialogs don't stop it.<br><br>
<a href="adobe/aftereffects-bridge#readme">Install guide and download →</a>
</td>
</tr>
</table>

| Skill | Use it for |
|---|---|
| [aftereffects-bridge](adobe/aftereffects-bridge/SKILL.md) | **Core for After Effects.** The panel, comps and keys, preview frames, render-queue exports, Cinema 4D cameras matched to 0.04 px, keys retimed to a voice-over. |
| [aftereffects-expression-rigs](adobe/aftereffects-expression-rigs/SKILL.md) | **Expression rigs.** One controller with sliders, seamless loops, a looping 3D spiral flythrough, depth fog. |
| [aftereffects-look-matching](adobe/aftereffects-look-matching/SKILL.md) | **Matching a reference look.** Exact display values with `sampleImage`, a look signature, an optimiser on a sandbox copy. |
| [aftereffects-scripting](adobe/aftereffects-scripting/SKILL.md) | **macOS shell, no panel.** AppleScript plus ExtendScript for comps, markers, shot tables and review comps. |
| [premiere-bridge](adobe/premiere-bridge/SKILL.md) | **Premiere Pro, Windows.** Its own panel, sequences and bins, frame export, relinking to transcoded media with before-and-after proof. |

### Figma

| Skill | Use it for |
|---|---|
| [figma-mcp](figma/figma-mcp/SKILL.md) | **Core.** Crop images in Figma (never pre-crop), local files into existing layers, Instagram boards, large-board screenshots, layout and font traps. Load it with Figma's own `figma-use`. |

### General

| Skill | Use it for |
|---|---|
| [vo-timing](general/vo-timing/SKILL.md) | **Animation keyed to the voice-over.** Word timings from an mp3 or wav with faster-whisper, in frames at the project rate. |
| [edit-to-music](general/edit-to-music/SKILL.md) | **Cutting footage to music.** Fast footage review, exact tempo and downbeats, music edited to length, frame-exact cuts for Premiere, After Effects or ffmpeg. |
| [project-notes](general/project-notes/SKILL.md) | **Memory between sessions.** One private `NOTES.md` per production, read at the start of a task and updated at the end. |

## Installation

### Claude Code, by app (recommended)

Add this repo as a plugin marketplace, then install the apps you use:

```bash
claude plugin marketplace add dima-rdnv/claude-skills
```

```bash
claude plugin install cinema4d@dima-rdnv
```

The plugins match the folders: `houdini`, `cinema4d`, `unreal`, `adobe`, `figma` and `general`.
Skills installed this way are named with the plugin first, for example `cinema4d:cinema4d-redshift`.
To get new findings later:

```bash
claude plugin marketplace update dima-rdnv
```

```bash
claude plugin update cinema4d@dima-rdnv
```

The After Effects and Premiere panels are installed separately: see the
[After Effects bridge guide](adobe/aftereffects-bridge#readme) and the Premiere skill's
[install steps](adobe/premiere-bridge/SKILL.md#installing-and-finding-it-verified).

<details>
<summary><b>Claude Code, as a git clone</b> (if you want Claude to add its findings back)</summary>

Claude Code only looks one folder deep in `~/.claude/skills`, so clone the repo next to it and link
the skills in:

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

Run the script again after a pull that adds, moves or renames a skill. Edits Claude makes through
the links land in the clone, ready to commit.

</details>

<details>
<summary><b>Claude apps</b> (claude.ai, Desktop)</summary>

Zip a skill folder (the folder itself, with `SKILL.md` inside) and upload it in Claude's Skills
settings.

</details>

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
