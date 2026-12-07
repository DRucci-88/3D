# Builds kandang-babi/freecad/kandang-babi_v01.FCStd: a modern, clean farrow-to-finish pig barn
# (12 sows + 2 boars, ~264 fatteners/yr) on a 30 x 30 m plot.
#
# Concept
#   - One open-sided main barn 22 x 12 m, long axis east-west (low sun load on the long walls),
#     1.0 m knee wall + wire mesh + roll-up curtains, insulated gable roof with a monitor ridge vent.
#   - Two pen rows face a 1.5 m central feeding aisle. North row (clean, breeding): boars, group
#     gestation pens with individual feeding stalls, farrowing crates with heated creep boxes.
#     South row: grower-finisher group pens + raised-slat nursery pens next to farrowing.
#   - Each pen: concrete floor sloping 2 % to the rear, front trough or hopper feeder, nipple drinkers
#     on the rear wall, manure door to a 0.9 m rear alley with a covered gutter (1 % to the east).
#   - Waste line (east strip): collection pit -> fixed-dome biogas digester -> outlet -> 2-cell
#     stabilisation pond; solids to a roofed separator / compost house. Biogas feeds the genset.
#   - Biosecurity (south strip): single gate with wheel dip, office + changing / shower, feed store at
#     the fence, loading ramp AT the fence so trucks never enter, quarantine shed and carcass pit in
#     the north-west corner, BRC fence all round.
#
# Run inside FreeCAD (GUI):
#   g = {"AUTORUN": False}; exec(open(r"C:\le\3d\kandang-babi\freecad\kandang-babi_v01.py", encoding="utf-8-sig").read(), g)
#   g["build_all"](); g["save"](); g["render"]()
import math
import os
import random
import FreeCAD as App
import Part

try:
    import FreeCADGui as Gui
except ImportError:
    Gui = None

V = App.Vector
M = 1000.0
DOC_NAME = "Kandang_Babi_v01"
PROJ = r"C:\le\3d\kandang-babi"
SAVE_PATH = os.path.join(PROJ, "freecad", "kandang-babi_v01.FCStd")
EXPORT_DIR = os.path.join(PROJ, "images")
DATE = "2026-12-07"

L = {}
exec(open(os.path.join(PROJ, "freecad", "kandang-babi_v01_layout.py"), encoding="utf-8-sig").read(), L)
globals().update({k: v for k, v in L.items() if k.isupper() or k in ("roof_z",)})


def C(rgb, sh=0.2, em=None, tr=0.0):
    return (rgb, sh, em, tr)


COL = {
    "ground": C((0.45, 0.60, 0.32), 0.0), "grass2": C((0.38, 0.55, 0.28), 0.0),
    "concrete": C((0.74, 0.73, 0.70), 0.05), "slab": C((0.66, 0.66, 0.64), 0.05),
    "floor": C((0.80, 0.79, 0.76), 0.05), "aisle": C((0.86, 0.85, 0.82), 0.05),
    "wall": C((0.95, 0.94, 0.90), 0.05), "partition": C((0.90, 0.89, 0.85), 0.05),
    "tile": C((0.92, 0.95, 0.96), 0.3), "column": C((0.28, 0.32, 0.36), 0.5),
    "steel": C((0.35, 0.38, 0.42), 0.5), "galv": C((0.76, 0.78, 0.80), 0.7),
    "mesh": C((0.70, 0.72, 0.74), 0.4, None, 0.85), "roof": C((0.20, 0.36, 0.48), 0.5),
    "roof_mon": C((0.24, 0.42, 0.55), 0.5), "truss": C((0.62, 0.64, 0.67), 0.6),
    "purlin": C((0.55, 0.58, 0.62), 0.6), "gutter": C((0.50, 0.52, 0.56), 0.6),
    "curtain": C((0.10, 0.38, 0.72), 0.2), "grate": C((0.25, 0.26, 0.27), 0.4),
    "drain": C((0.30, 0.28, 0.25), 0.05), "trough": C((0.62, 0.62, 0.60), 0.1),
    "feed": C((0.80, 0.62, 0.30), 0.05), "slat": C((0.20, 0.55, 0.35), 0.3),
    "pvc": C((0.93, 0.93, 0.93), 0.4), "pvc_blue": C((0.15, 0.35, 0.78), 0.4),
    "nipple": C((0.85, 0.20, 0.10), 0.6), "lamp_red": C((1.0, 0.35, 0.15), 0.6, (0.9, 0.25, 0.05)),
    "lamp": C((1.0, 0.95, 0.80), 0.6, (0.90, 0.85, 0.65)), "creep": C((0.95, 0.80, 0.20), 0.3),
    "fan": C((0.22, 0.22, 0.24), 0.4), "pig": C((0.96, 0.74, 0.70), 0.15),
    "pig_dark": C((0.86, 0.52, 0.52), 0.2), "boar": C((0.62, 0.40, 0.32), 0.15),
    "liquid": C((0.36, 0.30, 0.20), 0.6), "water": C((0.30, 0.48, 0.52), 0.8, None, 0.15),
    "disinf": C((0.35, 0.70, 0.90), 0.9, None, 0.35), "compost": C((0.40, 0.28, 0.16), 0.0),
    "dome": C((0.70, 0.69, 0.66), 0.1), "gas": C((0.95, 0.80, 0.10), 0.5),
    "bld_wall": C((0.96, 0.94, 0.88), 0.05), "bld_roof": C((0.55, 0.22, 0.16), 0.3),
    "door": C((0.45, 0.32, 0.20), 0.2), "rolldoor": C((0.70, 0.72, 0.74), 0.6),
    "glass": C((0.55, 0.72, 0.80), 0.9, None, 0.45), "tank": C((0.12, 0.38, 0.75), 0.3),
    "fence": C((0.25, 0.40, 0.30), 0.4), "fence_mesh": C((0.25, 0.42, 0.30), 0.3, None, 0.82),
    "trunk": C((0.40, 0.28, 0.18), 0.1), "leaf": C((0.20, 0.45, 0.18), 0.1),
    "leaf2": C((0.28, 0.52, 0.20), 0.1), "sack": C((0.88, 0.85, 0.76), 0.05),
    "wood": C((0.58, 0.40, 0.22), 0.15), "red": C((0.80, 0.12, 0.10), 0.4),
    "yellow": C((0.98, 0.78, 0.10), 0.4), "machine": C((0.30, 0.50, 0.30), 0.4),
}

doc = None
ROOF = []          # object names hidden for "no roof" views


# ======================================================================= helpers
def paint(o, key):
    if Gui is None or key is None or getattr(o, "ViewObject", None) is None:
        return
    rgb, sh, em, tr = COL[key]
    m = App.Material()
    m.DiffuseColor = rgb
    m.AmbientColor = tuple(c * 0.4 for c in rgb)
    m.SpecularColor = (sh * 0.5,) * 3
    m.Shininess = sh
    m.EmissiveColor = em or (0.0, 0.0, 0.0)
    m.Transparency = tr
    vo = o.ViewObject
    try:
        vo.ShapeAppearance = [m]
    except Exception:
        vo.ShapeColor = rgb
    if tr:
        vo.Transparency = int(tr * 100)
    try:
        vo.DisplayMode = "Flat Lines" if key in ("wall", "partition", "bld_wall") else "Shaded"
    except Exception:
        pass


def group(name, parent=None):
    o = doc.addObject("App::DocumentObjectGroup", name)
    o.Label = name
    if parent is not None:
        parent.addObject(o)
    return o


def feat(name, parent, shapes, col, roof=False):
    if isinstance(shapes, (list, tuple)):
        shapes = [s for s in shapes if s is not None]
        if not shapes:
            return None
        shp = Part.makeCompound(shapes)
    else:
        shp = shapes
    o = doc.addObject("Part::Feature", name)
    o.Label = name
    o.Shape = shp
    if parent is not None:
        parent.addObject(o)
    paint(o, col)
    if roof:
        ROOF.append(o.Name)
    return o


def B(x0, y0, z0, x1, y1, z1):
    xa, xb = sorted((x0, x1)); ya, yb = sorted((y0, y1)); za, zb = sorted((z0, z1))
    return Part.makeBox(max(xb - xa, 0.001) * M, max(yb - ya, 0.001) * M, max(zb - za, 0.001) * M, V(xa * M, ya * M, za * M))


def R(A, Bp, r):
    A, Bp = V(*A) * M, V(*Bp) * M
    d = Bp - A
    return Part.makeCylinder(r * M, d.Length, A, d)


def CYL(cx, cy, z0, r, h):
    return Part.makeCylinder(r * M, h * M, V(cx * M, cy * M, z0 * M))


def ELL(c, rx, ry, rz):
    s = Part.makeSphere(1.0)
    m = App.Matrix()
    m.scale(rx * M, ry * M, rz * M)
    s = s.transformGeometry(m)
    s.translate(V(*c) * M)
    return s


def prism_yz(pts, x0, Lx):
    w = Part.makePolygon([V(x0 * M, y * M, z * M) for y, z in pts] + [V(x0 * M, pts[0][0] * M, pts[0][1] * M)])
    return Part.Face(w).extrude(V(Lx * M, 0, 0))


def prism_xz(pts, y0, Ly):
    w = Part.makePolygon([V(x * M, y0 * M, z * M) for x, z in pts] + [V(pts[0][0] * M, y0 * M, pts[0][1] * M)])
    return Part.Face(w).extrude(V(0, Ly * M, 0))


def beam_yz(y1, z1, y2, z2, h, x0, Lx):
    dy, dz = y2 - y1, z2 - z1
    n = math.hypot(dy, dz)
    ny, nz = -dz / n * h / 2, dy / n * h / 2
    return prism_yz([(y1 - ny, z1 - nz), (y2 - ny, z2 - nz), (y2 + ny, z2 + nz), (y1 + ny, z1 + nz)], x0, Lx)


def rails_x(x0, x1, y, zs, r=0.02, post_dx=0.6, z_top=None):
    """Tubular steel gate/fence running along x at y: horizontal rails at zs + posts."""
    out = [R((x0, y, z), (x1, y, z), r) for z in zs]
    zt = z_top if z_top is not None else max(zs)
    n = max(1, int(round((x1 - x0) / post_dx)))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        out.append(R((x, y, Z0), (x, y, zt), r * 1.2))
    return out


def rails_y(x, y0, y1, zs, r=0.02, post_dy=0.6):
    out = [R((x, y0, z), (x, y1, z), r) for z in zs]
    n = max(1, int(round(abs(y1 - y0) / post_dy)))
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        out.append(R((x, y, Z0), (x, y, max(zs)), r * 1.2))
    return out


# ----------------------------------------------------------------- pigs
def pig(x, y, z0, ang, Lp, kind="pig"):
    """Simple stylised pig, total length Lp (m), heading ang (deg, 0 = +x). Returns (body, snout) lists."""
    rx, ry, rz = 0.36 * Lp, 0.15 * Lp, 0.18 * Lp
    leg = 0.20 * Lp
    zc = leg + rz * 0.7
    body = [ELL((0, 0, zc), rx, ry, rz),
            ELL((0.36 * Lp, 0, zc + 0.03 * Lp), 0.14 * Lp, 0.11 * Lp, 0.11 * Lp)]
    for sy in (-1, 1):
        body.append(ELL((0.38 * Lp, sy * 0.08 * Lp, zc + 0.12 * Lp), 0.05 * Lp, 0.03 * Lp, 0.06 * Lp))
        for sx in (-1, 1):
            body.append(R((sx * 0.22 * Lp, sy * 0.08 * Lp, 0), (sx * 0.22 * Lp, sy * 0.08 * Lp, zc), 0.035 * Lp))
    body.append(R((-rx * 0.98, 0, zc + 0.05 * Lp), (-rx * 1.12, 0, zc + 0.09 * Lp), 0.012 * Lp))
    snout = [R((0.47 * Lp, 0, zc - 0.01 * Lp), (0.53 * Lp, 0, zc - 0.01 * Lp), 0.045 * Lp)]
    out = []
    for lst in (body, snout):
        res = []
        for s in lst:
            s = s.copy()
            s.rotate(V(0, 0, 0), V(0, 0, 1), ang)
            s.translate(V(x * M, y * M, z0 * M))
            res.append(s)
        out.append(res)
    return out


# ======================================================================= setup
def init():
    global doc
    doc = App.listDocuments().get(DOC_NAME)
    if doc is None:
        doc = App.newDocument(DOC_NAME)
        doc.Label = "Kandang Babi v01"
    sh = doc.getObject("Params")
    if sh is None:
        sh = doc.addObject("Spreadsheet::Sheet", "Params")
        sh.set("A1", "alias"); sh.set("B1", "nilai"); sh.set("C1", "satuan"); sh.set("D1", "keterangan")
        for i, (a, v, u, n) in enumerate(PARAMS, start=2):
            sh.set(f"A{i}", a); sh.set(f"B{i}", str(v)); sh.set(f"C{i}", u); sh.set(f"D{i}", n)
            sh.setAlias(f"B{i}", a)
        sh.setColumnWidth("D", 320)
    doc.recompute()
    return doc


def fresh_doc():
    global doc
    if App.listDocuments().get(DOC_NAME) is not None:
        App.closeDocument(DOC_NAME)
    doc = None
    ROOF.clear()
    init()


# ======================================================================= site
def build_site():
    g = group("Tapak")
    feat("Tanah", g, B(-2, -6, -0.10, PLOT + 2, PLOT + 2, 0.0), "ground")
    feat("Rumput_Lahan", g, B(0, 0, 0.0, PLOT, PLOT, 0.01), "grass2")
    a = SITE["apron"]
    pads = [B(a[0], a[1], 0, a[2], a[3], 0.12),
            B(10.0, 0.0, 0, 14.0, a[1], 0.12),                      # entrance road
            B(a[2], 9.0, 0, 29.7, 21.8, 0.12),                      # waste area pad
            B(4.5, 5.6, 0, 9.3, a[1], 0.12), B(15.0, 5.6, 0, 21.5, a[1], 0.12),
            B(1.2, 4.2, 0, 3.4, a[1], 0.12),                        # ramp lane
            B(3.0, a[3], 0, 4.6, 22.5, 0.12)]                       # path to quarantine
    feat("Perkerasan_Beton", g, pads, "concrete")

    # perimeter fence (BRC) with gaps for the gate and the loading ramp
    posts, mesh = [], []

    def run(p0, p1):
        (x0, y0), (x1, y1) = p0, p1
        Ls = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(round(Ls / 2.4)))
        for i in range(n + 1):
            t = i / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            posts.append(B(x - 0.03, y - 0.03, 0, x + 0.03, y + 0.03, FENCE_H))
        if abs(x1 - x0) > abs(y1 - y0):
            mesh.append(B(min(x0, x1), y0 - 0.005, 0.1, max(x0, x1), y0 + 0.005, FENCE_H - 0.05))
        else:
            mesh.append(B(x0 - 0.005, min(y0, y1), 0.1, x0 + 0.005, max(y0, y1), FENCE_H - 0.05))

    e = 0.15
    ra, ga = SITE["ramp"], SITE["gate"]
    run((e, e), (ra[0], e)); run((ra[2], e), (ga[0], e)); run((ga[2], e), (PLOT - e, e))
    run((PLOT - e, e), (PLOT - e, PLOT - e)); run((PLOT - e, PLOT - e), (e, PLOT - e)); run((e, PLOT - e), (e, e))
    feat("Pagar_Tiang", g, posts, "fence")
    feat("Pagar_BRC", g, mesh, "fence_mesh")

    # main gate (two steel leaves) + vehicle wheel dip
    gl = []
    for xa, xb in ((ga[0], (ga[0] + ga[2]) / 2 - 0.02), ((ga[0] + ga[2]) / 2 + 0.02, ga[2])):
        gl += [R((xa, e, z), (xb, e, z), 0.025) for z in (0.15, 0.9, 1.75)]
        gl += [R((x, e, 0.15), (x, e, 1.75), 0.015) for x in [xa + i * (xb - xa) / 10 for i in range(11)]]
    feat("Gerbang_Utama", g, gl, "steel")
    d = SITE["dip"]
    feat("Kolam_Celup_Roda_Rim", g, [B(d[0], d[1], -0.05, d[0] + 0.2, d[3], 0.14), B(d[2] - 0.2, d[1], -0.05, d[2], d[3], 0.14),
                                      B(d[0], d[1], -0.25, d[2], d[3], -0.20)], "concrete")
    feat("Kolam_Celup_Roda_Disinfektan", g, B(d[0] + 0.2, d[1], -0.20, d[2] - 0.2, d[3], 0.05), "disinf")
    # signs: biosecurity board at the gate
    feat("Papan_Biosekuriti", g, [B(14.4, 0.4, 0, 14.48, 0.48, 1.9), B(14.2, 0.40, 1.3, 15.4, 0.46, 2.0)], "yellow")

    # trees: windbreak along the west and north fence (outside the waste corner)
    trunks, crowns, crowns2 = [], [], []
    spots = [(0.8, y) for y in (8.0, 11.5, 15.0, 18.5)] + [(x, 29.3) for x in (13.5, 16.5, 19.5, 22.5)] + [(9.0, 22.6), (21.5, 25.5)]
    for i, (x, y) in enumerate(spots):
        h = 3.6 + 0.4 * (i % 3)
        trunks.append(CYL(x, y, 0, 0.12, h - 1.2))
        (crowns if i % 2 else crowns2).append(ELL((x, y, h), 1.2, 1.2, 1.0))
    feat("Pohon_Batang", g, trunks, "trunk")
    feat("Pohon_Daun_A", g, crowns, "leaf")
    feat("Pohon_Daun_B", g, crowns2, "leaf2")


# ======================================================================= barn shell
def build_barn():
    g = group("Kandang_Utama")
    gs = group("Struktur", g)
    feat("Pelat_Lantai", gs, B(BX0, BY0, 0, BX1, BY1, Z0), "slab")
    feat("Lantai_Lorong_Pakan", gs, B(IX0, S_FRONT, Z0, IX1, N_FRONT, Z0 + 0.01), "aisle")
    feat("Lantai_Pen", gs, [B(IX0, S_REAR, Z0, IX1, S_FRONT, Z0 + 0.005), B(IX0, N_FRONT, Z0, IX1, N_REAR, Z0 + 0.005)], "floor")

    # knee walls (gaps: end-wall doors on the aisle, gutter outlets)
    kz = Z0 + KNEE
    dw = [AISLE_C - 0.75, AISLE_C + 0.75]
    walls = [B(BX0, BY0, 0, BX1, BY0 + WT, kz), B(BX0, BY1 - WT, 0, BX1, BY1, kz)]
    for x0 in (BX0, BX1 - WT):
        walls += [B(x0, BY0, 0, x0 + WT, dw[0], kz), B(x0, dw[1], 0, x0 + WT, BY1, kz)]
    feat("Dinding_Rendah_Bata", gs, walls, "wall")
    # columns + ring beam
    xs = [BX0 + WT / 2 + i * (BX1 - BX0 - WT) / N_BAYS for i in range(N_BAYS + 1)]
    cols = []
    for x in xs:
        for y in (BY0 + WT / 2, BY1 - WT / 2):
            cols.append(B(x - 0.075, y - 0.075, 0, x + 0.075, y + 0.075, EAVE))
    for y in (dw[0] - 0.075, dw[1] + 0.075):
        for x in (BX0 + WT / 2, BX1 - WT / 2):
            cols.append(B(x - 0.075, y - 0.075, 0, x + 0.075, y + 0.075, roof_z(y)))
    feat("Kolom_Baja", gs, cols, "column")
    feat("Balok_Ring", gs, [B(BX0, BY0, EAVE - 0.15, BX1, BY0 + WT, EAVE), B(BX0, BY1 - WT, EAVE - 0.15, BX1, BY1, EAVE)], "column")

    # wire mesh above the knee wall + gable mesh + roll-up curtains
    mesh = [B(BX0, BY0 + 0.07, kz, BX1, BY0 + 0.08, EAVE - 0.15), B(BX0, BY1 - 0.08, kz, BX1, BY1 - 0.07, EAVE - 0.15)]
    for x in (BX0 + 0.07, BX1 - 0.08):
        mesh.append(B(x, BY0, kz, x + 0.01, dw[0], EAVE))
        mesh.append(B(x, dw[1], kz, x + 0.01, BY1, EAVE))
        pts = [(BY0, EAVE), (BY1, EAVE), ((BY0 + BY1) / 2, roof_z((BY0 + BY1) / 2))]
        mesh.append(prism_yz(pts, x, 0.01))
    feat("Kawat_Ram", gs, mesh, "mesh")
    cur = []
    for y in (BY0 - 0.09, BY1 + 0.09):
        cur.append(R((BX0 + 0.1, y, EAVE - 0.30), (BX1 - 0.1, y, EAVE - 0.30), 0.09))
        cur.append(B(BX0 + 0.1, y - 0.005, EAVE - 0.30, BX1 - 0.1, y + 0.005, EAVE - 0.15))
    feat("Tirai_Gulung", gs, cur, "curtain")

    # end doors on the feeding aisle (steel bar double doors) + footbaths
    drs = []
    for x in (BX0 + WT / 2, BX1 - WT / 2):
        drs += rails_y(x, dw[0], dw[1], [Z0 + 0.1, Z0 + 0.6, Z0 + 1.2, Z0 + 2.0], post_dy=0.15)
    feat("Pintu_Ujung_Lorong", gs, drs, "galv")
    fb = []
    for x0 in (BX0 - 1.0, BX1 + 0.2):
        fb.append(B(x0, dw[0] + 0.1, 0.12, x0 + 0.8, dw[1] - 0.1, 0.18))
    feat("Bak_Celup_Kaki", gs, fb, "disinf")
    feat("Tangga_Pintu", gs, [B(BX0 - 0.3, dw[0], 0, BX0, dw[1], 0.15), B(BX1, dw[0], 0, BX1 + 0.3, dw[1], 0.15)], "concrete")


def build_roof():
    g = group("Atap")
    yc = (BY0 + BY1) / 2
    t = math.tan(math.radians(PITCH))
    ya, yb = BY0 - OVH_SIDE, BY1 + OVH_SIDE
    xa, xl = BX0 - OVH_END, (BX1 - BX0) + 2 * OVH_END
    ym = MON_W / 2 - 0.4           # main sheet stops 0.4 m inside the monitor cap
    zr = roof_z(yc - ym)
    sheets = []
    for s in (-1, 1):
        y_e, y_r = yc + s * (yc - ya), yc + s * ym
        z_e = EAVE - OVH_SIDE * t
        sheets.append(beam_yz(y_e, z_e + 0.04, y_r, zr + 0.04, 0.06, xa, xl))
    feat("Atap_Sandwich_Panel", g, sheets, "roof", roof=True)
    zc0 = zr + MON_GAP
    mon = []
    for s in (-1, 1):
        mon.append(beam_yz(yc + s * MON_W / 2, zc0, yc, zc0 + MON_W / 2 * t, 0.05, xa, xl))
    feat("Atap_Monitor", g, mon, "roof_mon", roof=True)
    # trusses on column lines + monitor posts
    xs = [BX0 + WT / 2 + i * (BX1 - BX0 - WT) / N_BAYS for i in range(N_BAYS + 1)]
    tr, pur = [], []
    for x in xs:
        x0 = x - 0.04
        tr.append(beam_yz(BY0, EAVE, BY1, EAVE, 0.08, x0, 0.08))
        for s in (-1, 1):
            tr.append(beam_yz(yc + s * (yc - BY0), EAVE, yc + s * ym, zr, 0.10, x0, 0.08))
            tr.append(beam_yz(yc + s * MON_W / 2, zc0, yc, zc0 + MON_W / 2 * t, 0.08, x0, 0.08))
            tr.append(beam_yz(yc + s * ym, zr, yc + s * ym, zc0 + 0.05, 0.06, x0, 0.08))
            for f in (0.25, 0.5, 0.75):
                yy = yc + s * (yc - BY0) * (1 - f)
                tr.append(beam_yz(yy, EAVE, yy, roof_z(yy) - 0.05, 0.05, x0, 0.08))
                yn = yc + s * (yc - BY0) * (1 - f - 0.25)
                tr.append(beam_yz(yy, EAVE, yn, roof_z(yn) - 0.05, 0.04, x0, 0.08))
    feat("Kuda_Kuda_Baja_Ringan", g, tr, "truss", roof=True)
    for s in (-1, 1):
        for f in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
            y = yc + s * (ym + (yc - ya - ym) * f)
            z = zr - (yc - ya - ym) * f * t
            pur.append(B(xa, y - 0.04, z - 0.04, xa + xl, y + 0.04, z + 0.04))
    feat("Gording", g, pur, "purlin", roof=True)
    gut = []
    for y in (ya - 0.08, yb + 0.08):
        z = EAVE - OVH_SIDE * t - 0.05
        gut.append(B(xa, y - 0.08, z - 0.12, xa + xl, y + 0.08, z))
        for x in (xa + 0.3, xa + xl - 0.3):
            gut.append(R((x, y, z - 0.1), (x, y, 0.15), 0.04))
    feat("Talang_Air_Hujan", g, gut, "gutter", roof=True)


# ======================================================================= pens
def row_y(row, d):
    yf, s = ROWS[row]
    return yf + s * d


def by(row, d0, d1):
    return sorted((row_y(row, d0), row_y(row, d1)))


def build_pens():
    g = group("Pen_Ternak")
    parts, rear, gates, mdoors, troughs, feed, grates, gutters = [], [], [], [], [], [], [], []
    pvc, nip, stalls, crates, creeps, lamps_r, slats, hoppers = [], [], [], [], [], [], [], []
    for row in ROWS:
        yf, s = ROWS[row]
        pens = [p for p in PENS if p["row"] == row]
        # partitions on every pen boundary (incl. row ends)
        bounds = sorted({round(p["x0"], 4) for p in pens} | {round(p["x1"], 4) for p in pens})
        for x in bounds:
            kind = next((p["kind"] for p in pens if abs(p["x0"] - x) < 1e-3 or abs(p["x1"] - x) < 1e-3), "finish")
            y0, y1 = by(row, 0.0, PEN_D)
            xa = min(max(x - PART_T / 2, IX0), IX1 - PART_T)
            parts.append(B(xa, y0, Z0, xa + PART_T, y1, Z0 + PART_H[kind]))
        # rear wall with a 0.6 m manure door per pen, gutter + grating in the alley
        y0, y1 = by(row, PEN_D, PEN_D + 0.10)
        for p in pens:
            xm = (p["x0"] + p["x1"]) / 2
            h = PART_H[p["kind"]]
            rear += [B(p["x0"], y0, Z0, xm - 0.3, y1, Z0 + h), B(xm + 0.3, y0, Z0, p["x1"], y1, Z0 + h)]
            yd = row_y(row, PEN_D + 0.05)
            mdoors += [R((xm - 0.28, yd, z), (xm + 0.28, yd, z), 0.016) for z in (Z0 + 0.15, Z0 + 0.5, Z0 + 0.85)]
            mdoors += [R((xm + dx, yd, Z0 + 0.05), (xm + dx, yd, Z0 + 0.9), 0.016) for dx in (-0.28, 0.0, 0.28)]
            # nipple drinkers (2 per pen) on the rear wall, inside
            yn = row_y(row, PEN_D - 0.06)
            for xx in (p["x0"] + 0.35, p["x1"] - 0.35):
                nip.append(R((xx, yn, Z0 + NIPPLE_Z[p["kind"]] + 0.12), (xx, yn - s * 0.0, Z0 + NIPPLE_Z[p["kind"]]), 0.012))
                nip.append(R((xx, yn, Z0 + NIPPLE_Z[p["kind"]] + 0.12), (xx, yn, Z0 + h + 0.05), 0.008))
        gy0, gy1 = by(row, PEN_D + 0.10, PEN_D + 0.10 + GUTTER_W)
        gutters.append(B(IX0, gy0, Z0 - 0.002, IX1 + WT + 0.02, gy1, Z0 + 0.003))
        n = int((IX1 - IX0) / 0.08)
        for i in range(n):
            x = IX0 + i * 0.08
            grates.append(B(x, gy0, Z0 + 0.003, x + 0.025, gy1, Z0 + 0.02))
        # water line along the rear walls (PVC 1")
        yp = row_y(row, PEN_D - 0.06)
        pvc.append(R((IX0, yp, Z0 + 1.25), (IX1, yp, Z0 + 1.25), 0.017))

        for p in pens:
            kind, x0, x1 = p["kind"], p["x0"] + PART_T / 2, p["x1"] - PART_T / 2
            xm = (x0 + x1) / 2
            # front: steel bar gate on the aisle line
            yg = row_y(row, 0.02)
            h = PART_H[kind]
            gates += rails_x(x0, x1, yg, [Z0 + 0.12, Z0 + 0.45, Z0 + h], post_dx=0.15 if kind == "nursery" else 0.25)
            ty0, ty1 = by(row, 0.05, 0.05 + TROUGH_W)
            if kind in ("boar", "gest", "farrow"):
                troughs += [B(x0, ty0, Z0, x1, ty1, Z0 + 0.06), B(x0, ty0, Z0, x1, ty0 + 0.06, Z0 + 0.28),
                            B(x0, ty1 - 0.06, Z0, x1, ty1, Z0 + 0.28)]
                feed.append(B(x0 + 0.05, ty0 + 0.06, Z0 + 0.06, x1 - 0.05, ty1 - 0.06, Z0 + 0.12))
            else:
                # dry hopper feeder at the front centre (ad-lib, little waste)
                hx = 0.9 if kind == "finish" else 0.7
                hoppers += [B(xm - hx / 2, ty0, Z0, xm + hx / 2, ty1 + 0.1, Z0 + 0.18),
                            prism_xz([(xm - hx / 2 + 0.1, Z0 + 0.18), (xm + hx / 2 - 0.1, Z0 + 0.18),
                                      (xm + hx / 2, Z0 + 1.05), (xm - hx / 2, Z0 + 1.05)], (ty0 + ty1) / 2 - 0.12, 0.24)]
                feed.append(B(xm - hx / 2 + 0.05, ty0 + 0.03, Z0 + 0.18, xm + hx / 2 - 0.05, ty1 + 0.07, Z0 + 0.20))
            if kind == "gest":
                # 4 individual feeding stalls (0.6 m) behind the trough, open at the rear
                w = 0.6
                xs0 = xm - 2 * w
                for i in range(5):
                    xx = xs0 + i * w
                    stalls += rails_y(xx, row_y(row, 0.45), row_y(row, 2.15), [Z0 + 0.3, Z0 + 0.65, Z0 + 0.95], post_dy=0.85)
            if kind == "farrow":
                cw = 0.62
                for xx in (xm - cw / 2, xm + cw / 2):
                    crates += rails_y(xx, row_y(row, 0.45), row_y(row, 2.75), [Z0 + 0.25, Z0 + 0.55, Z0 + 0.95], post_dy=0.575)
                crates += rails_x(xm - cw / 2, xm + cw / 2, row_y(row, 2.75), [Z0 + 0.25, Z0 + 0.95], post_dx=0.31)
                # heated creep box on the west side next to the crate + red heat lamp
                cx0, cx1 = x0 + 0.05, xm - cw / 2 - 0.08
                cy0, cy1 = by(row, 0.5, 1.5)
                creeps += [B(cx0, cy0, Z0, cx1, cy0 + 0.02, Z0 + 0.55), B(cx0, cy1 - 0.02, Z0, cx1, cy1, Z0 + 0.55),
                           B(cx0, cy0, Z0 + 0.55, cx1, cy1, Z0 + 0.57), B(cx0, cy0, Z0, cx0 + 0.02, cy1, Z0 + 0.55)]
                lamps_r.append(ELL(((cx0 + cx1) / 2, (cy0 + cy1) / 2, Z0 + 1.25), 0.09, 0.09, 0.12))
                lamps_r.append(R(((cx0 + cx1) / 2, (cy0 + cy1) / 2, Z0 + 1.35), ((cx0 + cx1) / 2, (cy0 + cy1) / 2, EAVE - 0.1), 0.004))
            if kind == "nursery":
                # raised plastic slat floor (0.35 m) for dry, warm weaners
                sy0, sy1 = by(row, 0.47, PEN_D - 0.05)
                slats.append(B(x0 + 0.02, sy0, Z0 + 0.33, x1 - 0.02, sy1, Z0 + 0.36))
                for xx in (x0 + 0.1, xm, x1 - 0.1):
                    for yy in (sy0 + 0.1, (sy0 + sy1) / 2, sy1 - 0.1):
                        slats.append(B(xx - 0.03, yy - 0.03, Z0, xx + 0.03, yy + 0.03, Z0 + 0.33))
                lamps_r.append(ELL((x0 + 0.5, row_y(row, 3.2), Z0 + 1.35), 0.09, 0.09, 0.12))
                lamps_r.append(R((x0 + 0.5, row_y(row, 3.2), Z0 + 1.45), (x0 + 0.5, row_y(row, 3.2), EAVE - 0.1), 0.004))
    feat("Sekat_Pen_Bata", g, parts, "partition")
    feat("Dinding_Belakang_Pen", g, rear, "partition")
    feat("Pintu_Depan_Pen", g, gates, "galv")
    feat("Pintu_Kotoran", g, mdoors, "galv")
    feat("Palung_Pakan_Beton", g, troughs, "trough")
    feat("Pakan", g, feed, "feed")
    feat("Feeder_Otomatis", g, hoppers, "galv")
    feat("Sekat_Makan_Individu", g, stalls, "galv")
    feat("Crate_Beranak", g, crates, "galv")
    feat("Kotak_Penghangat_Anak", g, creeps, "creep")
    feat("Lampu_Pemanas", g, lamps_r, "lamp_red")
    feat("Lantai_Slat_Sapih", g, slats, "slat")
    feat("Selokan_Kotoran", g, gutters, "drain")
    feat("Penutup_Selokan", g, grates, "grate")
    feat("Pipa_Air_Minum", g, pvc, "pvc_blue")
    feat("Nipel_Minum", g, nip, "nipple")


# ======================================================================= utilities inside the barn
def build_utilities():
    g = group("Utilitas_Kandang")
    mist, noz, lamps, fans, fan_b = [], [], [], [], []
    for row in ROWS:
        y = row_y(row, 2.2)
        mist.append(R((IX0, y, EAVE - 0.4), (IX1, y, EAVE - 0.4), 0.012))
        for i in range(int((IX1 - IX0) / 1.5)):
            x = IX0 + 0.75 + i * 1.5
            noz.append(R((x, y, EAVE - 0.4), (x, y, EAVE - 0.5), 0.01))
    feat("Pipa_Pengkabutan", g, mist, "pvc")
    feat("Nozel_Kabut", g, noz, "steel")
    for i in range(7):
        x = IX0 + 1.5 + i * 3.1
        lamps.append(B(x - 0.6, AISLE_C - 0.03, EAVE - 0.08, x + 0.6, AISLE_C + 0.03, EAVE - 0.04))
    feat("Lampu_LED_Lorong", g, lamps, "lamp")
    for x in (6.5, 12.5, 18.5):
        for y in (row_y("utara", 2.2), row_y("selatan", 2.2)):
            fans.append(R((x, y, EAVE - 0.05), (x, y, EAVE - 0.35), 0.015))
            fans.append(R((x - 0.15, y, EAVE - 0.55), (x + 0.05, y, EAVE - 0.55), 0.18))
            for k in range(3):
                a = math.radians(k * 120)
                fan_b.append(B(x + 0.06, y - 0.02, EAVE - 0.56, x + 0.08, y + 0.02, EAVE - 0.54).rotate(
                    V(x * M, y * M, (EAVE - 0.55) * M), V(1, 0, 0), k * 120))
                fan_b.append(R((x + 0.07, y, EAVE - 0.55), (x + 0.07, y + 0.38 * math.cos(a), EAVE - 0.55 + 0.38 * math.sin(a)), 0.05))
    feat("Kipas_Sirkulasi", g, fans, "fan")
    feat("Baling_Kipas", g, fan_b, "galv")
    # feed cart in the aisle
    cx = 9.0
    cart = [B(cx - 0.45, AISLE_C - 0.3, Z0 + 0.25, cx + 0.45, AISLE_C + 0.3, Z0 + 0.75),
            R((cx + 0.45, AISLE_C - 0.25, Z0 + 0.8), (cx + 0.75, AISLE_C - 0.25, Z0 + 0.8), 0.015),
            R((cx + 0.45, AISLE_C + 0.25, Z0 + 0.8), (cx + 0.75, AISLE_C + 0.25, Z0 + 0.8), 0.015)]
    feat("Gerobak_Pakan", g, cart, "galv")
    feat("Roda_Gerobak", g, [R((cx + sx * 0.3, AISLE_C - 0.32, Z0 + 0.12), (cx + sx * 0.3, AISLE_C + 0.32, Z0 + 0.12), 0.12)
                              for sx in (-1, 1)], "fan")
    # gutter outlets through the east wall into the collection pit + water header from the tower
    pipes = []
    p = SITE["pit"]
    for row in ROWS:
        gy = row_y(row, PEN_D + 0.25)
        pipes.append(R((IX1, gy, Z0 - 0.05), (p[0] + 0.3, gy if p[1] < gy < p[3] else min(max(gy, p[1] + 0.3), p[3] - 0.3), 0.05), 0.08))
    feat("Pipa_Buang_Kotoran", g, pipes, "pvc")
    t = SITE["tower"]
    tx, ty = (t[0] + t[2]) / 2, (t[1] + t[3]) / 2
    feat("Pipa_Air_Bersih", g, [R((tx, ty, 0.05), (tx, BY0 - 0.3, 0.05), 0.025), R((tx, BY0 - 0.3, 0.05), (tx, BY0 - 0.3, Z0 + 1.25), 0.025),
                                 R((tx, BY0 - 0.3, Z0 + 1.25), (IX1 - 0.2, BY0 - 0.3, Z0 + 1.25), 0.025)], "pvc_blue")


# ======================================================================= animals (illustration)
def build_animals():
    g = group("Ternak_Ilustrasi")
    rnd = random.Random(7)
    pink, snout, dark = [], [], []

    def add(res, col_body):
        col_body.extend(res[0]); snout.extend(res[1])

    for p in PENS:
        row, kind = p["row"], p["kind"]
        yf, s = ROWS[row]
        head = -90 if s > 0 else 90           # facing the aisle
        x0, x1 = p["x0"] + 0.1, p["x1"] - 0.1
        xm = (x0 + x1) / 2
        if kind == "boar":
            add(pig(xm + 0.2, row_y(row, 2.2), Z0, head + 35, 1.75), dark)
        elif kind == "gest":
            for i in range(4):
                if p["code"] == "BT2" and i == 2:
                    add(pig(xm + 0.6, row_y(row, 3.2), Z0, rnd.uniform(0, 360), 1.55), pink)
                    continue
                add(pig(xm - 0.9 + i * 0.6, row_y(row, 1.3), Z0, head, 1.55), pink)
        elif kind == "farrow":
            add(pig(xm, row_y(row, 1.6), Z0, head, 1.6), pink)
            if p["code"] != "BR4":
                for k in range(6):
                    add(pig(xm + 0.45 + 0.12 * (k % 2), row_y(row, 1.9 + 0.22 * k), Z0, rnd.uniform(0, 360), 0.32), pink)
                for k in range(3):
                    add(pig(x0 + 0.25, row_y(row, 0.7 + 0.25 * k), Z0, rnd.uniform(0, 360), 0.30), pink)
        elif kind == "nursery":
            for k in range(8):
                add(pig(x0 + 0.4 + (k % 3) * 0.65, row_y(row, 1.0 + (k // 3) * 0.95 + rnd.uniform(-0.1, 0.1)),
                        Z0 + 0.36, rnd.uniform(0, 360), 0.65), pink)
        elif kind == "finish":
            for k in range(7):
                xx = x0 + 0.5 + (k % 2) * 1.2 + rnd.uniform(-0.1, 0.1)
                yy = row_y(row, 0.9 + (k // 2) * 0.9 + rnd.uniform(-0.1, 0.1))
                ang = head if k < 2 else rnd.uniform(0, 360)
                add(pig(xx, yy, Z0, ang, 1.15), pink)
    # quarantine shed
    q = SITE["quar"]
    add(pig(q[0] + 1.8, q[1] + 2.5, 0.15, 30, 1.2), pink)
    feat("Babi_Pink", g, pink, "pig")
    feat("Babi_Pejantan_Duroc", g, dark, "boar")
    feat("Moncong", g, snout, "pig_dark")


# ======================================================================= support buildings
def small_building(name, parent, box, h, roof_dir="N", door=None, windows=(), roll=None, col="bld_wall"):
    x0, y0, x1, y1 = box
    t = 0.15
    w = [B(x0, y0, 0, x1, y0 + t, h), B(x0, y1 - t, 0, x1, y1, h), B(x0, y0, 0, x0 + t, y1, h), B(x1 - t, y0, 0, x1, y1, h)]
    feat(f"{name}_Dinding", parent, w + [B(x0, y0, 0, x1, y1, 0.2)], col)
    rise = 0.6
    if roof_dir == "N":
        r = prism_yz([(y0 - 0.5, h + 0.05), (y1 + 0.5, h + rise + 0.05), (y1 + 0.5, h + rise + 0.13), (y0 - 0.5, h + 0.13)], x0 - 0.4, x1 - x0 + 0.8)
    else:
        r = prism_xz([(x0 - 0.5, h + rise + 0.05), (x1 + 0.5, h + 0.05), (x1 + 0.5, h + 0.13), (x0 - 0.5, h + rise + 0.13)], y0 - 0.4, y1 - y0 + 0.8)
    feat(f"{name}_Atap", parent, r, "bld_roof", roof=True)
    if door:
        feat(f"{name}_Pintu", parent, [B(*d) for d in door], "door")
    if windows:
        feat(f"{name}_Jendela", parent, [B(*d) for d in windows], "glass")
    if roll:
        feat(f"{name}_Rolling_Door", parent, [B(*d) for d in roll], "rolldoor")


def build_support():
    g = group("Bangunan_Penunjang")
    # office + changing room + shower (one-way: dirty side south, clean side north)
    o = SITE["office"]
    small_building("Kantor_Ruang_Ganti", g, o, 3.0, "N",
                   door=[(16.0, o[1] - 0.02, 0.2, 16.9, o[1] + 0.02, 2.3), (19.6, o[3] - 0.02, 0.2, 20.5, o[3] + 0.02, 2.3)],
                   windows=[(17.4, o[1] - 0.02, 1.0, 19.0, o[1] + 0.02, 2.0), (o[2] - 0.02, 2.4, 1.0, o[2] + 0.02, 4.0, 2.0),
                            (o[0] - 0.02, 2.4, 1.0, o[0] + 0.02, 4.0, 2.0)])
    # feed store at the fence, roller door to the access road
    f = SITE["feed"]
    small_building("Gudang_Pakan", g, f, 3.4, "N", roll=[(f[2] - 0.02, 1.6, 0.2, f[2] + 0.02, 4.4, 2.8)],
                   windows=[(5.5, f[3] - 0.02, 2.4, 8.3, f[3] + 0.02, 3.0)])
    sacks = []
    for i in range(3):
        for j in range(2):
            for k in range(4):
                sacks.append(B(5.0 + i * 1.0, 2.0 + j * 0.65, 0.3 + k * 0.2, 5.9 + i * 1.0, 2.6 + j * 0.65, 0.48 + k * 0.2))
    feat("Karung_Pakan", g, sacks, "sack")
    feat("Palet", g, [B(4.95, 1.95, 0.2, 7.95, 3.3, 0.3)], "wood")
    # genset (biogas) house
    s = SITE["genset"]
    small_building("Rumah_Genset_Panel", g, s, 2.6, "E", door=[(27.0, s[1] - 0.02, 0.2, 28.0, s[1] + 0.02, 2.2)])
    # water tower
    t = SITE["tower"]
    legs = [R((x, y, 0), (x, y, 4.0), 0.05) for x in (t[0], t[2]) for y in (t[1], t[3])]
    legs += [B(t[0] - 0.1, t[1] - 0.1, 4.0, t[2] + 0.1, t[3] + 0.1, 4.12)]
    legs += [R((t[0], t[1], 1.2), (t[2], t[3], 3.6), 0.02), R((t[2], t[1], 1.2), (t[0], t[3], 3.6), 0.02)]
    feat("Menara_Air", g, legs, "steel")
    feat("Toren_2x1000L", g, [CYL(t[0] + 0.55, (t[1] + t[3]) / 2, 4.12, 0.5, 1.25),
                              CYL(t[2] - 0.55, (t[1] + t[3]) / 2, 4.12, 0.5, 1.25)], "tank")
    # loading ramp at the fence: concrete wedge 1.0 m at the truck end, side rails
    r = SITE["ramp"]
    ramp = prism_yz([(r[3], 0.0), (r[1] + 1.0, 1.0), (r[1], 1.0), (r[1], 0.0)], r[0], r[2] - r[0])
    feat("Ramp_Muat_Babi", g, ramp, "concrete")
    rl = []
    for x in (r[0] + 0.05, r[2] - 0.05):
        for dz in (0.5, 1.0):
            rl.append(R((x, r[3], dz), (x, r[1] + 1.0, 1.0 + dz), 0.025))
            rl.append(R((x, r[1] + 1.0, 1.0 + dz), (x, r[1], 1.0 + dz), 0.025))
        for y in (r[1], r[1] + 1.0, (r[1] + r[3]) / 2, r[3]):
            zb = 1.0 if y <= r[1] + 1.0 else 1.0 * (r[3] - y) / (r[3] - r[1] - 1.0)
            rl.append(R((x, y, zb), (x, y, zb + 1.0), 0.03))
    rl += rails_x(r[0], r[2], r[3] - 0.02, [0.3, 0.7, 1.0], post_dx=0.55)
    feat("Pagar_Ramp", g, rl, "steel")

    # quarantine / isolation shed: slab, knee wall, two pens, mono roof
    q = SITE["quar"]
    qx0, qy0, qx1, qy1 = q
    feat("Karantina_Lantai", g, B(qx0, qy0, 0, qx1, qy1, 0.15), "slab")
    kw = [B(qx0, qy0, 0, qx1, qy0 + 0.12, 1.1), B(qx0, qy1 - 0.12, 0, qx1, qy1, 1.1),
          B(qx0, qy0, 0, qx0 + 0.12, qy1, 1.1), B(qx1 - 0.12, qy0, 0, qx1, qy0 + 2.0, 1.1),
          B(qx1 - 0.12, qy0 + 3.0, 0, qx1, qy1, 1.1), B((qx0 + qx1) / 2 - 0.05, qy0, 0, (qx0 + qx1) / 2 + 0.05, qy1 - 1.6, 1.0)]
    feat("Karantina_Dinding", g, kw, "wall")
    posts = [B(x - 0.06, y - 0.06, 0, x + 0.06, y + 0.06, 2.8 if y < 25 else 3.4) for x in (qx0 + 0.06, (qx0 + qx1) / 2, qx1 - 0.06)
             for y in (qy0 + 0.06, qy1 - 0.06)]
    feat("Karantina_Tiang", g, posts, "column")
    feat("Karantina_Atap", g, prism_yz([(qy0 - 0.6, 2.75), (qy1 + 0.6, 3.45), (qy1 + 0.6, 3.52), (qy0 - 0.6, 2.82)], qx0 - 0.4, qx1 - qx0 + 0.8),
         "roof", roof=True)
    feat("Karantina_Pintu", g, rails_y(qx1 - 0.06, qy0 + 2.0, qy0 + 3.0, [0.3, 0.7, 1.1], post_dy=0.2), "galv")
    # carcass disposal pit (concrete box with lid)
    m = SITE["mort"]
    feat("Lubang_Bangkai", g, [B(m[0], m[1], 0, m[2], m[3], 0.35), B(m[0] + 0.3, m[1] + 0.3, 0.35, m[2] - 0.3, m[3] - 0.3, 0.42)], "concrete")


# ======================================================================= waste line
def build_waste():
    g = group("Pengolahan_Limbah")
    p = SITE["pit"]
    feat("Bak_Penampung_Rim", g, [B(p[0], p[1], -0.1, p[2], p[1] + 0.15, 0.35), B(p[0], p[3] - 0.15, -0.1, p[2], p[3], 0.35),
                                  B(p[0], p[1], -0.1, p[0] + 0.15, p[3], 0.35), B(p[2] - 0.15, p[1], -0.1, p[2], p[3], 0.35)], "concrete")
    feat("Bak_Penampung_Isi", g, B(p[0] + 0.15, p[1] + 0.15, -0.1, p[2] - 0.15, p[3] - 0.15, 0.15), "liquid")
    gr = [B(p[0] + 0.15, p[1] + 0.15 + i * 0.12, 0.33, p[2] - 0.15, p[1] + 0.18 + i * 0.12, 0.35) for i in range(int((p[3] - p[1] - 0.3) / 0.12))]
    feat("Bak_Penampung_Penutup", g, gr, "grate")
    # biogas fixed dome + inlet / outlet
    cx, cy, r = SITE["digester"]
    dome = Part.makeSphere(r * M, V(cx * M, cy * M, -0.6 * M), V(0, 0, 1), 0, 90)
    feat("Digester_Biogas_Kubah", g, [dome, CYL(cx, cy, 0, r + 0.1, 0.08)], "dome")
    feat("Digester_Manhole", g, [CYL(cx, cy, r - 0.65, 0.35, 0.12)], "steel")
    o = SITE["outlet"]
    feat("Bak_Outlet_Ekspansi", g, [B(o[0], o[1], -0.1, o[2], o[3], 0.3)], "concrete")
    feat("Bak_Outlet_Isi", g, [B(o[0] + 0.15, o[1] + 0.15, 0.3, o[2] - 0.15, o[3] - 0.15, 0.31)], "liquid")
    feat("Pipa_Inlet_Outlet", g, [R((p[2], (p[1] + p[3]) / 2, 0.0), (cx - r + 0.1, cy, 0.0), 0.08),
                                  R((cx, cy - r + 0.1, 0.0), ((o[0] + o[2]) / 2, o[3], 0.0), 0.08)], "pvc")
    s = SITE["genset"]
    feat("Pipa_Gas", g, [R((cx, cy, r - 0.4), (cx, cy, r + 0.6), 0.03), R((cx, cy, r + 0.6), (cx + 0.6, cy, r + 0.6), 0.025),
                         R((cx + 0.6, cy, r + 0.6), (cx + 0.6, cy, 0.15), 0.025),
                         R((cx + 0.6, cy, 0.15), (cx + 0.6, s[3] + 0.2, 0.15), 0.025),
                         R((cx + 0.6, s[3] + 0.2, 0.15), (cx + 0.6, s[3] + 0.2, 1.0), 0.025)], "gas")
    # effluent pipe from the outlet to the ponds runs along the east fence
    pd = SITE["pond"]
    feat("Pipa_Efluen", g, [R((o[2] - 0.2, o[3], 0.05), (o[2] - 0.2, 9.0, 0.05), 0.06),
                            R((29.75, 9.0, 0.05), (29.75, pd[1] + 0.3, 0.05), 0.06),
                            R((o[2] - 0.2, 9.0, 0.05), (29.75, 9.0, 0.05), 0.06)], "pvc")
    # roofed separator + compost house
    c = SITE["compost"]
    cx0, cy0, cx1, cy1 = c
    feat("Rumah_Kompos_Lantai", g, B(cx0, cy0, 0, cx1, cy1, 0.2), "slab")
    feat("Rumah_Kompos_Dinding", g, [B(cx0, cy1 - 0.15, 0, cx1, cy1, 1.2), B(cx1 - 0.15, cy0, 0, cx1, cy1, 1.2),
                                     B(cx0 + 1.6, cy0 + 1.0, 0, cx0 + 1.75, cy1, 1.0), B(cx0 + 3.3, cy0 + 1.0, 0, cx0 + 3.45, cy1, 1.0)], "wall")
    feat("Rumah_Kompos_Tiang", g, [B(x - 0.06, y - 0.06, 0, x + 0.06, y + 0.06, 3.2) for x in (cx0 + 0.1, cx1 - 0.1) for y in (cy0 + 0.1, cy1 - 0.1)],
         "column")
    feat("Rumah_Kompos_Atap", g, prism_xz([(cx0 - 0.5, 3.6), (cx1 + 0.5, 3.0), (cx1 + 0.5, 3.07), (cx0 - 0.5, 3.67)], cy0 - 0.5, cy1 - cy0 + 1.0),
         "roof", roof=True)
    feat("Tumpukan_Kompos", g, [ELL((cx0 + 2.5, cy0 + 2.9, 0.2), 0.7, 1.6, 0.55), ELL((cx0 + 4.15, cy0 + 2.9, 0.2), 0.6, 1.6, 0.6)], "compost")
    feat("Separator_Padatan", g, [B(cx0 + 0.3, cy0 + 1.4, 0.2, cx0 + 1.3, cy0 + 2.6, 1.2),
                                  R((cx0 + 0.8, cy0 + 2.0, 1.2), (cx0 + 0.8, cy0 + 2.0, 1.6), 0.25)], "machine")
    # 2-cell stabilisation pond
    pd = SITE["pond"]
    px0, py0, px1, py1 = pd
    pym = (py0 + py1) / 2
    feat("Kolam_Stabilisasi_Tanggul", g, [B(px0, py0, -0.1, px1, py0 + 0.3, 0.3), B(px0, py1 - 0.3, -0.1, px1, py1, 0.3),
                                          B(px0, py0, -0.1, px0 + 0.3, py1, 0.3), B(px1 - 0.3, py0, -0.1, px1, py1, 0.3),
                                          B(px0, pym - 0.12, -0.1, px1, pym + 0.12, 0.3)], "concrete")
    feat("Kolam_Anaerob", g, B(px0 + 0.3, py0 + 0.3, -0.1, px1 - 0.3, pym - 0.12, 0.0), "liquid")
    feat("Kolam_Aerob", g, B(px0 + 0.3, pym + 0.12, -0.1, px1 - 0.3, py1 - 0.3, 0.0), "water")


# ======================================================================= run
SECTIONS = ["build_site", "build_barn", "build_roof", "build_pens", "build_utilities", "build_animals",
            "build_support", "build_waste"]


def check():
    doc.recompute()
    bad = [o.Name for o in doc.Objects if "Invalid" in o.State or "Error" in o.State]
    return len(doc.Objects), bad


def save():
    os.makedirs(os.path.dirname(SAVE_PATH), exist_ok=True)
    if doc.FileName and os.path.normcase(doc.FileName) == os.path.normcase(SAVE_PATH):
        doc.save()
    else:
        doc.saveAs(SAVE_PATH)
    return SAVE_PATH


def build_all(sections=None):
    fresh_doc()
    for f in (sections or SECTIONS):
        globals()[f]()
    res = check()
    if Gui:
        Gui.SendMsgToActiveView("ViewFit")
    return res


# ======================================================================= renders
def shot(name, pos=None, target=None, preset=None, persp=True, w=1920, h=1080, ss=2, hide=(), fov=55, bg="Current", oh=None):
    from pivy import coin
    from PySide import QtGui, QtCore
    v = Gui.getDocument(DOC_NAME).ActiveView
    hidden = []
    for n in hide:
        o = doc.getObject(n)
        if o is not None and o.ViewObject.Visibility:
            o.ViewObject.Visibility = False
            hidden.append(o)
    v.setCameraType("Perspective" if persp else "Orthographic")
    if preset:
        getattr(v, preset)()
        v.fitAll()
        if oh:
            v.getCameraNode().height.setValue(oh)
    else:
        cam = v.getCameraNode()
        cam.position.setValue(*[c * M for c in pos])
        cam.pointAt(coin.SbVec3f(*[c * M for c in target]), coin.SbVec3f(0, 0, 1))
        cam.heightAngle = math.radians(fov)
    v.redraw()
    Gui.updateGui()
    path = os.path.join(EXPORT_DIR, f"kandang-babi_v01_{name}_{DATE}.png")
    tmp = path + ".big.png"
    v.saveImage(tmp, w * ss, h * ss, bg)
    img = QtGui.QImage(tmp)
    img.scaled(w, h, QtCore.Qt.IgnoreAspectRatio, QtCore.Qt.SmoothTransformation).save(path)
    os.remove(tmp)
    for o in hidden:
        o.ViewObject.Visibility = True
    return path


def views():
    nr = tuple(ROOF)
    no_ground = ("Tanah",)
    return [
        ("eksterior", dict(pos=(36.0, -14.0, 17.0), target=(14.0, 14.0, 1.0), fov=45)),
        ("isometrik-tanpa-atap", dict(pos=(33.0, -9.0, 24.0), target=(13.0, 14.0, 0.0), fov=45, hide=nr)),
        ("isometrik-barat-laut", dict(pos=(-9.0, 37.0, 20.0), target=(14.0, 13.0, 0.5), fov=45)),
        ("lorong-pakan", dict(pos=(BX1 - 1.0, AISLE_C - 0.2, Z0 + 1.7), target=(BX0, AISLE_C + 0.2, Z0 + 0.9), fov=70)),
        ("detail-beranak", dict(pos=(17.0, AISLE_C - 0.3, 3.4), target=(19.5, 17.0, Z0 + 0.2), fov=60, hide=nr)),
        ("detail-sapih-penggemukan", dict(pos=(20.5, AISLE_C + 0.4, 3.2), target=(15.0, 10.5, Z0 + 0.2), fov=62, hide=nr)),
        ("limbah-biogas", dict(pos=(18.0, 4.0, 9.0), target=(27.0, 16.0, 0.5), fov=55)),
        ("denah-atas", dict(preset="viewTop", persp=False, hide=nr + no_ground, bg="White", oh=31500)),
        ("tampak-selatan", dict(preset="viewFront", persp=False, hide=no_ground, bg="White", oh=18500)),
        ("tampak-timur", dict(preset="viewRight", persp=False, hide=no_ground, bg="White", oh=18500)),
    ]


def render(names=None):
    v = Gui.getDocument(DOC_NAME).ActiveView
    out = []
    try:
        for n, kw in views():
            if names is None or n in names:
                out.append(shot(n, **kw))
    finally:
        v.setCameraType("Perspective")
        v.viewIsometric()
        v.fitAll()
    return out


if globals().get("AUTORUN", True):
    build_all()
    save()
