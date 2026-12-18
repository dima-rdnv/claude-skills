# Per-take animation and per-take rig offsets (verified C4D 2027.0, c4dpy + Commandline, Dec 2026)

Use case: one scene, several shots whose rig needs DIFFERENT animation over overlapping frame ranges (e.g. an engine crank
keyed differently per shot, handles that overlap), plus a rig-internal offset that only some takes use. No variant files.

## A take with its own animation track
- An override of an **animated** parameter holds its own track. `FindOrAddOverrideParam(td, node, did, value)` on an
  animated parameter (user data included) **copies the Main track into the BaseOverride** right away: `ov.GetCTracks()`
  lists it. Re-key that copy (`tr.GetCurve()`, delete the keys, add your own). Don't `InsertTrackSorted` a new track as
  well: the override then holds two tracks of the same parameter.
- Main keeps its own track, so every other take renders as before.
- Verified: `td.TakeToDocument(take)` has exactly one track for the parameter, the take's; sampled per frame it matched the
  intended Hermite curve to 0.0005°; a Commandline render with `-take <child of that take>` showed the rig at the take's
  values (child takes inherit the animated override).
- Check with `TakeToDocument`, not with `SetCurrentTake` + `ExecutePasses` on the document you just built: in a fresh
  in-memory test that returned Main's animated value for the take; after save and reload the same call returned the take's.
- Spline keys with explicit tangents: clear `NBIT_CKEY_AUTO` (and `NBIT_CKEY_CLAMP`), tangent length h/3 with value
  slope·h/3 on each side (h = time to that neighbour); with collinear tangents no BREAK bit is needed.
- Keep the override track's keys only around the shot (outside its keys the curve holds); the render ranges, handles
  included, must lie between the first and the last key.

## A take-switchable offset inside an XPresso rig
- Add user data with a **neutral default** (0 for an added phase) to the rig's control object, wire it into a free input
  of an existing node, override it per take. The rig, and every take that doesn't override it, stays as it was.
- Object node output port for user data: `port = objnode.AddPort(c4d.GV_PORT_OUTPUT, ud_descid, c4d.GV_PORT_FLAG_IS_VISIBLE,
  True)`, then `port.Connect(math_node.GetInPorts()[1])`. A Math node's unconnected input values sit in its operator
  container: `node.GetOperatorContainer().GetContainer(2000).GetFloat(1001)` (second input); function in
  `node[c4d.GV_MATH_FUNCTION_ID]` (`c4d.GV_ADD_NODE_FUNCTION` = add); assert the value you replace is the neutral one.
- Find the node by wiring, not by name or order: follow `port.GetDestination()` from a start node to the object nodes it
  reaches (`node[c4d.GV_OBJECT_OBJECT_ID]`).
- **GvPort wrappers do not compare equal** (`q == port` was False for the same port): match `q.GetNode() == node and
  q.GetSubID() == port.GetSubID()`.
- Match the unit of the chain you feed: a plain `DTYPE_REAL` (`DESC_UNIT_FLOAT`) holding degrees went straight into a chain
  that works in degrees; the rig's own crank control holds radians and goes through a rad -> deg node first.
- Proof that nothing else changed: load the source file next to the new one and compare the driven objects (positions,
  the control value) on Main at several frames of other shots: identical to 1e-6.
- Several parameters of one node overridden in one take share a single BaseOverride (the animated one and the offsets);
  pass takes below inherit all of them (checked per pass with `TakeToDocument`).
