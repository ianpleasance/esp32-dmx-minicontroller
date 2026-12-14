#!/usr/bin/env python3
"""3D-printable case for the ESP32 DMX board v0.2 -> binary STL files (numpy only, no CAD needed).

    python3 case/generate_case.py case

Writes case-base.stl, case-lid.stl, test-fit-wall.stl and button-pin.stl into the given folder.
All dimensions are in mm, in PCB coordinates (x right, y up, origin = board bottom-left corner),
z = 0 is the underside of the case floor. Every solid is a closed shell; touching or overlapping
shells inside one STL are meant to be merged by the slicer (they all are, by default).
Edit the PARAMETERS block and re-run to adapt the case.
"""
import math, os, struct, sys
import numpy as np

# ----------------------------------------------------------------- PARAMETERS
W, H = 72.0, 60.0                 # PCB size
PCB_T = 1.6                       # PCB thickness
WALL = 2.4                        # wall thickness
FLOOR = 3.0                       # floor thickness (counterbore for the screw heads is cut into it)
STAND = 4.0                       # PCB underside above the floor (room for through-hole pin tails)
LID = 2.0                         # lid plate thickness
CEIL = 37.0                       # inner ceiling height above case underside (XLR sockets are the tallest part)
LEFT_IN = -0.7                    # inside face of the XLR wall; the socket flange touches it (board edge is x=0)
CLR = 0.6                         # clearance PCB edge to inner wall on the other three sides

Z_PCB_BOT = FLOOR + STAND
Z_PCB_TOP = Z_PCB_BOT + PCB_T
X_IN0, X_IN1 = LEFT_IN, W + CLR
Y_IN0, Y_IN1 = -CLR, H + CLR
X_OUT0, X_OUT1 = X_IN0 - WALL, X_IN1 + WALL
Y_OUT0, Y_OUT1 = Y_IN0 - WALL, Y_IN1 + WALL

# XLR sockets (Neutrik NC3FAH1, geometry derived from the KiCad footprint, see pcb/README.md)
XLR_Y = (20.5, 46.5)              # socket axes (board y) for universe 0 and 1
XLR_AXIS_H = 12.65                # socket axis above the PCB top surface (ASSUMED: half of the 25.3 mm body width)
XLR_HOLE_D = 22.8                 # round opening: nose 22 mm + 0.8 clearance (ASSUMED, check with test-fit-wall.stl)
# USB-C receptacle (HRO TYPE-C-31-M-12)
USB_X = 44.0
USB_Z = Z_PCB_TOP + 1.6           # plug axis height above case underside
USB_HOLE = (13.0, 7.2)            # width x height of the opening (leaves room for plug overmoulds)
# mounting points (PCB holes) -> M3 screw from underneath, through floor+post+PCB into the lid column
MOUNTS = [(3.5, 2.8), (68.5, 2.8), (68.5, 57.0), (32.5, 57.2)]
POST_R, SCREW_CLEAR_R, PILOT_R, CBORE_R, CBORE_DEPTH = 3.0, 1.7, 1.25, 3.2, 2.4
# lid openings: (name, kind, centre x, centre y, size)
LID_HOLES = [
    ("red LED",       "circle", 49.0, 22.4, 4.0),
    ("EN button pin", "circle", 24.5, 55.5, 4.4),
    ("BOOT button pin", "circle", 64.0, 36.0, 4.4),
    ("service window: green+blue LED, UART header", "slot", 64.0, 47.0, (4.8, 12.0)),
]
LIP_CLR, LIP_T, LIP_H = 0.3, 1.6, 2.0
N_CIRC = 72

# ----------------------------------------------------------------- mesh helpers
class Shell:
    def __init__(self, name): self.name = name; self.tris = []
    def tri(self, a, b, c): self.tris.append((a, b, c))
    def quad(self, a, b, c, d): self.tri(a, b, c); self.tri(a, c, d)
    def arr(self): return np.array(self.tris, dtype=np.float64)

def check_and_orient(sh):
    t = sh.arr()
    vol = np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6.0
    if vol < 0:
        t = t[:, ::-1, :]; vol = -vol
    # watertight: every directed edge must have exactly one opposite twin
    q = np.round(t * 1e4).astype(np.int64)
    edges = {}
    for tri in q:
        for i in range(3):
            e = (tuple(tri[i]), tuple(tri[(i + 1) % 3]))
            edges[e] = edges.get(e, 0) + 1
    bad = [e for e, c in edges.items() if c != 1 or (e[1], e[0]) not in edges]
    sh.tris = [tuple(map(tuple, x)) for x in t]
    return vol, len(bad)

def box(name, x0, y0, z0, x1, y1, z1):
    s = Shell(name)
    p = lambda x, y, z: (x, y, z)
    s.quad(p(x0, y0, z0), p(x0, y1, z0), p(x1, y1, z0), p(x1, y0, z0))   # bottom
    s.quad(p(x0, y0, z1), p(x1, y0, z1), p(x1, y1, z1), p(x0, y1, z1))   # top
    s.quad(p(x0, y0, z0), p(x1, y0, z0), p(x1, y0, z1), p(x0, y0, z1))
    s.quad(p(x1, y0, z0), p(x1, y1, z0), p(x1, y1, z1), p(x1, y0, z1))
    s.quad(p(x1, y1, z0), p(x0, y1, z0), p(x0, y1, z1), p(x1, y1, z1))
    s.quad(p(x0, y1, z0), p(x0, y0, z0), p(x0, y0, z1), p(x0, y1, z1))
    return s

def cylinder(name, cx, cy, r, z0, z1, n=N_CIRC):
    s = Shell(name)
    ang = [2 * math.pi * i / n for i in range(n)]
    P = lambda a, z: (cx + r * math.cos(a), cy + r * math.sin(a), z)
    for i in range(n):
        a0, a1 = ang[i], ang[(i + 1) % n]
        s.quad(P(a0, z0), P(a1, z0), P(a1, z1), P(a0, z1))
        s.tri((cx, cy, z1), P(a0, z1), P(a1, z1))
        s.tri((cx, cy, z0), P(a1, z0), P(a0, z0))
    return s

def tube(name, cx, cy, r_out, r_in, z0, z1, n=N_CIRC):
    s = Shell(name)
    ang = [2 * math.pi * i / n for i in range(n)]
    P = lambda r, a, z: (cx + r * math.cos(a), cy + r * math.sin(a), z)
    for i in range(n):
        a0, a1 = ang[i], ang[(i + 1) % n]
        s.quad(P(r_out, a0, z0), P(r_out, a1, z0), P(r_out, a1, z1), P(r_out, a0, z1))       # outer
        s.quad(P(r_in, a1, z0), P(r_in, a0, z0), P(r_in, a0, z1), P(r_in, a1, z1))           # inner
        s.quad(P(r_in, a0, z1), P(r_out, a0, z1), P(r_out, a1, z1), P(r_in, a1, z1))         # top ring
        s.quad(P(r_in, a1, z0), P(r_out, a1, z0), P(r_out, a0, z0), P(r_in, a0, z0))         # bottom ring
    return s

# ---- polygon with one hole -> triangles (ear clipping with a bridge to a rectangle corner)
def _cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
def _inside(p, a, b, c):
    d1, d2, d3 = _cross(a, b, p), _cross(b, c, p), _cross(c, a, p)
    return d1 >= -1e-9 and d2 >= -1e-9 and d3 >= -1e-9
def _seg_cross(p, q, r, s):
    d1, d2, d3, d4 = _cross(p, q, r), _cross(p, q, s), _cross(r, s, p), _cross(r, s, q)
    return d1 * d2 < -1e-12 and d3 * d4 < -1e-12
def tri_rect_with_hole(rect, hole):
    """rect = (u0,v0,u1,v1); hole = CCW convex-ish polygon strictly inside. Returns CCW triangles."""
    u0, v0, u1, v1 = rect
    corners = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    hole = hole[::-1]                                     # clockwise for the bridged polygon
    best = None
    for ci, c in enumerate(corners):
        for hi, h in enumerate(hole):
            ok = True
            for k in range(len(hole)):
                a, b = hole[k], hole[(k + 1) % len(hole)]
                if a == h or b == h: continue
                if _seg_cross(c, h, a, b): ok = False; break
            if ok:
                d = math.hypot(c[0] - h[0], c[1] - h[1])
                if best is None or d < best[0]: best = (d, ci, hi)
    _, ci, hi = best
    poly = corners[:ci + 1] + hole[hi:] + hole[:hi + 1] + [corners[ci]] + corners[ci + 1:]
    idx = list(range(len(poly))); out = []
    guard = 0
    while len(idx) > 3 and guard < 20000:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = poly[i0], poly[i1], poly[i2]
            if _cross(a, b, c) <= 1e-9: continue
            if any(poly[j] not in (a, b, c) and _inside(poly[j], a, b, c) for j in idx if j not in (i0, i1, i2)): continue
            out.append((a, b, c)); idx.pop(k); break
        else:
            raise RuntimeError("ear clipping failed")
    a, b, c = (poly[i] for i in idx)
    if _cross(a, b, c) > 1e-9: out.append((a, b, c))
    return out

def hole_poly(kind, cx, cy, size, n=N_CIRC):
    if kind == "circle":
        return [(cx + size / 2 * math.cos(2 * math.pi * i / n), cy + size / 2 * math.sin(2 * math.pi * i / n)) for i in range(n)]
    if kind == "slot":                                    # rounded rectangle (w,h), corner radius 1.2
        w, h = size; r = min(1.2, w / 2, h / 2); pts = []
        for (ox, oy, a0) in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
            for k in range(0, 19):
                a = math.radians(a0 + 90 * k / 18)
                pts.append((cx + ox + r * math.cos(a), cy + oy + r * math.sin(a)))
        return pts
    raise ValueError(kind)

def plate(name, u0, u1, v0, v1, w0, w1, holes, mapping, cell_margin=1.0):
    """Flat plate in local (u,v) with thickness along w, holes = [(kind,cu,cv,size)].
    mapping(u,v,w)->(x,y,z). The plate is cut into a grid of rectangles so every hole sits in its own
    rectangular cell: no T-junctions and a clean closed mesh."""
    polys = [hole_poly(k, cu, cv, s) for (k, cu, cv, s) in holes]
    cells = []
    for pl in polys:
        us = [p[0] for p in pl]; vs = [p[1] for p in pl]
        cells.append([min(us) - cell_margin, min(vs) - cell_margin, max(us) + cell_margin, max(vs) + cell_margin])
    # holes that share a column/row get identical cell bounds so grid lines never cut through a hole
    def snap(i0, i1):
        changed = True
        while changed:
            changed = False
            for i in range(len(cells)):
                for j in range(len(cells)):
                    if i != j and cells[i][i0] < cells[j][i1] and cells[j][i0] < cells[i][i1] and (cells[i][i0], cells[i][i1]) != (cells[j][i0], cells[j][i1]):
                        lo, hi = min(cells[i][i0], cells[j][i0]), max(cells[i][i1], cells[j][i1])
                        for c in (cells[i], cells[j]): c[i0], c[i1] = lo, hi
                        changed = True
    snap(0, 2); snap(1, 3)
    us = sorted(set([u0, u1] + [c[0] for c in cells] + [c[2] for c in cells]))
    vs = sorted(set([v0, v1] + [c[1] for c in cells] + [c[3] for c in cells]))
    s = Shell(name)
    P = lambda u, v, w: mapping(u, v, w)
    def top(a, b, c): s.tri(P(*a, w1), P(*b, w1), P(*c, w1))
    def bot(a, b, c): s.tri(P(*a, w0), P(*c, w0), P(*b, w0))
    for iu in range(len(us) - 1):
        for iv in range(len(vs) - 1):
            r = (us[iu], vs[iv], us[iu + 1], vs[iv + 1])
            hit = [k for k, c in enumerate(cells) if abs(c[0] - r[0]) < 1e-9 and abs(c[1] - r[1]) < 1e-9 and abs(c[2] - r[2]) < 1e-9 and abs(c[3] - r[3]) < 1e-9]
            if hit:
                for (a, b, c) in tri_rect_with_hole(r, polys[hit[0]]):
                    top(a, b, c); bot(a, b, c)
            else:
                a, b, c, d = (r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])
                top(a, b, c); top(a, c, d); bot(a, b, c); bot(a, c, d)
            # perimeter walls (only on the plate boundary)
            q = lambda a, b: s.quad(P(*a, w0), P(*b, w0), P(*b, w1), P(*a, w1))
            if iv == 0: q((r[0], r[1]), (r[2], r[1]))
            if iu == len(us) - 2: q((r[2], r[1]), (r[2], r[3]))
            if iv == len(vs) - 2: q((r[2], r[3]), (r[0], r[3]))
            if iu == 0: q((r[0], r[3]), (r[0], r[1]))
    for pl in polys:                                       # hole walls (facing into the hole)
        for i in range(len(pl)):
            a, b = pl[i], pl[(i + 1) % len(pl)]
            s.quad(P(*b, w0), P(*a, w0), P(*a, w1), P(*b, w1))
    return s

def save_stl(path, shells):
    tris = np.concatenate([np.array(sh.tris, dtype=np.float32) for sh in shells])
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    ln = np.linalg.norm(n, axis=1); ln[ln == 0] = 1
    n = n / ln[:, None]
    rec = np.zeros(len(tris), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    rec['n'], rec['v'] = n, tris
    with open(path, 'wb') as f:
        f.write(b'ESP32 DMX case v0.2'.ljust(80, b' ')); f.write(struct.pack('<I', len(tris))); f.write(rec.tobytes())

# ----------------------------------------------------------------- parts
ZW0 = FLOOR                         # walls stand on the floor
XYZ = lambda u, v, w: (u, v, w)

def left_wall():       # (y, z) plane, thickness along x
    holes = [("circle", y, Z_PCB_TOP + XLR_AXIS_H, XLR_HOLE_D) for y in XLR_Y]
    return plate("wall-left", Y_OUT0, Y_OUT1, ZW0, CEIL, X_OUT0, X_IN0, holes, lambda u, v, w: (w, u, v))
def right_wall():
    return plate("wall-right", Y_OUT0, Y_OUT1, ZW0, CEIL, X_IN1, X_OUT1, [], lambda u, v, w: (w, u, v))
def front_wall():      # (x, z) plane, thickness along y, USB opening
    holes = [("slot", USB_X, USB_Z, USB_HOLE)]
    return plate("wall-front", X_IN0, X_IN1, ZW0, CEIL, Y_OUT0, Y_IN0, holes, lambda u, v, w: (u, w, v))
def back_wall():
    return plate("wall-back", X_IN0, X_IN1, ZW0, CEIL, Y_IN1, Y_OUT1, [], lambda u, v, w: (u, w, v))
def floor_slabs():
    cb = [("circle", x, y, 2 * CBORE_R) for x, y in MOUNTS]
    th = [("circle", x, y, 2 * SCREW_CLEAR_R) for x, y in MOUNTS]
    return [plate("floor-lower", X_OUT0, X_OUT1, Y_OUT0, Y_OUT1, 0.0, CBORE_DEPTH, cb, XYZ, cell_margin=0.6),
            plate("floor-upper", X_OUT0, X_OUT1, Y_OUT0, Y_OUT1, CBORE_DEPTH, FLOOR, th, XYZ, cell_margin=0.6)]
def posts():
    return [tube(f"post{i}", x, y, POST_R, SCREW_CLEAR_R, FLOOR, Z_PCB_BOT) for i, (x, y) in enumerate(MOUNTS)]

def lid_plate():
    holes = [(k, cx, cy, sz) for (_, k, cx, cy, sz) in LID_HOLES]
    return plate("lid", X_OUT0, X_OUT1, Y_OUT0, Y_OUT1, CEIL, CEIL + LID, holes, XYZ, cell_margin=0.7)
def lid_lip():
    xo0, xo1, yo0, yo1 = X_IN0 + LIP_CLR, X_IN1 - LIP_CLR, Y_IN0 + LIP_CLR, Y_IN1 - LIP_CLR
    z0 = CEIL - LIP_H
    return [box("lip-left", xo0, yo0, z0, xo0 + LIP_T, yo1, CEIL), box("lip-right", xo1 - LIP_T, yo0, z0, xo1, yo1, CEIL),
            box("lip-front", xo0 + LIP_T, yo0, z0, xo1 - LIP_T, yo0 + LIP_T, CEIL),
            box("lip-back", xo0 + LIP_T, yo1 - LIP_T, z0, xo1 - LIP_T, yo1, CEIL)]
def lid_columns():
    out = []
    zc = Z_PCB_TOP - 0.1            # presses on the PCB with 0.1 mm of squeeze
    for i, (x, y) in enumerate(MOUNTS):
        out.append(tube(f"col-lower{i}", x, y, POST_R, PILOT_R, zc, zc + 12.0))   # M3 pilot hole, blind
        out.append(cylinder(f"col-upper{i}", x, y, POST_R, zc + 12.0, CEIL))
    return out

def test_fit_flat():
    """a 2.4 mm slice with the XLR opening and the USB opening, to test-print before the full case"""
    xl = plate("test-xlr", -2.0, 44.0, -2.0, 36.0, 0.0, WALL, [("circle", 21.0 - 0.0, 18.0, XLR_HOLE_D)], XYZ)
    ub = plate("test-usb", 55.0, 85.0, -2.0, 14.0, 0.0, WALL, [("slot", 70.0, 6.0, USB_HOLE)], XYZ)
    return [xl, ub]

def button_pin():
    L = CEIL + LID - (Z_PCB_TOP + 4.6)   # from the lid top down to just above a typical 6x6x4.3 tact switch
    return [cylinder("pin-shaft", 0, 0, 1.9, 0.0, L), cylinder("pin-head", 0, 0, 3.4, L, L + 1.6)]

# ----------------------------------------------------------------- build
def build(outdir):
    os.makedirs(outdir, exist_ok=True)
    sets = {
        "case-base.stl": floor_slabs() + [left_wall(), right_wall(), front_wall(), back_wall()] + posts(),
        "case-lid.stl": [lid_plate()] + lid_lip() + lid_columns(),
        "test-fit-wall.stl": test_fit_flat(),
        "button-pin.stl": button_pin(),
    }
    for fn, shells in sets.items():
        total = 0.0
        for sh in shells:
            vol, bad = check_and_orient(sh)
            if bad: raise SystemExit(f"{fn}: shell {sh.name} is not watertight ({bad} bad edges)")
            total += vol
        save_stl(os.path.join(outdir, fn), shells)
        allv = np.concatenate([np.array(sh.tris).reshape(-1, 3) for sh in shells])
        lo, hi = allv.min(0), allv.max(0)
        print(f"{fn}: {sum(len(s.tris) for s in shells)} triangles, {len(shells)} shells, size {hi[0]-lo[0]:.1f} x {hi[1]-lo[1]:.1f} x {hi[2]-lo[2]:.1f} mm, solid volume {total/1000:.1f} cm3")

if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "case")
