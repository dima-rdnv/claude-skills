# Calling the Maxon MCP server from a shell (verified 2027.0, adapter 1.0.0.26, Windows)

- plain HTTP to :5556 gets 401. Run Maxon's relay with its token file instead of
  handling the token: `python <C4D>/resource/mxn_plugins/mcp_adapter/scripts/stdio_relay.py
  http://127.0.0.1:5556/mcp --token-file %APPDATA%/Maxon/Maxon Cinema 4D 2027_<id>/prefs/mcp/token`,
  newline JSON-RPC: initialize → notifications/initialized → tools/call. An `exec_python` reply that
  times out after 30 s ("adapter dispatch timed out") keeps running in C4D — never resend.
  Verified 2027.0 (adapter 1.0.0.26, Windows): one relay process per call, the three messages written
  to its stdin at once, works for every tool; `exec_python` (`code`, `timeout_seconds`) answers with
  text content holding JSON `{"stdout": …, "warnings": [...]}`. Keep the code in a file and send it —
  a session whose own cinema4d tools disconnected kept working this way.
- A session started before C4D never gets its own cinema4d tools (the client connects at startup); this relay
  reached the user's open GUI scene anyway (verified 9 Dec 2026). Find the document by name and check the current
  take is Main before editing.
- Helper: `python -I scripts/c4d_mcp_call.py ping`, `… list_documents`, `… TOOL '{"json": "args"}'`,
  `… py script.py [timeout_s] [undo]` (sends the file as `exec_python`; `undo` passes `"undo": true`, and the
  script still calls `add_undo_create` / `add_undo_change` for each edit). It uses the C4D that is **running**
  (else `C4D_YEAR`, else the newest installed) and that version's token (Windows paths): with 2026 open and 2027
  installed, the 2027 token was rejected with "rejected this token (401)" (verified 17 Dec 2026).
- **Write scripts that contain Windows paths with the file-writing tool, not a shell heredoc.** In the
  Bash tool, `"\\03 …"` inside a quoted heredoc arrived as `"\03 …"` (a Python octal escape, so
  `LoadDocument` silently returned None), and `"…\\${N}_"` arrived as `"…\${N}_"`. Prefer
  `os.path.join(folder, name)` or raw strings in files written with Write/Edit (verified 2027.0).
- `c4d.documents.KillDocument` on the active document inside `exec_python` closes it fine, but the
  call then ends with "ReferenceError: the object 'c4d.documents.BaseDocument' is not alive" (the
  adapter's own `doc`); the script's stdout is intact. `SetActiveDocument` to another open one after.
- macOS (verified 2027.0): relay at `/Applications/Maxon Cinema 4D 2027/resource/mxn_plugins/mcp_adapter/
  scripts/stdio_relay.py`, token at `~/Library/Preferences/Maxon/Maxon Cinema 4D 2027_<id>/prefs/mcp/token`;
  `/usr/bin/python3` runs it. `scripts/c4d_mcp_call.py` has Windows paths — point its C4D, RELAY and
  TOKEN at these. Pass `"undo": true` in the exec_python arguments for edits. `capture_viewport`
  answers with an `image` content item (base64 `data`, `mimeType` image/png) — decode it to a file.
  On Windows the helper now saves image items itself (`image saved: <path>`; folder from
  `C4D_MCP_IMAGE_DIR`, default the current one). Before that it printed only their first 500 characters.
- macOS Commandline (verified 2027.0): `"/Applications/Maxon Cinema 4D 2027/Commandline.app/Contents/MacOS/Commandline"
  g_licenseModel=LICENSEMODEL::MAXONAPP -render scene.c4d -take NAME -frame F F -oresolution W H -oimage /abs/prefix`
  rendered Redshift while the GUI was open (6–90 s per small frame). The file name came out `prefix_0030.png` for one
  scene and `prefix0030.png` for another (render-setting name format): list the folder rather than guess.
- A relay call that gets no answer within the client's timeout keeps waiting in C4D; kill your own relay
  processes before C4D frees up, or the queued request runs later.
