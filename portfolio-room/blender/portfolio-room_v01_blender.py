# Stylized coffee-themed portfolio room (diorama) for the three.js site.
# Pure-Blender pipeline, run headless:
#   blender -b -P portfolio-room_v01_blender.py -- build preview            (layout check render)
#   blender -b -P portfolio-room_v01_blender.py -- build bake export [size=4096 samples=256]
# Stages: build (geometry + UV), preview (Cycles still to images/), bake (day + night lightmaps
# to web/assets/bake-day.jpg / bake-night.jpg), export (web/assets/room.glb), save (.blend).
# Naming used by the web code: Click_<Section> groups (raycast targets), Anim_<Thing> pivots,
# Screen / Photo / Sky meshes are not baked (the site draws them live).
import bpy, bmesh, math, os, random, sys
import numpy as np
from mathutils import Vector

PROJ = r"C:\le\3d\portfolio-room"
ASSETS = os.path.join(PROJ, "web", "assets")
IMAGES = os.path.join(PROJ, "images")
BLEND = os.path.join(PROJ, "blender", "portfolio-room_v01.blend")
DATE = "2026-12-14"
NOBAKE = {"Screen", "Photo", "Sky"}

random.seed(7)
_mats = {}


def lin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


def mat(hexcol, emit=0.0, rough=0.85, name=None):
    key = name or f"m_{hexcol.lstrip('#')}_{emit}"
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    col = lin(hexcol) + [1.0]
    p.inputs["Base Color"].default_value = col
    p.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in p.inputs:
        p.inputs["Specular IOR Level"].default_value = 0.2
    if emit:
        p.inputs["Emission Color"].default_value = col
        p.inputs["Emission Strength"].default_value = emit
    m["emit_base"] = emit
    _mats[key] = m
    return m


C = dict(wall="#EFE2CF", wall2="#E9D5BC", espresso="#3B2620", mocha="#6B4430", caramel="#B9784A",
         latte="#D8B48C", foam="#F6EDE1", mint="#8CC5AE", teal="#3E8A86", coral="#E8735A",
         mustard="#E2B13C", leaf="#5E9B5A", leaf2="#3F7A4A", terra="#C8643E", cork="#C9A06A",
         chalk="#2E3A36", floor1="#A8714A", floor2="#97633F", rug="#D9A47A", rug2="#F3E3CC",
         metal="#5A5552", black="#26221F", cream="#FFF6E6", ginger="#E39A4C", pink="#F3A6A0",
         lav="#B9A7D6", sky="#9FD3E8")

coll = None


def link(ob, parent=None):
    coll.objects.link(ob)
    if parent is not None:
        ob.parent = parent
        ob.location = ob.location - parent.location
    return ob


def empty(name, loc):
    e = bpy.data.objects.new(name, None)
    e.location = loc
    e.empty_display_size = 0.2
    coll.objects.link(e)
    return e


def _finish(name, bm, m, loc, parent, rot, bevel, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.rotation_euler = rot
    link(ob, parent)
    if bevel:
        md = ob.modifiers.new("bev", 'BEVEL')
        md.width = bevel
        md.segments = 2
        md.limit_method = 'ANGLE'
    return ob


def box(name, size, loc, col, bevel=0.008, parent=None, rot=(0, 0, 0), m=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bev = min(bevel, min(size) / 2.5) if bevel else 0
    return _finish(name, bm, m or mat(col), loc, parent, rot, bev)


def cyl(name, r, h, loc, col, seg=24, r2=None, parent=None, rot=(0, 0, 0), bevel=0.004, m=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r,
                          radius2=r if r2 is None else r2, depth=h)
    bev = min(bevel, h / 2.5, r / 2.5) if bevel else 0
    return _finish(name, bm, m or mat(col), loc, parent, rot, bev)


def sph(name, r, loc, col, scale=(1, 1, 1), sub=2, parent=None, rot=(0, 0, 0), smooth=False, m=None):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    for v in bm.verts:
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
    return _finish(name, bm, m or mat(col), loc, parent, rot, 0, smooth)


def plane(name, w, h, loc, m, rot=(math.pi / 2, 0, 0), parent=None):
    """Plane in XY (w x h) with 0..1 UVs, default rotated to face -Y."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.rotation_euler = rot
    return link(ob, parent)


def torus(name, R, r, loc, col, rot=(0, 0, 0), parent=None, seg=(24, 8)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=seg[0],
                                     minor_segments=seg[1], location=(0, 0, 0))
    ob = bpy.context.active_object
    for c in ob.users_collection:
        c.objects.unlink(ob)
    ob.name = name
    ob.data.name = name
    ob.data.materials.append(mat(col))
    ob.location = loc
    ob.rotation_euler = rot
    return link(ob, parent)


def text(name, body, size, loc, col, rot=(math.pi / 2, 0, 0), emit=0.0, extrude=0.004, parent=None, align='CENTER'):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align
    cu.align_y = 'CENTER'
    cu.materials.append(mat(col, emit=emit))
    ob = bpy.data.objects.new(name, cu)
    ob.location = loc
    ob.rotation_euler = rot
    return link(ob, parent)


# ---------------------------------------------------------------- build
def build():
    global coll
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()
    coll = bpy.data.collections.new("Room")
    bpy.context.scene.collection.children.link(coll)

    # floor slab + planks
    box("Slab", (6.4, 6.4, 0.3), (-0.1, 0.1, -0.15), C["caramel"], bevel=0.03)
    for i in range(12):
        y = -3.0 + 0.25 + i * 0.5
        box(f"Plank_{i:02d}", (6.0, 0.49, 0.02), (0, y, 0.01), C["floor1"] if i % 2 else C["floor2"], bevel=0.004)
    # walls: back (y=3) and left (x=-3) with a window hole y -1..1, z 1..2.4
    box("WallBack", (6.0, 0.2, 3.2), (0, 3.1, 1.6), C["wall2"], bevel=0.02)
    box("WallLeft_Low", (0.2, 6.4, 1.0), (-3.1, 0.1, 0.5), C["wall"], bevel=0.02)
    box("WallLeft_High", (0.2, 6.4, 0.8), (-3.1, 0.1, 2.8), C["wall"], bevel=0.02)
    box("WallLeft_A", (0.2, 2.1, 1.4), (-3.1, -2.05, 1.7), C["wall"], bevel=0.0)
    box("WallLeft_B", (0.2, 2.2, 1.4), (-3.1, 2.1, 1.7), C["wall"], bevel=0.0)
    box("TrimBack", (6.0, 0.24, 0.08), (0, 3.1, 3.24), C["mocha"], bevel=0.01)
    box("TrimLeft", (0.24, 6.4, 0.08), (-3.1, 0.1, 3.24), C["mocha"], bevel=0.01)
    box("BaseBack", (6.0, 0.04, 0.1), (0, 2.98, 0.07), C["mocha"])
    box("BaseLeft", (0.04, 6.0, 0.1), (-2.98, 0, 0.07), C["mocha"])
    # window frame + sill + sky backdrop
    for nm, s, l in [("WinTop", (0.24, 2.1, 0.08), (-3.1, 0, 2.4)), ("WinBot", (0.24, 2.1, 0.08), (-3.1, 0, 1.0)),
                     ("WinL", (0.24, 0.08, 1.4), (-3.1, -1.0, 1.7)), ("WinR", (0.24, 0.08, 1.4), (-3.1, 1.0, 1.7)),
                     ("WinMidV", (0.06, 0.05, 1.4), (-3.1, 0, 1.7)), ("WinMidH", (0.06, 2.0, 0.05), (-3.1, 0, 1.7))]:
        box(nm, s, l, C["foam"], bevel=0.01)
    box("Sill", (0.36, 2.3, 0.06), (-2.86, 0, 1.0), C["foam"], bevel=0.01)
    sky = plane("Sky", 2.6, 2.0, (-3.7, 0, 1.7), mat(C["sky"], emit=1.0, name="m_sky"), rot=(math.pi / 2, 0, -math.pi / 2))
    sky.visible_shadow = False
    sky.visible_diffuse = False
    sky.visible_glossy = False
    for k, y in enumerate((-0.6, 0.0, 0.6)):
        cyl(f"SillPot_{k}", 0.07, 0.12, (-2.86, y, 1.09), C["terra"], r2=0.09)
        if k == 1:
            cyl(f"Cactus_{k}", 0.045, 0.22, (-2.86, y, 1.26), C["leaf"], seg=10)
            cyl(f"CactusArm_{k}", 0.025, 0.1, (-2.86, y + 0.06, 1.3), C["leaf"], seg=8)
        else:
            sph(f"Succ_{k}", 0.09, (-2.86, y, 1.2), C["leaf2" if k else "leaf"], scale=(1, 1, 0.7), sub=1)

    # string lights on back + left walls
    bulbs = []
    for i in range(15):
        t = i / 14
        x = -2.9 + t * 5.8
        z = 2.95 - 0.18 * math.sin(math.pi * ((t * 3) % 1))
        bulbs.append(sph(f"Bulb_B{i:02d}", 0.035, (x, 2.97, z), C["cream"], sub=1, m=mat("#FFD58A", emit=6, name="m_bulb")))
    for i in range(10):
        t = i / 9
        y = 2.7 - t * 5.4
        z = 2.95 - 0.16 * math.sin(math.pi * ((t * 2) % 1))
        bulbs.append(sph(f"Bulb_L{i:02d}", 0.035, (-2.97, y, z), C["cream"], sub=1, m=mat("#FFD58A", emit=6, name="m_bulb")))

    # neon sign (Home)
    g = empty("Click_Home", (-1.55, 2.98, 2.72))
    box("NeonBoard", (2.7, 0.03, 0.62), (-1.55, 2.985, 2.72), C["espresso"], bevel=0.02, parent=g)
    text("NeonText", "build secure  \u2022  scale smart", 0.2, (-1.55, 2.95, 2.76), "#FF8A65", emit=8, parent=g)
    text("NeonSub", "rucci's coffee lab", 0.1, (-1.55, 2.95, 2.53), C["mint"], emit=6, parent=g)

    # bookshelf (Skills)
    g = empty("Click_Skills", (-1.7, 2.82, 0))
    W, D, H, x0 = 1.8, 0.34, 2.1, -1.7
    box("ShelfSideL", (0.05, D, H), (x0 - W / 2, 2.82, H / 2), C["mocha"], parent=g)
    box("ShelfSideR", (0.05, D, H), (x0 + W / 2, 2.82, H / 2), C["mocha"], parent=g)
    box("ShelfBack", (W, 0.02, H), (x0, 2.98, H / 2), C["espresso"], parent=g)
    pal = [C["coral"], C["mint"], C["mustard"], C["teal"], C["latte"], C["pink"], C["lav"], C["foam"], C["caramel"]]
    levels = [0.06, 0.48, 0.9, 1.32, 1.74, 2.08]
    for k, z in enumerate(levels):
        box(f"ShelfBoard_{k}", (W, D, 0.04), (x0, 2.82, z), C["mocha"], parent=g)
    for k, z in enumerate(levels[:-1]):
        x = x0 - W / 2 + 0.06
        end = x0 + W / 2 - 0.06
        if k == 2:   # coffee jars + small plant on one shelf
            for j in range(3):
                cyl(f"Jar_{j}", 0.07, 0.2, (x0 - 0.6 + j * 0.2, 2.8, z + 0.12), C["foam"], parent=g)
                cyl(f"JarBeans_{j}", 0.065, 0.12, (x0 - 0.6 + j * 0.2, 2.8, z + 0.08), C["espresso"], bevel=0, parent=g)
                cyl(f"JarLid_{j}", 0.072, 0.03, (x0 - 0.6 + j * 0.2, 2.8, z + 0.235), C["caramel"], parent=g)
            cyl("ShelfPot", 0.09, 0.14, (x0 + 0.5, 2.8, z + 0.09), C["terra"], parent=g)
            for j in range(5):
                sph(f"Trail_{j}", 0.06, (x0 + 0.45 + 0.03 * j, 2.72, z + 0.12 - j * 0.08), C["leaf"], sub=1, parent=g)
            x = x0 + 0.25
            end = x0 + 0.38
        n = 0
        while x < end - 0.05:
            w = random.uniform(0.035, 0.07)
            h = random.uniform(0.2, 0.34)
            lean = 0.25 if random.random() < 0.08 else 0.0
            box(f"Book_{k}_{n:02d}", (w, random.uniform(0.2, 0.26), h), (x + w / 2, 2.83, z + 0.02 + h / 2 + (0.01 if lean else 0)),
                random.choice(pal), bevel=0.004, parent=g, rot=(0, lean, 0))
            x += w + (0.05 if lean else 0.004)
            n += 1
            if random.random() < 0.06:
                x += 0.12

    # wall clock (animated hands)
    cyl("ClockRim", 0.24, 0.05, (-0.33, 2.975, 2.12), C["mocha"], seg=32, rot=(math.pi / 2, 0, 0))
    cyl("ClockFace", 0.21, 0.02, (-0.33, 2.945, 2.12), C["foam"], seg=32, rot=(math.pi / 2, 0, 0))
    for i in range(12):
        a = i / 12 * 2 * math.pi
        box(f"ClockTick_{i:02d}", (0.015, 0.01, 0.04 if i % 3 else 0.06),
            (-0.33 + 0.17 * math.sin(a), 2.932, 2.12 + 0.17 * math.cos(a)), C["espresso"], bevel=0, rot=(0, a, 0))
    pv = empty("Anim_ClockHour", (-0.33, 2.925, 2.12))
    box("HandHour", (0.022, 0.008, 0.11), (-0.33, 2.925, 2.12 + 0.045), C["espresso"], bevel=0, parent=pv)
    pv = empty("Anim_ClockMin", (-0.33, 2.918, 2.12))
    box("HandMin", (0.016, 0.008, 0.16), (-0.33, 2.918, 2.12 + 0.07), C["espresso"], bevel=0, parent=pv)
    cyl("ClockPin", 0.014, 0.03, (-0.33, 2.91, 2.12), C["coral"], seg=12, rot=(math.pi / 2, 0, 0), bevel=0)

    # desk
    dx, dy = 1.4, 2.6
    box("DeskTop", (2.6, 0.8, 0.06), (dx, dy, 0.76), C["caramel"], bevel=0.015)
    box("DeskSideL", (0.05, 0.72, 0.73), (dx - 1.22, dy, 0.365), C["mocha"])
    box("DeskSideR", (0.05, 0.72, 0.73), (dx + 1.22, dy, 0.365), C["mocha"])
    box("Drawer", (0.5, 0.7, 0.45), (dx + 0.92, dy, 0.5), C["mocha"])
    for k in range(2):
        box(f"DrawerFront_{k}", (0.46, 0.02, 0.19), (dx + 0.92, dy - 0.355, 0.4 + k * 0.21), C["latte"], bevel=0.005)
        box(f"DrawerKnob_{k}", (0.1, 0.02, 0.02), (dx + 0.92, dy - 0.37, 0.43 + k * 0.21), C["espresso"], bevel=0.004)
    # monitor (Projects)
    g = empty("Click_Projects", (dx, 2.75, 0.79))
    box("MonBase", (0.3, 0.2, 0.02), (dx, 2.78, 0.8), C["black"], parent=g)
    box("MonNeck", (0.05, 0.04, 0.3), (dx, 2.82, 0.95), C["black"], parent=g)
    box("MonFrame", (1.12, 0.05, 0.64), (dx, 2.78, 1.33), C["black"], bevel=0.015, parent=g)
    plane("Screen", 1.04, 0.56, (dx, 2.753, 1.33), mat("#7FD4E8", emit=2.0, name="m_screen"), parent=g)
    box("Keyboard", (0.48, 0.16, 0.025), (dx - 0.05, 2.36, 0.8), C["foam"], bevel=0.006, parent=g)
    for r in range(4):
        box(f"Keys_{r}", (0.44, 0.025, 0.01), (dx - 0.05, 2.31 + r * 0.033, 0.815), C["latte"], bevel=0, parent=g)
    sph("Mouse", 0.04, (dx + 0.33, 2.37, 0.8), C["foam"], scale=(0.8, 1.2, 0.5), sub=2, parent=g, smooth=True)
    box("MousePad", (0.24, 0.2, 0.004), (dx + 0.33, 2.38, 0.79), C["teal"], bevel=0, parent=g)
    # mug on desk (steam in web)
    em = empty("Anim_Mug", (dx + 0.85, 2.38, 0.79))
    cyl("Mug", 0.055, 0.12, (dx + 0.85, 2.38, 0.85), C["coral"], seg=20, parent=em)
    cyl("MugCoffee", 0.048, 0.01, (dx + 0.85, 2.38, 0.905), C["espresso"], seg=20, bevel=0, parent=em)
    torus("MugHandle", 0.035, 0.01, (dx + 0.91, 2.38, 0.85), C["coral"], rot=(math.pi / 2, 0, 0), parent=em, seg=(16, 6))
    # desk lamp
    cyl("LampBase", 0.09, 0.03, (dx - 1.0, 2.75, 0.805), C["mustard"])
    box("LampArm1", (0.025, 0.025, 0.45), (dx - 1.0, 2.73, 1.0), C["mustard"], rot=(-0.35, 0, 0))
    box("LampArm2", (0.025, 0.025, 0.35), (dx - 1.0, 2.58, 1.27), C["mustard"], rot=(0.9, 0, 0))
    cyl("LampShade", 0.05, 0.14, (dx - 1.0, 2.46, 1.31), C["mustard"], r2=0.11, rot=(0.5, 0, 0))
    sph("LampBulb", 0.035, (dx - 1.0, 2.44, 1.27), C["cream"], sub=1, m=mat("#FFE2A8", emit=10, name="m_lampbulb"))
    # photo frame (Home)
    g = empty("Click_About", (dx - 0.62, 2.7, 0.79))
    box("FrameBody", (0.2, 0.025, 0.26), (dx - 0.62, 2.72, 0.93), C["espresso"], bevel=0.006, parent=g, rot=(-0.15, 0, 0))
    plane("Photo", 0.16, 0.21, (dx - 0.62, 2.705, 0.935), mat("#BFA58A", name="m_photo"), parent=g, rot=(math.pi / 2 - 0.15, 0, 0))
    # corkboard (Experience)
    g = empty("Click_Experience", (dx, 2.97, 2.1))
    box("Cork", (1.6, 0.03, 0.9), (dx, 2.985, 2.1), C["cork"], bevel=0.005, parent=g)
    for nm, s, l in [("CorkT", (1.68, 0.05, 0.05), (dx, 2.975, 2.55)), ("CorkB", (1.68, 0.05, 0.05), (dx, 2.975, 1.65)),
                     ("CorkL", (0.05, 0.05, 0.9), (dx - 0.82, 2.975, 2.1)), ("CorkR", (0.05, 0.05, 0.9), (dx + 0.82, 2.975, 2.1))]:
        box(nm, s, l, C["mocha"], bevel=0.008, parent=g)
    cards = [C["foam"], C["mint"], C["mustard"], C["pink"], C["lav"]]
    for k in range(5):
        x = dx - 0.6 + k * 0.3
        z = 2.15 + (0.12 if k % 2 else -0.1)
        box(f"Card_{k}", (0.22, 0.006, 0.17), (x, 2.965, z), cards[k], bevel=0, parent=g, rot=(0, random.uniform(-0.12, 0.12), 0))
        sph(f"Pin_{k}", 0.014, (x, 2.958, z + 0.07), C["coral"], sub=1, parent=g)
        for ln in range(3):
            box(f"CardLine_{k}_{ln}", (0.15 - 0.03 * ln, 0.004, 0.012), (x, 2.961, z + 0.02 - ln * 0.035), C["espresso"], bevel=0, parent=g)
    # yarn line connecting the cards (timeline)
    for k in range(4):
        a = Vector((dx - 0.6 + k * 0.3, 2.955, 2.15 + (0.12 if k % 2 else -0.1) + 0.07))
        b = Vector((dx - 0.6 + (k + 1) * 0.3, 2.955, 2.15 + (0.12 if (k + 1) % 2 else -0.1) + 0.07))
        mid = (a + b) / 2
        d = b - a
        box(f"Yarn_{k}", (d.length, 0.004, 0.006), mid, C["coral"], bevel=0, parent=g, rot=(0, -math.atan2(d.z, d.x), 0))

    # office chair (swivels)
    pv = empty("Anim_Chair", (1.35, 1.8, 0))
    for k in range(5):
        a = k / 5 * 2 * math.pi
        box(f"ChairLeg_{k}", (0.3, 0.04, 0.03), (1.35 + 0.15 * math.cos(a), 1.8 + 0.15 * math.sin(a), 0.07), C["black"], parent=pv, rot=(0, 0, a))
        sph(f"ChairWheel_{k}", 0.025, (1.35 + 0.29 * math.cos(a), 1.8 + 0.29 * math.sin(a), 0.03), C["black"], sub=1, parent=pv)
    cyl("ChairPole", 0.025, 0.36, (1.35, 1.8, 0.26), C["metal"], parent=pv)
    cyl("ChairSeat", 0.26, 0.08, (1.35, 1.8, 0.48), C["teal"], seg=28, parent=pv, bevel=0.02)
    box("ChairBack", (0.48, 0.07, 0.5), (1.35, 1.52, 0.84), C["teal"], bevel=0.04, parent=pv, rot=(-0.12, 0, 0))
    box("ChairSpine", (0.06, 0.04, 0.3), (1.35, 1.54, 0.6), C["black"], parent=pv)

    # coffee bar on the left wall (About)
    g = empty("Click_Brew", (-2.7, -2.1, 0))
    box("Counter", (0.62, 1.6, 0.9), (-2.69, -2.1, 0.45), C["mocha"], bevel=0.01, parent=g)
    box("CounterTop", (0.68, 1.66, 0.05), (-2.69, -2.1, 0.925), C["foam"], bevel=0.01, parent=g)
    for k in range(3):
        box(f"CounterDoor_{k}", (0.02, 0.48, 0.7), (-2.375, -2.62 + k * 0.52, 0.45), C["caramel"], bevel=0.008, parent=g)
        box(f"CounterKnob_{k}", (0.02, 0.02, 0.1), (-2.36, -2.45 + k * 0.52, 0.6), C["foam"], bevel=0.004, parent=g)
    # espresso machine (retro mint)
    box("EspBody", (0.4, 0.46, 0.38), (-2.75, -2.3, 1.14), C["mint"], bevel=0.04, parent=g)
    box("EspTop", (0.42, 0.48, 0.03), (-2.75, -2.3, 1.345), C["metal"], bevel=0.01, parent=g)
    for k in range(3):
        cyl(f"EspCup_{k}", 0.035, 0.05, (-2.78, -2.42 + k * 0.12, 1.385), C["foam"], seg=14, parent=g)
    cyl("EspGroup", 0.06, 0.06, (-2.52, -2.3, 1.07), C["metal"], parent=g)
    box("EspHandle", (0.2, 0.03, 0.03), (-2.4, -2.3, 1.03), C["espresso"], bevel=0.01, parent=g)
    cyl("EspGauge", 0.055, 0.02, (-2.545, -2.3, 1.24), C["foam"], seg=20, rot=(0, math.pi / 2, 0), parent=g)
    box("EspNeedle", (0.004, 0.006, 0.04), (-2.533, -2.3, 1.255), C["coral"], bevel=0, rot=(0.6, 0, 0), parent=g)
    box("EspTray", (0.22, 0.3, 0.025), (-2.5, -2.3, 0.965), C["metal"], parent=g)
    em = empty("Anim_EspCup", (-2.52, -2.3, 0.98))
    cyl("EspShotCup", 0.035, 0.05, (-2.52, -2.3, 1.005), C["foam"], seg=16, parent=em)
    # grinder
    cyl("GrinderBase", 0.08, 0.22, (-2.75, -1.65, 1.06), C["espresso"], parent=g)
    cyl("GrinderHopper", 0.05, 0.16, (-2.75, -1.65, 1.25), C["foam"], r2=0.09, parent=g)
    cyl("GrinderBeans", 0.075, 0.03, (-2.75, -1.65, 1.3), C["espresso"], bevel=0, parent=g)
    # menu chalkboard above the bar
    box("ChalkFrame", (0.04, 1.2, 0.8), (-2.98, -2.15, 1.95), C["caramel"], bevel=0.01, parent=g)
    box("Chalk", (0.03, 1.1, 0.7), (-2.965, -2.15, 1.95), C["chalk"], bevel=0, parent=g)
    rotL = (math.pi / 2, 0, math.pi / 2)
    text("ChalkTitle", "today's brew", 0.085, (-2.945, -2.15, 2.2), C["mustard"], rot=rotL, extrude=0.002, parent=g)
    for i, ln in enumerate(["clean architecture", "secure APIs  \u2022  HMAC", "microservices", "payment flows"]):
        text(f"ChalkLine_{i}", ln, 0.055, (-2.945, -2.15, 2.06 - i * 0.1), C["foam"], rot=rotL, extrude=0.002, parent=g)
    # cups shelf
    box("CupShelf", (0.22, 1.1, 0.03), (-2.89, -2.15, 1.5), C["caramel"], parent=g)
    for k in range(4):
        cyl(f"ShelfCup_{k}", 0.04, 0.08, (-2.88, -2.55 + k * 0.26, 1.555), [C["coral"], C["teal"], C["mustard"], C["foam"]][k], seg=16, parent=g)
    # bean sack
    sph("Sack", 0.3, (-1.95, -2.55, 0.25), C["latte"], scale=(1, 0.9, 0.85), sub=2, smooth=True)
    cyl("SackBeans", 0.2, 0.04, (-1.95, -2.55, 0.48), C["espresso"], bevel=0)
    for k in range(9):
        a = random.uniform(0, 2 * math.pi)
        sph(f"FloorBean_{k}", 0.025, (-1.95 + 0.45 * math.cos(a) + random.uniform(-0.1, 0.1), -2.55 + 0.4 * math.sin(a), 0.03),
            C["espresso"], scale=(1.3, 0.9, 0.6), sub=1, rot=(0, 0, a))

    # rug, beanbag, cat
    cyl("Rug", 1.3, 0.016, (0.2, -0.4, 0.028), C["rug"], seg=48, bevel=0.005)
    cyl("RugRing", 1.05, 0.004, (0.2, -0.4, 0.037), C["rug2"], seg=48, bevel=0)
    cyl("RugInner", 0.95, 0.006, (0.2, -0.4, 0.038), C["rug"], seg=48, bevel=0)
    sph("Beanbag", 0.55, (-1.5, -0.3, 0.32), C["mustard"], scale=(1, 1, 0.62), sub=3, smooth=True)
    sph("BeanbagDent", 0.38, (-1.42, -0.28, 0.55), C["mustard"], scale=(1, 1, 0.35), sub=3, smooth=True)
    pv = empty("Anim_Cat", (0.55, -0.55, 0.04))
    sph("CatBody", 0.24, (0.55, -0.55, 0.14), C["ginger"], scale=(1.15, 0.85, 0.5), sub=3, parent=pv, smooth=True)
    sph("CatHead", 0.1, (0.78, -0.42, 0.13), C["ginger"], sub=3, parent=pv, smooth=True)
    cyl("CatEarL", 0.035, 0.07, (0.8, -0.36, 0.22), C["ginger"], seg=4, r2=0.0, parent=pv, rot=(-0.4, 0.3, 0))
    cyl("CatEarR", 0.035, 0.07, (0.86, -0.46, 0.21), C["ginger"], seg=4, r2=0.0, parent=pv, rot=(0.2, 0.6, 0))
    sph("CatMuzzle", 0.045, (0.86, -0.44, 0.11), C["cream"], sub=2, parent=pv, smooth=True)
    torus("CatTail", 0.2, 0.035, (0.5, -0.62, 0.07), C["ginger"], rot=(0, 0, 0.4), parent=pv, seg=(20, 8))
    for k in range(3):
        box(f"CatStripe_{k}", (0.04, 0.33, 0.02), (0.42 + k * 0.1, -0.55, 0.255 - abs(k - 1) * 0.01), "#C9782F", bevel=0.008, parent=pv)

    # side table + phone (Contact)
    cyl("TableTop", 0.32, 0.04, (2.0, -1.2, 0.55), C["caramel"], seg=32, bevel=0.01)
    cyl("TableLeg", 0.04, 0.52, (2.0, -1.2, 0.27), C["mocha"])
    cyl("TableFoot", 0.2, 0.03, (2.0, -1.2, 0.03), C["mocha"])
    g = empty("Click_Contact", (2.0, -1.2, 0.57))
    box("PhoneBase", (0.24, 0.2, 0.1), (1.98, -1.22, 0.62), C["coral"], bevel=0.03, parent=g, rot=(0, 0, 0.5))
    cyl("PhoneDial", 0.06, 0.02, (2.02, -1.28, 0.675), C["foam"], seg=20, parent=g, rot=(0.25, 0, 0.5))
    box("Handset", (0.28, 0.06, 0.04), (1.96, -1.18, 0.7), C["coral"], bevel=0.02, parent=g, rot=(0, 0, 0.5))
    for s in (-1, 1):
        box(f"HandsetEnd_{'L' if s < 0 else 'R'}", (0.07, 0.08, 0.05), (1.96 + s * 0.12 * math.cos(0.5), -1.18 + s * 0.12 * math.sin(0.5), 0.685),
            C["coral"], bevel=0.02, parent=g, rot=(0, 0, 0.5))
    # envelopes stacked
    for k in range(3):
        box(f"Envelope_{k}", (0.2, 0.13, 0.008), (2.13, -0.98, 0.575 + k * 0.009), C["foam"] if k % 2 else C["cream"], bevel=0, parent=g, rot=(0, 0, 0.2 + k * 0.25))

    # big floor plant (sways)
    pv = empty("Anim_Plant", (-2.55, 1.85, 0))
    cyl("PlantPot", 0.2, 0.4, (-2.55, 1.85, 0.2), C["foam"], r2=0.24, parent=pv)
    cyl("PlantSoil", 0.22, 0.02, (-2.55, 1.85, 0.4), C["espresso"], bevel=0, parent=pv)
    for k in range(7):
        a = k / 7 * 2 * math.pi + 0.3
        h = 0.9 + 0.35 * ((k * 37) % 5) / 4
        tilt = 0.35
        x = -2.55 + math.cos(a) * 0.32
        y = 1.85 + math.sin(a) * 0.32
        cyl(f"Stem_{k}", 0.012, h - 0.35, (-2.55 + math.cos(a) * 0.13, 1.85 + math.sin(a) * 0.13, 0.4 + (h - 0.35) / 2),
            C["leaf2"], seg=6, bevel=0, parent=pv, rot=(-math.sin(a) * tilt, math.cos(a) * tilt, 0))
        sph(f"Leaf_{k}", 0.2, (x, y, h + 0.1), C["leaf"] if k % 2 else C["leaf2"], scale=(1, 0.55, 0.18), sub=2,
            parent=pv, rot=(0.3 * math.sin(a), -0.5 * math.cos(a), a))

    # lights
    sun = bpy.data.lights.new("Sun", 'SUN')
    sun.color = (1.0, 0.86, 0.68)
    sun.energy = 3.5
    sun.angle = math.radians(4)
    so = bpy.data.objects.new("Sun", sun)
    so.rotation_euler = Vector((1.0, 0.35, -0.75)).to_track_quat('-Z', 'Y').to_euler()
    coll.objects.link(so)
    fill = bpy.data.lights.new("Fill", 'AREA')
    fill.shape = 'DISK'
    fill.size = 4.0
    fill.color = (1.0, 0.9, 0.8)
    fill.energy = 120
    fo = bpy.data.objects.new("Fill", fill)
    fo.location = (0.3, 0.3, 3.8)
    coll.objects.link(fo)
    lamp = bpy.data.lights.new("DeskLamp", 'POINT')
    lamp.color = (1.0, 0.8, 0.55)
    lamp.energy = 30
    lamp.shadow_soft_size = 0.05
    lo = bpy.data.objects.new("DeskLamp", lamp)
    lo.location = (dx - 1.0, 2.42, 1.24)
    coll.objects.link(lo)
    neon = bpy.data.lights.new("NeonGlow", 'AREA')
    neon.shape = 'RECTANGLE'
    neon.size, neon.size_y = 2.4, 0.4
    neon.color = (1.0, 0.55, 0.42)
    neon.energy = 40
    no = bpy.data.objects.new("NeonGlow", neon)
    no.location = (-1.55, 2.85, 2.7)
    no.rotation_euler = (-math.pi / 2, 0, 0)
    coll.objects.link(no)

    w = bpy.data.worlds.new("World")
    w.use_nodes = True
    bpy.context.scene.world = w
    cam = bpy.data.cameras.new("Cam")
    cam.lens = 38
    co = bpy.data.objects.new("Cam", cam)
    co.location = (8.2, -8.2, 6.6)
    co.rotation_euler = (Vector((0, 0, 1.1)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(co)
    bpy.context.scene.camera = co

    # bake modifiers/text into meshes
    bpy.ops.object.select_all(action='DESELECT')
    for ob in coll.objects:
        if ob.type in ('MESH', 'FONT'):
            ob.select_set(True)
    bpy.context.view_layer.objects.active = next(o for o in coll.objects if o.type == 'MESH')
    bpy.ops.object.convert(target='MESH')
    unwrap()


def bake_objects():
    return [o for o in coll.objects if o.type == 'MESH' and o.name not in NOBAKE]


def unwrap():
    obs = bake_objects()
    for o in obs:
        me = o.data
        while me.uv_layers:
            me.uv_layers.remove(me.uv_layers[0])
        me.uv_layers.new(name="bake")
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.002)
    bpy.ops.uv.pack_islands(rotate=True, margin=0.0025)
    bpy.ops.object.mode_set(mode='OBJECT')


# ---------------------------------------------------------------- lighting modes
def set_mode(mode):
    sc = bpy.context.scene
    night = mode == "night"
    L = bpy.data.lights
    L["Sun"].energy = 0.25 if night else 3.5
    L["Sun"].color = (0.6, 0.7, 1.0) if night else (1.0, 0.86, 0.68)
    L["Fill"].energy = 25 if night else 110
    L["Fill"].color = (0.65, 0.7, 1.0) if night else (1.0, 0.9, 0.8)
    L["DeskLamp"].energy = 45 if night else 12
    L["NeonGlow"].energy = 60 if night else 15
    bg = sc.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.03, 0.045, 0.11, 1) if night else (0.62, 0.7, 0.82, 1)
    bg.inputs[1].default_value = 0.35 if night else 0.75
    boost = {"m_bulb": 3.0, "m_lampbulb": 1.6}
    for m in bpy.data.materials:
        e = m.get("emit_base", 0)
        if e:
            p = m.node_tree.nodes["Principled BSDF"]
            p.inputs["Emission Strength"].default_value = e * (boost.get(m.name, 1.4) if night else (0.5 if m.name == "m_bulb" else 1.0))


def cycles(samples):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type != 'CPU'
        sc.cycles.device = 'GPU'
    except Exception as e:
        print("GPU setup failed, CPU:", e)
    sc.cycles.samples = samples
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 4
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast' if False else 'None'


def preview(mode="day"):
    set_mode(mode)
    cycles(48)
    sc = bpy.context.scene
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1280, 860
    sc.render.filepath = os.path.join(IMAGES, f"portfolio-room_v01_blender-preview-{mode}_{DATE}.png")
    bpy.ops.render.render(write_still=True)


def tonemap(rgb, exposure):
    x = np.clip(rgb * exposure, 0, None)
    x = (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14)   # ACES fit
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def bake(mode, size, samples, exposure):
    set_mode(mode)
    cycles(samples)
    sc = bpy.context.scene
    sc.render.bake.margin = 16
    sc.render.bake.use_clear = True
    img = bpy.data.images.get("bake_raw") or bpy.data.images.new("bake_raw", size, size, float_buffer=True, alpha=False)
    obs = bake_objects()
    for m in {s.material for o in obs for s in o.material_slots if s.material}:
        nt = m.node_tree
        n = nt.nodes.get("BakeTarget") or nt.nodes.new("ShaderNodeTexImage")
        n.name = "BakeTarget"
        n.image = img
        nt.nodes.active = n
    # Baking ~250 objects one by one is very slow (hours at 4096). Bake one joined copy instead,
    # with the originals hidden from render so they don't double-shadow.
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.duplicate()
    dups = list(bpy.context.selected_objects)
    bpy.context.view_layer.objects.active = dups[0]
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    bpy.ops.object.join()
    joined = bpy.context.active_object
    for o in obs:
        o.hide_render = True
    bpy.ops.object.select_all(action='DESELECT')
    joined.select_set(True)
    bpy.context.view_layer.objects.active = joined
    bpy.ops.object.bake(type='COMBINED', margin=16, use_clear=True, target='IMAGE_TEXTURES')
    for o in obs:
        o.hide_render = False
    bpy.data.objects.remove(joined, do_unlink=True)
    px = np.empty(size * size * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(-1, 4)
    out_px = np.ones_like(px)
    out_px[:, :3] = tonemap(px[:, :3], exposure)
    out = bpy.data.images.new(f"bake_{mode}", size, size, alpha=False)
    out.pixels.foreach_set(out_px.ravel())
    path = os.path.join(ASSETS, f"bake-{mode}.jpg")
    out.file_format = 'JPEG'
    out.filepath_raw = path
    try:
        out.save(filepath=path, quality=90)
    except TypeError:
        out.save()
    print("BAKED", mode, path)


def export():
    bpy.ops.object.select_all(action='DESELECT')
    for o in coll.objects:
        if o.type in ('MESH', 'EMPTY'):
            o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(ASSETS, "room.glb"), export_format='GLB', use_selection=True,
                              export_materials='NONE', export_normals=False, export_texcoords=True,
                              export_apply=True, export_yup=True)
    print("EXPORTED")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts = dict(a.split("=") for a in argv if "=" in a)
    size = int(opts.get("size", 4096))
    samples = int(opts.get("samples", 256))
    for st in [a for a in argv if "=" not in a]:
        if st == "build":
            build()
        elif st == "preview":
            preview("day")
        elif st == "previewnight":
            preview("night")
        elif st == "bake":
            bake("day", size, samples, float(opts.get("expday", 1.0)))
            bake("night", size, samples, float(opts.get("expnight", 1.4)))
        elif st == "bakenight":
            bake("night", size, samples, float(opts.get("expnight", 1.4)))
        elif st == "bakeday":
            bake("day", size, samples, float(opts.get("expday", 1.0)))
        elif st == "export":
            export()
        elif st == "save":
            bpy.ops.wm.save_as_mainfile(filepath=BLEND)


if __name__ == "__main__":
    main()
