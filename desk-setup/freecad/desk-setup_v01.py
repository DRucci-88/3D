# Builds desk-setup/freecad/desk-setup_v01.FCStd: a room-scale, coffee-oriented desk setup.
#
#   Room ........ dark walls, wood-plank floor, rust rug, slatted walnut wall, exposed beams
#   Desk ........ thick rustic oak L-desk on black steel legs, copper coaster inlaid in the top,
#                 cable tray, plank seams
#   Workstation . curved ultrawide + two portrait monitors on a pole arm, backlit keyboard,
#                 mouse, studio speakers on iso pads, mic boom arm, laptop stand, headphone stand,
#                 coffee mug on the coaster
#   Chair ....... ergonomic mesh chair (5-star base, reclined back, headrest, copper lumbar)
#   Coffee_Station walnut credenza, espresso machine, grinder, knock box, tamper, milk pitcher,
#                 wall mug rack, two bean shelves with jars and bags, copper COFFEE sign
#   Wall_Shelves  floating shelves with books, moka pot, Chemex, kettle
#   Lighting .... Edison pendants on the beams, amber LED strips
#   Plants ...... floor fig, snake plant, desk succulent, shelf and hanging plants
#
# Run inside FreeCAD (GUI):
#   exec(open(r"C:\le\3d\desk-setup\freecad\desk-setup_v01.py").read())
# or build one section at a time:
#   g = {"AUTORUN": False}; exec(open(path).read(), g); g["init"](); g["build_desk"](); g["save"]()
#
# Units: mm, Z up, floor top at Z=0. Back wall on +Y (y = room_d), left wall on x = 0.
# Every main size and every furniture position lives in the "Params" spreadsheet and is bound
# with expressions, so editing Params + recompute moves and resizes the pieces live.
# Small cosmetic details (arm rods, mic, chair base legs, plant leaves) are placed in each
# piece's local frame with fixed numbers; the monitor side arms and the mic arm are computed
# from Params at build time, so rerun the script after big monitor/desk changes.
# Rerunning a section deletes that section's App::Part tree and rebuilds it; Params is kept.
import math
import os
import re
import FreeCAD as App
import Part

try:
    import FreeCADGui as Gui
except ImportError:
    Gui = None

V = App.Vector
DOC_NAME = "Desk_Setup"
# Project folder; works before and after the workspace root is renamed C:\le\freecad -> C:\le\3d.
PROJ = next(p for p in (r"C:\le\3d\desk-setup", r"C:\le\freecad\desk-setup") if os.path.isdir(p))
SAVE_PATH = os.path.join(PROJ, "freecad", "desk-setup_v01.FCStd")
EXPORT_DIR = os.path.join(PROJ, "images")
FONT = r"C:\Windows\Fonts\impact.ttf"

PARAMS = [
    # room
    ("room_w", "4200 mm", "room width along X"),
    ("room_d", "3600 mm", "room depth along Y (back wall at room_d)"),
    ("wall_h", "2700 mm", "wall height"),
    ("wall_t", "120 mm", "wall thickness"),
    ("floor_t", "20 mm", "floor slab thickness (below Z=0)"),
    ("plank_w", "180 mm", "floor plank width"),
    ("slat_pitch", "65 mm", "walnut wall slat spacing"),
    # desk
    ("desk_x", "1000 mm", "left end of the desk"),
    ("desk_w", "2100 mm", "main desk length along X"),
    ("desk_d", "800 mm", "main desk depth"),
    ("desk_h", "760 mm", "desk top surface height"),
    ("top_t", "60 mm", "solid slab thickness"),
    ("desk_gap", "40 mm", "gap between desk and back wall"),
    ("leg_s", "70 mm", "square steel leg size"),
    ("ret_l", "1100 mm", "return wing length toward the room"),
    ("ret_d", "600 mm", "return wing depth"),
    ("coaster_r", "55 mm", "coaster recess radius"),
    ("coaster_dp", "6 mm", "coaster recess depth"),
    # monitors
    ("mon_set", "330 mm", "ultrawide screen front to desk back edge"),
    ("uw_w", "810 mm", "ultrawide arc width"),
    ("uw_h", "360 mm", "ultrawide height"),
    ("uw_r", "1800 mm", "ultrawide curvature radius (1800R)"),
    ("uw_t", "22 mm", "ultrawide panel thickness"),
    ("uw_z", "170 mm", "ultrawide bottom above desk"),
    ("side_w", "340 mm", "portrait side monitor width"),
    ("side_h", "600 mm", "portrait side monitor height"),
    ("side_t", "25 mm", "side monitor thickness"),
    ("side_z", "120 mm", "side monitor bottom above desk"),
    ("side_ang", "28 deg", "side monitor toe-in"),
    ("kb_w", "360 mm", "keyboard width"),
    ("kb_d", "130 mm", "keyboard depth"),
    ("spk_toe", "20 deg", "speaker toe-in"),
    # chair
    ("chair_y", "2250 mm", "chair centre Y"),
    ("seat_h", "480 mm", "seat top height"),
    ("chair_rot", "0 deg", "chair swivel"),
    # coffee station
    ("cs_y", "1700 mm", "credenza start along the left wall"),
    ("cs_l", "1600 mm", "credenza length"),
    ("cs_d", "550 mm", "credenza depth"),
    ("cs_h", "900 mm", "counter top height"),
    ("cs_top_t", "40 mm", "counter top thickness"),
    ("bean_z1", "650 mm", "bean shelf 1 above the counter"),
    ("bean_z2", "950 mm", "bean shelf 2 above the counter"),
    # shelves and light
    ("shelf_z1", "1750 mm", "lower wall shelf height"),
    ("shelf_z2", "2100 mm", "upper wall shelf height"),
    ("lamp_z", "1950 mm", "Edison bulb height over the desk"),
    # derived
    ("desk_y", "=room_d - desk_gap - desk_d", "desk front edge Y"),
    ("cx", "=desk_x + desk_w / 2", "workspace centre X"),
    ("mon_y", "=room_d - desk_gap - mon_set", "ultrawide screen front Y"),
    ("uw_half", "=uw_w / uw_r * 90 / pi * 1 deg", "half arc angle of the ultrawide"),
]
ALIASES = {p[0] for p in PARAMS}


def C(rgb, sh=0.2, em=None, tr=0.0):
    return (rgb, sh, em, tr)


COL = {
    "floor": C((0.26, 0.17, 0.10), 0.15),
    "floor_seam": C((0.12, 0.07, 0.04), 0.0),
    "wall": C((0.15, 0.15, 0.16), 0.05),
    "oak": C((0.46, 0.29, 0.15), 0.3),
    "seam": C((0.16, 0.09, 0.04), 0.0),
    "dark_wood": C((0.22, 0.12, 0.06), 0.25),
    "walnut_light": C((0.33, 0.19, 0.10), 0.3),
    "copper": C((0.80, 0.43, 0.22), 0.9),
    "steel": C((0.07, 0.07, 0.08), 0.45),
    "chrome": C((0.74, 0.75, 0.77), 0.95),
    "alu": C((0.55, 0.56, 0.58), 0.7),
    "screen_body": C((0.05, 0.05, 0.06), 0.5),
    "screen": C((0.02, 0.03, 0.05), 0.95, (0.02, 0.035, 0.07)),
    "screen_on": C((0.10, 0.12, 0.17), 0.8, (0.10, 0.12, 0.20)),
    "kb_body": C((0.09, 0.09, 0.10), 0.3),
    "key": C((0.04, 0.04, 0.04), 0.3),
    "glow": C((1.0, 0.62, 0.26), 0.2, (1.0, 0.52, 0.16)),
    "bulb": C((1.0, 0.72, 0.32), 0.6, (1.0, 0.62, 0.22), 0.1),
    "leather": C((0.12, 0.08, 0.06), 0.25),
    "rug": C((0.36, 0.13, 0.08), 0.0),
    "mesh": C((0.13, 0.13, 0.14), 0.1),
    "rubber": C((0.12, 0.12, 0.12), 0.1),
    "glass": C((0.75, 0.86, 0.86), 0.95, None, 0.7),
    "smoke": C((0.25, 0.22, 0.20), 0.95, None, 0.55),
    "beans": C((0.17, 0.08, 0.04), 0.35),
    "beans_med": C((0.29, 0.15, 0.07), 0.35),
    "beans_light": C((0.42, 0.25, 0.12), 0.3),
    "crema": C((0.56, 0.34, 0.16), 0.5),
    "cream": C((0.90, 0.86, 0.78), 0.4),
    "mug_black": C((0.06, 0.06, 0.06), 0.6),
    "kraft": C((0.62, 0.48, 0.32), 0.1),
    "green": C((0.15, 0.33, 0.15), 0.2),
    "green2": C((0.24, 0.44, 0.19), 0.2),
    "trunk": C((0.30, 0.22, 0.15), 0.1),
    "terracotta": C((0.60, 0.32, 0.21), 0.1),
    "book_red": C((0.45, 0.10, 0.08), 0.15),
    "book_navy": C((0.10, 0.14, 0.28), 0.15),
    "book_olive": C((0.30, 0.32, 0.16), 0.15),
    "book_cream": C((0.82, 0.76, 0.62), 0.15),
    "book_black": C((0.08, 0.08, 0.08), 0.15),
}

doc = None
sheet = None


# ---------------------------------------------------------------- helpers
def X(expr):
    """Prefix Params aliases in an expression string."""
    return re.sub(r"\b([a-z_][a-z0-9_]*)\b",
                  lambda m: "Params." + m.group(1) if m.group(1) in ALIASES else m.group(1),
                  expr)


def init():
    global doc, sheet
    doc = App.listDocuments().get(DOC_NAME)
    if doc is None:
        doc = App.newDocument(DOC_NAME)
        doc.Label = "Desk Setup"
    sheet = doc.getObject("Params")
    if sheet is None:
        sheet = doc.addObject("Spreadsheet::Sheet", "Params")
        sheet.set("A1", "alias"); sheet.set("B1", "value"); sheet.set("C1", "note")
        for i, (alias, val, note) in enumerate(PARAMS, start=2):
            sheet.set(f"A{i}", alias)
            sheet.set(f"B{i}", val if val.startswith("=") else "=" + val)
            sheet.set(f"C{i}", note)
            sheet.setAlias(f"B{i}", alias)
        sheet.setColumnWidth("C", 320)
    doc.recompute()
    return doc


def pv(alias):
    v = sheet.get(alias)
    return float(v.Value) if hasattr(v, "Value") else float(v)


def paint(o, key):
    if Gui is None or key is None or getattr(o, "ViewObject", None) is None:
        return
    rgb, sh, em, tr = COL[key]
    m = App.Material()
    m.DiffuseColor = rgb
    m.AmbientColor = tuple(c * 0.35 for c in rgb)
    m.SpecularColor = (sh * 0.6,) * 3
    m.Shininess = sh
    m.EmissiveColor = em or (0.0, 0.0, 0.0)
    m.Transparency = tr
    try:
        o.ViewObject.ShapeAppearance = [m]
    except Exception:
        o.ViewObject.ShapeColor = rgb
    if tr:
        o.ViewObject.Transparency = int(tr * 100)


def add(typ, name, parent):
    o = doc.addObject(typ, name)
    o.Label = name
    if parent is not None:
        parent.addObject(o)
    return o


def setv(o, prop, val):
    if isinstance(val, str):
        o.setExpression(prop, X(val))
    else:
        setattr(o, prop, val)


def place(o, x=0, y=0, z=0, rot=None):
    r, rexpr = App.Rotation(), None
    if isinstance(rot, App.Rotation):
        r = rot
    elif rot is not None:
        axis, ang = rot
        if isinstance(ang, str):
            r, rexpr = App.Rotation(V(*axis), 1), ang
        else:
            r = App.Rotation(V(*axis), ang)
    base = V(*[0 if isinstance(v, str) else v for v in (x, y, z)])
    o.Placement = App.Placement(base, r)
    for a, v in zip("xyz", (x, y, z)):
        if isinstance(v, str):
            o.setExpression(f"Placement.Base.{a}", X(v))
    if rexpr:
        o.setExpression("Placement.Rotation.Angle", X(rexpr))


def part(name, parent, x=0, y=0, z=0, rot=None):
    o = add("App::Part", name, parent)
    place(o, x, y, z, rot)
    return o


def box(name, parent, L, W, H, x=0, y=0, z=0, col=None, rot=None):
    o = add("Part::Box", name, parent)
    setv(o, "Length", L); setv(o, "Width", W); setv(o, "Height", H)
    place(o, x, y, z, rot); paint(o, col)
    return o


def cyl(name, parent, r, h, x=0, y=0, z=0, col=None, rot=None, angle=None):
    o = add("Part::Cylinder", name, parent)
    setv(o, "Radius", r); setv(o, "Height", h)
    if angle is not None:
        setv(o, "Angle", angle)
    place(o, x, y, z, rot); paint(o, col)
    return o


def cone(name, parent, r1, r2, h, x=0, y=0, z=0, col=None, rot=None):
    o = add("Part::Cone", name, parent)
    setv(o, "Radius1", r1); setv(o, "Radius2", r2); setv(o, "Height", h)
    place(o, x, y, z, rot); paint(o, col)
    return o


def sph(name, parent, r, x=0, y=0, z=0, col=None):
    o = add("Part::Sphere", name, parent)
    setv(o, "Radius", r)
    place(o, x, y, z); paint(o, col)
    return o


def ell(name, parent, rz, rx, ry, x=0, y=0, z=0, col=None, rot=None):
    o = add("Part::Ellipsoid", name, parent)
    o.Radius1, o.Radius2, o.Radius3 = rz, rx, ry
    place(o, x, y, z, rot); paint(o, col)
    return o


def tor(name, parent, R, r, x=0, y=0, z=0, col=None, rot=None, sweep=360):
    o = add("Part::Torus", name, parent)
    o.Radius1, o.Radius2 = R, r
    o.Angle3 = sweep
    place(o, x, y, z, rot); paint(o, col)
    return o


def rod(name, parent, A, B, r, col=None):
    A, B = V(*A), V(*B)
    d = B - A
    o = add("Part::Cylinder", name, parent)
    o.Radius, o.Height = r, d.Length
    o.Placement = App.Placement(A, App.Rotation(V(0, 0, 1), d))
    paint(o, col)
    return o


def cut(name, parent, base, tool, col=None):
    o = add("Part::Cut", name, parent)
    o.Base, o.Tool = base, tool
    if Gui is not None:
        base.ViewObject.Visibility = False
        tool.ViewObject.Visibility = False
    paint(o, col)
    return o


def array(name, parent, base, nx, ny, px, py, nx_expr=None, ny_expr=None, col=None):
    """Draft ortho array of `base` (kept parametric, one object)."""
    import Draft
    a = Draft.make_ortho_array(base, v_x=V(px, 0, 0), v_y=V(0, py, 0), v_z=V(0, 0, 10),
                               n_x=nx, n_y=ny, n_z=1, use_link=False)
    a.Label = name
    if parent is not None:
        parent.addObject(a)
    if nx_expr:
        a.setExpression("NumberX", X(nx_expr))
    if ny_expr:
        a.setExpression("NumberY", X(ny_expr))
    if Gui is not None:
        base.ViewObject.Visibility = False
    paint(a, col)
    return a


def mug(name, parent, x, y, z, col, r=42, h=95, coffee=True, rotz=0):
    m = part(name, parent, x, y, z, ((0, 0, 1), rotz) if rotz else None)
    o = cyl(name + "_Outer", m, r, h)
    i = cyl(name + "_Inner", m, r - 5, h, 0, 0, 7)
    cut(name + "_Body", m, o, i, col)
    if coffee:
        cyl(name + "_Coffee", m, r - 5, 2, 0, 0, h - 0.22 * h, "crema")
    tor(name + "_Handle", m, 0.25 * h, 6, r + 0.15 * h, 0, 0.5 * h, col, ((1, 0, 0), 90))
    return m


def remove_tree(o):
    for c in list(getattr(o, "Group", []) or []):
        remove_tree(c)
    if doc.getObject(o.Name) is not None:
        doc.removeObject(o.Name)


def fresh(name):
    o = doc.getObject(name)
    if o is not None:
        remove_tree(o)
        doc.recompute()


def save():
    doc.recompute()
    if doc.FileName.replace("/", "\\").lower() != SAVE_PATH.lower():
        doc.saveAs(SAVE_PATH)
    else:
        doc.save()


# ---------------------------------------------------------------- room
def build_room():
    fresh("Room")
    R = part("Room", None)
    box("Floor", R, "room_w", "room_d", "floor_t", 0, 0, "0 mm - floor_t", "floor")
    seam = box("Floor_Seam", R, "room_w", 4, 0.4, 0, "plank_w", 0, "floor_seam")
    fs = array("Floor_Seams", R, seam, 1, 19, 10, 180, None, "floor(room_d / plank_w) - 1", "floor_seam")
    fs.setExpression("IntervalY.y", X("plank_w"))
    box("Wall_Back", R, "room_w + wall_t", "wall_t", "wall_h + floor_t",
        "0 mm - wall_t", "room_d", "0 mm - floor_t", "wall")
    box("Wall_Left", R, "wall_t", "room_d", "wall_h + floor_t",
        "0 mm - wall_t", 0, "0 mm - floor_t", "wall")
    box("Skirting_Back", R, "room_w", 15, 90, 0, "room_d - 15 mm", 0, "steel")
    box("Skirting_Left", R, 15, "room_d - 15 mm", 90, 0, 0, 0, "steel")
    # walnut slat feature wall behind the desk
    slat = box("Slat", R, 40, 22, "wall_h - 300 mm", "desk_x", "room_d - 22 mm", 150, "dark_wood")
    a = array("Slat_Wall", R, slat, 33, 1, 65, 1, "floor(desk_w / slat_pitch) + 1", None, "dark_wood")
    a.setExpression("IntervalX.x", X("slat_pitch"))
    # exposed beams carry the pendants
    box("Beam_Desk", R, "room_w", 150, 180, 0, "room_d - 520 mm", "wall_h - 180 mm", "dark_wood")
    box("Beam_Coffee", R, 150, "room_d", 180, 250, 0, "wall_h - 180 mm", "dark_wood")
    box("Rug", R, 2200, 1700, 8, "cx - 1100 mm", "chair_y - 950 mm", 0, "rug")
    doc.recompute()


# ---------------------------------------------------------------- desk
def build_desk():
    fresh("Desk")
    D = part("Desk", None, "desk_x", "desk_y", 0)
    top = "desk_h - top_t"
    blank = box("Desk_Top_Blank", D, "desk_w", "desk_d", "top_t", 0, 0, top)
    rec = cyl("Coaster_Recess", D, "coaster_r", "coaster_dp + 1 mm",
              "desk_w - 450 mm", 130, "desk_h - coaster_dp")
    cut("Desk_Top_Main", D, blank, rec, "oak")
    box("Desk_Top_Return", D, "ret_d", "ret_l", "top_t", "desk_w - ret_d", "0 mm - ret_l", top, "oak")
    cyl("Copper_Coaster", D, "coaster_r - 3 mm", "coaster_dp - 1 mm",
        "desk_w - 450 mm", 130, "desk_h - coaster_dp", "copper")
    for k in (1, 2, 3):   # plank seams in the slab
        box(f"Desk_Seam_{k}", D, "desk_w", 3, 0.6, 0, f"desk_d * {k} / 4", "desk_h", "seam")
    box("Desk_Seam_Return", D, 3, "ret_l", 0.6, "desk_w - ret_d / 2", "0 mm - ret_l", "desk_h", "seam")
    # steel frame
    lh = "desk_h - top_t"
    legs = {
        "Leg_Front_Left": (30, 30),
        "Leg_Back_Left": (30, "desk_d - 30 mm - leg_s"),
        "Leg_Back_Right": ("desk_w - 30 mm - leg_s", "desk_d - 30 mm - leg_s"),
        "Leg_Return_Out": ("desk_w - 30 mm - leg_s", "30 mm - ret_l"),
        "Leg_Return_In": ("desk_w - ret_d + 30 mm", "30 mm - ret_l"),
    }
    for n, (x, y) in legs.items():
        box(n, D, "leg_s", "leg_s", lh, x, y, 0, "steel")
    rz = "desk_h - top_t - 50 mm"
    box("Rail_Back", D, "desk_w - 60 mm", 40, 40, 30, "desk_d - 50 mm - leg_s / 2", rz, "steel")
    box("Rail_Left", D, 40, "desk_d - 60 mm", 40, "10 mm + leg_s / 2", 30, rz, "steel")
    box("Rail_Return_Out", D, 40, "ret_l + desk_d - 60 mm", 40,
        "desk_w - 50 mm - leg_s / 2", "30 mm - ret_l", rz, "steel")
    box("Rail_Return_Front", D, "ret_d - 60 mm", 40, 40,
        "desk_w - ret_d + 30 mm", "10 mm - ret_l + leg_s / 2", rz, "steel")
    box("Foot_Left", D, 40, "desk_d - 60 mm", 40, "10 mm + leg_s / 2", 30, 60, "steel")
    box("Foot_Return", D, "ret_d - 60 mm", 40, 40,
        "desk_w - ret_d + 30 mm", "10 mm - ret_l + leg_s / 2", 60, "steel")
    # cable tray under the back edge
    tb = box("Cable_Tray_Blank", D, "desk_w - 700 mm", 160, 90, 250, "desk_d - 230 mm", "desk_h - top_t - 110 mm")
    ti = box("Cable_Tray_Cavity", D, "desk_w - 706 mm", 154, 90, 253, "desk_d - 227 mm", "desk_h - top_t - 107 mm")
    cut("Cable_Tray", D, tb, ti, "steel")
    box("Desk_Mat", D, 900, 400, 3, "desk_w / 2 - 450 mm", 50, "desk_h", "leather")
    doc.recompute()


# ---------------------------------------------------------------- workstation
def build_workstation():
    fresh("Workstation")
    W = part("Workstation", None)
    # --- monitors on a pole arm. Local origin: ultrawide screen apex at desk height.
    M = part("Monitors", W, "cx", "mon_y", "desk_h")
    pole_y = "mon_set - 70 mm"
    box("Arm_Clamp", M, 90, 90, 15, -45, "mon_set - 115 mm", 0, "steel")
    cyl("Arm_Pole", M, 20, 640, 0, pole_y, 15, "steel")
    cyl("Arm_Pole_Cap", M, 22, 12, 0, pole_y, 655, "copper")
    rotA = ((0, 0, 1), "90 deg - uw_half")
    ho = cyl("UW_Housing_Outer", M, "uw_r + uw_t", "uw_h", 0, "0 mm - uw_r", "uw_z", None, rotA, "2 * uw_half")
    hi = cyl("UW_Housing_Inner", M, "uw_r + 1 mm", "uw_h + 2 mm", 0, "0 mm - uw_r", "uw_z - 1 mm", None,
             ((0, 0, 1), "90 deg - uw_half - 1 deg"), "2 * uw_half + 2 deg")
    cut("UW_Monitor", M, ho, hi, "screen_body")
    so = cyl("UW_Screen_Outer", M, "uw_r + 1 mm", "uw_h - 16 mm", 0, "0 mm - uw_r", "uw_z + 8 mm", None,
             ((0, 0, 1), "90 deg - uw_half + 0.6 deg"), "2 * uw_half - 1.2 deg")
    si = cyl("UW_Screen_Inner", M, "uw_r", "uw_h", 0, "0 mm - uw_r", "uw_z - 1 mm", None,
             ((0, 0, 1), "90 deg - uw_half - 1 deg"), "2 * uw_half + 2 deg")
    cut("UW_Screen", M, so, si, "screen")
    box("UW_Back_Hump", M, 320, 60, 220, -160, "uw_t", "uw_z + 70 mm", "screen_body")
    box("UW_Arm", M, 40, "mon_set - 70 mm - uw_t - 60 mm", 40, -20, "uw_t + 60 mm", "uw_z + 160 mm", "steel")
    # side monitors pivot at the ultrawide's edges
    r, half = pv("uw_r"), math.radians(pv("uw_half"))
    sw, st, sz, sh = pv("side_w"), pv("side_t"), pv("side_z"), pv("side_h")
    ang = pv("side_ang")
    pole = V(0, pv("mon_set") - 70, sz + sh / 2)
    for side, s in (("Left", -1), ("Right", 1)):
        px = f"0 mm - uw_r * sin(uw_half) - 12 mm" if s < 0 else "uw_r * sin(uw_half) + 12 mm"
        rz = "side_ang" if s < 0 else "0 deg - side_ang"
        P = part(f"Monitor_{side}", M, px, "uw_r * cos(uw_half) - uw_r", 0, ((0, 0, 1), rz))
        x0 = "0 mm - side_w" if s < 0 else 0
        box(f"M{side[0]}_Panel", P, "side_w", "side_t", "side_h", x0, 0, "side_z", "screen_body")
        box(f"M{side[0]}_Screen", P, "side_w - 16 mm", 1, "side_h - 16 mm",
            "8 mm - side_w" if s < 0 else 8, -1, "side_z + 8 mm", "screen")
        box(f"M{side[0]}_VESA", P, 100, 20, 100, "0 mm - side_w / 2 - 50 mm" if s < 0 else "side_w / 2 - 50 mm",
            "side_t", "side_z + side_h / 2 - 50 mm", "steel")
        # arm in the Monitors frame (computed from Params now)
        th = math.radians(ang if s < 0 else -ang)
        lx, ly = s * sw / 2, st + 20
        piv = V(s * (r * math.sin(half) + 12), r * math.cos(half) - r, 0)
        tip = V(piv.x + lx * math.cos(th) - ly * math.sin(th), piv.y + lx * math.sin(th) + ly * math.cos(th), pole.z)
        elbow = V((pole.x + tip.x) / 2, max(pole.y, tip.y) + 40, pole.z)
        rod(f"Arm_{side}_Inner", M, tuple(pole), tuple(elbow), 15, "steel")
        rod(f"Arm_{side}_Outer", M, tuple(elbow), tuple(tip), 13, "steel")
        sph(f"Arm_{side}_Joint", M, 20, elbow.x, elbow.y, elbow.z, "copper")

    # --- keyboard (backlit) and mouse
    K = part("Keyboard", W, "cx - kb_w / 2", "desk_y + 110 mm", "desk_h + 3 mm")
    box("KB_Base", K, "kb_w", "kb_d", 18, 0, 0, 0, "kb_body")
    box("KB_Backlight", K, "kb_w - 12 mm", "kb_d - 12 mm", 2, 6, 6, 18, "glow")
    key = box("KB_Key", K, 19, 19, 9, 13, 11, 19, "key")
    array("KB_Keys", K, key, 15, 5, 22.5, 22.5, None, None, "key")
    ell("Mouse", W, 16, 32, 58, "cx + 330 mm", "desk_y + 200 mm", "desk_h + 3 mm", "kb_body")

    # --- studio speakers on iso pads, toed in toward the chair
    for side, s in (("L", -1), ("R", 1)):
        x = "desk_x + 170 mm" if s < 0 else "desk_x + desk_w - 170 mm"
        S = part(f"Speaker_{side}", W, x, "room_d - desk_gap - 250 mm", "desk_h",
                 ((0, 0, 1), "spk_toe" if s < 0 else "0 deg - spk_toe"))
        p = f"Spk{side}_"
        box(p + "Iso_Pad", S, 190, 240, 40, -95, -120, 0, "rubber")
        box(p + "Cabinet", S, 170, 230, 290, -85, -115, 40, "dark_wood")
        box(p + "Baffle", S, 170, 4, 290, -85, -119, 40, "kb_body")
        fx = ((1, 0, 0), 90)
        cyl(p + "Woofer", S, 66, 5, 0, -119, 150, "copper", fx)
        cyl(p + "Woofer_Cap", S, 24, 9, 0, -119, 150, "kb_body", fx)
        cyl(p + "Tweeter", S, 26, 6, 0, -119, 283, "copper", fx)
        cyl(p + "Tweeter_Dome", S, 13, 10, 0, -119, 283, "kb_body", fx)

    # --- mic boom arm, clamped at the back left, mic in front of the left monitor
    MA = part("Mic_Arm", W, "desk_x + 400 mm", "room_d - desk_gap - 60 mm", "desk_h")
    box("Mic_Clamp", MA, 60, 60, 40, -30, -30, 0, "steel")
    rod("Mic_Riser", MA, (0, 0, 40), (0, 0, 160), 14, "steel")
    A, B, Cm = (0, 0, 160), (-130, -300, 850), (270, -720, 470)
    rod("Mic_Boom_1", MA, A, B, 12, "steel")
    rod("Mic_Boom_2", MA, B, Cm, 11, "steel")
    sph("Mic_Elbow", MA, 18, *B, col="copper")
    mouth = V(pv("cx") - (pv("desk_x") + 400), pv("chair_y") + 150 - (pv("room_d") - pv("desk_gap") - 60),
              1150 - pv("desk_h"))
    c = V(*Cm)
    d = mouth - c
    d.normalize()
    rod("Mic_Body", MA, tuple(c - d * 40), tuple(c + d * 140), 30, "kb_body")
    rod("Mic_Grille", MA, tuple(c + d * 140), tuple(c + d * 170), 31, "copper")

    # --- laptop on a stand, on the return wing, facing the chair
    LS = part("Laptop_Stand", W, "desk_x + desk_w - ret_d / 2", "desk_y - ret_l / 2", "desk_h", ((0, 0, 1), -90))
    box("Stand_Base", LS, 260, 220, 6, -130, -110, 0, "alu")
    rod("Stand_Post_L", LS, (-110, 90, 6), (-110, 90, 140), 8, "alu")
    rod("Stand_Post_R", LS, (110, 90, 6), (110, 90, 140), 8, "alu")
    T = part("Laptop_Tray", LS, 0, -110, 50, ((1, 0, 0), 20))
    box("Stand_Tray", T, 300, 240, 6, -150, 0, 0, "alu")
    box("Laptop_Base", T, 310, 220, 16, -155, 10, 6, "alu")
    box("Laptop_Keys", T, 270, 100, 1, -135, 100, 22, "key")
    Ld = part("Laptop_Lid", T, 0, 230, 22, ((1, 0, 0), 55))
    box("Laptop_Lid_Shell", Ld, 310, 210, 7, -155, 0, 0, "alu")
    box("Laptop_Display", Ld, 290, 190, 1, -145, 10, 7, "screen_on")

    # --- coffee mug sitting in the copper coaster
    mug("Desk_Mug", W, "desk_x + desk_w - 450 mm", "desk_y + 130 mm", "desk_h - 1 mm", "mug_black", rotz=-30)

    # --- headphone stand
    H = part("Headphone_Stand", W, "desk_x + 130 mm", "desk_y + 220 mm", "desk_h")
    cyl("HP_Base", H, 60, 10, 0, 0, 0, "copper")
    rod("HP_Post", H, (0, 0, 10), (0, 0, 300), 9, "steel")
    tor("HP_Band", H, 85, 12, 0, 0, 225, "kb_body", ((1, 0, 0), 90), sweep=180)
    for s in (-1, 1):
        cyl(f"HP_Cup_{'L' if s < 0 else 'R'}", H, 45, 35, s * 85 - (35 if s < 0 else 0), 0, 225 - 20,
            "leather", ((0, 1, 0), 90))
    doc.recompute()


# ---------------------------------------------------------------- chair
def build_chair():
    fresh("Chair")
    CH = part("Chair", None, "cx", "chair_y", 0, ((0, 0, 1), "chair_rot"))
    cyl("Chair_Hub", CH, 45, 60, 0, 0, 60, "steel")
    for i in range(5):
        a = 90 + i * 72
        R = App.Rotation(V(0, 0, 1), a)
        o = box(f"Chair_Leg_{i + 1}", CH, 330, 50, 28, 0, 0, 0, "steel")
        o.Placement = App.Placement(R.multVec(V(0, -25, 0)) + V(0, 0, 70), R)
        e = R.multVec(V(320, 0, 0))
        sph(f"Chair_Caster_{i + 1}", CH, 28, e.x, e.y, 28, "kb_body")
    cyl("Chair_Gas_Lift", CH, 26, "seat_h - 260 mm", 0, 0, 120, "chrome")
    box("Chair_Mechanism", CH, 220, 240, 50, -110, -120, "seat_h - 140 mm", "steel")
    box("Chair_Seat_Pan", CH, 520, 500, 30, -260, -250, "seat_h - 90 mm", "steel")
    box("Chair_Seat_Cushion", CH, 500, 480, 60, -250, -240, "seat_h - 60 mm", "mesh")
    box("Chair_Back_Bracket", CH, 80, 200, 30, -40, -300, "seat_h - 120 mm", "steel")
    box("Chair_Back_Spine", CH, 80, 30, 150, -40, -300, "seat_h - 120 mm", "steel")
    BK = part("Chair_Back", CH, 0, -250, "seat_h - 30 mm", ((1, 0, 0), 12))
    box("Chair_Back_Frame", BK, 500, 30, 640, -250, -50, 60, "steel")
    box("Chair_Back_Mesh", BK, 470, 22, 600, -235, -22, 80, "mesh")
    box("Chair_Lumbar", BK, 380, 20, 90, -190, 0, 160, "copper")
    rod("Chair_Headrest_Post", BK, (0, -35, 700), (0, -35, 760), 12, "chrome")
    box("Chair_Headrest", BK, 300, 50, 140, -150, -40, 750, "mesh")
    for s, n in ((-1, "L"), (1, "R")):
        box(f"Chair_Arm_Post_{n}", CH, 40, 60, 220, s * 275 - 20, -60, "seat_h - 90 mm", "steel")
        box(f"Chair_Arm_Pad_{n}", CH, 80, 260, 35, s * 275 - 40, -170, "seat_h + 130 mm", "mesh")
        box(f"Chair_Arm_Bracket_{n}", CH, 275, 50, 25, 0 if s > 0 else -275, -50, "seat_h - 115 mm", "steel")
    doc.recompute()


# ---------------------------------------------------------------- coffee station
def build_coffee():
    fresh("Coffee_Station")
    # Local frame: credenza length along local +X (= world +Y), front faces local -Y (= world +X).
    CS = part("Coffee_Station", None, "cs_d + 20 mm", "cs_y", 0, ((0, 0, 1), 90))
    CR = part("Credenza", CS)
    for n, (x, y) in {"FL": (30, 30), "FR": ("cs_l - 70 mm", 30), "BL": (30, "cs_d - 70 mm"),
                      "BR": ("cs_l - 70 mm", "cs_d - 70 mm")}.items():
        box(f"Credenza_Leg_{n}", CR, 40, 40, 120, x, y, 0, "steel")
    box("Credenza_Carcass", CR, "cs_l", "cs_d", "cs_h - cs_top_t - 120 mm", 0, 0, 120, "dark_wood")
    dw = "(cs_l - 10 mm) / 4 - 10 mm"
    for i in range(4):
        dx = f"10 mm + {i} * (cs_l - 10 mm) / 4"
        box(f"Credenza_Door_{i + 1}", CR, dw, 4, "cs_h - cs_top_t - 140 mm", dx, -4, 130, "walnut_light")
        box(f"Credenza_Handle_{i + 1}", CR, 140, 12, 14, f"{dx} + ({dw}) / 2 - 70 mm", -16,
            "cs_h - cs_top_t - 70 mm", "copper")
    box("Credenza_Top", CR, "cs_l + 30 mm", "cs_d + 10 mm", "cs_top_t", -15, -25, "cs_h - cs_top_t", "oak")

    # espresso machine (E61 style, walnut side panels)
    EM = part("Espresso_Machine", CS, 380, 120, "cs_h")
    box("EM_Body", EM, 330, 380, 390, -165, 0, 0, "chrome")
    box("EM_Side_L", EM, 8, 382, 392, -173, -1, 0, "dark_wood")
    box("EM_Side_R", EM, 8, 382, 392, 165, -1, 0, "dark_wood")
    box("EM_Cup_Tray", EM, 300, 340, 4, -150, 20, 390, "steel")
    rod("EM_Rail_Front", EM, (-150, 20, 420), (150, 20, 420), 5, "copper")
    rod("EM_Rail_Left", EM, (-150, 20, 420), (-150, 360, 420), 5, "copper")
    rod("EM_Rail_Right", EM, (150, 20, 420), (150, 360, 420), 5, "copper")
    for n, x in (("L", -150), ("R", 150)):
        rod(f"EM_Rail_Post_{n}", EM, (x, 20, 394), (x, 20, 420), 5, "copper")
    mug("EM_Warm_Cup_1", EM, -70, 220, 394, "cream", r=30, h=55, coffee=False)
    mug("EM_Warm_Cup_2", EM, 50, 240, 394, "copper", r=30, h=55, coffee=False, rotz=40)
    box("EM_Drip_Tray", EM, 280, 130, 35, -140, -130, 0, "chrome")
    box("EM_Drip_Grill", EM, 270, 120, 2, -135, -125, 35, "steel")
    fx = ((1, 0, 0), 90)
    cyl("EM_Group_Head", EM, 40, 80, 0, 0, 300, "chrome", fx)
    rod("EM_Lever", EM, (0, -40, 335), (0, -60, 430), 6, "chrome")
    sph("EM_Lever_Knob", EM, 13, 0, -60, 430, "copper")
    cyl("EM_Portafilter", EM, 34, 40, 0, -55, 245, "chrome")
    cyl("EM_Spout", EM, 9, 22, 0, -55, 223, "chrome")
    rod("EM_Portafilter_Handle", EM, (0, -89, 262), (0, -250, 240), 13, "dark_wood")
    mug("EM_Espresso_Cup", EM, 0, -60, 37, "cream", r=30, h=55, rotz=-60)
    for n, x in (("L", -90), ("R", 90)):
        cyl(f"EM_Gauge_{n}", EM, 30, 10, x, 0, 345, "copper", fx)
        cyl(f"EM_Gauge_Face_{n}", EM, 24, 11, x, 0, 345, "cream", fx)
    rod("EM_Steam_Wand", EM, (130, -10, 300), (155, -95, 140), 6, "chrome")
    rod("EM_Water_Wand", EM, (-130, -10, 300), (-140, -60, 190), 6, "chrome")
    cyl("EM_Steam_Knob", EM, 18, 30, 130, -20, 395, "copper")
    cyl("EM_Water_Knob", EM, 18, 30, -130, -20, 395, "copper")

    # grinder
    GR = part("Grinder", CS, 820, 160, "cs_h")
    box("GR_Base", GR, 170, 230, 110, -85, -115, 0, "kb_body")
    cyl("GR_Body", GR, 72, 230, 0, 15, 110, "kb_body")
    cyl("GR_Collar", GR, 75, 18, 0, 15, 250, "copper")
    cone("GR_Hopper", GR, 50, 88, 150, 0, 15, 340, "smoke")
    cone("GR_Hopper_Beans", GR, 46, 70, 95, 0, 15, 342, "beans")
    cyl("GR_Lid", GR, 90, 14, 0, 15, 490, "kb_body")
    box("GR_Chute", GR, 40, 60, 40, -20, -110, 200, "kb_body")
    cyl("GR_Dosing_Cup", GR, 32, 55, 0, -75, 110, "copper")

    # tools on the counter
    BT = part("Barista_Tools", CS, 0, 0, "cs_h")
    cyl("Knock_Box", BT, 75, 130, 1080, 180, 0, "kb_body")
    rod("Knock_Bar", BT, (1005, 180, 115), (1155, 180, 115), 10, "rubber")
    box("Tamping_Mat", BT, 150, 150, 10, 1170, 40, 0, "rubber")
    cyl("Tamper_Base", BT, 29, 18, 1245, 115, 10, "chrome")
    cyl("Tamper_Handle", BT, 18, 70, 1245, 115, 28, "dark_wood")
    sph("Tamper_Knob", BT, 22, 1245, 115, 105, "copper")
    cone("Milk_Pitcher", BT, 42, 36, 110, 1380, 150, 0, "copper")
    tor("Milk_Pitcher_Handle", BT, 30, 6, 1440, 150, 60, "copper", ((1, 0, 0), 90))
    box("Coffee_Bag_Counter", BT, 130, 80, 220, 1450, 300, 0, "kraft")

    # wall mug rack
    MR = part("Mug_Rack", CS, 1000, "cs_d - 5 mm", "cs_h + 380 mm")
    box("Mug_Rack_Board", MR, 560, 25, 110, 0, 0, 0, "dark_wood")
    cols = ["copper", "mug_black", "cream", "mug_black", "copper"]
    for i in range(5):
        px = 60 + i * 110
        rod(f"Mug_Peg_{i + 1}", MR, (px, 0, 40), (px, -110, 55), 7, "copper")
        mug(f"Rack_Mug_{i + 1}", MR, px, -80, -95, cols[i], coffee=False, rotz=90)

    # bean shelves with jars and bags
    BS = part("Bean_Shelves", CS, 100, "cs_d - 220 mm", "cs_h")
    fills = [(150, "beans"), (120, "beans_med"), (165, "beans_light"), (100, "beans"), (140, "beans_med")]
    for k, zx in ((1, "bean_z1"), (2, "bean_z2")):
        box(f"Bean_Shelf_{k}", BS, 860, 220, 40, 0, 0, zx, "dark_wood")
        box(f"Bean_Shelf_{k}_Edge", BS, 860, 4, 12, 0, -4, f"{zx} + 26 mm", "copper")
        box(f"LED_Bean_Shelf_{k}", BS, 820, 10, 5, 20, 20, f"{zx} - 5 mm", "glow")
        J = part(f"Bean_Jars_{k}", BS, 0, 0, f"{zx} + 40 mm")
        njar = 5 if k == 1 else 2
        for j in range(njar):
            x = 90 + j * 170
            fh, fc = fills[(j + k) % 5]
            cyl(f"Jar_{k}_{j + 1}_Beans", J, 51, fh, x, 110, 2, fc)
            cyl(f"Jar_{k}_{j + 1}_Glass", J, 55, 185, x, 110, 0, "glass")
            cyl(f"Jar_{k}_{j + 1}_Lid", J, 57, 20, x, 110, 185, "copper")
        if k == 2:
            for j in range(3):
                x = 360 + j * 160
                box(f"Bean_Bag_{j + 1}", J, 120, 80, 200 - j * 15, x, 90, 0, "kraft")
                box(f"Bean_Bag_{j + 1}_Label", J, 70, 1, 50, x + 25, 89, 90, "copper")
    # copper COFFEE sign on the wall above the bean shelves
    try:
        import Draft
        ss = Draft.make_shapestring(String="COFFEE", FontFile=FONT, Size=130, Tracking=0)
        ss.Label = "Coffee_Sign_Text"
        CS.addObject(ss)
        ss.Placement = App.Placement(V(180, pv("cs_d") - 12, 0), App.Rotation(V(1, 0, 0), 90))
        ss.setExpression("Placement.Base.z", X("cs_h + bean_z2 + 330 mm"))
        ex = add("Part::Extrusion", "Coffee_Sign", CS)
        ex.Base = ss
        ex.DirMode = "Custom"
        ex.Dir = V(0, -1, 0)
        ex.LengthFwd = 10
        ex.Solid = True
        if Gui is not None:
            ss.ViewObject.Visibility = False
        paint(ex, "copper")
    except Exception as e:
        print("COFFEE sign skipped:", e)
    doc.recompute()


# ---------------------------------------------------------------- wall shelves
def build_shelves():
    fresh("Wall_Shelves")
    SH = part("Wall_Shelves", None, 0, "room_d", 0)   # local y = 0 is the back wall face
    for n, x, ln, zx in (("Right_Low", 2300, 1000, "shelf_z1"), ("Right_High", 2300, 1000, "shelf_z2"),
                         ("Left", 1000, 700, "shelf_z1 + 150 mm")):
        box(f"Shelf_{n}", SH, ln, 240, 40, x, -262, zx, "dark_wood")
        box(f"Shelf_{n}_Edge", SH, ln, 4, 12, x, -266, f"{zx} + 26 mm", "copper")
        box(f"LED_Shelf_{n}", SH, ln - 40, 10, 5, x + 20, -150, f"{zx} - 5 mm", "glow")
    # lower right: books + copper moka pot
    A = part("Shelf_Items_Low", SH, 2300, -262, "shelf_z1 + 40 mm")
    books = [(34, 240, "book_red"), (40, 225, "book_black"), (30, 255, "book_navy"), (45, 210, "book_cream"),
             (36, 245, "book_olive"), (28, 230, "book_black"), (42, 260, "book_red"), (32, 220, "book_navy")]
    x = 30
    for i, (t, h, c) in enumerate(books):
        box(f"Book_{i + 1}", A, t, 170, h, x, 40, 0, c)
        x += t + 2
    box("Bookend", A, 12, 120, 140, x + 2, 60, 0, "copper")
    cone("Moka_Base", A, 45, 34, 95, 560, 120, 0, "copper")
    cone("Moka_Top", A, 34, 44, 100, 560, 120, 95, "copper")
    cone("Moka_Lid", A, 44, 10, 25, 560, 120, 195, "copper")
    rod("Moka_Handle", A, (600, 120, 170), (640, 120, 100), 7, "kb_body")
    # upper right: Chemex, kettle, small jars
    B = part("Shelf_Items_High", SH, 2300, -262, "shelf_z2 + 40 mm")
    cone("Chemex_Lower", B, 70, 25, 110, 120, 120, 0, "glass")
    cone("Chemex_Upper", B, 25, 70, 120, 120, 120, 110, "glass")
    cyl("Chemex_Collar", B, 32, 45, 120, 120, 95, "dark_wood")
    cyl("Kettle_Body", B, 60, 110, 330, 120, 0, "copper")
    cone("Kettle_Lid", B, 60, 15, 30, 330, 120, 110, "copper")
    rod("Kettle_Spout", B, (380, 120, 20), (470, 120, 150), 7, "copper")
    tor("Kettle_Handle", B, 45, 8, 280, 120, 85, "kb_body", ((1, 0, 0), 90))
    for j in range(3):
        cyl(f"Small_Jar_{j + 1}", B, 40, 140, 560 + j * 100, 120, 0, "glass")
        cyl(f"Small_Jar_{j + 1}_Beans", B, 37, 70 + 25 * j, 560 + j * 100, 120, 1,
            ["beans", "beans_med", "beans_light"][j])
        cyl(f"Small_Jar_{j + 1}_Lid", B, 42, 15, 560 + j * 100, 120, 140, "copper")
    # left: espresso cup collection
    Cc = part("Shelf_Items_Left", SH, 1000, -262, "shelf_z1 + 190 mm")
    for j, c in enumerate(["copper", "cream", "mug_black", "copper", "cream"]):
        mug(f"Shelf_Cup_{j + 1}", Cc, 80 + j * 90, 120, 0, c, r=30, h=55, coffee=False, rotz=20 * j)
    doc.recompute()


# ---------------------------------------------------------------- lighting
def pendant(name, parent, x, y, z, cord):
    P = part(name, parent, x, y, z)
    ell(name + "_Bulb", P, 75, 48, 48, 0, 0, 0, "bulb")
    cyl(name + "_Socket", P, 20, 60, 0, 0, 55, "copper")
    cyl(name + "_Cord", P, 3, cord, 0, 0, 115, "kb_body")
    cyl(name + "_Canopy", P, 45, 20, 0, 0, f"{cord} + 95 mm", "copper")
    return P


def build_lighting():
    fresh("Lighting")
    L = part("Lighting", None)
    cord = "wall_h - 180 mm - lamp_z - 135 mm"
    for i, dx in enumerate(("cx - 550 mm", "cx", "cx + 550 mm")):
        pendant(f"Pendant_Desk_{i + 1}", L, dx, "room_d - 445 mm", "lamp_z", cord)
    cord_c = "wall_h - 180 mm - lamp_z - 85 mm"
    for i, dy in enumerate(("cs_y + 450 mm", "cs_y + 1150 mm")):
        pendant(f"Pendant_Coffee_{i + 1}", L, 325, dy, "lamp_z - 50 mm", cord_c)
    box("LED_Monitor_Backlight", L, "desk_w - 400 mm", 8, 12, "desk_x + 200 mm", "room_d - 30 mm",
        "desk_h + 650 mm", "glow")
    box("LED_Under_Desk", L, "desk_w - 200 mm", 10, 8, "desk_x + 100 mm", "desk_y + 20 mm",
        "desk_h - top_t - 8 mm", "glow")
    box("LED_Credenza_Toe", L, 10, "cs_l - 100 mm", 8, 580 - 30, "cs_y + 50 mm", 100, "glow")
    doc.recompute()


# ---------------------------------------------------------------- plants
def build_plants():
    fresh("Plants")
    PL = part("Plants", None)
    F = part("Plant_Floor_Fig", PL, 350, "cs_y - 350 mm", 0)
    cyl("Fig_Pot", F, 170, 420, 0, 0, 0, "kb_body")
    cyl("Fig_Pot_Band", F, 172, 30, 0, 0, 360, "copper")
    cyl("Fig_Soil", F, 160, 5, 0, 0, 412, "beans")
    rod("Fig_Trunk", F, (0, 0, 415), (20, 10, 1150), 18, "trunk")
    for i, (x, y, z, r, c) in enumerate([(0, 0, 1150, 230, "green"), (-120, 60, 950, 170, "green2"),
                                         (130, -50, 1300, 190, "green2"), (60, 90, 1500, 150, "green"),
                                         (-60, -80, 1420, 140, "green2")]):
        sph(f"Fig_Leaves_{i + 1}", F, r, x, y, z, c)
    S = part("Plant_Snake", PL, "room_w - 350 mm", "room_d - 350 mm", 0)
    cyl("Snake_Pot", S, 150, 380, 0, 0, 0, "terracotta")
    cyl("Snake_Soil", S, 140, 5, 0, 0, 372, "beans")
    for i in range(8):
        a = i * 45
        tilt = 6 + (i % 3) * 4
        h = 600 + (i * 137) % 320
        rot = App.Rotation(V(math.cos(math.radians(a)), math.sin(math.radians(a)), 0), tilt)
        o = cone(f"Snake_Leaf_{i + 1}", S, 32, 3, h, 0, 0, 0, "green2" if i % 2 else "green")
        o.Placement = App.Placement(V(60 * math.cos(math.radians(a + 90)), 60 * math.sin(math.radians(a + 90)), 375), rot)
    D = part("Plant_Desk_Succulent", PL, "desk_x + desk_w - 150 mm", "desk_y - ret_l + 150 mm", "desk_h")
    cyl("Succulent_Pot", D, 60, 100, 0, 0, 0, "copper")
    for i, (x, y, z, r) in enumerate([(0, 0, 120, 45), (-25, 20, 145, 32), (25, -15, 150, 30), (5, 25, 170, 22)]):
        sph(f"Succulent_{i + 1}", D, r, x, y, z, "green2" if i % 2 else "green")
    for n, x, y, zx in (("Shelf_Plant_Right", 3170, -142, "shelf_z1 + 40 mm"),
                        ("Shelf_Plant_Left", 1590, -142, "shelf_z1 + 190 mm")):
        P = part(n, PL, x, f"room_d + {y} mm", zx)
        cyl(n + "_Pot", P, 55, 110, 0, 0, 0, "kb_body")
        sph(n + "_Crown", P, 85, 0, 0, 130, "green")
        for j, (dx, dz, rz) in enumerate([(-40, -60, 110), (30, -160, 150), (-10, -280, 120)]):
            ell(f"{n}_Trail_{j + 1}", P, rz, 35, 35, dx, -95, dz, "green2")
    H = part("Plant_Hanging", PL, 3450, "room_d - 445 mm", 1750)
    cyl("Hanging_Pot", H, 110, 150, 0, 0, 0, "terracotta")
    sph("Hanging_Foliage", H, 160, 0, 0, 180, "green")
    for j, (dx, dy, rz) in enumerate([(-90, 40, 160), (80, -60, 200), (10, 100, 130)]):
        ell(f"Hanging_Trail_{j + 1}", H, rz, 40, 40, dx, dy, -60, "green2")
    cyl("Hanging_Cord", H, 3, "wall_h - 180 mm - 1750 mm - 150 mm", 0, 0, 150, "kb_body")
    doc.recompute()


# ---------------------------------------------------------------- views
def shot(fname, pos, target, w=1920, h=1080, persp=True):
    from pivy import coin
    gd = Gui.getDocument(DOC_NAME)
    v = gd.ActiveView
    v.setCameraType("Perspective" if persp else "Orthographic")
    cam = v.getCameraNode()
    cam.position.setValue(*pos)
    cam.pointAt(coin.SbVec3f(*target), coin.SbVec3f(0, 0, 1))
    cam.focalDistance = (V(*pos) - V(*target)).Length
    if persp:
        cam.heightAngle = math.radians(50)
    path = EXPORT_DIR + "\\" + fname
    v.saveImage(path, w, h, "Current")
    return path


def check():
    doc.recompute()
    bad = [o.Name for o in doc.Objects if "Invalid" in o.State or "Error" in o.State]
    print("objects:", len(doc.Objects), "errors:", bad)
    return bad


def build_all():
    init()
    for f in (build_room, build_desk, build_workstation, build_chair, build_coffee,
              build_shelves, build_lighting, build_plants):
        f()
    check()
    save()


if globals().get("AUTORUN", True):
    build_all()
