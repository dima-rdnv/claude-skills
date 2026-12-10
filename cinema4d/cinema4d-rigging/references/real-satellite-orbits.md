# Real satellites around a C4D globe: public orbit data → live Python Generator (verified C4D 2027.0, Windows, Dec 2026)

## Data
- CelesTrak GP API, no account: `https://celestrak.org/NORAD/elements/gp.php?GROUP=active&FORMAT=csv`
  (~17k active satellites in Dec 2026, ~11k of them Starlink). Other groups (`starlink`, `military`, `resource`,
  `gnss`, `geo`, …) are separate downloads. CSV columns are OMM fields.
- **One download per group per data refresh (every 2 h).** A repeat request gets a short text ("GP data has not
  updated since your last successful download …") instead of CSV, and repeated requests risk an IP block. Save the
  first response to a file; never pipe it straight into a one-off script. When refused, schedule a few spaced
  attempts (e.g. every 30 min) in a background job; don't poll. (Seen: refused at 12:01 UTC after a download at
  11:57; the 13:00 UTC attempt got fresh data.)
- The full catalogue including debris needs a Space-Track account. Classified military satellites have no public
  elements, so they can't be shown "for real".
- Python: `pip install sgp4`, then
  `from sgp4 import omm; from sgp4.api import Satrec, jday; for f in omm.parse_csv(fh): s = Satrec(); omm.initialize(s, f)`,
  `err, r, v = s.sgp4(jd, fr)`: TEME, km and km/s. A non-zero `err` means decayed or invalid: skip it.

## Frames
- TEME → Earth-fixed: `th = sgp4.propagation.gstime(jd + fr)`; x' = cos th·x + sin th·y, y' = −sin th·x + cos th·y,
  z' = z (polar motion ignored).
- **C4D Sphere primitive UVs**, read from the cache's UVW tag: u = 0 at +X, 0.25 at +Z, 0.5 at −X, 0.75 at −Z;
  v = 0 at +Y (top), 1 at −Y. With an equirectangular Earth map (lon −180 at the left edge) that puts longitude 0
  at −X, 90° E at −Z and north at +Y, so **Earth-fixed (X, Y, Z) → sphere-local (−X, Z, −Y)**, scaled by
  radius / 6371 km. Checked with real cities projected through the render camera onto a frame: they sat on their
  coasts and on the night-map lights. Check the texture node's UV scale/offset/rotate first; here they were defaults.

## Live rig: two-body motion in a Python Generator
- Per satellite, store its **osculating orbit at the snapshot** (from r, v): a = 1/(2/|r| − |v|²/μ), e-vector
  `(v × h)/μ − r/|r|`, perifocal unit vectors P = ê (r̂ when e ≈ 0) and Q = ĥ × P, b = a√(1−e²),
  E0 = atan2(r·Q / b, r·P / a + e), M0 = E0 − e sin E0. At time Δt: M = M0 + nΔt, Kepler by Newton (2 steps for
  e < 0.01, more for eccentric orbits), p = a(cos E − e)·P + b sin E·Q. The dot then always sits exactly on its
  drawn ellipse.
- **Advance at SGP4's secular rate, not the osculating one:** n = (`s.mdot` + `s.argpdot` if e < 0.1) / 60 rad/s
  (both are on the `Satrec` after `omm.initialize`, rad/min). Against SGP4, 260 LEO/GEO satellites: after 10 min
  either way ≈ 2 km; after 75 / 150 / 300 min the osculating √(μ/a³) drifted along-track median 36 / 67 / 115 km
  (max 450), the secular rate 15 / 24 / 27 km (max 290). What remains is mostly the fixed ring plane (J2 turns LEO
  nodes ≈ 4.5°/day): take a new snapshot instead of simulating days.
- Earth-fixed placement: keep points in "inertial C4D axes" and put them under a root null with `Ml = G × A(θ)`:
  G = linked globe's `GetMg()` normalised and made relative to the generator, so the rig follows a globe that is
  moved or turned. A has v1 = (cos θ, 0, −sin θ), v2 = (0, 1, 0), v3 = (sin θ, 0, cos θ); θ = GMST at the snapshot.
- **Earth spin with the rings fixed in space** (verified: ring points moved 0.0000 units between frames 0 and 150
  while the globe turned 18.80° = ω_E × 4500 s): put the globe group under "Earth Axis" (world matrix = the globe's
  normalised `GetMg()`, so its Y is the pole) > "Earth Spin" (identity at rest; the group keeps its world matrix).
  A Python tag on Earth Spin (Expression, before generators) sets `Ml = A(−m·ω_E·Δt)` from the rig's Speed / Offset /
  "Spin Speed" m, and the generator uses θ = GMST₀ + m·ω_E·Δt. The two rotations cancel in world space, so rings stay
  still, the Earth turns under them and every satellite stays over the right ground (m ≠ 1 speeds the spin up for
  the look, ground tracks then run m× fast). Spin off: both angles 0, Earth and rings still.
- Speed control: Δt = frame × (simulated seconds per frame) + offset. 30 s/frame at 30 fps = one LEO orbit in ~6 s.
- Performance (`OPYTHON_OPTIMIZE` off, own signature cache incl. frame, user data and globe matrix): 11.5k
  satellites in 15–20 ms per frame. Orbit splines don't change with time, so build them once per data file and
  resolution and return `GetClone()`: all 11k Starlink orbits × 128 points = 1.4M points took 0.4 s on the first frame
  and 40 ms after that.
- Output as Redshift curves (see `cinema4d-redshift`, splines as RS curves): dots = 2-point segments, Capsules (34);
  orbits = closed segments, Cylinders (33). RS Object tags and texture tags made inside the generator render in
  Commandline. Thickness is in scene units. For a 96-unit globe and a 100 mm lens, camera at 1,400 units: dots 0.25,
  orbit satellites 1.2, lines 0.08. Camera at 4,500 units: 1.0 / 3.0 / 0.35 (as take overrides on the user data).
- Switchable sets: name patterns per set (first match wins: Starlink, navigation, RF/AIS, SAR, optical, military …),
  one Bool per set in the generator's user data. Ticked sets draw orbit lines and bigger dots; the rest are small dots.
- Name prefixes in the public catalogue (CelesTrak `active`, Dec 2026) that sort Western ISR well: **SAR** ICEYE,
  CAPELLA, UMBRA, QPS-SAR, STRIX, COSMO-SKYMED / CSG, TERRASAR / TANDEM, PAZ, RADARSAT / RCM, SAOCOM, NOVASAR, NISAR,
  SENTINEL-1, ALOS-2/4, KOMPSAT-5. **Optical** WORLDVIEW / LEGION, GEOEYE, SKYSAT, PELICAN, BLACKSKY / GLOBAL-n, NUSAT
  (Satellogic), PLEIADES (NEO), SPOT, CO3D, EROS, KOMPSAT-2/3/7 (but not GEO-KOMPSAT = weather), TANAGER, HOTSAT,
  IRIDE, LANDSAT, SENTINEL-2. Planet's Doves (FLOCK) number ~100 on their own. **RF / AIS** LEMUR (Spire), HAWK
  (HawkEye 360), NORSAT, AISSAT, EXACTVIEW. **Military, public part** SDA-… and PRAETORIAN (SDA tranches), WGS, AEHF,
  MUOS, SBIRS, UFO, DMSP, WSF-M, STPSAT, SKYNET, SYRACUSE, SICRAL, SPAINSAT, COMSATBW, HELIOS, CSO, SAR-LUPE / SARAH,
  NAOS, GOKTURK and "USA nnn" names. Russian military satellites are COSMOS nnnn. Print each set's name
  families and probe the "everything else" set for missed prefixes before using the data.
- How many orbits per class: LEO (apogee < 2,000 km), GEO (0.9–1.1 rev/day, e < 0.2) and MEO/HEO each get a count,
  plus a Seed. Shuffle each class's eligible list with `random.Random(seed * 7919 + class_index)` and take the first N;
  raising N only adds orbits. Key the orbit-spline cache on (data, ticked sets, counts, seed); unpicked ones become
  dots.
- **Orbit lines as trails with a thickness curve** (verified 2027.0): RS's curve Scale `[9002]` runs from each
  segment's first point, so start every orbit at its satellite and run backwards. Cache each orbit's ring once at even
  eccentric anomaly (E_j = 2πj/N), and per frame take `[p_sat] + ring[j::-1] + ring[:j:-1]` with
  j = int((E_sat mod 2π)/2π·N), cut to Trail·N + 1 points (open segments, equal length per spline). One spline per
  (set, orbit class) so LEO / MEO+HEO / GEO each get their own Scale. All 20 trail heads sat exactly on their
  satellites; ~600 trails + 17k dots took 25 ms per frame.
- A Scale control on the rig = SplineData user data: `bc = c4d.GetCustomDataTypeDefault(c4d.CUSTOMDATATYPE_SPLINE)`;
  value `sd = c4d.SplineData(); sd.DeleteAllPoints(); sd.InsertKnot(0, 1); sd.InsertKnot(1, 1)` (flat = old look),
  then `rs_tag[9002] = op[did]`. **`str(SplineData)` doesn't show its knots**, so a cache signature built with str() misses
  curve edits: serialise `sd.GetKnots()` (vPos, tangents, interpolation) instead.
- **RS curve thickness doesn't show in the viewport** (2-point "dots" are invisible there). Add editor-only markers in
  the generator: one tiny tetrahedron per satellite, ~Dot Size wide, `ID_BASEOBJECT_VISIBILITY_RENDER = 1`, display
  colour on. Cache the polygon topology per count and only `SetAllPoints` per frame: +5 ms for 17k satellites, and a
  Redshift frame came out unchanged (mean difference 8e-6 = noise).
- If the orbit lines are as bright as the satellite dots on them, the dots disappear. Give the lines about a quarter
  of the dots' emission.
- Keep the rig's code and its data in files beside the project (prep script → JSON, generator code, builder that adds
  the user data, updater that swaps code/data in a saved scene). Re-reading the JSON keyed on its mtime lets a new
  snapshot replace the old one without touching the scene.

## Framing the geostationary ring
- GEO radius 42,164 km = 6.6 Earth radii (637 units for a 96-unit globe), so a close globe shot never shows it.
- Edge-on: project the current camera direction into the equatorial plane, `d = (d0 − pole·(d0·pole)).normalized`
  with pole = globe `GetMg().v2`. Camera at centre + d·D, looking at the centre, up = pole made orthogonal to the
  view. Lift d by ~10° toward the pole and the ring opens into an ellipse around the Earth. A 100 mm lens at
  D = 4,500 holds the whole ring in 16:9.
- Redshift Camera object (1057516): 500 = focal length (mm); 7003 = sensor size (defaults to 36, though its label also
  reads "Focal Length (mm)"); 7005 = fit; 1123 / 1129 = near / far clip. These IDs were read from the description;
  only 500 was tested in a render.

## Designing a data overlay on a render frame (verified Dec 2026)
- To place a lock on a real satellite in a rendered frame: in c4dpy, `TakeToDocument(take)`, set the frame, `ExecutePasses`
  twice, read the generator cache's "Orbit Satellites - <set>" points (world space) and project them through the take's
  camera (`~cam.GetMg() * p`, x_px = W/2 + x/z·W·focal/sensor, y_px = H/2 − y/z·W·focal/sensor). Drop points hidden behind the
  cloud shell (ray-sphere test).
- Name the points by re-running the rig's own selection outside C4D (same class rule, `random.Random(seed*7919 + class)`,
  data order). The counts matched (141/141, 16/16), and the marks sat on the rendered beads.
- The values shown are the selected satellite's state at frame time t0 + frame × speed, from SGP4: altitude, speed, sub-point,
  elements, `sgp4.exporter.export_tle(sat)` for the TLE lines, and a 24 h ground track (a GEO satellite with 10°
  inclination draws a narrow figure-of-eight).
- Per-frame screen tracks for compositing: run the same projection for every frame of the take (two `ExecutePasses` per
  frame, the camera may move) and check it against rendered frames. A full bead (a 7 px disc above threshold) sat within
  1 px of the baked point in every frame checked. Write After Effects Keyframe Data for each object: CRLF text,
  `Adobe After Effects 9.0 Keyframe Data`, `Units Per Second`, `Transform	Position`, rows `	frame	x	y	0	`,
  `End of Keyframe Data`. Write one copy at the render fps and one at the comp fps when the sequence is conformed.
  (Pasting this into AE is not tested yet.)

