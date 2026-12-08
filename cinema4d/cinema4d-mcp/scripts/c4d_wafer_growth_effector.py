"""AI Wafer Growth (Python Effector, Full Control).
Dies of a wafer grow from the centre one generation at a time: each generation appears on its parents (the nearest dies
one ring in), eases out to its own dies and fades in, so the wafer is full at 'Grow end'. From 'Fade-out start' the
generations fade out in turn from the centre, each over 'Fade length', the last one gone at 'Fade-out end'.
The fade is written as the clone colour; the material multiplies its opacity by it (Color User Data 'RSMGColor').
Generations are rings of distance from the centre die, in die pitches. Dies not fully inside 'Wafer radius' are hidden."""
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


def layout(pos, radius):
    key = (len(pos), round(radius, 3), tuple(round(v, 2) for p in (pos[0], pos[-1]) for v in (p.x, p.y, p.z)))
    hit = _layouts.get(op.GetGUID())
    if hit and hit[0] == key:
        return hit[1]
    n = len(pos)
    centre = sum(pos, c4d.Vector()) / n
    pitch = min((pos[i] - pos[0]).GetLength() for i in range(1, n)) if n > 1 else 1.0
    half = pitch * 0.475                       # half a die (38 of a 40 cm pitch)
    inside, dist = [], []
    for p in pos:
        dx, dy = abs(p.x - centre.x), abs(p.y - centre.y)
        dist.append(math.hypot(dx, dy))
        inside.append(math.hypot(dx + half, dy + half) <= radius)
    gen = [int(round(d / pitch)) if ok else -1 for d, ok in zip(dist, inside)]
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
    gen, parent, last = layout(pos, control("Wafer radius", 330.0))
    t = doc.GetTime().Get() * doc.GetFps()
    grow_end = control("Grow end", 160.0)
    out_start = control("Fade-out start", 160.0)
    out_end = control("Fade-out end", 240.0)
    fade = max(1.0, control("Fade length", 40.0))
    k = control("Fade curve", 6.0)
    step = grow_end / (last + 1)
    stagger = max(0.0, (out_end - out_start - fade) / max(last, 1))
    for i in range(cnt):
        g = gen[i]
        visible = g >= 0 and t >= g * step
        a = 0.0
        if visible:
            u = smooth((t - g * step) / step)
            if parent[i] >= 0:
                marr[i].off = pos[parent[i]] + (pos[i] - pos[parent[i]]) * u
            v = (t - (out_start + g * stagger)) / fade
            if v >= 1.0:
                visible = False
            a = u * (1.0 - smooth(v))
        o = curve(a, k)
        carr[i] = c4d.Vector(o, o, o)
        if visible and o > 0.0:
            farr[i] |= c4d.MOGENFLAG_CLONE_ON
        else:
            farr[i] &= ~c4d.MOGENFLAG_CLONE_ON
    blend = op[c4d.FIELDS].HasContent()      # True would blend by field weights, which are 0 with no fields
    md.SetArray(c4d.MODATA_MATRIX, marr, blend)
    md.SetArray(c4d.MODATA_COLOR, carr, blend)
    md.SetArray(c4d.MODATA_FLAGS, farr, blend)
    return True
