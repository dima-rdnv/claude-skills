"""AI Wafer Growth (Python Effector, Full Control).
The wafer's dies grow from the centre one ring at a time: each ring appears on its parents (the nearest dies of the ring
inside it), eases out to its own dies and fades in, so the wafer is full at 'Grow end'. 'Growth curve' is how many
times longer the first ring takes than the last (1 = even, 4 = slow and gentle first, fast later). 'Start size' is the
die's footprint when it appears (scaled in the clone's X and Y, the floor plane; Z, the beam, keeps its length); it grows
to full size as the die lands. Clones scale about their own centre, so the beam's profile must sit on the clone's origin.
'Start height' raises a die along its beam when it appears and settles it to the level as it lands, so its caps are
never coplanar with its parent's (coplanar caps flickered). From 'Fade-out start' the rings
fade out in turn from the centre, the last one gone at 'Fade-out end'.
Ring shape: Square = every die touching the ring inside it (closed rings, no gaps; the wafer's edge cuts the outer
ones), Round = rings of distance from the centre die. Dies not fully inside 'Wafer radius' are hidden (scaled to nothing).
The fade is written as the clone colour; the material multiplies its opacity by it (Color User Data 'RSMGColor').
Keep the cloner's Instance Mode on Instance: with Render Instance or Multi-Instance, Redshift kept the first frame's
clone colours through a rendered sequence."""
import c4d
import math
from c4d.modules import mograph as mo

_layouts = {}


def control(name, default):
    for did, bc in op.GetUserDataContainer():
        if bc[c4d.DESC_NAME] == name:
            return op[did]
    return default


def smooth(x):
    x = 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)
    return x * x * (3.0 - 2.0 * x)


def curve(a, k):
    """Opacity from fade progress a: exponential, so it stays faint for longer (emission saturates early)."""
    if k <= 0.001:
        return a
    return (math.exp(k * a) - 1.0) / (math.exp(k) - 1.0)


def layout(pos, radius, shape):
    key = (len(pos), round(radius, 3), shape, tuple(round(v, 2) for p in (pos[0], pos[-1]) for v in (p.x, p.y, p.z)))
    hit = _layouts.get(op.GetGUID())
    if hit and hit[0] == key:
        return hit[1]
    n = len(pos)
    centre = sum(pos, c4d.Vector()) / n
    pitch = min((pos[i] - pos[0]).GetLength() for i in range(1, n)) if n > 1 else 1.0
    half = pitch * 0.475                       # half a die (38 of a 40 cm pitch)
    gen, dist = [], []
    for p in pos:
        dx, dy = abs(p.x - centre.x), abs(p.y - centre.y)
        d = math.hypot(dx, dy)
        dist.append(d)
        if math.hypot(dx + half, dy + half) > radius:
            gen.append(-1)
        elif shape == 0:
            gen.append(int(round(max(dx, dy) / pitch)))
        else:
            gen.append(int(round(d / pitch)))
    g0 = min((g for g in gen if g >= 0), default=0)
    gen = [g - g0 if g >= 0 else -1 for g in gen]
    parent = [-1] * n
    for i in range(n):
        if gen[i] > 0:
            best, bd = -1, 1e30
            for j in range(n):
                if gen[j] == gen[i] - 1:
                    d = (pos[j] - pos[i]).GetLength() + 1e-3 * dist[j]
                    if d < bd:
                        best, bd = j, d
            parent[i] = best
    lay = (gen, parent, max(gen) if gen else 0)
    _layouts[op.GetGUID()] = (key, lay)
    return lay


def main():
    md = mo.GeGetMoData(op)
    if md is None:
        return False
    cnt = md.GetCount()
    if cnt == 0:
        return True
    marr = md.GetArray(c4d.MODATA_MATRIX)
    carr = md.GetArray(c4d.MODATA_COLOR)
    farr = md.GetArray(c4d.MODATA_FLAGS)
    pos = [m.off for m in marr]
    gen, parent, last = layout(pos, control("Wafer radius", 330.0), int(control("Ring shape", 1)))
    t = doc.GetTime().Get() * doc.GetFps()
    grow_end = control("Grow end", 160.0)
    out_start = control("Fade-out start", 160.0)
    out_end = control("Fade-out end", 240.0)
    k = control("Fade curve", 3.0)
    start_size = control("Start size", 0.7)            # footprint of a die when it appears, grows to 1 on arrival
    start_height = control("Start height", 300.0)      # how far above its level a die appears (along the beam)
    n = last + 1
    ratio = control("Growth curve", 4.0)               # first ring's slot / last ring's slot; 1 = even
    if abs(ratio - 1.0) < 1e-4 or n < 2:
        slots = [grow_end / n] * n
    else:
        r = (1.0 / max(ratio, 1e-3)) ** (1.0 / (n - 1))    # each ring's slot is r times the one before
        first = grow_end * (1.0 - r) / (1.0 - r ** n)
        slots = [first * r ** g for g in range(n)]
    starts = [sum(slots[:g]) for g in range(n)]
    slot = (out_end - out_start) / (last + 1)          # one ring's slot while fading out
    fade = control("Fade length", 0.0)
    fade = slot if fade <= 0.0 else fade               # 0: one ring at a time
    stagger = max(0.0, (out_end - out_start - fade) / max(last, 1))
    for i in range(cnt):
        g = gen[i]
        visible = g >= 0 and t >= starts[g]
        a = 0.0
        if visible:
            u = smooth((t - starts[g]) / slots[g])
            if parent[i] >= 0:
                marr[i].off = pos[parent[i]] + (pos[i] - pos[parent[i]]) * u
            if start_height != 0.0:                         # start raised along the beam, settle to the level:
                lift = start_height * (1.0 - u)             # never coplanar with the parent's caps (they flickered)
                marr[i].off = marr[i].off + marr[i].v3.GetNormalized() * lift
            size = start_size + (1.0 - start_size) * u      # the footprint grows as the die slides in
            if size != 1.0:
                m = marr[i]
                marr[i] = c4d.Matrix(m.off, m.v1 * size, m.v2 * size, m.v3)
            v = (t - (out_start + g * stagger)) / fade
            if v >= 1.0:
                visible = False
            a = u * (1.0 - smooth(v))
        o = curve(a, k)
        carr[i] = c4d.Vector(o, o, o)
        if not (visible and o > 0.0):
            # scaled to 1/1000, not switched off: Redshift reads RSMGColor by clone index, and switching clones
            # off packs the instances, so the colours land on the wrong dies
            m = marr[i]
            marr[i] = c4d.Matrix(m.off, m.v1 * 1e-3, m.v2 * 1e-3, m.v3 * 1e-3)
        farr[i] |= c4d.MOGENFLAG_CLONE_ON
    blend = op[c4d.FIELDS].HasContent()      # True would blend by field weights, which are 0 with no fields
    md.SetArray(c4d.MODATA_MATRIX, marr, blend)
    md.SetArray(c4d.MODATA_COLOR, carr, blend)
    md.SetArray(c4d.MODATA_FLAGS, farr, blend)
    return True
