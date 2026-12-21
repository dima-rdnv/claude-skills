<div align="center">

# Claude Bridge for After Effects

**Lets Claude drive After Effects without an MCP server.**<br>
A small panel runs the scripts Claude drops into a folder, one undo step each, and writes the results back.

[![Download](https://img.shields.io/badge/Download-Claude_Bridge_2.1.1-9999FF?style=for-the-badge&labelColor=00005B)](https://github.com/dima-rdnv/claude-skills/releases/latest)
[![The skill](https://img.shields.io/badge/The_skill-SKILL.md-D97757?style=for-the-badge&logo=claude&logoColor=white)](SKILL.md)

![After Effects 2026](https://img.shields.io/badge/After_Effects-2026-9999FF?labelColor=00005B)
![Windows | macOS](https://img.shields.io/badge/Windows_%7C_macOS-tested-2ea44f)
![Signed scripts only](https://img.shields.io/badge/scripts-signed_only-555)

<img src="../../docs/images/ae-bridge-panel.png" width="500" alt="The Claude Bridge panel in After Effects: a Stop button, the inbox it watches, and a log of the scripts it ran">

<sub>The panel with a sample session.</sub>

</div>

## How it works

```mermaid
sequenceDiagram
  autonumber
  participant C as Claude
  participant F as Bridge folder
  participant P as Claude Bridge panel
  participant AE as After Effects
  C->>F: signed script → inbox/
  P->>F: checks inbox/ once a second
  P->>P: checks the signature
  P->>AE: runs it as one undo step
  AE-->>P: result or error with line number
  P->>F: outbox/<script>.json
  F-->>C: reads the result
```

- **After Effects is left alone while idle.** The panel only calls it when a script is waiting, and
  open dialogs (Project Settings, say) don't stop the bridge.
- **Every script is one undo step** named `Claude: <script>`, so Ctrl+Z (Mac: Cmd+Z) reverts it.
- **Only Claude's scripts run.** See [Security](#security).

## Install

You need After Effects 2026 and Claude Code. Where each part goes:

| What | Windows | macOS |
|---|---|---|
| **The skill** (`aftereffects-bridge` folder): tells Claude how to use the bridge | `C:\Users\<you>\.claude\skills\` | `~/.claude/skills/` |
| **The panel** (`com.claude.aebridge`): runs inside After Effects | `%APPDATA%\Adobe\CEP\extensions\` | Installed by `install.sh` |
| **The bridge folder** (`inbox`, `outbox`, `done`): created by the panel | `Documents\ClaudeBridge` | `~/Documents/ClaudeBridge` |

Instead of copying the skill folder you can install it as a plugin:
`claude plugin marketplace add dima-rdnv/claude-skills`, then `claude plugin install adobe@dima-rdnv`.
The panel still needs the steps below.

### Windows

1. [Download the zip](https://github.com/dima-rdnv/claude-skills/releases/latest) and unpack it.
2. Copy `aftereffects-bridge` into your skills folder and `com.claude.aebridge` into the CEP
   extensions folder (create `CEP\extensions` if it doesn't exist). Copy the panel folder as it is:
   it is signed, and After Effects refuses it if a file changes.
3. In After Effects: **Edit › Preferences › Scripting & Expressions** › turn on *Allow Scripts to
   Write Files and Access Network*.
4. Restart After Effects, open **Window › Extensions › Claude Bridge** and dock it. It should say
   `Bridge 2.1.1 ready`. A docked panel opens with After Effects from then on.

### macOS

A panel signed on Windows doesn't load in After Effects on a Mac, so the Mac signs its own copy.

1. Copy `aftereffects-bridge` to `~/.claude/skills/` (from the zip, or install the plugin).
2. Quit After Effects and run:
   ```bash
   bash ~/.claude/skills/aftereffects-bridge/scripts/install.sh
   ```
   The first run prints three commands that download Adobe's signing tool into
   `~/.claude/cep-signing`. Run them, then run `install.sh` again. On Apple Silicon the tool needs
   Rosetta (`softwareupdate --install-rosetta`). You can also ask Claude to do this step.
3. In After Effects: **After Effects › Settings › Scripting & Expressions** › turn on *Allow Scripts
   to Write Files and Access Network*.
4. Open **Window › Extensions › Claude Bridge**. It opens large and floating at first: dock it.
5. If macOS asks whether After Effects or the app Claude runs in may use your Documents folder,
   allow it, or ask Claude to move the bridge to a folder outside Documents, Desktop and Downloads.
   Without Apple's Command Line Tools each script may pop up an "install developer tools" dialog:
   run `xcode-select --install` once.

Used the older version (`ClaudeBridge.jsx` under Window, or in a `ScriptUI Panels` folder)? Delete
it so two bridges never run at once. The install scripts do this for you.

## Using it

Tell Claude "the AE bridge is running". The status line shows the inbox folder; tell Claude that
path if you changed it. **Stop** pauses the bridge (scripts wait in `inbox`), **Start** picks up
again. Closing the panel stops it until you reopen it.

| You see | What it means |
|---|---|
| `OK 012_name.jsx (41 ms)` | The script ran; Claude reads its result. |
| `FAIL … – line 12: …` | The script threw. Claude gets the message and line and fixes it. |
| `REJECTED … signature expired` | A script waited more than an hour (for example, sent while After Effects was closed). Harmless: Claude sends it again. |
| `Waiting for After Effects… 8 s` | After Effects is busy (rendering, saving, a heavy comp). The script runs when it answers. |

Quitting After Effects with a big project can take a minute or two ("Not Responding" for a while).
That is After Effects itself, not the panel.

## Security

The first time Claude sends a script it creates a secret key, `~/.claude/ae-bridge.key` (never
inside the bridge folder), and signs every script with it. The panel refuses anything without a
valid signature: files dropped into `inbox` by another program, another person or a synced folder,
and scripts that were changed after signing, are older than an hour or already ran. Refused files go
to `rejected/`.

It doesn't limit what Claude's own scripts can do: they run with your user's rights, like any After
Effects script. Keep the bridge folder out of OneDrive, Dropbox and Google Drive. To revoke the key,
delete `ae-bridge.key`; Claude makes a new one with its next script. Signing uses `openssl`, which
comes with Git for Windows (Claude Code's shell) and with macOS.

## Housekeeping and troubleshooting

- Preview frames land in `outbox` and old scripts in `done`. Clear them whenever you like; keep the
  folders.
- `bridge.log` lists what ran and when (trimmed to 7 days on its own). `heartbeat.json` is rewritten
  every few seconds while the panel is open. If a script seems stuck, Claude reads both to tell
  whether the panel was closed, stopped, or After Effects was busy.
- **Updating:** on Windows, replace the `com.claude.aebridge` folder; on a Mac, update the skill and
  run `install.sh` again. Then close and reopen the panel.

## For maintainers

The panel source is in [`panel/`](panel). After editing it, re-sign and reinstall with
[`scripts/install.ps1`](scripts/install.ps1) (Windows) or [`scripts/install.sh`](scripts/install.sh)
(macOS); an edited file breaks the signature. [`scripts/make-release.ps1`](scripts/make-release.ps1)
builds the download zip: it signs the panel, adds this README and the skill, and writes
`Claude-Bridge-for-After-Effects-<version>.zip`. Never share or commit the signing kit
(`~/.claude/cep-signing`).
