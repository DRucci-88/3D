"""Kost concept v01: schematic BIM massing for a 14 x 30 m plot (FreeCAD 1.1, BIM/Arch).

Run inside FreeCAD (MCP execute_code or macro):
    g = {"AUTORUN": False}; exec(open(r"C:\\le\\3d\\kost\\freecad\\kost_konsep_v01.py", encoding="utf-8-sig").read(), g)
    g["build"]()          # (re)builds document "Kost_Konsep_v01"
    g["export_views"]()   # writes PNG views to kost/images/
Layout numbers live in kost_konsep_v01_layout.py (shared with the plan and report scripts).
Heights and thicknesses are bound to the Params spreadsheet (floor_h, wall_t, slab_t, col_s ...).
"""
import os, sys, importlib, datetime
import FreeCAD as App
import Arch, Draft, Part

# Project folder; works before and after the workspace root is renamed C:\le\freecad -> C:\le\3d.
PROJ = next(p for p in (r"C:\le\3d\kost", r"C:\le\freecad\kost") if os.path.isdir(p))
sys.path.insert(0, os.path.join(PROJ, "freecad"))
import kost_konsep_v01_layout as K
importlib.reload(K)

DOC = "Kost_Konsep_v01"
PATH = os.path.join(PROJ, "freecad", "kost_konsep_v01.FCStd")
EXP = os.path.join(PROJ, "images")
M = 1000.0
V = App.Vector

C_WALL = (0.93, 0.92, 0.88)
C_SLAB = (0.70, 0.70, 0.72)
C_COL = (0.55, 0.55, 0.58)
C_PARK = (0.45, 0.47, 0.50)


def _color(obj, rgb, transp=0):
    try:
        vo = obj.ViewObject
        vo.ShapeColor = rgb
        vo.Transparency = transp
    except Exception:
        pass


def _doc():
    if DOC in App.listDocuments():
        App.closeDocument(DOC)
    d = App.newDocument(DOC)
    return d


def _params(d):
    s = d.addObject("Spreadsheet::Sheet", "Params")
    rows = [
        ("land_w", K.LAND_W * M, "lebar tanah"), ("land_d", K.LAND_D * M, "panjang tanah"),
        ("gsb", K.GSB * M, "garis sempadan bangunan (asumsi)"), ("y0", K.Y0 * M, "jarak muka bangunan dari pagar"),
        ("mod", K.MOD * M, "modul kamar / grid kolom"), ("band", K.BAND * M, "kedalaman kamar"),
        ("cor", K.COR * M, "lebar koridor"), ("side", K.SIDE * M, "celah samping"),
        ("floor_h", K.FLOOR_H * M, "tinggi lantai ke lantai"), ("wall_t", K.WALL_T * M, "tebal dinding"),
        ("slab_t", K.SLAB_T * M, "tebal pelat"), ("col_s", K.COL * M, "ukuran kolom"),
        ("door_w", 800, "lebar pintu kamar"), ("door_h", 2100, "tinggi pintu"),
        ("win_w", 1500, "lebar jendela belakang"), ("win_h", 1200, "tinggi jendela"), ("sill", 900, "tinggi ambang"),
    ]
    s.set("A1", "param"); s.set("B1", "nilai (mm)"); s.set("C1", "keterangan")
    for i, (a, v, note) in enumerate(rows, start=2):
        s.set(f"A{i}", a); s.set(f"B{i}", f"={v} mm"); s.set(f"C{i}", note)
        s.setAlias(f"B{i}", a)
    d.recompute()
    return s


class Builder:
    def __init__(self, d):
        self.d = d
        self.n = 0

    def wall(self, p1, p2, z, group):
        ln = Draft.makeLine(V(p1[0] * M, p1[1] * M, z), V(p2[0] * M, p2[1] * M, z))
        ln.ViewObject.Visibility = False
        w = Arch.makeWall(ln, width=K.WALL_T * M, height=(K.FLOOR_H - K.SLAB_T) * M, align="Center")
        w.setExpression("Width", "Params.wall_t")
        w.setExpression("Height", "Params.floor_h - Params.slab_t")
        _color(w, C_WALL)
        group.addObject(w)
        self.n += 1
        return w

    def opening(self, wall, along, pos, z, width, height, sill, kind, group):
        """along='x' wall runs along x at y=const; pos = (start_along, wall_coord)."""
        a, c = pos
        if along == "x":
            pl = App.Placement(V(a * M, c * M - K.WALL_T * M / 2, z + sill * M), App.Rotation(V(1, 0, 0), 90))
        else:
            rot = App.Rotation(V(0, 0, 1), 90).multiply(App.Rotation(V(1, 0, 0), 90))
            pl = App.Placement(V(c * M + K.WALL_T * M / 2, a * M, z + sill * M), rot)
        preset = "Simple door" if kind == "door" else "Open 1-pane"
        o = Arch.makeWindowPreset(preset, width=width * M, height=height * M, h1=40, h2=40, h3=40,
                                  w1=K.WALL_T * M, w2=40, o1=0, o2=40, placement=pl)
        o.Hosts = [wall]
        group.addObject(o)
        return o


def _box(d, name, x, y, z, w, dd, h, rgb, group, transp=0):
    b = d.addObject("Part::Box", name)
    b.Length, b.Width, b.Height = w * M, dd * M, h * M
    b.Placement.Base = V(x * M, y * M, z * M)
    _color(b, rgb, transp)
    group.addObject(b)
    return b


def build_level(d, B, lv, building):
    z = (lv - 1) * K.FLOOR_H * M
    level = Arch.makeFloor(name=f"Lantai_{lv}")
    level.Placement.Base = V(0, 0, z)
    level.setExpression("Placement.Base.z", f"Params.floor_h * {lv - 1}")
    level.Height = K.FLOOR_H * M
    level.setExpression("Height", "Params.floor_h")
    building.addObject(level)
    rooms = K.rooms(lv)
    Yend = K.Y0 + K.L

    # end walls of both bands (front and back)
    ends = []
    for (x0, x1, band) in ((K.XA0, K.XA1, "A"), (K.XB0, K.XB1, "B")):
        ends.append((B.wall((x0, K.Y0), (x1, K.Y0), z, level), B.wall((x0, Yend), (x1, Yend), z, level), band))
    for r in rooms:
        A = r["band"] == "A"
        y0, y1 = r["y0"], r["y0"] + r["w"]
        xe = K.XA0 if A else K.XB1          # exterior wall line
        xc = K.XA1 if A else K.XB0          # corridor wall line
        ext = B.wall((xe, y0), (xe, y1), z, level)
        # partition at the far end of the module (skip last; end wall exists)
        if y1 < Yend - 1e-6:
            x0, x1 = (K.XA0, K.XA1) if A else (K.XB0, K.XB1)
            B.wall((x0, y1), (x1, y1), z, level)
        if r["kind"] == "tangga":
            B.opening(ext, "y", (y0 + 0.9, xe), z, 1.2, 1.0, 1.6, "win", level)
            st = Arch.makeStairs(length=4250, width=1100, height=K.FLOOR_H * M, steps=18)
            st.Placement.Base = V((K.XB0 + 0.15) * M, (y0 + 0.2) * M, z)
            level.addObject(st)
            continue
        cor = B.wall((xc, y0), (xc, y1), z, level)
        # en-suite bathroom in the corridor-side front corner
        xb = xc - K.BATH_D if A else xc + K.BATH_D
        B.wall((xb, y0), (xb, y0 + K.BATH_W), z, level)
        B.wall((min(xb, xc), y0 + K.BATH_W), (max(xb, xc), y0 + K.BATH_W), z, level)
        # openings: door + transom + bath vent on corridor side, big window on the back (exterior) side
        B.opening(cor, "y", (y0 + K.BATH_W + 0.15, xc), z, 0.8, 2.1, 0.0, "door", level)
        B.opening(cor, "y", (y0 + K.BATH_W + 0.15, xc), z, 0.8, 0.4, 2.25, "win", level)
        B.opening(cor, "y", (y0 + 0.5, xc), z, 0.5, 0.4, 1.8, "win", level)
        if r["kind"] == "pengelola":
            B.opening(ext, "y", (y0 + 1.0, xe), z, 1.5, 1.2, 0.9, "win", level)
            B.opening(ext, "y", (y0 + 3.5, xe), z, 1.5, 1.2, 0.9, "win", level)
        else:
            B.opening(ext, "y", (y0 + (r["w"] - 1.5) / 2 + 0.3, xe), z, 1.5, 1.2, 0.9, "win", level)
    # extra windows in the front and back end walls (owner room sees the parking / gate),
    # kept clear of the bathroom corner on the corridor side
    for (wf, wb, band) in ends:
        xs = K.XA0 + 1.2 if band == "A" else K.XB1 - 2.7
        B.opening(wf, "x", (xs, K.Y0), z, 1.5, 1.2, 0.9, "win", level)
        xs = K.XA0 + 1.0 if band == "A" else K.XB1 - 2.2
        B.opening(wb, "x", (xs, Yend), z, 1.2, 1.2, 0.9, "win", level)

    # columns on the structural grid
    for gx in K.GRID_X:
        for gy in K.GRID_Y:
            c = Arch.makeStructure(length=K.COL * M, width=K.COL * M, height=(K.FLOOR_H - K.SLAB_T) * M)
            c.Placement.Base = V(gx * M, gy * M, z)
            c.setExpression("Length", "Params.col_s"); c.setExpression("Width", "Params.col_s")
            c.setExpression("Height", "Params.floor_h - Params.slab_t")
            c.IfcType = "Column"
            _color(c, C_COL)
            level.addObject(c)
    # slab on top of this level (stair module left open, except the roof gets a stair house)
    zt = lv * K.FLOOR_H - K.SLAB_T
    ys = K.Y0 + 2 * K.MOD
    pieces = [(K.XA0, K.Y0, K.BAND + K.COR, K.L), (K.XB0, K.Y0, K.BAND, 2 * K.MOD),
              (K.XB0, ys + K.MOD, K.BAND, K.L - 3 * K.MOD),
              (K.XB0, ys + 1.45, K.BAND, K.MOD - 1.45),          # landing strip beside the stair
              (K.XB0 + 4.5, ys, K.BAND - 4.5, 1.45)]             # top landing
    for i, (x, y, w, dd) in enumerate(pieces):
        s = Arch.makeStructure(length=w * M, width=dd * M, height=K.SLAB_T * M, name=f"Pelat_L{lv + 1}_{i + 1}")
        s.Placement.Base = V((x + w / 2) * M, (y + dd / 2) * M, zt * M)  # Arch Structure is centred in x/y
        s.IfcType = "Slab"
        _color(s, C_SLAB)
        level.addObject(s)
    return level


def build():
    d = _doc()
    _params(d)
    B = Builder(d)
    site = Arch.makeSite(name="Tapak")
    building = Arch.makeBuilding(name="Kost")
    site.addObject(building)
    # site context
    tg = d.addObject("App::DocumentObjectGroup", "Konteks_Tapak")
    _box(d, "Tanah", 0, 0, -0.2, K.LAND_W, K.LAND_D, 0.05, (0.55, 0.68, 0.45), tg)
    _box(d, "Jalan", -3, -K.ROAD_W, -0.25, K.LAND_W + 6, K.ROAD_W, 0.05, (0.30, 0.30, 0.32), tg)
    x, y, w, dd = K.ENTRY_PATH
    _box(d, "Jalur_Masuk", x, y, -0.15, w, dd, 0.03, (0.80, 0.76, 0.68), tg)
    for i, (x, y, w, dd) in enumerate(K.CAR_BAYS):
        _box(d, f"Parkir_Mobil_{i + 1}", x + 0.05, y, -0.15, w - 0.1, dd, 0.03, C_PARK, tg)
    for i, (x, y, w, dd) in enumerate(K.MOTOR_SLOTS):
        _box(d, f"Parkir_Motor_{i + 1:02d}", x + 0.04, y, -0.15, w - 0.08, dd, 0.03, (0.62, 0.62, 0.66), tg)
    _box(d, "Pagar_Depan_Kiri", 0, 0, -0.15, K.XC0 - 0.1, 0.15, 1.2, (0.35, 0.35, 0.35), tg)
    _box(d, "Taman_Belakang", 0, K.Y0 + K.L, -0.15, K.LAND_W, K.BACK, 0.03, (0.40, 0.62, 0.35), tg)
    t = d.addObject("Part::Cylinder", "Menara_Toren")
    t.Radius, t.Height = 600, 1500
    t.Placement.Base = V(12.5 * M, 28.3 * M, 3500)
    _color(t, (0.25, 0.45, 0.75)); tg.addObject(t)
    site.addObject(tg)
    # ground slab
    gs = Arch.makeStructure(length=(K.XB1 - K.XA0) * M, width=K.L * M, height=K.SLAB_T * M, name="Pelat_Lantai_1")
    gs.IfcType = "Slab"; _color(gs, C_SLAB)
    gs.Placement.Base = V((K.XA0 + (K.XB1 - K.XA0) / 2) * M, (K.Y0 + K.L / 2) * M, -K.SLAB_T * M)
    building.addObject(gs)
    for lv in range(1, K.N_LEVELS + 1):
        build_level(d, B, lv, building)
    # stair house on the roof + ghost of the future 3rd floor
    zr = K.N_LEVELS * K.FLOOR_H
    rg = d.addObject("App::DocumentObjectGroup", "Atap_dan_Ekspansi")
    _box(d, "Rumah_Tangga_Atap", K.XB0, K.Y0 + 2 * K.MOD, zr, K.BAND, K.MOD, 2.6, (0.85, 0.83, 0.78), rg)
    _box(d, "Ekspansi_Lantai_3", K.XA0, K.Y0, zr, K.XB1 - K.XA0, K.L, K.FLOOR_H, (0.40, 0.65, 0.95), rg, transp=80)
    building.addObject(rg)
    d.recompute()
    errs = [o.Name for o in d.Objects if "Invalid" in o.State or "Error" in o.State]
    print("walls:", B.n, "objects:", len(d.Objects), "errors:", errs[:10])
    d.saveAs(PATH)
    return d


def export_views(date=None):
    import FreeCADGui as Gui
    date = date or datetime.date.today().isoformat()
    d = App.getDocument(DOC)
    Gui.ActiveDocument = Gui.getDocument(DOC)
    v = Gui.getDocument(DOC).activeView()
    out = []

    def shot(name, setup):
        setup()
        v.fitAll(); v.redraw(); Gui.updateGui()
        p = f"{EXP}\\kost_konsep_v01_{name}_{date}.png"
        v.saveImage(p, 1800, 1100, "White")
        out.append(p)

    ghost = d.getObject("Ekspansi_Lantai_3")
    l2 = d.getObjectsByLabel("Lantai_2")[0]
    roof = d.getObject("Rumah_Tangga_Atap")
    ghost.ViewObject.Visibility = False
    shot("isometrik", v.viewIsometric)
    shot("tampak-depan", v.viewFront)
    shot("tampak-samping", v.viewRight)
    ghost.ViewObject.Visibility = True
    shot("ekspansi-lantai3", v.viewIsometric)
    ghost.ViewObject.Visibility = False
    # ground floor revealed: hide upper level, roof slabs and stair house
    hidden = [o for o in l2.Group] + [roof]
    for o in d.Objects:
        if o.Label.startswith("Pelat_L2"):
            hidden.append(o)
    for o in hidden:
        o.ViewObject.Visibility = False
    shot("lantai1-3d", v.viewIsometric)
    shot("lantai1-atas", v.viewTop)
    for o in hidden:
        if not o.Name.startswith("Line"):
            o.ViewObject.Visibility = True
    v.viewIsometric(); v.fitAll()
    print("\n".join(out))
    return out


if globals().get("AUTORUN", True):
    build()
