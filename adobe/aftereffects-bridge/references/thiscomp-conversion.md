# Converting comp("…") expressions to thisComp + an Essential Properties chain (verified AE 2026, Dec 2026)

Used on two animation trees (52 nested comps, 2,114 expressions reading a CONTROLS layer by comp path). The user had
moved the master CONTROLS into a new comp, and 1,968 expressions failed ("layer named 'CONTROLS' is missing", AE
disables each failing expression). After the conversion: 0 errors project-wide, untouched trees pixel-identical, and a
change on the master CONTROLS reached comps three levels down.

## Method
1. Inventory, read-only: every `CONTROLS` layer (comp, effects, matchNames, keys), every expression containing
   `comp(`, grouped by comp and by the comp it names, and whether any path points at a layer other than CONTROLS
   (here none). Check the nested instances' `startTime`, `stretch` and time remap: with offsets, relayed timing values
   would need converting.
2. Plan offline in Python from a JSON dump of the expressions:
   - names each comp reads: literal args of the wrapper (`K("Sweep start (s)")` where `function K(n) { return
     CL.effect(n)(1); }` and `var CL = comp("…").layer("CONTROLS")`), `CL.effect("…")`, and direct
     `comp("…").layer("CONTROLS").effect("…")`. Match the literal with `"([^"]+)"`: names like `Sweep start (s)`
     contain parentheses, and a `[^)]*` pattern silently drops them. Flag any non-literal argument.
   - needs(comp) = its own names + needs of every nested comp (to relay them down) − effects its CONTROLS already has.
     Post-order over the tree. Masters need nothing.
3. Back up the .aep, render reference frames of every tree that still works.
4. One script, check pass first (comps exist, CONTROLS where expected, sources present, no clashing overrides; abort
   without changes otherwise), then:
   - a local CONTROLS (empty shape layer, `moveToBeginning`) in each comp that has none;
   - one control per needed name, same name and type as the source, value copied (Slider / Checkbox / Color). A
     dropdown is relayed as a Slider carrying its index: the readers only use the number;
   - each relayed control's property `addToMotionGraphicsTemplateAs(comp, name)` (added in reverse, since the panel
     lists the last added first);
   - on every instance in a parent of the tree:
     `layer.property("ADBE Layer Overrides").property(name).expression = 'thisComp.layer("CONTROLS").effect("name")(1)'`;
   - replace `comp("X").layer("CONTROLS")` with `thisComp.layer("CONTROLS")` and set `expressionEnabled = true`
     (the failing ones were disabled).
   52 comps: 48 new CONTROLS, 329 relayed controls, 313 Essential Properties, 348 overrides, 2,114 rewrites in 9 s.
5. Check: `expressionError` over the whole project, leftover `comp("X")` strings, still-disabled expressions.
6. Prove the chain in a render: change a master colour and a timing slider, render the master comp, check that both
   changed where expected (lines red, fewer marks three levels down), restore the exact values, render again: it must
   match the first render. `saveFrameToPng` is async, so each state goes in its own script.

## Consequences to tell the user
- A nested comp rendered **on its own** (aerender of the nested comp, texture exports) now uses its own CONTROLS
  values, which are copies: change the master and a standalone render won't follow. Render through the parent, or set
  the nested CONTROLS too.
- A top-level comp that read the master by path (a mask or export comp with no parent) gets a plain copy of the
  values; it has to be kept in step by hand.
- Old comps outside the tree that use the same precomps keep the copied values (no override expressions there).
