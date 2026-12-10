# Rescaling a comp tree (e.g. 1080p → 4K) without breaking expressions (verified AE 2026, Dec 2026)

Used on two UI animation trees (63 comps, ~750 shape/text layers, ~2000 expressions, controller sliders
in pixels): every comp ×2, frames rendered with aerender before and after matched to 0.1–0.3/255 mean
(differences only on antialiased edges). The final baked version was pixel-identical to the
helper-parent version.

## The user's rules
- **Helper parents are empty shape layers** (`comp.layers.addShape()`, named, no contents), never
  `layers.addNull()`: a null is a solid in the project's Solids folder, and deleting those solids from the
  project panel breaks the comps. (This run used nulls and had to remove 63 solids afterwards.)
- **Delete the helper at the end.** Deleting a parent bakes its transform into the children (AE keeps
  their look: scale 200 %, position ×2), so no helper stays behind in the user's comps.
- **Continuously Rasterize (collapse transformations) only when a nested comp is deliberately NOT
  scaled up** — it is heavy and drops some effects. After scaling the nested comps natively, switch it
  off on their layers (verified: identical at 100 %, text equally crisp when the precomp is scaled to 60 %).

## Method
1. Back up the .aep (`p.save()` then `p.file.copy(...)`); render reference frames from the backup with
   aerender for the comparison later.
2. Collect the tree: walk precomp layers from the root comps, each comp once (`inSet[comp.id]`).
   Include companion comps that must stay in step (e.g. a mask comp built from duplicates of the same precomps).
3. Per comp: `comp.width *= 2; comp.height *= 2`, add the helper shape layer with anchor `[0,0]`,
   position `[0,0]`, scale 200 %, at the top.
4. Every layer that has no parent and is NOT a precomp of the tree: `L.setParentWithJump(helper)`.
   "With jump" keeps the child's own values, so the content doubles while keys, pixel constants in
   expressions and slider values still work in the old units. Shapes and text stay vector-sharp.
5. Precomp layers whose source is in the tree (content already ×2): leave unparented, double the
   **position only** — see the anchor trap below. Scale unchanged.
6. Position expressions on those precomp layers that add pixel offsets (`value[1] + 8 * …`, dock targets,
   `linear(time, …, 130, 1580)`): double the constants with exact search/replace; report any expression
   without a rule instead of guessing.
7. Render and compare (step 1 frames, downscaled with `INTER_AREA`).
8. Bake and delete the helper. Before deleting, every child's transform expression that returns absolute
   values must be multiplied, because AE's compensation does not touch expressions: scale results
   `[s, s]` → `[2 * s, 2 * s]`, `[100 * g, 100]` → `[200 * g, 200]` (only the final array; an expression
   that multiplies `value` follows by itself), pixel offsets added to `value` ×2, `toComp`-based positions
   back to comp units. Validate all expressions against the rules first and change nothing if one has no rule.
   Done explicitly here (record values, `L.parent = null`, set position/scale ×2, edit the expressions, remove
   the helper and its solid): 743 layers, 335 expression edits, 0 expression errors, pixel-identical frames.
9. Other comps outside the tree that use one of the doubled precomps would now show it at 2×: halve
   that layer's scale there (AE already moved its anchor, see below) and compare against the backup.
10. Scan every enabled expression for `expressionError`, save.

## Traps
- **AE rescales a precomp layer's anchor point itself** when its source comp's size changes,
  proportionally (960.5, 492.5 → 1921, 985). Doubling the anchor in the script as well gave ×4 and
  pushed nested content off-frame (empty renders two levels up). Double position only; static anchors
  follow by themselves (not checked for keyed or expression-driven anchors).
- **`Property.value` is the post-expression value.** `P.setValue(x2(P.value))` on a position with an
  expression baked the expression's current offset into the static value (a label 290 px off, a strip
  12 px low). Read `P.valueAtTime(comp.time, true)` (pre-expression) instead. If it already happened and
  the expression is `value + offset(t)` with the offset doubled too, the original static ×2 is
  `2·S − post(tCTI)` at the same playhead, which came out exactly round in every case.
- aerender `-output "$DIR\\$4_[#####].tif"` inside a bash function: `\$4` lost the separator and every
  render overwrote one file in the parent folder. Build the path first:
  `o="$(cygpath -w "$PWD/$name")_[#####].tif"`.
- Dense fans of semi-transparent hairlines carry ~3 % less total alpha at 4K downscaled than at 1080p
  (lines drawn at their true width instead of smeared across pixels) — not a placement error; check the
  crops by eye.
