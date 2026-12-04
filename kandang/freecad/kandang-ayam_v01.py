# Builds kandang/freecad/kandang-ayam_v01.FCStd: an elongated multi-tier chicken coop
# (petelur / layers + broiler) on an 8 x 15 m plot.
#
# Concept
#   - Open-sided house: 600 mm knee wall, galvanized wire mesh above, roll-up curtains, monitor
#     (double) roof for ridge ventilation, one exhaust fan per zone on the end wall.
#   - Central service hub (entry with foot bath, egg room, vaccine bench + fridge, feed store,
#     header tank + medicator, electrical / IoT panel) splits the house into a LAYER zone (west)
#     and a BROILER zone (east), each with its own door from the hub (biosecurity, all-in all-out).
#   - Each zone: 4 cage faces (single row on each wall + back-to-back double row), 3 tiers,
#     two 1.3 m work aisles + cross and end aisles forming a walking loop.
#   - Layer cages: 8 deg sloped wire floor -> eggs roll to a front egg tray under the feed trough.
#     Broiler cages: flat plastic slat floor, wider front bars.
#   - Every tier: front feed trough, nipple drinker line with regulator, pull-out manure tray.
#   - IoT is only PROVIDED FOR (orange): cable tray over each aisle, junction box, sensor / camera /
#     feeder-motor mounting plates. Lighting hangs from the same tray.
#
# Run inside FreeCAD (GUI):
#   g = {"AUTORUN": False}; exec(open(r"C:\le\3d\kandang\freecad\kandang-ayam_v01.py", encoding="utf-8-sig").read(), g)
#   g["build_all"]()            # or g["init"](); g["build_cages"](); ...
#   g["render"]()               # PNG views into kandang/images/
#
# Main building elements (slab, walls, columns) are bound to the Params sheet by expressions.
# Equipment (cages, utilities, roof, hub fittings) is generated from Params by this script:
# change Params, then rerun build_all() (it rebuilds everything except the sheet).
import math
import os
import FreeCAD as App
import Part

try:
    import FreeCADGui as Gui
except ImportError:
    Gui = None

V = App.Vector
DOC_NAME = "Kandang_Ayam_v01"
# Project folder; works before and after the workspace root is renamed C:\le\freecad -> C:\le\3d.
PROJ = next(p for p in (r"C:\le\3d\kandang", r"C:\le\freecad\kandang") if os.path.isdir(p))
SAVE_PATH = os.path.join(PROJ, "freecad", "kandang-ayam_v01.FCStd")
EXPORT_DIR = os.path.join(PROJ, "images")
LAYOUT_PATH = os.path.join(PROJ, "freecad", "kandang-ayam_v01_layout.py")
DATE = "2026-12-04"

LAY = {}
exec(open(LAYOUT_PATH, encoding="utf-8-sig").read(), LAY)


def C(rgb, sh=0.2, em=None, tr=0.0):
    return (rgb, sh, em, tr)


COL = {
    "ground": C((0.42, 0.58, 0.30), 0.0), "gravel": C((0.62, 0.60, 0.56), 0.0),
    "concrete": C((0.72, 0.71, 0.68), 0.05), "slab": C((0.60, 0.60, 0.58), 0.05),
    "drain": C((0.30, 0.30, 0.30), 0.05), "wall": C((0.92, 0.90, 0.85), 0.05),
    "steel": C((0.28, 0.31, 0.34), 0.5), "column": C((0.30, 0.34, 0.38), 0.5),
    "mesh": C((0.70, 0.72, 0.74), 0.4, None, 0.86), "cage_mesh": C((0.78, 0.80, 0.82), 0.6, None, 0.62),
    "rod": C((0.82, 0.84, 0.86), 0.85), "galv": C((0.74, 0.76, 0.78), 0.7),
    "egg_tray": C((0.86, 0.87, 0.88), 0.8), "trough": C((0.66, 0.68, 0.70), 0.7),
    "feed": C((0.80, 0.62, 0.30), 0.05), "manure_tray": C((0.55, 0.57, 0.59), 0.5),
    "slat": C((0.18, 0.52, 0.30), 0.3), "pvc": C((0.93, 0.93, 0.93), 0.4),
    "pvc_blue": C((0.15, 0.35, 0.78), 0.4), "nipple": C((0.90, 0.20, 0.10), 0.6),
    "regulator": C((0.98, 0.78, 0.10), 0.5), "roof": C((0.72, 0.75, 0.78), 0.7),
    "roof_mon": C((0.80, 0.82, 0.85), 0.7), "truss": C((0.62, 0.64, 0.67), 0.6),
    "purlin": C((0.55, 0.58, 0.62), 0.6), "gutter": C((0.50, 0.52, 0.56), 0.6),
    "curtain": C((0.10, 0.38, 0.72), 0.2), "fan": C((0.22, 0.22, 0.24), 0.4),
    "fan_blade": C((0.70, 0.71, 0.73), 0.8), "wood": C((0.58, 0.40, 0.22), 0.15),
    "sack": C((0.88, 0.85, 0.76), 0.05), "sack2": C((0.30, 0.55, 0.32), 0.05),
    "tank": C((0.12, 0.38, 0.75), 0.3), "fridge": C((0.95, 0.95, 0.95), 0.6),
    "bench": C((0.80, 0.82, 0.84), 0.7), "footbath": C((0.15, 0.45, 0.80), 0.3),
    "disinf": C((0.45, 0.80, 0.95), 0.9, None, 0.45), "crate": C((0.97, 0.76, 0.10), 0.3),
    "crate2": C((0.15, 0.45, 0.85), 0.3), "kraft": C((0.74, 0.60, 0.42), 0.05),
    "rubber": C((0.10, 0.10, 0.10), 0.1), "red": C((0.80, 0.12, 0.10), 0.4),
    "hen_brown": C((0.56, 0.26, 0.10), 0.15), "hen_white": C((0.96, 0.95, 0.91), 0.15),
    "comb": C((0.86, 0.06, 0.06), 0.3), "beak": C((0.95, 0.72, 0.15), 0.3),
    "egg": C((0.82, 0.62, 0.44), 0.35), "iot": C((1.0, 0.48, 0.0), 0.4),
    "iot_box": C((1.0, 0.55, 0.05), 0.5), "panel": C((0.85, 0.86, 0.87), 0.5),
    "lamp": C((1.0, 0.92, 0.70), 0.6, (0.95, 0.85, 0.55)), "fence": C((0.30, 0.42, 0.32), 0.4),
    "fence_mesh": C((0.30, 0.45, 0.32), 0.3, None, 0.88), "path": C((0.78, 0.75, 0.70), 0.05),
    "sink": C((0.90, 0.92, 0.95), 0.8), "glass": C((0.70, 0.85, 0.90), 0.9, None, 0.6),
}

doc = None
sheet = None
G = None          # layout dict for the current Params
P = None          # Params values


# ======================================================================= setup
def init():
    global doc, sheet
    doc = App.listDocuments().get(DOC_NAME)
    if doc is None:
        doc = App.newDocument(DOC_NAME)
        doc.Label = "Kandang Ayam v01"
    sheet = doc.getObject("Params")
    if sheet is None:
        sheet = doc.addObject("Spreadsheet::Sheet", "Params")
        sheet.set("A1", "alias"); sheet.set("B1", "nilai"); sheet.set("C1", "keterangan")
        rows = [(a, v, u, n) for a, v, u, n in LAY["PARAMS"]]
        i = 2
        for a, v, u, n in rows:
            sheet.set(f"A{i}", a)
            sheet.set(f"B{i}", f"={v} {u}".strip())
            sheet.set(f"C{i}", n)
            sheet.setAlias(f"B{i}", a)
            i += 1
        for a, expr, n in LAY["DERIVED"]:
            sheet.set(f"A{i}", a)
            sheet.set(f"B{i}", "=" + expr)
            sheet.set(f"C{i}", n)
            sheet.setAlias(f"B{i}", a)
            i += 1
        sheet.setColumnWidth("C", 380)
    doc.recompute()
    read_params()
    return doc


def read_params():
    global G, P
    P = {}
    for a, v, u, n in LAY["PARAMS"]:
        q = sheet.get(a)
        P[a] = float(q.Value) if hasattr(q, "Value") else float(q)
    G = LAY["layout"](P)
    return G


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
        if "Shaded" in vo.listDisplayModes() and tr == 0:
            vo.DisplayMode = "Flat Lines" if key in ("wall", "slab") else "Shaded"
    except Exception:
        pass


def group(name, parent=None):
    o = doc.addObject("App::DocumentObjectGroup", name)
    o.Label = name
    if parent is not None:
        parent.addObject(o)
    return o


def feat(name, parent, shapes, col):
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
    return o


# ---------------------------------------------------------------- shapes
def B(x0, y0, z0, x1, y1, z1):
    xa, xb = sorted((x0, x1)); ya, yb = sorted((y0, y1)); za, zb = sorted((z0, z1))
    return Part.makeBox(max(xb - xa, 0.5), max(yb - ya, 0.5), max(zb - za, 0.5), V(xa, ya, za))


def R(A, Bp, r):
    A, Bp = V(*A), V(*Bp)
    d = Bp - A
    return Part.makeCylinder(r, d.Length, A, d)


def SQ(A, Bp, s):
    """Square tube s x s between two points on an axis-parallel line."""
    (x0, y0, z0), (x1, y1, z1) = A, Bp
    h = s / 2
    if abs(x1 - x0) > 1e-6:
        return B(x0, y0 - h, z0 - h, x1, y0 + h, z0 + h)
    if abs(y1 - y0) > 1e-6:
        return B(x0 - h, y0, z0 - h, x0 + h, y1, z0 + h)
    return B(x0 - h, y0 - h, z0, x0 + h, y0 + h, z1)


def prism_yz(pts, x0, Lx):
    w = Part.makePolygon([V(x0, y, z) for y, z in pts] + [V(x0, pts[0][0], pts[0][1])])
    return Part.Face(w).extrude(V(Lx, 0, 0))


def prism_xy(pts, z0, h):
    w = Part.makePolygon([V(x, y, z0) for x, y in pts] + [V(pts[0][0], pts[0][1], z0)])
    return Part.Face(w).extrude(V(0, 0, h))


def beam_yz(y1, z1, y2, z2, h, x0, Lx):
    dy, dz = y2 - y1, z2 - z1
    n = math.hypot(dy, dz)
    ny, nz = -dz / n * h / 2, dy / n * h / 2
    return prism_yz([(y1 - ny, z1 - nz), (y2 - ny, z2 - nz), (y2 + ny, z2 + nz), (y1 + ny, z1 + nz)], x0, Lx)


def u_profile(ya, yb, zb, zt, t, x0, Lx):
    ya, yb = sorted((ya, yb))
    return prism_yz([(ya, zb), (yb, zb), (yb, zt), (yb - t, zt), (yb - t, zb + t), (ya + t, zb + t),
                     (ya + t, zt), (ya, zt)], x0, Lx)


def ellipsoid(c, rx, ry, rz):
    s = Part.makeSphere(1.0)
    m = App.Matrix()
    m.scale(rx, ry, rz)
    s = s.transformGeometry(m)
    s.translate(V(*c))
    return s


def remove_tree(o):
    for ch in list(getattr(o, "Group", []) or []):
        remove_tree(ch)
    try:
        doc.removeObject(o.Name)
    except Exception:
        pass


def clear_model():
    for o in list(doc.Objects):
        if o.Name == "Params":
            continue
        try:
            doc.removeObject(o.Name)
        except Exception:
            pass
    doc.recompute()


# ======================================================================= BIM skeleton
def build_bim():
    import Arch
    import Draft
    global SITE, BLD, LVL
    SITE = Arch.makeSite(name="Tapak")
    BLD = Arch.makeBuilding(name="Kandang")
    SITE.addObject(BLD)
    LVL = Arch.makeFloor(name="Lantai_Kandang")
    LVL.Height = P["eave_h"]
    LVL.setExpression("Height", "Params.eave_h")
    BLD.addObject(LVL)
    return SITE, BLD, LVL


def build_site():
    g = group("Konteks_Tapak")
    SITE.addObject(g)
    pl, pw = P["plot_l"], P["plot_w"]
    feat("Tanah_Lahan", g, B(0, 0, -80, pl, pw, 0), "ground")
    X0, X1, Y0, Y1 = G["X0"], G["X1"], G["Y0"], G["Y1"]
    # concrete apron + open drain around the house
    ap = 500
    ring = B(X0 - ap, Y0 - ap, 0, X1 + ap, Y1 + ap, 60).cut(B(X0, Y0, 0, X1, Y1, 60))
    feat("Apron_Beton", g, ring, "concrete")
    dr = B(X0 - ap - 250, Y0 - ap - 250, -60, X1 + ap + 250, Y1 + ap + 250, 5).cut(
        B(X0 - ap, Y0 - ap, -60, X1 + ap, Y1 + ap, 5))
    feat("Saluran_Drainase", g, dr, "drain")
    # fence BRC around the plot with a gate in front of the hub door
    hub = G["st"]["hub"]
    gx = (hub[0] + hub[1]) / 2
    gate = (gx - 750, gx + 750)
    posts, mesh = [], []
    sp = 2500

    def fence_line(a, b, fixed, along_x):
        n = max(1, int(round((b - a) / sp)))
        xs = [a + (b - a) * i / n for i in range(n + 1)]
        for x in xs:
            if along_x:
                posts.append(B(x - 25, fixed - 25, 0, x + 25, fixed + 25, 1600))
            else:
                posts.append(B(fixed - 25, x - 25, 0, fixed + 25, x + 25, 1600))
        if along_x:
            mesh.append(B(a, fixed - 3, 150, b, fixed + 3, 1500))
        else:
            mesh.append(B(fixed - 3, a, 150, fixed + 3, b, 1500))
    e = 30
    fence_line(e, gate[0], e, True)
    fence_line(gate[1], pl - e, e, True)
    fence_line(e, pl - e, pw - e, True)
    fence_line(e, pw - e, e, False)
    fence_line(e, pw - e, pl - e, False)
    feat("Pagar_Tiang", g, posts, "fence")
    feat("Pagar_BRC", g, mesh, "fence_mesh")
    feat("Pintu_Pagar", g, [B(gate[0] + 20, e - 20, 100, gx - 10, e + 20, 1500).cut(
        B(gate[0] + 70, e - 30, 150, gx - 60, e + 30, 1450)),
        B(gx + 10, e - 20, 100, gate[1] - 20, e + 20, 1500).cut(
        B(gx + 60, e - 30, 150, gate[1] - 70, e + 30, 1450))], "fence")
    # path gate -> hub door, gate foot dip
    feat("Jalur_Masuk", g, B(gx - 600, e + 20, 0, gx + 600, Y0 - ap, 50), "path")
    feat("Bak_Celup_Gerbang", g, B(gx - 500, 300, 50, gx + 500, 900, 120).cut(B(gx - 450, 350, 70, gx + 450, 850, 130)),
         "footbath")
    feat("Cairan_Desinfektan_Gerbang", g, B(gx - 450, 350, 70, gx + 450, 850, 105), "disinf")
    # roofed compost / manure bin at the NE corner
    cx0, cy0 = X1 + 80, pw - 1500
    comp = []
    for k in range(4):
        comp.append(B(cx0, cy0 + 300 * k, 0, cx0 + 800, cy0 + 300 * k + 40, 900))
    comp.append(B(cx0, cy0, 0, cx0 + 40, cy0 + 940, 900))
    comp.append(B(cx0 + 760, cy0, 0, cx0 + 800, cy0 + 940, 900))
    feat("Bak_Kompos_Kotoran", g, comp, "wood")
    feat("Atap_Bak_Kompos", g, B(cx0 - 60, cy0 - 100, 1300, cx0 + 860, cy0 + 1040, 1330), "roof")
    feat("Tiang_Bak_Kompos", g, [B(cx0 + dx, cy0 + dy, 0, cx0 + dx + 40, cy0 + dy + 40, 1300)
                                 for dx in (0, 760) for dy in (0, 900)], "steel")


def build_structure():
    import Arch
    import Draft
    gS = group("Struktur")
    LVL.addObject(gS)
    X0, Y0, Z0, L, W = G["X0"], G["Y0"], G["Z0"], G["L"], G["W"]
    wt = P["wall_t"]
    st = G["st"]
    # floor slab (plinth)
    s = Arch.makeStructure(length=L, width=W, height=Z0, name="Pelat_Lantai")
    s.IfcType = "Slab"
    s.Placement.Base = V(X0 + L / 2, Y0 + W / 2, 0)
    s.setExpression("Length", "Params.bld_l")
    s.setExpression("Width", "Params.bld_w")
    s.setExpression("Height", "Params.floor_z")
    s.setExpression("Placement.Base.x", "Params.bld_x + Params.bld_l / 2")
    s.setExpression("Placement.Base.y", "Params.bld_y + Params.bld_w / 2")
    paint(s, "slab")
    gS.addObject(s)

    walls = {}

    def wall(name, p1, p2, hexpr):
        ln = Draft.makeLine(V(p1[0], p1[1], Z0), V(p2[0], p2[1], Z0))
        ln.Label = name + "_Garis"
        if Gui:
            ln.ViewObject.Visibility = False
        gS.addObject(ln)
        w = Arch.makeWall(ln, width=wt, height=P[hexpr], align="Center", name=name)
        w.Label = name
        w.setExpression("Width", "Params.wall_t")
        w.setExpression("Height", f"Params.{hexpr}")
        paint(w, "wall")
        gS.addObject(w)
        walls[name] = w
        return w
    ys, yn = Y0 + wt / 2, Y0 + W - wt / 2
    xw, xe = X0 + wt / 2, X0 + L - wt / 2
    pw_, pe_ = st["part_w"], st["part_e"]
    # knee walls of the two bird zones
    wall("Dinding_Rendah_Selatan_Petelur", (X0, ys), (pw_[0], ys), "knee_h")
    wall("Dinding_Rendah_Utara_Petelur", (X0, yn), (pw_[0], yn), "knee_h")
    wall("Dinding_Rendah_Selatan_Broiler", (pe_[1], ys), (X0 + L, ys), "knee_h")
    wall("Dinding_Rendah_Utara_Broiler", (pe_[1], yn), (X0 + L, yn), "knee_h")
    wall("Dinding_Rendah_Barat", (xw, Y0 + wt), (xw, Y0 + W - wt), "knee_h")
    wall("Dinding_Rendah_Timur", (xe, Y0 + wt), (xe, Y0 + W - wt), "knee_h")
    # service hub: full-height walls
    wall("Dinding_Servis_Selatan", (pw_[0], ys), (pe_[1], ys), "eave_h")
    wall("Dinding_Servis_Utara", (pw_[0], yn), (pe_[1], yn), "eave_h")
    wall("Sekat_Barat", ((pw_[0] + pw_[1]) / 2, Y0 + wt), ((pw_[0] + pw_[1]) / 2, Y0 + W - wt), "eave_h")
    wall("Sekat_Timur", ((pe_[0] + pe_[1]) / 2, Y0 + wt), ((pe_[0] + pe_[1]) / 2, Y0 + W - wt), "eave_h")

    gD = group("Pintu_Jendela")
    LVL.addObject(gD)

    def opening(name, host, along, a, c, width, height, sill, kind):
        if along == "x":
            pl = App.Placement(V(a, c - wt / 2, Z0 + sill), App.Rotation(V(1, 0, 0), 90))
        else:
            rot = App.Rotation(V(0, 0, 1), 90).multiply(App.Rotation(V(1, 0, 0), 90))
            pl = App.Placement(V(c + wt / 2, a, Z0 + sill), rot)
        preset = "Simple door" if kind == "door" else "Open 1-pane"
        o = Arch.makeWindowPreset(preset, width=width, height=height, h1=40, h2=40, h3=40,
                                  w1=wt, w2=40, o1=0, o2=40, placement=pl)
        o.Label = name
        o.Hosts = [host]
        gD.addObject(o)
        return o
    a1 = G["aisle_c"][0]
    a2 = G["aisle_c"][1]
    hubc = (st["hub"][0] + st["hub"][1]) / 2
    dw, dh = P["door_w"], P["door_h"]
    opening("Pintu_Masuk_Utama", walls["Dinding_Servis_Selatan"], "x", hubc - P["hub_door_w"] / 2, ys,
            P["hub_door_w"], dh + 100, 0, "door")
    opening("Pintu_Zona_Petelur", walls["Sekat_Barat"], "y", a1 - dw / 2, (pw_[0] + pw_[1]) / 2, dw, dh, 0, "door")
    opening("Pintu_Zona_Broiler", walls["Sekat_Timur"], "y", a1 - dw / 2, (pe_[0] + pe_[1]) / 2, dw, dh, 0, "door")
    opening("Jendela_Pantau_Petelur", walls["Sekat_Barat"], "y", a2 - 500, (pw_[0] + pw_[1]) / 2, 1000, 800, 1100, "win")
    opening("Jendela_Pantau_Broiler", walls["Sekat_Timur"], "y", a2 - 500, (pe_[0] + pe_[1]) / 2, 1000, 800, 1100, "win")
    hd = P["harvest_door_w"]
    opening("Pintu_Kotoran_Barat", walls["Dinding_Rendah_Barat"], "y", a1 - dw / 2, xw, dw, dh, 0, "door")
    opening("Pintu_Panen_Broiler", walls["Dinding_Rendah_Timur"], "y", a1 - hd / 2, xe, hd, dh, 0, "door")

    # columns on the long walls, one truss per column line
    G["col_x"] = col_x = [X0 + 50, (X0 + 50 + pw_[0]) / 2 + 25, (pw_[0] + pw_[1]) / 2, (pe_[0] + pe_[1]) / 2,
                          (pe_[1] + X0 + L - 50) / 2 - 25, X0 + L - 50]
    for i, x in enumerate(col_x):
        for side, y in (("S", Y0 + 50), ("N", Y0 + W - 50)):
            c = Arch.makeStructure(length=100, width=100, height=P["eave_h"], name=f"Kolom_{side}{i + 1}")
            c.IfcType = "Column"
            c.Placement.Base = V(x, y, Z0)
            c.setExpression("Height", "Params.eave_h")
            c.setExpression("Placement.Base.z", "Params.floor_z")
            paint(c, "column")
            gS.addObject(c)
    # ring beam on top of the columns
    E = G["roof"]["E"]
    feat("Balok_Ring", gS, [B(X0, Y0, E - 150, X0 + L, Y0 + 100, E), B(X0, Y0 + W - 100, E - 150, X0 + L, Y0 + W, E),
                            B(X0, Y0, E - 150, X0 + 100, Y0 + W, E), B(X0 + L - 100, Y0, E - 150, X0 + L, Y0 + W, E)],
         "column")


def build_envelope():
    gE = group("Selubung_Ventilasi")
    LVL.addObject(gE)
    X0, Y0, Z0, L, W = G["X0"], G["Y0"], G["Z0"], G["L"], G["W"]
    wt = P["wall_t"]
    st = G["st"]
    zk, E = Z0 + P["knee_h"], G["roof"]["E"] - 150
    a1 = G["aisle_c"][0]
    a2 = G["aisle_c"][1]
    mesh, roll, bar = [], [], []
    for xa, xb in ((X0, st["part_w"][0]), (st["part_e"][1], X0 + L)):
        for yy, sgn in ((Y0 + wt / 2, -1), (Y0 + W - wt / 2, +1)):
            mesh.append(B(xa, yy - 2, zk, xb, yy + 2, E))
            roll.append(R((xa + 50, yy + sgn * 110, zk + 70), (xb - 50, yy + sgn * 110, zk + 70), 65))
            bar.append(SQ((xa, yy + sgn * 60, E - 20), (xb, yy + sgn * 60, E - 20), 30))
    # end walls: mesh around the door, a fan panel in aisle 2
    dw, dh, hd = P["door_w"], P["door_h"], P["harvest_door_w"]
    fans, blades = [], []
    for xx, wd, sgn in ((X0 + wt / 2, dw, -1), (X0 + L - wt / 2, hd, +1)):
        d0, d1 = a1 - wd / 2, a1 + wd / 2
        mesh += [B(xx - 2, Y0 + wt, zk, xx + 2, d0, E), B(xx - 2, d1, zk, xx + 2, Y0 + W - wt, E),
                 B(xx - 2, d0, Z0 + dh + 60, xx + 2, d1, E)]
        # 36" exhaust fan box on the outer face
        fz = zk + 650
        box = B(xx + sgn * 2, a2 - 520, fz - 520, xx + sgn * 402, a2 + 520, fz + 520).cut(
            R((xx, a2, fz), (xx + sgn * 410, a2, fz), 460))
        fans.append(box)
        fans.append(R((xx + sgn * 330, a2, fz), (xx + sgn * 420, a2, fz), 110))
        for k in range(6):
            ang = k * math.pi / 3
            dy, dz = math.cos(ang), math.sin(ang)
            blades.append(beam_yz(a2 + dy * 100, fz + dz * 100, a2 + dy * 430, fz + dz * 430, 140,
                                  xx + sgn * 250 - 4, 8))
        for k in range(-4, 5):
            fans.append(B(xx + sgn * 404, a2 + k * 110 - 3, fz - 470, xx + sgn * 410, a2 + k * 110 + 3, fz + 470))
    feat("Kawat_Ram_Dinding", gE, mesh, "mesh")
    feat("Tirai_Terpal_Gulung", gE, roll, "curtain")
    feat("Rel_Tirai", gE, bar, "steel")
    feat("Kipas_Exhaust_Rangka", gE, fans, "fan")
    feat("Kipas_Exhaust_Baling", gE, blades, "fan_blade")


def build_roof():
    gR = group("Atap")
    LVL.addObject(gR)
    X0, Y0, L, W = G["X0"], G["Y0"], G["L"], G["W"]
    r = G["roof"]
    t, E, yu, yl, zu, zr = r["t"], r["E"], r["yu"], r["yl"], r["zu"], r["zr"]
    oh, goh = P["roof_oh"], P["gable_oh"]
    xa, Lx = X0 - goh, L + 2 * goh

    def ysym(y):
        return [Y0 + y, Y0 + W - y]
    # roof sheets (zincalume), 5 mm, lying on top of the purlins (+60)
    sh, mon = [], []
    for s in (+1, -1):
        def Yp(y):
            return Y0 + y if s > 0 else Y0 + W - y
        sh.append(beam_yz(Yp(-oh), E - t * oh + 65, Yp(yl), E + t * yl + 65, 6, xa, Lx))
        mon.append(beam_yz(Yp(yu - 60), zu - t * 60 + 65, Yp(W / 2), zr + 65, 6, xa, Lx))
    feat("Atap_Zincalume", gR, sh, "roof")
    feat("Atap_Monitor", gR, mon, "roof_mon")
    # ridge cap
    feat("Bubungan", gR, prism_yz([(Y0 + W / 2 - 200, zr + 40), (Y0 + W / 2, zr + 110), (Y0 + W / 2 + 200, zr + 40),
                                   (Y0 + W / 2, zr + 90)], xa, Lx), "roof_mon")
    # trusses at every column line (light steel C sections approximated as 40 x 90 members)
    tr = []
    for xc in G["col_x"]:
        x0 = xc - 20
        tr.append(B(x0, Y0, E, x0 + 40, Y0 + W, E + 90))                       # bottom chord / tie
        for s in (+1, -1):
            def Yp(y):
                return Y0 + y if s > 0 else Y0 + W - y
            tr.append(beam_yz(Yp(-oh), E - t * oh + 15, Yp(yl), E + t * yl + 15, 90, x0, 40))   # lower rafter
            tr.append(beam_yz(Yp(yu - 60), zu - t * 60 + 15, Yp(W / 2), zr + 15, 90, x0, 40))     # upper rafter
            tr.append(beam_yz(Yp(yu), E + 45, Yp(yu), zu + 15, 50, x0, 40))                     # monitor post
            tr.append(beam_yz(Yp(yu * 0.5), E + 45, Yp(yu * 0.5), E + t * yu * 0.5, 40, x0, 40))   # web
            tr.append(beam_yz(Yp(yu * 0.5), E + 45, Yp(yu), E + t * yu, 40, x0, 40))               # diagonal
            tr.append(beam_yz(Yp(yu), E + 45, Yp(W / 2), zr - 30, 40, x0, 40))                    # diagonal
        tr.append(beam_yz(Y0 + W / 2, E + 45, Y0 + W / 2, zr, 50, x0, 40))                    # king post
    feat("Kuda_Kuda_Baja_Ringan", gR, tr, "truss")
    # purlins (reng / gording) along the house
    pu = []
    for s in (+1, -1):
        def Yp(y):
            return Y0 + y if s > 0 else Y0 + W - y
        n = 5
        for k in range(n + 1):
            y = -oh + (yl - 40 + oh) * k / n
            z = E + t * y + 15 + 45 + 15
            pu.append(B(xa, Yp(y) - 20, z - 15, xa + Lx, Yp(y) + 20, z + 15))
        for y in (yu - 40, yu + (W / 2 - yu) * 0.5, W / 2 - 60):
            z = zu + t * (y - yu) + 15 + 45 + 15
            pu.append(B(xa, Yp(y) - 20, z - 15, xa + Lx, Yp(y) + 20, z + 15))
    feat("Gording", gR, pu, "purlin")
    # gable mesh (incl. monitor gap) at both ends
    gm = []
    for xx in (X0 + 2, X0 + L - 6):
        pts = [(Y0, E), (Y0 + yu, E + t * yu), (Y0 + yu, zu), (Y0 + W / 2, zr), (Y0 + W - yu, zu),
               (Y0 + W - yu, E + t * yu), (Y0 + W, E)]
        gm.append(prism_yz(pts, xx, 4))
    # monitor gap mesh along the house
    for s in (+1, -1):
        yy = Y0 + yu if s > 0 else Y0 + W - yu
        gm.append(B(xa, yy - 2, E + t * yu + 70, xa + Lx, yy + 2, zu))
    feat("Kawat_Gevel_Monitor", gR, gm, "mesh")
    # gutters + downpipes
    gu, dp = [], []
    for s in (+1, -1):
        yy = Y0 - oh - 70 if s > 0 else Y0 + W + oh + 70
        z = E - t * oh - 40
        gu.append(u_profile(yy - 75, yy + 75, z - 110, z, 2, xa, Lx))
        for xx in (xa + 150, xa + Lx - 150):
            dp.append(R((xx, yy, z - 110), (xx, yy, 60), 40))
    feat("Talang_Air", gR, gu, "gutter")
    feat("Pipa_Talang", gR, dp, "pvc")


# ======================================================================= cages
def face_geom(yb, d):
    cd, tw = P["cage_d"], P["trough_w"]
    return yb + d * cd, yb + d * (cd + tw)


def build_cages():
    for z in G["zones"]:
        build_zone_cages(z)


def build_zone_cages(z):
    kind = z["kind"]
    gz = group(f"Sangkar_{z['name']}")
    LVL.addObject(gz)
    x0, x1 = z["x0"], z["x1"]
    cd, ch = P["cage_d"], P["cage_h"]
    Z0 = G["Z0"]
    mod, cell = P["mod_l"], P["cell_l"]
    sl = math.tan(math.radians(P["egg_slope"])) if kind == "layer" else 0.0
    drop = cd * sl
    seen_back = set()
    top = G["tiers"][-1] + ch
    for name, yb, d in G["faces"]:
        yf, yt = face_geom(yb, d)
        gf = group(f"{z['name']}_Baris_{name}", gz)
        mesh, rods, floor, eggt, trough, feed, mtray, posts, frame = [], [], [], [], [], [], [], [], []
        part_step = cell if kind == "layer" else mod
        nparts = int(round((x1 - x0) / part_step))
        for tz in G["tiers"]:
            # wire panels: back, top, partitions
            mesh.append(B(x0, yb, tz + drop, x1, yb + d * 3, tz + ch))
            mesh.append(B(x0, yb, tz + ch - 3, x1, yf, tz + ch))
            for k in range(nparts + 1):
                xx = x0 + k * part_step
                mesh.append(B(xx - 1.5, yb, tz + drop * 0.0, xx + 1.5, yf, tz + ch))
            if kind == "layer":
                # sloped wire floor, eggs roll to the front tray
                mesh.append(beam_yz(yb, tz + drop, yf, tz, 4, x0, x1 - x0))
                ye = yf + d * 150
                eggt.append(beam_yz(yf, tz - 1, ye, tz - 150 * sl - 1, 3, x0, x1 - x0))
                eggt.append(B(x0, ye, tz - 150 * sl - 3, x1, ye + d * 3, tz - 150 * sl + 30))
                ztr = tz + 85
            else:
                floor.append(B(x0, yb, tz - 25, x1, yf, tz))
                ztr = tz + 45
            # front bars + rails
            sp = 75 if kind == "layer" else 80
            n = int((x1 - x0) / sp)
            for k in range(n + 1):
                xx = x0 + (x1 - x0) * k / n
                rods.append(R((xx, yf, tz), (xx, yf, tz + ch), 2.5 if kind == "layer" else 3.0))
            frame.append(SQ((x0, yf, tz + ch), (x1, yf, tz + ch), 14))
            frame.append(SQ((x0, yf, tz), (x1, yf, tz), 14))
            frame.append(SQ((x0, yb, tz + ch), (x1, yb, tz + ch), 14))
            # feed trough (galvanized U) with feed
            ya, yz = yf + d * 25, yf + d * 145
            trough.append(u_profile(ya, yz, ztr, ztr + 85, 2.5, x0, x1 - x0))
            yy0, yy1 = sorted((ya, yz))
            feed.append(B(x0 + 5, yy0 + 3, ztr + 3, x1 - 5, yy1 - 3, ztr + 55))
            for xx in [x0 + k * mod for k in range(int(P["n_mod"]) + 1)]:
                frame.append(B(xx - 4, min(yf, yz), ztr + 80, xx + 4, max(yf, yz), ztr + 90))   # trough hangers
            # pull-out manure tray under the tier
            mtray.append(u_profile(yb + d * 5, yf - d * 5, tz - 100, tz - 55, 2, x0 + 10, x1 - x0 - 20))
            yy0, yy1 = sorted((yf - d * 5, yf + d * 25))
            mtray.append(B(x0 + mod / 2 - 60, yy0, tz - 90, x0 + mod / 2 + 60, yy1, tz - 70))  # handle
        # posts at module boundaries (front + back, back shared by the double row)
        for k in range(int(P["n_mod"]) + 1):
            xx = x0 + k * mod
            posts.append(SQ((xx, yf - d * 20, Z0), (xx, yf - d * 20, top + 40), 40))
            if (round(xx), round(yb)) not in seen_back:
                seen_back.add((round(xx), round(yb)))
                posts.append(SQ((xx, yb + d * 20, Z0), (xx, yb + d * 20, top + 40), 40))
            posts.append(B(xx - 50, min(yb, yf) - 10, Z0, xx + 50, max(yb, yf) + 10, Z0 + 6))
        pre = f"{z['name'][0]}{name}"
        feat(f"{pre}_Kawat_Sangkar", gf, mesh, "cage_mesh")
        feat(f"{pre}_Jeruji_Depan", gf, rods, "rod")
        feat(f"{pre}_Rangka", gf, frame, "galv")
        feat(f"{pre}_Tiang_Rak", gf, posts, "steel")
        feat(f"{pre}_Tempat_Pakan", gf, trough, "trough")
        feat(f"{pre}_Isi_Pakan", gf, feed, "feed")
        feat(f"{pre}_Baki_Kotoran", gf, mtray, "manure_tray")
        if eggt:
            feat(f"{pre}_Talang_Telur", gf, eggt, "egg_tray")
        if floor:
            feat(f"{pre}_Lantai_Slat", gf, floor, "slat")


# ======================================================================= water
def build_water():
    gW = group("Utilitas_Air_Minum")
    LVL.addObject(gW)
    Z0 = G["Z0"]
    ch, cd = P["cage_h"], P["cage_d"]
    st = G["st"]
    hub = st["hub"]
    pipes, nip, regs, blue = [], [], [], []
    zh = Z0 + 2300                    # header height
    # toren on a stand in the NE corner of the hub
    tx, ty = hub[1] - 520, G["Y1"] - P["wall_t"] - 520
    zs = Z0 + P["tank_stand_h"]
    stand = [B(tx + dx - 20, ty + dy - 20, Z0, tx + dx + 20, ty + dy + 20, zs) for dx in (-400, 400) for dy in (-400, 400)]
    stand.append(B(tx - 440, ty - 440, zs - 40, tx + 440, ty + 440, zs))
    for zz in (Z0 + 600, Z0 + 1300):
        stand += [B(tx - 420, ty - 420, zz, tx + 420, ty - 380, zz + 30), B(tx - 420, ty + 380, zz, tx + 420, ty + 420, zz + 30)]
    feat("Dudukan_Toren", gW, stand, "steel")
    tank = Part.makeCylinder(430, 900, V(tx, ty, zs)).fuse(Part.makeSphere(430, V(tx, ty, zs + 900)).common(
        B(tx - 500, ty - 500, zs + 900, tx + 500, ty + 500, zs + 1000)))
    for k in range(1, 5):
        tank = tank.fuse(Part.makeCylinder(436, 18, V(tx, ty, zs + 180 * k)))
    feat("Toren_Air_500L", gW, tank, "tank")
    # tank -> filter -> medicator (dosing pump for vitamins / vaccines in water) -> header
    yh = G["aisles"][1][0] - 250       # header line inside the hub (south of the feed store)
    xm = tx - 300
    pipes.append(R((tx, ty, zs), (tx, ty, Z0 + 1500), 16))
    pipes.append(R((tx, ty, Z0 + 1500), (xm, ty, Z0 + 1500), 16))
    pipes.append(R((xm, ty, Z0 + 1500), (xm, yh, Z0 + 1500), 16))
    regs.append(Part.makeCylinder(60, 300, V(xm, ty - 300, Z0 + 1350)))           # medicator body
    blue.append(Part.makeCylinder(45, 220, V(xm, ty - 650, Z0 + 1380)))           # filter
    pipes.append(R((xm, yh, Z0 + 1500), (xm, yh, zh), 16))
    for z in G["zones"]:
        xe =z["hub_x"] + (60 if z["kind"] == "layer" else -60)
        pipes.append(R((xm, yh, zh), (xe, yh, zh), 16))
        ys_ = []
        for name, yb, d in G["faces"]:
            yn = yb + d * cd * 0.45
            ys_.append(yn)
            ztop = G["tiers"][-1] + ch - 70
            pipes.append(R((xe, yn, zh), (xe, yn, G["tiers"][0] + ch - 70), 11))
            for tz in G["tiers"]:
                zn = tz + ch - 70
                regs.append(B(xe - 35, yn - 35, zn - 50, xe + 35, yn + 35, zn + 60))      # pressure regulator
                blue.append(R((xe, yn, zn + 60), (xe, yn, zn + 260), 8))                 # sight tube
                far = z["far_x"]
                pipes.append(R((xe, yn, zn), (far, yn, zn), 11))
                step = P["cell_l"] if z["kind"] == "layer" else 300
                nn = int(round(abs(far - z["hub_x"]) / step))
                for k in range(nn):
                    xx = min(z["x0"], z["x1"]) + step * (k + 0.5)
                    nip.append(Part.makeCylinder(5, 45, V(xx, yn, zn - 55)))
                    nip.append(Part.makeCylinder(12, 14, V(xx, yn, zn - 18)))
        pipes.append(R((xe, min(ys_ + [yh]), zh), (xe, max(ys_ + [yh]), zh), 16))
    feat("Pipa_Air_PVC", gW, pipes, "pvc")
    feat("Nipel_Minum", gW, nip, "nipple")
    feat("Regulator_Medikator", gW, regs, "regulator")
    feat("Filter_Selang_Pantau", gW, blue, "pvc_blue")


# ======================================================================= hub
def build_hub():
    gH = group("Ruang_Servis")
    LVL.addObject(gH)
    Z0, Y0, Y1, wt = G["Z0"], G["Y0"], G["Y1"], P["wall_t"]
    h0, h1 = G["st"]["hub"]
    hc = (h0 + h1) / 2
    yi0, yi1 = Y0 + wt, Y1 - wt
    a1, a2 = G["aisle_c"]
    # foot bath + disinfectant at the entry
    feat("Bak_Celup_Kaki", gH, B(hc - 450, yi0 + 80, Z0, hc + 450, yi0 + 680, Z0 + 100).cut(
        B(hc - 410, yi0 + 120, Z0 + 20, hc + 410, yi0 + 640, Z0 + 110)), "footbath")
    feat("Cairan_Bak_Kaki", gH, B(hc - 410, yi0 + 120, Z0 + 20, hc + 410, yi0 + 640, Z0 + 80), "disinf")
    # boot rack + lockers (change area) SW corner
    rack = [B(h0 + 40, yi0 + 40, Z0, h0 + 440, yi0 + 900, Z0 + 1800).cut(B(h0 + 60, yi0 + 60, Z0 + 20, h0 + 460, yi0 + 880, Z0 + 1780))]
    for zz in (400, 800, 1200):
        rack.append(B(h0 + 60, yi0 + 60, Z0 + zz, h0 + 440, yi0 + 880, Z0 + zz + 20))
    feat("Rak_Sepatu_Loker", gH, rack, "wood")
    boots = [B(h0 + 120 + 0 * 1, yi0 + 100 + k * 150, Z0 + 20, h0 + 360, yi0 + 200 + k * 150, Z0 + 340) for k in range(5)]
    feat("Sepatu_Boot", gH, boots, "rubber")
    # hand wash sink SE of the door
    feat("Wastafel", gH, [B(h1 - 520, yi0 + 40, Z0 + 780, h1 - 40, yi0 + 460, Z0 + 850).cut(
        B(h1 - 480, yi0 + 80, Z0 + 800, h1 - 80, yi0 + 420, Z0 + 860)),
        B(h1 - 300, yi0 + 220, Z0, h1 - 260, yi0 + 260, Z0 + 780)], "sink")
    feat("Kran_Wastafel", gH, R((h1 - 280, yi0 + 20, Z0 + 960), (h1 - 280, yi0 + 160, Z0 + 960), 12), "galv")
    # electrical panel + IoT junction box (provision) on the south wall, east of the door
    feat("Panel_Listrik", gH, B(h1 - 900, yi0 + 0, Z0 + 1400, h1 - 600, yi0 + 140, Z0 + 1900), "panel")
    feat("IoT_Kotak_Sambung", gH, B(h1 - 540, yi0, Z0 + 1500, h1 - 290, yi0 + 120, Z0 + 1800), "iot_box")
    # egg room corner: egg racks with tray stacks along the west partition, north of the door
    ex0, ey0 = h0 + 40, a1 + P["door_w"] / 2 + 250
    rk = [B(ex0, ey0, Z0, ex0 + 500, ey0 + 1500, Z0 + 1700).cut(B(ex0 + 20, ey0 + 20, Z0 + 0, ex0 + 520, ey0 + 1480, Z0 + 1680))]
    trays = []
    for zz in (150, 550, 950, 1350):
        rk.append(B(ex0 + 20, ey0 + 20, Z0 + zz, ex0 + 480, ey0 + 1480, Z0 + zz + 20))
        for j in range(4):
            trays.append(B(ex0 + 90, ey0 + 60 + j * 350, Z0 + zz + 20, ex0 + 390, ey0 + 360 + j * 350, Z0 + zz + 20 + 60 + 50 * (j % 3)))
    feat("Rak_Telur", gH, rk, "galv")
    feat("Tumpukan_Egg_Tray", gH, trays, "kraft")
    feat("Meja_Sortir_Telur", gH, [B(ex0 + 560, ey0 + 200, Z0 + 820, ex0 + 1160, ey0 + 1300, Z0 + 860)] +
         [B(ex0 + 560 + dx, ey0 + 200 + dy, Z0, ex0 + 600 + dx, ey0 + 240 + dy, Z0 + 820) for dx in (0, 560) for dy in (0, 1060)],
         "bench")
    # vaccination bench + vaccine fridge along the east partition
    vx1, vy0 = h1 - 40, a1 + P["door_w"] / 2 + 250
    feat("Meja_Vaksinasi", gH, [B(vx1 - 600, vy0, Z0 + 840, vx1, vy0 + 1300, Z0 + 880)] +
         [B(vx1 - 600 + dx, vy0 + dy, Z0, vx1 - 560 + dx, vy0 + 40 + dy, Z0 + 840) for dx in (0, 560) for dy in (0, 1260)] +
         [B(vx1 - 580, vy0 + 20, Z0 + 250, vx1 - 20, vy0 + 1280, Z0 + 270)], "bench")
    feat("Peralatan_Vaksin", gH, [Part.makeCylinder(60, 160, V(vx1 - 300, vy0 + 200 + k * 220, Z0 + 880)) for k in range(4)] +
         [B(vx1 - 450, vy0 + 1000, Z0 + 880, vx1 - 150, vy0 + 1250, Z0 + 1000)], "crate2")
    feat("Kulkas_Vaksin", gH, B(vx1 - 600, vy0 + 1400, Z0, vx1, vy0 + 2000, Z0 + 1450), "fridge")
    # feed store: pallets with sacks along the north wall (west part)
    sacks, sacks2, pal = [], [], []
    fx0, fy1 = h0 + 60, yi1 - 60
    for i in range(2):
        px = fx0 + i * 820
        pal.append(B(px, fy1 - 1000, Z0, px + 780, fy1, Z0 + 120))
        for lv in range(4):
            for j in range(2):
                for k in range(2):
                    sx, sy = px + 20 + k * 380, fy1 - 980 + j * 490
                    s = B(sx, sy, Z0 + 120 + lv * 190, sx + 360, sy + 470, Z0 + 120 + lv * 190 + 180)
                    (sacks if (lv + i) % 2 == 0 else sacks2).append(s)
    feat("Palet_Kayu", gH, pal, "wood")
    feat("Karung_Pakan_Layer", gH, sacks, "sack")
    feat("Karung_Pakan_Broiler", gH, sacks2, "sack2")
    # hub lighting
    feat("Lampu_Ruang_Servis", gH, [Part.makeSphere(60, V(hc + dx, (Y0 + Y1) / 2, Z0 + 2500)) for dx in (-500, 500)], "lamp")


# ======================================================================= carts and tools in the aisles
def build_carts():
    gC = group("Troli_Peralatan")
    LVL.addObject(gC)
    Z0 = G["Z0"]
    a1, a2 = G["aisle_c"]
    lay, bro = G["zones"]

    def cart(x, y, name, col_body):
        body = B(x - 500, y - 260, Z0 + 250, x + 500, y + 260, Z0 + 750).cut(B(x - 470, y - 230, Z0 + 280, x + 470, y + 230, Z0 + 760))
        wheels = [R((x + dx, y + dy - 25, Z0 + 100), (x + dx, y + dy + 25, Z0 + 100), 100) for dx in (-380, 380) for dy in (-260, 260)]
        frame = [R((x + 500, y - 220, Z0 + 700), (x + 750, y - 220, Z0 + 950), 12), R((x + 500, y + 220, Z0 + 700), (x + 750, y + 220, Z0 + 950), 12),
                 R((x + 750, y - 240, Z0 + 950), (x + 750, y + 240, Z0 + 950), 14), B(x - 480, y - 240, Z0 + 180, x + 480, y + 240, Z0 + 250)]
        feat(name, gC, body, col_body)
        feat(name + "_Roda", gC, wheels, "rubber")
        feat(name + "_Rangka", gC, frame, "steel")
        feat(name + "_Isi", gC, B(x - 460, y - 220, Z0 + 290, x + 460, y + 220, Z0 + 700), "feed")
    cart((lay["x0"] + lay["x1"]) / 2 + 400, a1, "Troli_Pakan_Petelur", "galv")
    cart((bro["x0"] + bro["x1"]) / 2 - 400, a1, "Troli_Pakan_Broiler", "galv")
    # egg trolley in layer aisle 2
    x, y = (lay["x0"] + lay["x1"]) / 2 - 300, a2
    fr = [B(x - 400, y - 250, Z0 + 150, x + 400, y + 250, Z0 + 180), B(x - 400, y - 250, Z0 + 700, x + 400, y + 250, Z0 + 720)]
    fr += [SQ((x + dx, y + dy, Z0 + 100), (x + dx, y + dy, Z0 + 1050), 25) for dx in (-390, 390) for dy in (-240, 240)]
    feat("Troli_Telur", gC, fr, "galv")
    feat("Troli_Telur_Roda", gC, [R((x + dx, y + dy - 20, Z0 + 75), (x + dx, y + dy + 20, Z0 + 75), 75) for dx in (-340, 340) for dy in (-200, 200)], "rubber")
    trays, eggs = [], []
    for zz in (180, 720):
        for i in (-1, 1):
            for k in range(6 if zz == 180 else 3):
                trays.append(B(x + i * 190 - 150, y - 150, Z0 + zz + k * 50, x + i * 190 + 150, y + 150, Z0 + zz + k * 50 + 45))
    for i in range(5):
        for j in range(6):
            eggs.append(ellipsoid((x + 50 - 140 + i * 50 + 0, y - 125 + j * 50, Z0 + 720 + 3 * 50 + 25), 19, 19, 24))
    feat("Egg_Tray_Troli", gC, trays, "kraft")
    feat("Telur_Di_Troli", gC, eggs, "egg")
    # rolling step for top-tier checks / vaccination (broiler aisle 2)
    x, y = (bro["x0"] + bro["x1"]) / 2 + 600, a2
    st = [B(x - 300, y - 250, Z0 + 250, x + 300, y + 250, Z0 + 280), B(x - 300, y - 250, Z0 + 500, x, y + 250, Z0 + 530)]
    st += [SQ((x + dx, y + dy, Z0 + 0), (x + dx, y + dy, Z0 + h), 30) for dx, h in ((-290, 530), (290, 280)) for dy in (-240, 240)]
    st += [SQ((x - 10, y + dy, Z0 + 0), (x - 10, y + dy, Z0 + 530), 30) for dy in (-240, 240)]
    feat("Tangga_Dorong", gC, st, "galv")
    # crates for harvest near the broiler door, wheelbarrow near the manure door
    crates = []
    xe = G["X1"] - P["wall_t"] - 650
    for k in range(4):
        crates.append(B(xe - 300, a2 - 400, Z0 + k * 260, xe + 300, a2 + 400, Z0 + k * 260 + 250).cut(
            B(xe - 280, a2 - 380, Z0 + k * 260 + 20, xe + 280, a2 + 380, Z0 + k * 260 + 260)))
    feat("Keranjang_Panen", gC, crates, "crate2")
    xw = G["X0"] + P["wall_t"] + 380
    wb = [prism_yz([(a2 - 300, Z0 + 350), (a2 + 300, Z0 + 350), (a2 + 380, Z0 + 650), (a2 - 380, Z0 + 650)], xw - 300, 700)]
    feat("Gerobak_Sorong_Kotoran", gC, wb, "galv")
    feat("Gerobak_Sorong_Roda", gC, [R((xw + 470, a2 - 30, Z0 + 180), (xw + 470, a2 + 30, Z0 + 180), 180),
                                      R((xw - 300, a2 - 250, Z0 + 650), (xw + 470, a2 - 50, Z0 + 180), 14),
                                      R((xw - 300, a2 + 250, Z0 + 650), (xw + 470, a2 + 50, Z0 + 180), 14)], "rubber")


# ======================================================================= lighting + IoT provisions
def build_lighting_iot():
    gL = group("Penerangan")
    gI = group("Provisi_IoT")
    LVL.addObject(gL); LVL.addObject(gI)
    Z0 = G["Z0"]
    zt = Z0 + P["tray_z"]
    a1, a2 = G["aisle_c"]
    h0, h1 = G["st"]["hub"]
    tray, lamps, cords, mounts, cam = [], [], [], [], []

    def ctray(A, Bp):
        (x0, y0), (x1, y1) = A, Bp
        if abs(x1 - x0) > 1:
            xa, xb = sorted((x0, x1))
            return u_profile(y0 - 100, y0 + 100, zt, zt + 60, 2, xa, xb - xa)
        ya, yb = sorted((y0, y1))
        return B(x0 - 100, ya, zt, x0 + 100, yb, zt + 3).fuse(B(x0 - 100, ya, zt, x0 - 98, yb, zt + 60)).fuse(
            B(x0 + 98, ya, zt, x0 + 100, yb, zt + 60))
    # hub run along aisle 1 line, through both partitions
    hx_w, hx_e = G["zones"][0]["cross"], G["zones"][1]["cross"]
    tray.append(ctray(((hx_w[0] + hx_w[1]) / 2, a1), ((hx_e[0] + hx_e[1]) / 2, a1)))
    # riser from the IoT junction box
    tray.append(B(h1 - 470, G["Y0"] + P["wall_t"], Z0 + 1800, h1 - 360, G["Y0"] + P["wall_t"] + 80, zt))
    tray.append(ctray((h1 - 415, G["Y0"] + P["wall_t"] + 40), (h1 - 415, a1)))
    for z in G["zones"]:
        xc = (z["cross"][0] + z["cross"][1]) / 2
        tray.append(ctray((xc, a1), (xc, a2)))
        xf = (z["end"][0] + z["end"][1]) / 2
        for ay in (a1, a2):
            tray.append(ctray((xc, ay), (xf, ay)))
            # LED lamps on drop cords, one per module, centred over the aisle
            for k in range(int(P["n_mod"])):
                xx = z["x0"] + P["mod_l"] * (k + 0.5)
                cords.append(R((xx, ay, zt), (xx, ay, zt - 230), 4))
                lamps.append(Part.makeSphere(55, V(xx, ay, zt - 280)))
                lamps.append(Part.makeCone(110, 30, 60, V(xx, ay, zt - 260)))
        # sensor mounting plates (provision only): T/RH at bird height, NH3 near the floor,
        # light/lux on the tray, CCTV bracket in the cross aisle, feeder-motor plate at each row end
        yc = G["y_center"]
        hx = z["hub_x"] + (90 if z["kind"] == "layer" else -90)
        for zz in (Z0 + 1300, Z0 + 350):
            mounts.append(B(hx - 8, yc - 80, zz - 80, hx + 8, yc + 80, zz + 80))
        fx = z["far_x"] + (-90 if z["kind"] == "layer" else 90)
        mounts.append(B(fx - 8, yc - 80, Z0 + 1300 - 80, fx + 8, yc + 80, Z0 + 1300 + 80))
        mounts.append(B((z["x0"] + z["x1"]) / 2 - 80, a2 - 80, zt - 20, (z["x0"] + z["x1"]) / 2 + 80, a2 + 80, zt))
        for name, yb, d in G["faces"]:
            yf, yt = face_geom(yb, d)
            mounts.append(B(fx - 10, min(yb, yt) + 40, G["tiers"][-1] + P["cage_h"] + 60, fx + 10,
                            max(yb, yt) - 40, G["tiers"][-1] + P["cage_h"] + 260))
        cxp = xc
        cam.append(B(cxp - 60, G["Y1"] - P["wall_t"] - 260, Z0 + 2550, cxp + 60, G["Y1"] - P["wall_t"] - 0, Z0 + 2650))
        cam.append(R((cxp, G["Y1"] - P["wall_t"] - 260, Z0 + 2600), (cxp, G["Y1"] - P["wall_t"] - 360, Z0 + 2560), 55))
    feat("IoT_Rak_Kabel", gI, tray, "iot")
    feat("IoT_Plat_Dudukan_Sensor", gI, mounts, "iot_box")
    feat("IoT_Dudukan_CCTV", gI, cam, "iot_box")
    feat("Lampu_LED", gL, lamps, "lamp")
    feat("Kabel_Lampu", gL, cords, "rubber")


# ======================================================================= birds and eggs
def hen_shapes(x, y, z, d, big=False):
    rx, ry, rz = (85, 150, 105) if big else (70, 135, 95)
    body = ellipsoid((x, y, z + rz), rx, ry, rz)
    head = Part.makeSphere(40 if big else 38, V(x, y + d * (ry - 10), z + rz + 95))
    neck = R((x, y + d * (ry - 60), z + rz + 30), (x, y + d * (ry - 10), z + rz + 90), 30)
    tail = ellipsoid((x, y - d * (ry - 20), z + rz + 70), rx * 0.5, 45, 70)
    comb = B(x - 6, y + d * (ry - 40), z + rz + 120, x + 6, y + d * (ry + 15), z + rz + 150)
    beak = Part.makeCone(12, 1, 35, V(x, y + d * (ry + 25), z + rz + 90), V(0, d, 0))
    return [body, head, neck, tail], [comb], [beak]


def build_birds():
    gB = group("Ternak_Ilustrasi")
    LVL.addObject(gB)
    cd = P["cage_d"]
    for z in G["zones"]:
        lay = z["kind"] == "layer"
        bodies, combs, beaks, eggs = [], [], [], []
        sl = math.tan(math.radians(P["egg_slope"])) if lay else 0
        for name, yb, d in G["faces"]:
            yf, yt = face_geom(yb, d)
            for ti, tz in enumerate(G["tiers"]):
                if lay:
                    cells = G["cells_per_row"]
                    for c in range(cells):
                        cx = z["x0"] + P["cell_l"] * (c + 0.5)
                        for k, dx in enumerate((-95, 95)):
                            y = yb + d * (cd * 0.48 + (20 if k else -10))
                            zz = tz + (cd - abs(y - yb)) * sl
                            b, cb, bk = hen_shapes(cx + dx, y, zz, d)
                            bodies += b; combs += cb; beaks += bk
                        if (c + ti) % 2 == 0:
                            ey = yf + d * 105
                            eggs.append(ellipsoid((cx + 40 * ((c % 3) - 1), ey, tz - 105 * sl + 22), 21, 26, 21))
                else:
                    for m in range(int(P["n_mod"])):
                        for k in range(4):
                            cx = z["x0"] + P["mod_l"] * m + 150 + k * 300
                            y = yb + d * (cd * 0.5 + (25 if k % 2 else -25))
                            b, cb, bk = hen_shapes(cx, y, tz, d if k % 3 else -d, big=True)
                            bodies += b; combs += cb; beaks += bk
        feat(f"Ayam_{z['name']}", gB, bodies, "hen_brown" if lay else "hen_white")
        feat(f"Jengger_{z['name']}", gB, combs, "comb")
        feat(f"Paruh_{z['name']}", gB, beaks, "beak")
        if eggs:
            feat("Telur_Di_Talang", gB, eggs, "egg")


# ======================================================================= checks, save, views
def check():
    doc.recompute()
    bad = [o.Name for o in doc.Objects if "Invalid" in o.State or "Error" in o.State]
    print("objects:", len(doc.Objects), "errors:", bad)
    return bad


def save():
    os.makedirs(os.path.dirname(SAVE_PATH), exist_ok=True)
    if doc.FileName and os.path.normcase(doc.FileName) == os.path.normcase(SAVE_PATH):
        doc.save()
    else:
        doc.saveAs(SAVE_PATH)
    return SAVE_PATH


SECTIONS = ["build_site", "build_structure", "build_envelope", "build_roof", "build_cages", "build_water",
            "build_hub", "build_carts", "build_lighting_iot", "build_birds"]


def fresh_doc():
    """Close the document and start a clean one, keeping the Params values (labels stay unsuffixed)."""
    global doc, sheet
    keep = {}
    old = App.listDocuments().get(DOC_NAME)
    if old is not None:
        sh = old.getObject("Params")
        if sh is not None:
            for a, *_ in LAY["PARAMS"]:
                try:
                    keep[a] = sh.getContents(sh.getCellFromAlias(a))
                except Exception:
                    pass
        App.closeDocument(DOC_NAME)
    doc = sheet = None
    init()
    for a, v in keep.items():
        sheet.set(a, v)
    doc.recompute()
    read_params()


def build_all(sections=None):
    fresh_doc()
    build_bim()
    for f in (sections or SECTIONS):
        globals()[f]()
    check()
    if Gui:
        Gui.SendMsgToActiveView("ViewFit")
    return doc


ROOF_OBJS = ("Atap_Zincalume", "Atap_Monitor", "Bubungan", "Gording", "Kuda_Kuda_Baja_Ringan", "Kawat_Gevel_Monitor",
             "Talang_Air", "Pipa_Talang", "Balok_Ring")


def shot(name, pos=None, target=None, preset=None, persp=True, w=1920, h=1080, ss=2, hide=(), fov=55, bg="Current", oh=None):
    from pivy import coin
    from PySide import QtGui, QtCore
    v = Gui.getDocument(DOC_NAME).ActiveView
    hidden = []
    for n in hide:
        for o in doc.getObjectsByLabel(n) or [doc.getObject(n)]:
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
        cam.position.setValue(*pos)
        cam.pointAt(coin.SbVec3f(*target), coin.SbVec3f(0, 0, 1))
        cam.heightAngle = math.radians(fov)
    v.redraw()
    Gui.updateGui()
    path = os.path.join(EXPORT_DIR, f"kandang-ayam_v01_{name}_{DATE}.png")
    tmp = path + ".big.png"
    v.saveImage(tmp, w * ss, h * ss, bg)
    img = QtGui.QImage(tmp)
    img.scaled(w, h, QtCore.Qt.IgnoreAspectRatio, QtCore.Qt.SmoothTransformation).save(path)
    os.remove(tmp)
    for o in hidden:
        o.ViewObject.Visibility = True
    return path


def views():
    X0, X1, Y0, Y1, Z0 = G["X0"], G["X1"], G["Y0"], G["Y1"], G["Z0"]
    a1, a2 = G["aisle_c"]
    lay, bro = G["zones"]
    hub = G["st"]["hub"]
    return [
        ("eksterior", dict(pos=(X1 + 5200, Y0 - 9000, 6200), target=((X0 + X1) / 2 + 600, (Y0 + Y1) / 2, 1600), fov=38)),
        ("isometrik-tanpa-atap", dict(pos=(X1 + 4200, Y0 - 7600, 9800), target=((X0 + X1) / 2, (Y0 + Y1) / 2, 900),
                                      fov=36, hide=ROOF_OBJS)),
        ("lorong-petelur", dict(pos=(lay["x1"] + 650, a1 - 250, Z0 + 1650), target=(lay["x0"], a1 + 150, Z0 + 1100), fov=62)),
        ("lorong-broiler", dict(pos=(bro["x0"] - 650, a2 + 250, Z0 + 1650), target=(bro["x1"], a2 - 150, Z0 + 1100), fov=62)),
        ("detail-sangkar", dict(pos=(lay["x0"] + 1900, a1 + 300, Z0 + 1150), target=(lay["x0"] + 1300, a1 - 900, Z0 + 1000),
                                fov=50)),
        ("ruang-servis", dict(pos=((hub[0] + hub[1]) / 2 + 200, Y0 + 300, Z0 + 2300),
                              target=((hub[0] + hub[1]) / 2 - 100, Y1 - 1500, Z0 + 900), fov=75,
                              hide=("Dinding_Servis_Selatan", "Pintu_Masuk_Utama"))),
        ("denah-atas", dict(preset="viewTop", persp=False, hide=ROOF_OBJS, bg="White", oh=9000)),
        ("tampak-selatan", dict(preset="viewFront", persp=False, bg="White", oh=9000)),
        ("tampak-timur", dict(preset="viewRight", persp=False, bg="White", oh=5600)),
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
