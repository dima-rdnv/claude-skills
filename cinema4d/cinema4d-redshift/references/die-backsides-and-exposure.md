# Die backsides, TSV pads and fitting an exposure rig to a die (verified C4D 2027.0 + Redshift, 8 Dec 2026)

## Outer faces of stacked dies (a DRAM / HBM-style stack)
- The scene's dies were a silicon Cube each (one plain "silicon edge" material on all six sides) plus a separate
  one-quad face just off the active side (0.002 cm), with its own material and a UVW 0–1 across the die. The user
  asked for the "outer materials": the backsides. Done the same way: a one-quad face 0.002 cm off each outer side
  (normal outward, same UV layout), so the cube keeps the edges.
- **Backside material** (thinned silicon): a copy of the edge material with base 0.015, roughness 0.03, and faint
  backgrind marks in the bump: `state.uvwcoord` → `rsmathsubvector` (− the wheel centre, (−10, 0.3, 0) in die UVs,
  so the arcs are nearly straight like a 300 mm grind seen on one die) → `rsmathlengthvector` → `rsmathmul` (× 750)
  → `rsmathsin` → `bumpmap` (`scale` 0.02) → `bump_input`. Six nodes, named. Readable close up, invisible from afar.
- **TSV pads**: TSVs run straight through the die, so the backside pads sit at the front bumps' positions. A copy of
  the scene's own pad cloner (Object mode on a hidden point object) linked to a copy of the bump point object with
  every point moved onto the outer face; the cloned `Pad` cylinder keeps the copper material.
- Ports seen: `rsmathsubvector` `input1/input2/out`, `rsmathlengthvector` `input/out`, `rsmathsin`
  `input/isradians/out`, `bumpmap` `input/scale/inputtype/…/out`.

## Fitting a scanner exposure rig to a die
- The rig (copied from the wafer scenes, 1 mm = 10 cm): per scanner an RS area light the size of the field (26 × 33 mm
  = 260 × 330 cm), a beam Extrude of the slit ∩ field (Spline Mask), the slit keyed to scan across the field, the
  light keyed to step to the next field (261 cm), a Python tag switching the scanner by a "Scanner" menu.
- To fit the field to a 72.9 × 54.8 cm die: **scale the rig's parent null non-uniformly in the field's two world
  axes** ((72.9 / 260, 1, 54.8 / 330)) and leave the beam height axis at 1. Lights, slits, keys, the step and the beams'
  texture projections all follow, with nothing to retype; the children are rotated by multiples of 90°, so no shear.
  Measured the field's world extent from the rectangle's cache before (260 × 330) and after (72.9 × 54.8, centred).
- DRAM lithography for the shot (the user's question): most DRAM layers are exposed with DUV (ArF immersion,
  multi-patterning); leading nodes add EUV at 0.33 NA for a few critical layers; High-NA EUV is not in DRAM production.
  DUV is the safe beam for a DRAM die.

## Matching the rig to another animation's timing
- The user asked to match the exposure rig's keys to an older simplified beam (its profile grew over frames 0–120, its
  material's Radiance fell 10 → 0 over 70–120). Done as: each scanner's keys (slit sweep, light step) scaled in time so
  its first sweep ends at 120 (first key on the far side of the field = end of the sweep; DUV 236.5 → 120, EUV low NA
  245 → 120, EUV high NA already 120); key times and both tangent times scaled together, keys moved first-to-last when
  shrinking (last-to-first when stretching) so none passes a neighbour. Each beam got a Stacking-only copy of its
  material (the originals were shared with the wafer shots) carrying a clone of the user's Radiance track, and each light
  a clone of the same track on its intensity (`[11004]`, values × 100), so the die is not left lit after the beam goes.

## Trap: keep the node material reference alive
- `g = mat.GetNodeMaterialReference().GetGraph(space)` in a loop, then `port.IsValid()` / `GetConnections` on its
  ports raised "ValueError: no target to copy for '<net.maxon.graph.interface.graphmodel>'". Keeping
  `ref = mat.GetNodeMaterialReference()` and `g` in variables that live as long as the ports fixed it.
