# Rescaling a comp tree (e.g. 1080p → 4K) without breaking expressions (verified AE 2026, Dec 2026)

Used on two UI animation trees (63 comps, ~750 shape/text layers, ~2000 expressions, controller sliders
in pixels): every comp ×2, frames rendered with aerender before and after matched to 0.1–0.3/255 mean
(differences only on antialiased edges).

## Method
1. Back up the .aep (`p.save()` then `p.file.copy(...)`), render reference frames from the backup later
   with aerender.
2. Collect the tree: walk precomp layers from the root comps, each comp once (`inSet[comp.id]`).
   Include companion comps that must stay in step (e.g. a mask comp built from duplicates of the same precomps).
3. Per comp: `comp.width *= 2; comp.height *= 2`, add a null named e.g. "4K x2 (… leave at 0,0 / 200 %)"
   with anchor `[0,0]`, position `[0,0]`, scale 200 %, move it to the top, lock it.
4. Every layer that has no parent and is NOT a precomp of the tree: `L.setParentWithJump(nl)`.
   "With jump" keeps the child's own values, so keys, pixel constants in expressions and slider values
   all stay valid in the old units, and text/shapes stay vector-sharp (parent scale is rasterised at full res).
5. Precomp layers whose source is in the tree (its content is already ×2): leave unparented, double the
   **position only** — see the anchor trap below. Scale unchanged.
6. Position expressions on those precomp layers that add pixel offsets (`value[1] + 8 * …`, dock targets,
   `linear(time, …, 130, 1580)`) need their constants doubled: edit the text with exact search/replace and
   report any expression without a rule instead of guessing.
7. Expressions that go through comp space (`toComp`) on a layer now under the null: wrap them,
   `parent.fromComp(q.toComp(p))`, so the result is back in the null's (old) units.
8. Scan every enabled expression for `expressionError`, render, compare, save.
9. Other comps outside the tree that use one of the doubled precomps would now show it at 2×: halve
   that layer's scale there (AE already moved its anchor, see below) and compare against the backup.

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
