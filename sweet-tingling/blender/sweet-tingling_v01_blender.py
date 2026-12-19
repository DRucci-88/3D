# Sweet Tingling's Room: a dreamy blush-pink bedroom diorama for the three.js site in web/.
# Pure-Blender pipeline, run headless so the open Blender stays free:
#   blender -b -P sweet-tingling_v01_blender.py -- build preview              (day layout check render)
#   blender -b -P sweet-tingling_v01_blender.py -- build previewnight previewseat   (night look, view from the armchair)
#   blender -b -P sweet-tingling_v01_blender.py -- build previewtrips   (close-up of the suitcases, day + night)
#   blender -b -P sweet-tingling_v01_blender.py -- build bake export save size=4096 samples=128
# Stages: build (geometry + UV), preview (Cycles still to images/), bake (day + night lightmaps to
# web/assets/bake-day.jpg / bake-night.jpg + half-size -2k copies for phones), export (web/assets/room.glb,
# Draco), save (.blend). The last run used expday=0.95 expnight=1.35.
# Naming contract with web/main.js:
#   Click_<Section>  groups of clickable objects       Anim_<Thing>  pivots animated in JS
#   Pic_<Slot>       photo planes (not baked)           Mirror_<Name> mirror surfaces that cycle photos (not baked)
#   Sheer_<Name>     sheer curtains / canopy (not baked, translucent swaying shader)
#   Glass_<Name>     glass (not baked)                  Sky           window sky (not baked)
#   Bulb_<..>        fairy-light bulbs (baked; the site adds twinkling glow sprites on them)
#   Seat_Eye / Seat_Look  empties: the seated camera in the tea armchair (Tea for Two)
#   Tag_<k>      luggage tags on the suitcase (not baked; the site draws one label per trip, hides the rest)
import bpy, bmesh, math, os, random, sys
import numpy as np
from mathutils import Vector, Matrix, Euler

PROJ = r"C:\le\3d\sweet-tingling"
ASSETS = os.path.join(PROJ, "web", "assets")
IMAGES = os.path.join(PROJ, "images")
BLEND = os.path.join(PROJ, "blender", "sweet-tingling_v01.blend")
DATE = __import__("datetime").date.today().isoformat()
FONT_SCRIPT = r"C:\Windows\Fonts\segoescb.ttf"
FONT_SCRIPT_THIN = r"C:\Windows\Fonts\segoesc.ttf"
NOBAKE = ("Sky", "Pic_", "Mirror_", "Sheer_", "Glass_", "Tag_")
PI = math.pi

random.seed(14)
_mats = {}
coll = None

P = dict(
    wall="#F4D2DA", wall2="#F7DDE3", wains="#FFF3F1", trim="#FFF8F4", floor1="#EFD8C2", floor2="#E7CCB2",
    slab="#E2C0A6", rose="#E79DB0", rose2="#F2B6C5", petal="#FADDE5", blush="#FCEAF0", mauve="#C9A2C8",
    lilac="#D9C3EA", sage="#B3CCA8", leaf="#88B07F", leaf2="#6C996A", lawn="#A9C98F", gold="#E2BE7C",
    cream="#FFF6EC", ivory="#F3E7D8", white="#FFFFFF", wood="#D8B190", wood2="#B98D6C", red="#D4486A",
    dark="#3B2F36", black="#2E2A31", hot="#E0548A", blos1="#F6B9CB", blos2="#FBD3DF", blos3="#EE9FB6",
    trunk="#8B6A5A", peach="#F7C6A3", tea="#C98F6A",
)


def lin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


def mat(hexcol, emit=0.0, rough=0.8, name=None):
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
        p.inputs["Specular IOR Level"].default_value = 0.25
    if emit:
        p.inputs["Emission Color"].default_value = col
        p.inputs["Emission Strength"].default_value = emit
    m["emit_base"] = emit
    _mats[key] = m
    return m


def wloc(p):
    v = p.location.copy()
    q = p.parent
    while q is not None:
        v += q.location
        q = q.parent
    return v


def link(ob, parent=None):
    coll.objects.link(ob)
    if parent is not None:
        ob.location = ob.location - wloc(parent)
        ob.parent = parent
    return ob


def empty(name, loc, parent=None, rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.location = Vector(loc)
    e.rotation_euler = rot
    e.empty_display_size = 0.15
    return link(e, parent)


def _finish(name, bm, m, loc, parent, rot, bevel, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    ob.location = Vector(loc)
    ob.rotation_euler = rot
    link(ob, parent)
    if bevel:
        md = ob.modifiers.new("bev", 'BEVEL')
        md.width = bevel
        md.segments = 3
        md.limit_method = 'ANGLE'
    return ob


def box(name, size, loc, col, bevel=0.006, parent=None, rot=(0, 0, 0), m=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bev = min(bevel, min(size) / 2.2) if bevel else 0
    return _finish(name, bm, m or mat(col), loc, parent, rot, bev)


def cyl(name, r, h, loc, col, seg=24, r2=None, parent=None, rot=(0, 0, 0), bevel=0.004, m=None, sy=1.0, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r,
                          radius2=r if r2 is None else r2, depth=h)
    if sy != 1.0:
        for v in bm.verts:
            v.co.y *= sy
    bev = min(bevel, h / 2.5, r / 2.5) if bevel else 0
    ob = _finish(name, bm, m or mat(col), loc, parent, rot, bev)
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = abs(p.normal.z) < 0.7
    return ob


def sph(name, r, loc, col, scale=(1, 1, 1), sub=2, parent=None, rot=(0, 0, 0), smooth=True, m=None):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    for v in bm.verts:
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
    return _finish(name, bm, m or mat(col), loc, parent, rot, 0, smooth)


def torus(name, R, r, loc, col, rot=(0, 0, 0), parent=None, seg=(32, 8), m=None):
    pts = [(R * math.cos(a), R * math.sin(a), 0) for a in [k / seg[0] * 2 * PI for k in range(seg[0] + 1)]]
    ob = tube(name, pts, r, col, seg=seg[1], parent=None, m=m, caps=False)
    coll.objects.unlink(ob)
    ob.location = Vector(loc)
    ob.rotation_euler = rot
    return link(ob, parent)


def plane(name, w, h, loc, m, rot=(PI / 2, 0, 0), parent=None):
    """Plane in local XY (w x h) with 0..1 UVs; default rotation faces -Y."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    ob.location = Vector(loc)
    ob.rotation_euler = rot
    return link(ob, parent)


def outline_plane(name, pts, loc, m, rot, parent=None):
    """Flat n-gon from 2D points (local XY) with UVs normalized to its bounding box."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, y, 0) for x, y in pts], [], [tuple(range(len(pts)))])
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x0, y0, w, h = min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
    uv = me.uv_layers.new(name="UVMap")
    for li, l in enumerate(me.loops):
        x, y, _ = me.vertices[l.vertex_index].co
        uv.data[li].uv = ((x - x0) / w, (y - y0) / h)
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    ob.location = Vector(loc)
    ob.rotation_euler = rot
    return link(ob, parent)


def arch_pts(w, h, n=24):
    r = w / 2
    return [(-r, 0), (r, 0), (r, h)] + [(r * math.cos(a), h + r * math.sin(a)) for a in [k / n * PI for k in range(1, n)]] + [(-r, h)]


def disc_pts(r, n=40):
    return [(r * math.cos(a), r * math.sin(a)) for a in [k / n * 2 * PI for k in range(n)]]


def text(name, body, size, loc, col, rot=(PI / 2, 0, 0), emit=0.0, extrude=0.004, parent=None, font=None, m=None):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    if font:
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.materials.append(m or mat(col, emit=emit))
    ob = bpy.data.objects.new(name, cu)
    ob.location = Vector(loc)
    ob.rotation_euler = rot
    return link(ob, parent)


def prism(name, pts, depth, loc, col, rot=(0, 0, 0), bevel=0.0, parent=None, m=None, smooth=False):
    """Extrude a 2D outline (local XY) along local +Z by depth."""
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new((x, y, 0)) for x, y in pts])
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z += depth
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish(name, bm, m or mat(col), loc, parent, rot, bevel, smooth)


def heart_pts(size, n=44):
    pts = []
    for i in range(n):
        t = 2 * PI * i / n
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x * size / 32, (y + 2) * size / 32))
    return pts


def star_pts(r, ri=0.48, n=5):
    return [((r if i % 2 == 0 else r * ri) * math.cos(PI / 2 + i * PI / n),
             (r if i % 2 == 0 else r * ri) * math.sin(PI / 2 + i * PI / n)) for i in range(2 * n)]


def tube(name, pts, r, col, seg=6, parent=None, m=None, caps=True):
    pts = [Vector(p) for p in pts]
    closed = (pts[0] - pts[-1]).length < 1e-6
    bm = bmesh.new()
    rings, prev_n = [], None
    for i, p in enumerate(pts):
        if closed and (i == 0 or i == len(pts) - 1):
            t = (pts[1] - pts[-2]).normalized()
        else:
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        if prev_n is None:
            up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            n = t.cross(up).normalized()
        else:
            n = (prev_n - t * prev_n.dot(t)).normalized()
        b = t.cross(n)
        prev_n = n
        rings.append([bm.verts.new(p + (n * math.cos(a) + b * math.sin(a)) * r) for a in [k / seg * 2 * PI for k in range(seg)]])
    for i in range(len(rings) - 1):
        for k in range(seg):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % seg], rings[i + 1][(k + 1) % seg], rings[i + 1][k]))
    if caps and not closed:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4 * max(r, 0.001) / 0.01)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish(name, bm, m or mat(col), (0, 0, 0), parent, (0, 0, 0), 0, smooth=True)


def grid(name, nu, nv, fn, m, parent=None):
    """Surface from fn(u, v) -> world point, UVs = (u, v). Used for sheer fabric."""
    me = bpy.data.meshes.new(name)
    verts = [tuple(fn(i / nu, j / nv)) for j in range(nv + 1) for i in range(nu + 1)]
    faces = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i)
             for j in range(nv) for i in range(nu)]
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name="UVMap")
    for li, l in enumerate(me.loops):
        vi = l.vertex_index
        uv.data[li].uv = ((vi % (nu + 1)) / nu, (vi // (nu + 1)) / nv)
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(m)
    return link(bpy.data.objects.new(name, me), parent)


def face_rot(e):
    """Rotation for a plane() (faces -Y by default) that should sit flush on an object rotated by e."""
    return (Euler(e).to_matrix() @ Matrix.Rotation(PI / 2, 3, 'X')).to_euler()


def bloom(name, loc, r, col, parent=None):
    c = Vector(loc)
    sph(f"{name}_c", r, c, col, sub=2, parent=parent)
    for k in range(6):
        a = k / 6 * 2 * PI + random.uniform(-0.2, 0.2)
        sph(f"{name}_{k}", r * 0.72, c + Vector((math.cos(a) * r * 0.75, math.sin(a) * r * 0.75, -r * 0.25)), col, sub=1, parent=parent)


def bow(name, loc, s, col, parent=None, yaw=0.0):
    c = Vector(loc)

    def off(dx, dz):
        return c + Vector((dx * math.cos(yaw), dx * math.sin(yaw), dz))
    sph(f"{name}_LoopL", s * 0.5, off(-s * 0.52, 0), col, scale=(1, 0.42, 0.62), rot=(0, -0.35, yaw), parent=parent)
    sph(f"{name}_LoopR", s * 0.5, off(s * 0.52, 0), col, scale=(1, 0.42, 0.62), rot=(0, 0.35, yaw), parent=parent)
    sph(f"{name}_Knot", s * 0.2, c, col, scale=(1, 0.8, 1.1), parent=parent)
    box(f"{name}_TailL", (s * 0.18, s * 0.05, s * 0.75), off(-s * 0.2, -s * 0.42), col, bevel=0.002, rot=(0, -0.35, yaw), parent=parent)
    box(f"{name}_TailR", (s * 0.18, s * 0.05, s * 0.75), off(s * 0.2, -s * 0.42), col, bevel=0.002, rot=(0, 0.35, yaw), parent=parent)


# ---------------------------------------------------------------- build
def build():
    global coll
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()
    coll = bpy.data.collections.new("Room")
    bpy.context.scene.collection.children.link(coll)
    m_bulb = mat("#FFD9A0", emit=5, name="m_bulb")

    # ---------------- floor
    box("Slab", (6.4, 6.4, 0.3), (-0.1, 0.1, -0.15), P["slab"], bevel=0.03)
    for i in range(12):
        box(f"Plank_{i:02d}", (6.0, 0.49, 0.02), (0, -3.0 + 0.25 + i * 0.5, 0.01), P["floor1"] if i % 2 else P["floor2"], bevel=0.003)

    # ---------------- walls (back y=3, left x=-3 with an arched window)
    box("WallBack", (6.0, 0.2, 3.2), (0, 3.1, 1.6), P["wall"], bevel=0.02)
    yc, r, z0, zs = 0.8, 0.65, 1.05, 2.2
    arcL = [(yc + r * math.cos(a), zs + r * math.sin(a)) for a in [PI - k / 16 * PI / 2 for k in range(1, 17)]]
    arcR = [(yc + r * math.cos(a), zs + r * math.sin(a)) for a in [PI / 2 - k / 16 * PI / 2 for k in range(1, 17)]]
    wl = [(-3.1, 0), (yc, 0), (yc, z0), (yc - r, z0), (yc - r, zs)] + arcL + [(yc, 3.2), (-3.1, 3.2)]
    wr = [(yc, 0), (3.3, 0), (3.3, 3.2), (yc, 3.2)] + arcR + [(yc + r, z0), (yc, z0)]
    prism("WallLeft_A", wl, 0.2, (-3.2, 0, 0), P["wall2"], rot=(PI / 2, 0, PI / 2))
    prism("WallLeft_B", wr, 0.2, (-3.2, 0, 0), P["wall2"], rot=(PI / 2, 0, PI / 2))
    # wainscoting, rails, battens, crown
    box("WainBack", (6.0, 0.02, 0.98), (0, 2.99, 0.49), P["wains"], bevel=0.002)
    box("WainLeft", (0.02, 6.0, 0.98), (-2.99, 0.0, 0.49), P["wains"], bevel=0.002)
    box("RailBack", (6.0, 0.05, 0.045), (0, 2.975, 1.0), P["trim"], bevel=0.008)
    box("RailLeft", (0.05, 6.0, 0.045), (-2.975, 0.0, 1.0), P["trim"], bevel=0.008)
    box("BaseBack", (6.0, 0.035, 0.11), (0, 2.975, 0.075), P["trim"], bevel=0.006)
    box("BaseLeft", (0.035, 6.0, 0.11), (-2.975, 0.0, 0.075), P["trim"], bevel=0.006)
    box("CrownBack", (6.0, 0.07, 0.06), (0, 2.965, 3.16), P["trim"], bevel=0.01)
    box("CrownLeft", (0.07, 6.1, 0.06), (-2.965, 0.05, 3.16), P["trim"], bevel=0.01)
    for i in range(20):
        box(f"BattenB_{i:02d}", (0.03, 0.014, 0.84), (-2.85 + i * 0.3, 2.975, 0.55), P["trim"], bevel=0.004)
        box(f"BattenL_{i:02d}", (0.014, 0.03, 0.84), (-2.975, -2.85 + i * 0.3, 0.55), P["trim"], bevel=0.004)

    # ---------------- window: molding, mullions, sill, rod, sky, garden outside
    g = empty("Click_Garden", (-2.95, yc, 1.7))
    mold = [(-2.985, yc - r - 0.05, z0 - 0.02), (-2.985, yc - r - 0.05, zs)] + \
           [(-2.985, yc + (r + 0.05) * math.cos(a), zs + (r + 0.05) * math.sin(a)) for a in [PI - k / 20 * PI for k in range(1, 20)]] + \
           [(-2.985, yc + r + 0.05, zs), (-2.985, yc + r + 0.05, z0 - 0.02)]
    tube("WinMolding", mold, 0.03, P["trim"], seg=8, parent=g)
    tube("WinArchFrame", [(-3.1, yc + (r - 0.02) * math.cos(a), zs + (r - 0.02) * math.sin(a)) for a in [PI - k / 24 * PI for k in range(25)]],
         0.028, P["trim"], seg=8, parent=g)
    box("WinJambL", (0.2, 0.04, zs - z0), (-3.1, yc - r + 0.02, (z0 + zs) / 2), P["trim"], bevel=0.004, parent=g)
    box("WinJambR", (0.2, 0.04, zs - z0), (-3.1, yc + r - 0.02, (z0 + zs) / 2), P["trim"], bevel=0.004, parent=g)
    box("WinMullV", (0.04, 0.03, zs + r - z0), (-3.1, yc, (z0 + zs + r) / 2), P["trim"], bevel=0.004, parent=g)
    box("WinMullH", (0.04, 2 * r, 0.03), (-3.1, yc, zs), P["trim"], bevel=0.004, parent=g)
    box("WinMullH2", (0.04, 2 * r, 0.025), (-3.1, yc, (z0 + zs) / 2), P["trim"], bevel=0.004, parent=g)
    for k, a in enumerate((PI / 4, 3 * PI / 4)):
        box(f"WinSpoke_{k}", (0.035, 0.025, r), (-3.1, yc + r / 2 * math.cos(a), zs + r / 2 * math.sin(a)), P["trim"],
            bevel=0.003, rot=(a - PI / 2, 0, 0), parent=g)
    box("WinSill", (0.26, 1.5, 0.04), (-2.92, yc, z0 + 0.0), P["trim"], bevel=0.008, parent=g)
    cyl("CurtainRod", 0.012, 1.75, (-2.92, yc, 3.0), P["gold"], seg=12, rot=(PI / 2, 0, 0), parent=g)
    for s in (-1, 1):
        sph(f"RodFinial_{'L' if s < 0 else 'R'}", 0.028, (-2.92, yc + s * 0.89, 3.0), P["gold"], sub=2, parent=g)
    # curtain fairy lights (strands behind the sheers)
    for k in range(7):
        y = yc - 0.52 + k * (1.04 / 6)
        top = 2.95
        tube(f"Strand_{k}", [(-2.965, y, top), (-2.965, y, 1.22)], 0.0015, "#E9E2DA", seg=4, parent=g)
        for j in range(9):
            sph(f"Bulb_W{k}{j}", 0.011, (-2.96, y, top - 0.06 - j * 0.2 - (k % 2) * 0.08), "#FFFFFF", sub=1, parent=g, m=m_bulb)
    # sill plants
    cyl("SillPot_0", 0.055, 0.09, (-2.9, yc - 0.5, z0 + 0.065), P["trim"], r2=0.065, parent=g)
    for k in range(4):
        bloom(f"SillBloom_{k}", (-2.9 + random.uniform(-0.03, 0.03), yc - 0.5 + random.uniform(-0.04, 0.04), z0 + 0.16 + k * 0.025), 0.032,
              [P["rose"], P["blos2"], P["white"], P["rose2"]][k], parent=g)
    cyl("SillPot_1", 0.05, 0.08, (-2.9, yc + 0.02, z0 + 0.06), P["rose2"], r2=0.058, parent=g)
    for k in range(5):
        a = k / 5 * 2 * PI
        sph(f"Succ_{k}", 0.04, (-2.9 + 0.025 * math.cos(a), yc + 0.02 + 0.025 * math.sin(a), z0 + 0.13), P["sage"], scale=(1, 0.5, 0.6),
            rot=(0, 0.5, a), parent=g)
    cyl("SillVase", 0.035, 0.16, (-2.9, yc + 0.5, z0 + 0.1), P["blush"], r2=0.05, parent=g)
    for k in range(5):
        tube(f"PeonyStem_{k}", [(-2.9, yc + 0.5, z0 + 0.16), (-2.9 + random.uniform(-0.06, 0.06), yc + 0.5 + random.uniform(-0.08, 0.08), z0 + 0.3 + k * 0.02)],
             0.004, P["leaf2"], seg=4, parent=g)
    for k in range(5):
        bloom(f"Peony_{k}", (-2.9 + random.uniform(-0.06, 0.06), yc + 0.5 + random.uniform(-0.09, 0.09), z0 + 0.31 + random.uniform(0, 0.08)), 0.04,
              [P["blos2"], P["white"], P["rose2"], P["blos1"], P["white"]][k], parent=g)
    # window seat with cushion and pillows
    box("SeatBase", (0.48, 1.45, 0.42), (-2.76, yc, 0.23), P["trim"], bevel=0.012, parent=g)
    box("SeatCushion", (0.5, 1.47, 0.09), (-2.75, yc, 0.485), P["rose2"], bevel=0.04, parent=g)
    for k in range(3):
        box(f"SeatPanel_{k}", (0.01, 0.4, 0.26), (-2.515, yc - 0.46 + k * 0.46, 0.22), P["wains"], bevel=0.004, parent=g)
    sph("SeatPillow_0", 0.17, (-2.86, yc - 0.45, 0.66), P["petal"], scale=(0.42, 1, 0.85), rot=(0, -0.2, 0), parent=g)
    sph("SeatPillow_1", 0.16, (-2.86, yc + 0.48, 0.65), P["sage"], scale=(0.42, 1, 0.85), rot=(0, -0.2, 0.1), parent=g)
    prism("SeatHeart", heart_pts(0.24), 0.08, (-2.86, yc + 0.05, 0.64), P["rose"], rot=(PI / 2, -0.25, PI / 2), bevel=0.025, parent=g)
    box("SeatBook_0", (0.2, 0.15, 0.03), (-2.64, yc + 0.22, 0.545), P["lilac"], bevel=0.004, rot=(0, 0, 0.3), parent=g)
    box("SeatBook_1", (0.18, 0.13, 0.025), (-2.64, yc + 0.22, 0.572), P["cream"], bevel=0.004, rot=(0, 0, 0.1), parent=g)
    # sky right behind the window (the site paints a garden on it) + a blossom branch and hedge outside the glass
    sky = plane("Sky", 1.95, 2.15, (-3.36, yc, 2.0), mat("#CFE6F2", emit=1.0, name="m_sky"), rot=(PI / 2, 0, PI / 2))
    sky.visible_shadow = False
    sky.visible_diffuse = False
    sky.visible_glossy = False
    tube("Branch_0", [(-3.29, 1.75, 3.02), (-3.29, 1.45, 2.82), (-3.29, 1.15, 2.74), (-3.29, 0.92, 2.8)], 0.018, P["trunk"], seg=6)
    tube("Branch_1", [(-3.29, 1.45, 2.82), (-3.29, 1.35, 2.55), (-3.29, 1.2, 2.42)], 0.011, P["trunk"], seg=5)
    for k in range(13):
        y = random.uniform(0.95, 1.7)
        z = 2.5 + random.uniform(0, 0.48) if y > 1.2 else 2.68 + random.uniform(0, 0.25)
        sph(f"Blossom_{k}", random.uniform(0.07, 0.12), (-3.29, y, z), [P["blos1"], P["blos2"], P["blos3"]][k % 3], scale=(0.28, 1, 0.82), sub=2)
    for k in range(9):
        y = 0.12 + k * 0.17 + random.uniform(-0.03, 0.03)
        sph(f"Hedge_{k}", random.uniform(0.1, 0.14), (-3.29, y, 1.0 + random.uniform(0, 0.08)), P["leaf"] if k % 2 else P["leaf2"],
            scale=(0.3, 1, 0.9), sub=2)
        sph(f"HedgeFlower_{k}", 0.025, (-3.27, y + 0.04, 1.1 + random.uniform(0, 0.05)), [P["blos1"], P["white"], P["blos3"]][k % 3], scale=(0.4, 1, 1), sub=1)

    # ---------------- sheer curtains on the window (translucent, sway in the site)
    m_sheer = mat("#FFF2F6", name="m_sheer")

    def curtain(side, edge):
        def fn(u, v):
            z = 1.02 + v * 1.95
            w = 0.1 + 0.48 * ((z - 1.6) / 1.37) ** 0.8 if z > 1.6 else 0.1 + 0.22 * ((1.6 - z) / 0.58)
            y = edge + side * u * w
            x = -2.9 + 0.03 * math.sin(u * w * 46 + v) + 0.02 * math.sin(PI * v)
            return Vector((x, y, z))
        return fn
    grid("Sheer_WinL", 16, 22, curtain(1, yc - 0.86), m_sheer, parent=g)
    grid("Sheer_WinR", 16, 22, curtain(-1, yc + 0.86), m_sheer, parent=g)
    for s, y in ((-1, yc - 0.78), (1, yc + 0.78)):
        torus(f"TieBack_{'L' if s < 0 else 'R'}", 0.05, 0.012, (-2.89, y, 1.6), P["rose"], rot=(0, PI / 2, 0), parent=g, seg=(16, 6))
        bow(f"TieBow_{'L' if s < 0 else 'R'}", (-2.86, y, 1.6), 0.07, P["rose"], parent=g, yaw=PI / 2)

    # ---------------- neon sign (Home), back wall above the clothing rack
    g = empty("Click_Home", (-1.75, 2.96, 2.55))
    m_neon = mat("#FF6FAE", emit=2.4, name="m_neon")   # v01 had 8: tone-mapped to white, read as too bright
    neon = text("NeonText", "Sweet Tingling", 0.27, (-1.75, 2.962, 2.6), "#FF6FAE", font=FONT_SCRIPT, extrude=0.007, parent=g, m=m_neon)
    bpy.context.view_layer.update()
    if neon.dimensions.x > 0:
        neon.data.size *= 1.85 / neon.dimensions.x
    text("NeonSub", "around my heart", 0.12, (-1.55, 2.962, 2.27), "#FFE3EE", font=FONT_SCRIPT, extrude=0.005, parent=g,
         m=mat("#FFE3EE", emit=2.6, name="m_neon2"))
    prism("NeonHeart", heart_pts(0.15), 0.012, (-0.58, 2.97, 2.52), "#FF4F8B", rot=(PI / 2, 0, 0), bevel=0.004, parent=g,
          m=mat("#FF4F8B", emit=2.6, name="m_neonheart"))
    for k, x in enumerate((-2.55, -0.95)):
        cyl(f"NeonStandoff_{k}", 0.008, 0.03, (x, 2.985, 2.6), P["trim"], seg=8, rot=(PI / 2, 0, 0), parent=g, bevel=0)

    # ---------------- clothing rack + leaning mirror (Lookbook), back-left corner
    g = empty("Click_Lookbook", (-2.15, 2.62, 0.9))
    rk_y, zr = 2.62, 1.74
    for x in (-2.8, -1.45):
        cyl(f"RackPost_{x:+.1f}", 0.014, 1.74, (x, rk_y, 0.87), P["gold"], seg=12, parent=g)
        box(f"RackFoot_{x:+.1f}", (0.03, 0.42, 0.03), (x, rk_y, 0.025), P["gold"], bevel=0.008, parent=g)
    cyl("RackRail", 0.013, 1.38, (-2.125, rk_y, zr), P["gold"], seg=12, rot=(0, PI / 2, 0), parent=g)
    box("RackShelf", (1.36, 0.34, 0.025), (-2.125, rk_y, 0.2), P["wood"], bevel=0.006, parent=g)

    def garment(k, x, kind, col, dots=False):
        yaw = random.uniform(-0.22, 0.22)
        c, s = math.cos(yaw), math.sin(yaw)

        def L(dx, dy, z):
            return (x + dx * c - dy * s, rk_y + dx * s + dy * c, z)
        R = 0.024
        hook = [(x, rk_y, zr - 0.075)] + [(x, rk_y + R * math.cos(math.radians(a)), zr + R * math.sin(math.radians(a)))
                                          for a in (250, 205, 160, 115, 70, 25, -15)]
        tube(f"Hook_{k}", hook, 0.0028, P["gold"], seg=5, parent=g)
        box(f"Hanger_{k}", (0.31, 0.012, 0.016), L(0, 0, zr - 0.08), P["wood2"], bevel=0.004, rot=(0, 0, yaw), parent=g)
        if kind == "dress":
            box(f"Bodice_{k}", (0.2, 0.06, 0.24), L(0, 0, zr - 0.25), col, bevel=0.025, rot=(0, 0, yaw), parent=g)
            for sx in (-1, 1):
                box(f"Strap_{k}{sx:+d}", (0.014, 0.01, 0.07), L(sx * 0.065, 0, zr - 0.11), col, bevel=0.002, rot=(0, 0, yaw), parent=g)
            cyl(f"Skirt_{k}", 0.2, 0.62, L(0, 0, zr - 0.68), col, r2=0.1, sy=0.34, seg=24, rot=(0, 0, yaw), parent=g, bevel=0.01)
            box(f"Sash_{k}", (0.21, 0.065, 0.035), L(0, 0, zr - 0.375), P["white"] if col != P["white"] else P["rose"], bevel=0.008, rot=(0, 0, yaw), parent=g)
            if dots:
                for j in range(11):
                    zz = zr - 0.45 - random.uniform(0, 0.5)
                    half = 0.1 + (zr - 0.37 - zz) / 0.62 * 0.13
                    sph(f"Dot_{k}{j}", 0.011, L(random.uniform(-half * 0.8, half * 0.8), -0.075 - (zr - 0.37 - zz) * 0.1, zz), P["white"],
                        scale=(1, 0.3, 1), sub=1, rot=(0, 0, yaw), parent=g)
        elif kind == "top":
            box(f"Blouse_{k}", (0.28, 0.07, 0.36), L(0, 0, zr - 0.27), col, bevel=0.03, rot=(0, 0, yaw), parent=g)
            for sx in (-1, 1):
                sph(f"Puff_{k}{sx:+d}", 0.075, L(sx * 0.155, 0, zr - 0.16), col, scale=(1, 0.6, 1), rot=(0, 0, yaw), parent=g)
                box(f"Sleeve_{k}{sx:+d}", (0.07, 0.055, 0.16), L(sx * 0.165, 0, zr - 0.29), col, bevel=0.02, rot=(0, sx * 0.08, yaw), parent=g)
            for j in range(3):
                sph(f"Button_{k}{j}", 0.008, L(0, -0.037, zr - 0.17 - j * 0.08), P["white"], sub=1, parent=g)
            box(f"Collar_{k}", (0.12, 0.072, 0.03), L(0, 0, zr - 0.105), P["white"], bevel=0.008, rot=(0, 0, yaw), parent=g)
        elif kind == "cardigan":
            box(f"Cardi_{k}", (0.32, 0.08, 0.52), L(0, 0, zr - 0.36), col, bevel=0.03, rot=(0, 0, yaw), parent=g)
            for sx in (-1, 1):
                box(f"CardiSleeve_{k}{sx:+d}", (0.075, 0.07, 0.5), L(sx * 0.19, 0, zr - 0.37), col, bevel=0.025, rot=(0, sx * 0.06, yaw), parent=g)
            for j in range(4):
                sph(f"CardiBtn_{k}{j}", 0.009, L(0, -0.042, zr - 0.18 - j * 0.1), P["gold"], sub=1, parent=g)
            box(f"Pocket_{k}", (0.08, 0.084, 0.07), L(0.08, 0, zr - 0.5), col, bevel=0.01, rot=(0, 0, yaw), parent=g)
        elif kind == "skirt":
            for sx in (-1, 1):
                box(f"Clip_{k}{sx:+d}", (0.02, 0.02, 0.035), L(sx * 0.12, 0, zr - 0.1), P["gold"], bevel=0.003, rot=(0, 0, yaw), parent=g)
            box(f"Waist_{k}", (0.3, 0.055, 0.045), L(0, 0, zr - 0.135), col, bevel=0.01, rot=(0, 0, yaw), parent=g)
            cyl(f"SkirtB_{k}", 0.27, 0.5, L(0, 0, zr - 0.41), col, r2=0.15, sy=0.34, seg=28, rot=(0, 0, yaw), parent=g, bevel=0.01)

    for k, (x, kind, col) in enumerate([(-2.58, "dress", P["rose"]), (-2.4, "top", P["lilac"]), (-2.22, "dress", P["black"]),
                                       (-2.04, "cardigan", P["ivory"]), (-1.86, "skirt", P["hot"]), (-1.68, "dress", P["sage"])]):
        garment(k, x, kind, col, dots=(k == 2))
    # shoes, hat box, sun hat on the shelf
    for k, x in enumerate((-2.62, -2.5)):
        box(f"HeelSole_{k}", (0.07, 0.2, 0.012), (x, rk_y - 0.02, 0.235), P["rose"], bevel=0.004, rot=(0.15, 0, 0), parent=g)
        cyl(f"Heel_{k}", 0.008, 0.07, (x, rk_y + 0.065, 0.255), P["gold"], seg=8, parent=g, bevel=0)
        sph(f"HeelToe_{k}", 0.04, (x, rk_y - 0.09, 0.24), P["rose"], scale=(0.9, 1.3, 0.5), parent=g)
        box(f"HeelStrap_{k}", (0.075, 0.015, 0.03), (x, rk_y + 0.02, 0.27), P["rose"], bevel=0.004, parent=g)
    for k, x in enumerate((-2.25, -2.12)):
        box(f"Sneaker_{k}", (0.09, 0.24, 0.07), (x, rk_y - 0.02, 0.25), P["white"], bevel=0.03, parent=g)
        box(f"SneakerSole_{k}", (0.095, 0.245, 0.02), (x, rk_y - 0.02, 0.222), P["petal"], bevel=0.008, parent=g)
    cyl("HatBox", 0.15, 0.22, (-1.72, rk_y, 0.325), P["petal"], seg=32, parent=g)
    cyl("HatBoxLid", 0.157, 0.045, (-1.72, rk_y, 0.44), P["rose"], seg=32, parent=g)
    cyl("SunHatBrim", 0.2, 0.012, (-1.72, rk_y, 0.47), "#EAD6B0", seg=32, parent=g, bevel=0.004)
    cyl("SunHatCrown", 0.085, 0.07, (-1.72, rk_y, 0.51), "#EAD6B0", r2=0.075, seg=24, parent=g)
    cyl("SunHatBand", 0.087, 0.02, (-1.72, rk_y, 0.49), P["rose"], seg=24, parent=g, bevel=0)
    bow("SunHatBow", (-1.72, rk_y - 0.088, 0.49), 0.05, P["rose"], parent=g)
    # leaning full-length mirror (shows outfit photos in the site)
    lean = empty("Lean_Mirror", (-2.86, 1.98, 0.02), parent=g, rot=(0, -0.1, 0))
    mx = -2.86
    box("LeanFrameL", (0.04, 0.035, 1.2), (mx, 1.98 - 0.27, 0.62), P["gold"], bevel=0.008, parent=lean)
    box("LeanFrameR", (0.04, 0.035, 1.2), (mx, 1.98 + 0.27, 0.62), P["gold"], bevel=0.008, parent=lean)
    box("LeanFrameB", (0.045, 0.58, 0.05), (mx, 1.98, 0.045), P["gold"], bevel=0.008, parent=lean)
    tube("LeanFrameArch", [(mx, 1.98 + 0.27 * math.cos(a), 1.22 + 0.27 * math.sin(a)) for a in [k / 20 * PI for k in range(21)]], 0.02, P["gold"],
         seg=6, parent=lean)
    prism("LeanBack", arch_pts(0.54, 1.18), 0.02, (mx - 0.03, 1.98, 0.04), P["trim"], rot=(PI / 2, 0, PI / 2), parent=lean)
    outline_plane("Mirror_Long", arch_pts(0.5, 1.17), (mx - 0.005, 1.98, 0.05), mat("#E8EEF3", name="m_mirror"), rot=(PI / 2, 0, PI / 2), parent=lean)

    # ---------------- vanity with Hollywood mirror (Mirror), left wall
    g = empty("Click_Mirror", (-2.75, -1.75, 1.0))
    yv = -1.75
    box("VanityTop", (0.5, 1.2, 0.04), (-2.75, yv, 0.76), P["trim"], bevel=0.01, parent=g)
    box("VanityApron", (0.46, 1.16, 0.12), (-2.75, yv, 0.68), P["trim"], bevel=0.008, parent=g)
    for s in (-1, 1):
        box(f"VanityDrawer_{s:+d}", (0.02, 0.5, 0.085), (-2.505, yv + s * 0.29, 0.68), P["rose2"], bevel=0.006, parent=g)
        sph(f"VanityKnob_{s:+d}", 0.014, (-2.49, yv + s * 0.29, 0.68), P["gold"], parent=g)
    for i, (dx, dy) in enumerate([(-0.2, -0.55), (0.2, -0.55), (-0.2, 0.55), (0.2, 0.55)]):
        cyl(f"VanityLeg_{i}", 0.02, 0.62, (-2.75 + dx, yv + dy, 0.31), P["gold"], r2=0.013, seg=12, parent=g)
    m_mirror = mat("#E8EEF3", name="m_mirror")
    outline_plane("Mirror_Vanity", arch_pts(0.74, 0.62), (-2.982, yv, 1.0), m_mirror, rot=(PI / 2, 0, PI / 2), parent=g)
    R = 0.41
    frame = [(-2.975, yv - R, 0.97), (-2.975, yv - R, 1.62)] + \
            [(-2.975, yv + R * math.cos(a), 1.62 + R * math.sin(a)) for a in [PI - k / 20 * PI for k in range(1, 20)]] + \
            [(-2.975, yv + R, 1.62), (-2.975, yv + R, 0.97)]
    tube("VanityFrame", frame, 0.034, P["trim"], seg=8, parent=g)
    box("VanityFrameB", (0.06, 0.86, 0.05), (-2.975, yv, 0.97), P["trim"], bevel=0.01, parent=g)
    m_vbulb = mat("#FFF0D8", emit=5, name="m_vbulb")
    bulbs = [(yv + s * R, z) for s in (-1, 1) for z in (1.08, 1.3, 1.52)] + \
            [(yv + R * math.cos(a), 1.62 + R * math.sin(a)) for a in (5 * PI / 6, 2 * PI / 3, PI / 2, PI / 3, PI / 6)]
    for k, (y, z) in enumerate(bulbs):
        sph(f"VBulb_{k:02d}", 0.028, (-2.94, y, z), "#FFFFFF", sub=2, parent=g, m=m_vbulb)
    zt = 0.78
    cyl("Perfume_0", 0.03, 0.09, (-2.86, yv - 0.36, zt + 0.045), P["rose2"], parent=g)
    cyl("PerfumeCap_0", 0.012, 0.03, (-2.86, yv - 0.36, zt + 0.105), P["gold"], seg=12, parent=g)
    cyl("Perfume_1", 0.034, 0.075, (-2.88, yv - 0.25, zt + 0.0375), P["lilac"], seg=6, parent=g)
    cyl("PerfumeCap_1", 0.016, 0.025, (-2.88, yv - 0.25, zt + 0.088), P["gold"], seg=6, parent=g)
    sph("Perfume_2", 0.04, (-2.8, yv - 0.46, zt + 0.034), P["peach"], scale=(1, 1, 0.85), parent=g)
    cyl("PerfumeCap_2", 0.01, 0.03, (-2.8, yv - 0.46, zt + 0.08), P["gold"], seg=10, parent=g)
    for k in range(2):
        cyl(f"Lipstick_{k}", 0.009, 0.05, (-2.7, yv - 0.38 + k * 0.03, zt + 0.025), P["gold"], seg=10, parent=g)
        cyl(f"LipTip_{k}", 0.0075, 0.016, (-2.7, yv - 0.38 + k * 0.03, zt + 0.058), [P["red"], P["rose"]][k], seg=10, parent=g)
    cyl("BrushCup", 0.035, 0.08, (-2.88, yv + 0.36, zt + 0.04), P["petal"], parent=g)
    for k in range(4):
        a = k / 4 * 2 * PI
        tip = Vector((-2.88 + 0.03 * math.cos(a), yv + 0.36 + 0.03 * math.sin(a), zt + 0.2))
        tube(f"Brush_{k}", [(-2.88, yv + 0.36, zt + 0.02), tip], 0.004, P["dark"] if k % 2 else P["gold"], seg=5, parent=g)
        sph(f"BrushTip_{k}", 0.012, tip, P["peach"] if k % 2 else P["dark"], scale=(1, 1, 1.6), parent=g)
    box("JewelBox", (0.1, 0.14, 0.06), (-2.86, yv + 0.12, zt + 0.03), P["rose"], bevel=0.008, parent=g)
    box("JewelLid", (0.012, 0.14, 0.1), (-2.915, yv + 0.12, zt + 0.1), P["rose"], bevel=0.005, rot=(0, -0.25, 0), parent=g)
    box("JewelTrim", (0.102, 0.142, 0.008), (-2.86, yv + 0.12, zt + 0.062), P["gold"], bevel=0.002, parent=g)
    for k in range(9):
        a = k / 8 * PI
        sph(f"Pearl_{k}", 0.009, (-2.8 + 0.06 * math.sin(a), yv + 0.07 + 0.08 * math.cos(a) * 0.6, zt + 0.009), P["white"], sub=1, parent=g)
    cyl("BudVase", 0.02, 0.12, (-2.92, yv + 0.47, zt + 0.06), P["blush"], r2=0.012, parent=g)
    tube("RoseStem", [(-2.92, yv + 0.47, zt + 0.1), (-2.915, yv + 0.47, zt + 0.2)], 0.003, P["leaf2"], seg=4, parent=g)
    bloom("VanityRose", (-2.915, yv + 0.47, zt + 0.22), 0.025, P["red"], parent=g)
    tube("Headband", [(-2.66 + 0.075 * math.cos(a), yv + 0.04 + 0.075 * math.sin(a), zt + 0.01) for a in [k / 16 * PI for k in range(17)]],
         0.01, P["red"], seg=6, parent=g)
    cyl("HandMirror", 0.06, 0.012, (-2.63, yv - 0.17, zt + 0.006), P["rose"], seg=24, parent=g)
    box("HandMirrorGrip", (0.022, 0.1, 0.01), (-2.63, yv - 0.28, zt + 0.006), P["rose"], bevel=0.004, parent=g)
    cyl("RingDish", 0.035, 0.012, (-2.68, yv + 0.27, zt + 0.006), P["trim"], parent=g)
    torus("Ring", 0.012, 0.0025, (-2.68, yv + 0.27, zt + 0.016), P["gold"], parent=g, seg=(16, 5))
    cyl("Stool", 0.19, 0.14, (-2.3, yv, 0.42), P["rose2"], seg=32, parent=g, bevel=0.05)
    for i, (dx, dy) in enumerate([(-0.12, -0.12), (0.12, -0.12), (-0.12, 0.12), (0.12, 0.12)]):
        tube(f"StoolLeg_{i}", [(-2.3 + dx * 0.8, yv + dy * 0.8, 0.36), (-2.3 + dx * 1.15, yv + dy * 1.15, 0.0)], 0.011, P["gold"], seg=6, parent=g)

    # ---------------- ring light + phone (Booth), between vanity and window seat
    g = empty("Click_Booth", (-2.4, -0.6, 0.9))
    bx0, by0 = -2.4, -0.6
    for k in range(3):
        a = k / 3 * 2 * PI + 0.4
        tube(f"TripodLeg_{k}", [(bx0, by0, 0.72), (bx0 + 0.27 * math.cos(a), by0 + 0.27 * math.sin(a), 0.0)], 0.009, P["dark"], seg=6, parent=g)
    cyl("TripodPole", 0.011, 0.72, (bx0, by0, 1.08), P["dark"], seg=8, parent=g)
    rdir = Vector((1.0, -0.55, 0)).normalized()
    rrot = rdir.to_track_quat('Z', 'Y').to_euler()
    torus("RingLight", 0.19, 0.021, (bx0, by0, 1.62), "#FFF6FA", rot=rrot, parent=g, seg=(40, 8), m=mat("#FFF6FA", emit=4, name="m_ring"))
    torus("RingHousing", 0.19, 0.026, (bx0 - rdir.x * 0.012, by0 - rdir.y * 0.012, 1.62), P["white"], rot=rrot, parent=g, seg=(40, 8))
    box("RingArm", (0.02, 0.02, 0.22), (bx0, by0, 1.42 + 0.0), P["dark"], bevel=0.004, parent=g)
    prot = rdir.to_track_quat('-Y', 'Z').to_euler()
    box("Phone", (0.075, 0.01, 0.15), (bx0 + rdir.x * 0.01, by0 + rdir.y * 0.01, 1.62), P["rose"], bevel=0.008, rot=prot, parent=g)
    plane("Pic_Phone", 0.064, 0.13, (bx0 + rdir.x * 0.0162, by0 + rdir.y * 0.0162, 1.62), mat("#FBE3EA", name="m_pic"),
          rot=face_rot(prot), parent=g)
    box("PhoneClamp", (0.09, 0.014, 0.02), (bx0 + rdir.x * 0.004, by0 + rdir.y * 0.004, 1.54), P["dark"], bevel=0.004, rot=prot, parent=g)

    # ---------------- canopy bed (against the back wall)
    bx = 0.35
    for i, (dx, y) in enumerate([(-0.82, 2.85), (0.82, 2.85), (-0.82, 0.92), (0.82, 0.92)]):
        cyl(f"BedLeg_{i}", 0.025, 0.12, (bx + dx, y, 0.06), P["gold"], seg=10, r2=0.018)
    box("BedFrame", (1.76, 2.08, 0.22), (bx, 1.88, 0.23), P["trim"], bevel=0.03)
    box("Mattress", (1.68, 2.0, 0.2), (bx, 1.9, 0.44), P["white"], bevel=0.045)
    box("Duvet", (1.8, 1.55, 0.1), (bx, 1.6, 0.585), P["rose2"], bevel=0.045)
    for s in (-1, 1):
        box(f"DuvetSide_{s:+d}", (0.05, 1.55, 0.3), (bx + s * 0.905, 1.6, 0.47), P["rose2"], bevel=0.022)
    box("DuvetFoot", (1.8, 0.05, 0.3), (bx, 0.835, 0.47), P["rose2"], bevel=0.022)
    box("SheetFold", (1.82, 0.3, 0.12), (bx, 2.28, 0.6), "#FFF8FA", bevel=0.05)
    box("Throw", (1.84, 0.42, 0.04), (bx, 1.08, 0.648), P["sage"], bevel=0.015)
    for s in (-1, 1):
        box(f"ThrowSide_{s:+d}", (0.04, 0.42, 0.25), (bx + s * 0.925, 1.08, 0.53), P["sage"], bevel=0.012)
    for s, col in ((-1, P["white"]), (1, P["white"])):
        sph(f"Pillow_{s:+d}", 0.3, (bx + s * 0.4, 2.74, 0.75), col, scale=(1.0, 0.4, 0.55), rot=(-0.3, 0, 0))
    sph("PillowPink", 0.24, (bx - 0.36, 2.55, 0.73), P["petal"], scale=(1.0, 0.4, 0.6), rot=(-0.25, 0, 0.08))
    sph("PillowLilac", 0.24, (bx + 0.38, 2.55, 0.73), P["lilac"], scale=(1.0, 0.4, 0.6), rot=(-0.25, 0, -0.08))
    prism("PillowHeart", heart_pts(0.34), 0.1, (bx, 2.44, 0.69), P["rose"], rot=(PI / 2 - 0.3, 0, 0), bevel=0.035)
    # plush bunny
    bnx, bny = bx + 0.58, 2.25
    sph("BunnyBody", 0.1, (bnx, bny, 0.71), "#FFF6F8", scale=(1, 0.9, 1.1))
    sph("BunnyHead", 0.075, (bnx, bny - 0.01, 0.85), "#FFF6F8")
    for s in (-1, 1):
        sph(f"BunnyEar_{s:+d}", 0.06, (bnx + s * 0.035, bny, 0.96), "#FFF6F8", scale=(0.35, 0.25, 1), rot=(0, s * 0.25, 0))
        sph(f"BunnyEarIn_{s:+d}", 0.045, (bnx + s * 0.035, bny - 0.012, 0.955), P["rose2"], scale=(0.25, 0.15, 0.9), rot=(0, s * 0.25, 0))
        sph(f"BunnyEye_{s:+d}", 0.009, (bnx + s * 0.028, bny - 0.075, 0.86), P["dark"], sub=1)
        sph(f"BunnyFoot_{s:+d}", 0.04, (bnx + s * 0.06, bny - 0.08, 0.64), "#FFF6F8", scale=(0.9, 1.2, 0.6))
    sph("BunnyNose", 0.008, (bnx, bny - 0.082, 0.843), P["rose"], sub=1)
    bow("BunnyBow", (bnx, bny - 0.085, 0.78), 0.05, P["rose"])
    # scalloped channel headboard
    for k, h in enumerate((1.22, 1.36, 1.46, 1.36, 1.22)):
        box(f"Headboard_{k}", (0.345, 0.12, h - 0.28), (bx - 0.72 + k * 0.36, 2.93, 0.28 + (h - 0.28) / 2), P["rose"], bevel=0.07)
    # slippers at the bed foot
    for s in (-1, 1):
        box(f"Slipper_{s:+d}", (0.09, 0.22, 0.05), (bx - 0.25 + s * 0.07, 0.62, 0.07), P["petal"], bevel=0.024, rot=(0, 0, 0.15 + s * 0.08))
        sph(f"SlipperPuff_{s:+d}", 0.035, (bx - 0.25 + s * 0.07 - 0.01, 0.55, 0.1), P["white"], sub=2)

    # letter on the bed (Letter)
    g = empty("Click_Letter", (bx + 0.12, 1.55, 0.64))
    pv = empty("Anim_Letter", (bx + 0.12, 1.55, 0.641), parent=g)
    yaw = 0.25
    box("Envelope", (0.24, 0.16, 0.006), (bx + 0.12, 1.55, 0.643), "#FFF8EE", bevel=0.002, rot=(0, 0, yaw), parent=pv)
    prism("EnvelopeFlap", [(-0.12, 0.08), (0.0, -0.015), (0.12, 0.08)], 0.002, (bx + 0.12, 1.55, 0.6465), "#F6E0D2", rot=(0, 0, yaw), parent=pv)
    prism("WaxSeal", heart_pts(0.045), 0.007, (bx + 0.12, 1.55 - 0.003, 0.648), P["red"], rot=(0, 0, yaw), bevel=0.002, parent=pv)
    tube("LetterRoseStem", [(bx - 0.06, 1.44, 0.645), (bx + 0.04, 1.4, 0.645), (bx + 0.16, 1.37, 0.646)], 0.004, P["leaf2"], seg=5, parent=g)
    bloom("LetterRose", (bx - 0.07, 1.445, 0.67), 0.033, P["red"], parent=g)
    sph("LetterRoseLeaf", 0.025, (bx + 0.03, 1.375, 0.648), P["leaf"], scale=(1, 0.5, 0.2), rot=(0, 0, -0.4), parent=g)

    # canopy crown + sheer drapes
    cz, cr = 2.88, 0.42
    tube("CanopyCrown", [(bx + cr * math.cos(a), 3.0 + cr * math.sin(a), cz) for a in [PI + k / 24 * PI for k in range(25)]], 0.022, P["gold"], seg=8)
    box("CanopyMount", (0.12, 0.02, 0.16), (bx, 2.99, cz), P["gold"], bevel=0.006)
    sph("CanopyFinial", 0.03, (bx, 2.58, cz + 0.03), P["gold"])
    bow("CanopyBow", (bx, 2.565, cz - 0.02), 0.1, P["rose"])

    def drape(side):
        def fn(u, v):
            a = PI + u * PI / 2 if side < 0 else 2 * PI - u * PI / 2
            top = Vector((bx + cr * math.cos(a), 3.0 + cr * math.sin(a), cz))
            bot = Vector((bx + side * 0.97, 2.98 - u * 0.5, 0.02))
            s = v ** 0.9
            p = bot.lerp(top, s)
            p.x += side * (0.09 * math.sin(PI * v) + 0.025 * math.sin(u * 24 + v * 2.0) * (1 - 0.55 * v))
            p.y -= 0.05 * math.sin(PI * v) * u
            return p
        return fn
    grid("Sheer_CanopyL", 18, 26, drape(-1), m_sheer)
    grid("Sheer_CanopyR", 18, 26, drape(1), m_sheer)

    # ---------------- polaroid garland with fairy lights (Moments), above the headboard
    g = empty("Click_Moments", (bx, 2.95, 2.2))
    m_pic = mat("#FBE3EA", name="m_pic")
    strings = [(-0.42, 1.12, 2.5, 0.2, (0.12, 0.31, 0.5, 0.69, 0.88)), (-0.38, 1.08, 2.15, 0.18, (0.1, 0.3, 0.5, 0.7, 0.9))]
    n = 0
    for si, (xa, xb, ze, sag, fr) in enumerate(strings):
        xm, half = (xa + xb) / 2, (xb - xa) / 2

        def zf(x):
            return ze - sag * (1 - ((x - xm) / half) ** 2)
        tube(f"Twine_{si}", [(xa + (xb - xa) * k / 30, 2.955, zf(xa + (xb - xa) * k / 30)) for k in range(31)], 0.0028, "#9A7B68", seg=5, parent=g)
        for k in range(14):
            x = xa + (xb - xa) * (k + 0.5) / 14
            sph(f"Bulb_G{si}{k:02d}", 0.014, (x, 2.945, zf(x) - 0.012), "#FFFFFF", sub=1, parent=g, m=m_bulb)
        for f in fr:
            n += 1
            x = xa + (xb - xa) * f + random.uniform(-0.015, 0.015)
            t = random.uniform(-0.13, 0.13)
            zc = zf(x) - 0.098
            box(f"Polaroid_{n:02d}", (0.14, 0.004, 0.17), (x, 2.952, zc), P["white"], bevel=0.001, rot=(0, t, 0), parent=g)
            plane(f"Pic_M{n:02d}", 0.118, 0.118, (x + 0.016 * math.sin(t), 2.9495, zc + 0.016 * math.cos(t)), m_pic, rot=(PI / 2, t, 0), parent=g)
            box(f"Clip_{n:02d}", (0.012, 0.012, 0.032), (x + 0.085 * math.sin(t), 2.948, zc + 0.085 * math.cos(t)), P["wood"], bevel=0.002,
                rot=(0, t, 0), parent=g)

    # ---------------- nightstand right: jar of paper stars (Reasons) + photo frame
    nx, ny = 1.62, 2.75
    box("NightR", (0.44, 0.38, 0.5), (nx, ny, 0.29), P["trim"], bevel=0.015)
    for k, z in enumerate((0.42, 0.2)):
        box(f"NightRDrawer_{k}", (0.38, 0.02, 0.17), (nx, ny - 0.195, z), P["rose2"], bevel=0.006)
        sph(f"NightRKnob_{k}", 0.014, (nx, ny - 0.21, z), P["gold"])
    g = empty("Click_Reasons", (nx - 0.07, ny - 0.03, 0.64))
    jx, jy = nx - 0.07, ny - 0.03
    cyl("Glass_Jar", 0.075, 0.2, (jx, jy, 0.64), "#FFFFFF", seg=32, parent=g, bevel=0.012, m=mat("#FFFFFF", name="m_glass"))
    cyl("Glass_JarNeck", 0.062, 0.03, (jx, jy, 0.755), "#FFFFFF", seg=32, parent=g, bevel=0.004, m=mat("#FFFFFF", name="m_glass"))
    cyl("JarCork", 0.058, 0.04, (jx, jy, 0.787), P["wood"], seg=24, r2=0.062, parent=g)
    torus("JarRibbon", 0.063, 0.006, (jx, jy, 0.757), P["rose"], parent=g, seg=(28, 6))
    bow("JarBow", (jx, jy - 0.066, 0.757), 0.045, P["rose"], parent=g)
    box("JarTag", (0.045, 0.003, 0.055), (jx + 0.03, jy - 0.07, 0.715), P["cream"], bevel=0.001, rot=(0.1, 0, -0.2), parent=g)
    star_cols = [P["petal"], "#FFE59E", P["lilac"], "#BFE3D0", P["white"], P["rose2"], P["peach"]]
    for k in range(34):
        a, rr = random.uniform(0, 2 * PI), 0.052 * math.sqrt(random.random())
        prism(f"Star_{k:02d}", star_pts(0.017), 0.011, (jx + rr * math.cos(a), jy + rr * math.sin(a), 0.548 + random.uniform(0, 0.15)),
              star_cols[k % len(star_cols)], rot=(random.uniform(0, PI), random.uniform(0, PI), random.uniform(0, PI)), bevel=0.003, parent=g)
    for k in range(3):
        prism(f"StarOut_{k}", star_pts(0.02), 0.012, (nx + 0.07 + k * 0.04, ny - 0.13 + k * 0.03, 0.546), star_cols[k], rot=(0, 0, k), bevel=0.003, parent=g)
    fr_rot = (-0.12, 0, -0.35)
    box("FrameR", (0.13, 0.016, 0.17), (nx + 0.13, ny + 0.06, 0.63), P["gold"], bevel=0.004, rot=fr_rot)
    off = Euler(fr_rot).to_matrix() @ Vector((0, -0.0095, 0.0))
    plane("Pic_F01", 0.1, 0.135, Vector((nx + 0.13, ny + 0.06, 0.63)) + off, m_pic, rot=face_rot(fr_rot))
    box("FrameRStand", (0.03, 0.06, 0.12), (nx + 0.14, ny + 0.1, 0.6), P["gold"], bevel=0.003, rot=(0.35, 0, -0.35))

    # ---------------- nightstand left: mushroom lamp + music box
    lx, ly = -1.0, 2.75
    box("NightL", (0.44, 0.38, 0.5), (lx, ly, 0.29), P["trim"], bevel=0.015)
    for k, z in enumerate((0.42, 0.2)):
        box(f"NightLDrawer_{k}", (0.38, 0.02, 0.17), (lx, ly - 0.195, z), P["lilac"], bevel=0.006)
        sph(f"NightLKnob_{k}", 0.014, (lx, ly - 0.21, z), P["gold"])
    cyl("MushStem", 0.03, 0.2, (lx - 0.08, ly + 0.04, 0.64), P["cream"], r2=0.026, seg=16)
    sph("MushCap", 0.12, (lx - 0.08, ly + 0.04, 0.75), "#FFC9D9", scale=(1, 1, 0.58), sub=3, m=mat("#FFC9D9", emit=1.5, name="m_lampcap"))
    for k in range(7):
        a = k / 7 * 2 * PI
        sph(f"MushDot_{k}", 0.014, (lx - 0.08 + 0.07 * math.cos(a), ly + 0.04 + 0.07 * math.sin(a), 0.785), P["white"], scale=(1, 1, 0.5), sub=1)
    box("BookL_0", (0.18, 0.13, 0.03), (lx - 0.07, ly - 0.08, 0.555), P["mauve"], bevel=0.004, rot=(0, 0, 0.2))
    box("BookL_1", (0.16, 0.12, 0.025), (lx - 0.07, ly - 0.08, 0.582), P["sage"], bevel=0.004, rot=(0, 0, -0.1))
    g = empty("Click_Music", (lx + 0.11, ly - 0.06, 0.6))
    box("MusicBox", (0.13, 0.095, 0.065), (lx + 0.11, ly - 0.06, 0.573), P["lilac"], bevel=0.006, parent=g)
    box("MusicBoxTrim", (0.132, 0.097, 0.008), (lx + 0.11, ly - 0.06, 0.6), P["gold"], bevel=0.002, parent=g)
    box("MusicBoxLid", (0.13, 0.008, 0.095), (lx + 0.11, ly - 0.01, 0.65), P["lilac"], bevel=0.004, rot=(-0.3, 0, 0), parent=g)
    pv = empty("Anim_MusicBox", (lx + 0.11, ly - 0.065, 0.61), parent=g)
    cyl("MusicPin", 0.003, 0.03, (lx + 0.11, ly - 0.065, 0.62), P["gold"], seg=6, parent=pv, bevel=0)
    prism("MusicHeart", heart_pts(0.045), 0.008, (lx + 0.11, ly - 0.061, 0.635), P["rose"], rot=(PI / 2, 0, 0), bevel=0.002, parent=pv)

    # floral wreath with a round photo, back wall above the right nightstand
    wx, wz = 1.95, 2.15
    torus("Wreath", 0.26, 0.032, (wx, 2.965, wz), P["leaf2"], rot=(PI / 2, 0, 0), seg=(36, 8))
    for k in range(22):
        a = k / 22 * 2 * PI
        sph(f"WreathLeaf_{k}", 0.045, (wx + 0.26 * math.cos(a), 2.95, wz + 0.26 * math.sin(a)), P["leaf"] if k % 2 else P["sage"],
            scale=(1, 0.35, 0.5), rot=(0, -a + random.uniform(-0.4, 0.4), 0))
    for k in range(9):
        a = k / 9 * 2 * PI + 0.2
        bloom(f"WreathFlower_{k}", (wx + 0.27 * math.cos(a), 2.935, wz + 0.27 * math.sin(a)), 0.026, [P["rose2"], P["white"], P["lilac"]][k % 3])
    bow("WreathBow", (wx, 2.93, wz - 0.27), 0.08, P["rose"])
    cyl("WreathFrame", 0.17, 0.016, (wx, 2.98, wz), P["trim"], seg=40, rot=(PI / 2, 0, 0))
    outline_plane("Pic_F02", disc_pts(0.155), (wx, 2.971, wz), m_pic, rot=(PI / 2, 0, 0))

    # ---------------- corner plant (sways), back-right
    pv = empty("Anim_Plant", (2.55, 2.5, 0))
    cyl("PlantPot", 0.16, 0.42, (2.55, 2.5, 0.21), "#F3ECE4", r2=0.2, seg=28, parent=pv)
    cyl("PlantSoil", 0.19, 0.02, (2.55, 2.5, 0.42), P["dark"], bevel=0, parent=pv)
    for k in range(9):
        a = k / 9 * 2 * PI + 0.3
        h = 0.95 + 0.4 * ((k * 37) % 5) / 4
        tip = Vector((2.55 + math.cos(a) * 0.36, 2.5 + math.sin(a) * 0.36, h))
        tube(f"Stem_{k}", [(2.55 + math.cos(a) * 0.03, 2.5 + math.sin(a) * 0.03, 0.42), tip - Vector((math.cos(a), math.sin(a), 0)) * 0.12],
             0.009, P["leaf2"], seg=5, parent=pv)
        sph(f"Leaf_{k}", 0.2, tip, P["leaf"] if k % 2 else P["leaf2"], scale=(1, 0.55, 0.16), sub=2, parent=pv,
            rot=(0.35 * math.sin(a), -0.45 * math.cos(a), a))

    # ---------------- hanging planter (sways), front-left wall
    pv = empty("Anim_Hang", (-2.62, -2.68, 2.7))
    box("HangBracket", (0.42, 0.025, 0.025), (-2.8, -2.68, 2.7), P["gold"], bevel=0.006)
    sph("HangPot", 0.12, (-2.62, -2.68, 2.0), P["trim"], scale=(1, 1, 0.8), parent=pv)
    cyl("HangPotRim", 0.1, 0.03, (-2.62, -2.68, 2.08), P["trim"], seg=20, parent=pv)
    for k in range(3):
        a = k / 3 * 2 * PI
        tube(f"HangRope_{k}", [(-2.62, -2.68, 2.69), (-2.62 + 0.1 * math.cos(a), -2.68 + 0.1 * math.sin(a), 2.08)], 0.0035, "#E9D9C3", seg=4, parent=pv)
    for k in range(4):
        a = k / 4 * 2 * PI + 0.4
        x0v, y0v = -2.62 + 0.11 * math.cos(a), -2.68 + 0.11 * math.sin(a)
        for j in range(7):
            sph(f"Vine_{k}{j}", 0.03, (x0v + 0.01 * math.sin(j), y0v, 2.05 - j * 0.08), P["leaf"] if (j + k) % 2 else P["leaf2"],
                scale=(1, 0.5, 0.6), sub=1, parent=pv, rot=(0, 0, a + j))
    for k in range(5):
        a = k / 5 * 2 * PI
        sph(f"HangLeafTop_{k}", 0.06, (-2.62 + 0.06 * math.cos(a), -2.68 + 0.06 * math.sin(a), 2.13), P["leaf"], scale=(1, 0.5, 0.5),
            parent=pv, rot=(0, 0.6, a))

    # ---------------- rug, tea table, floor cushions
    rx, ry = 0.35, -0.4
    m_rug = mat("#FBE6EE", rough=1.0, name="m_rug")
    cyl("Rug", 1.45, 0.02, (rx, ry, 0.03), "#FBE6EE", seg=72, bevel=0.008, m=m_rug)
    for k in range(22):
        a = k / 22 * 2 * PI
        cyl(f"RugScallop_{k:02d}", 0.17, 0.018, (rx + 1.42 * math.cos(a), ry + 1.42 * math.sin(a), 0.029), "#FBE6EE", seg=20, bevel=0.007, m=m_rug)
    cyl("RugRing", 1.12, 0.004, (rx, ry, 0.042), P["rose2"], seg=72, bevel=0)
    cyl("RugInner", 1.06, 0.006, (rx, ry, 0.043), "#FBE6EE", seg=72, bevel=0, m=m_rug)
    for k in range(8):
        a = k / 8 * 2 * PI
        prism(f"RugHeart_{k}", heart_pts(0.12), 0.004, (rx + 0.72 * math.cos(a), ry + 0.72 * math.sin(a), 0.045), P["petal"], rot=(0, 0, a - PI / 2))
    # ---------------- Tea for Two: round tea table + a shell armchair to sit in (Click_Tea)
    tx, ty = 0.7, -0.75
    g = empty("Click_Tea", (tx, ty, 0))
    cyl("TeaTable", 0.36, 0.035, (tx, ty, 0.3), P["trim"], seg=40, bevel=0.01, parent=g)
    torus("TeaTableRim", 0.36, 0.008, (tx, ty, 0.3), P["gold"], seg=(48, 6), parent=g)
    for k in range(3):
        a = k / 3 * 2 * PI + 0.5
        tube(f"TeaLeg_{k}", [(tx + 0.22 * math.cos(a), ty + 0.22 * math.sin(a), 0.29), (tx + 0.28 * math.cos(a), ty + 0.28 * math.sin(a), 0.02)],
             0.013, P["gold"], seg=6, parent=g)
    zt = 0.318
    cups = [(tx + 0.12, ty + 0.12), (tx + 0.14, ty - 0.1)]   # cup 1 is hers: nearest the armchair
    for k, (cx, cy) in enumerate(cups):
        cyl(f"Saucer_{k}", 0.055, 0.008, (cx, cy, zt + 0.004), P["rose2"], seg=24, parent=g)
        cyl(f"Teacup_{k}", 0.034, 0.042, (cx, cy, zt + 0.029), P["trim"], r2=0.042, seg=24, parent=g)
        cyl(f"Tea_{k}", 0.038, 0.004, (cx, cy, zt + 0.047), P["tea"], seg=24, bevel=0, parent=g)
        torus(f"TeacupHandle_{k}", 0.016, 0.005, (cx + 0.045, cy, zt + 0.03), P["trim"], rot=(PI / 2, 0, 0), seg=(12, 5), parent=g)
    # teapot on a pivot at the foot of its spout, spout aimed at her cup (main.js tilts it to pour)
    pcx, pcy = tx - 0.1, ty + 0.05
    sd = Vector((cups[1][0] - pcx, cups[1][1] - pcy, 0)).normalized()
    yaw_t = math.atan2(sd.y, sd.x)

    def tp(dx, dy, dz):   # teapot-local (x along the spout) -> world
        return (pcx + dx * sd.x - dy * sd.y, pcy + dx * sd.y + dy * sd.x, zt + dz)
    pv = empty("Anim_Teapot", tp(0.075, 0, 0.004), parent=g)
    sph("Teapot", 0.08, tp(0, 0, 0.065), P["petal"], scale=(1, 1, 0.85), sub=3, parent=pv)
    cyl("TeapotLid", 0.04, 0.02, tp(0, 0, 0.135), P["petal"], seg=20, parent=pv)
    sph("TeapotKnob", 0.014, tp(0, 0, 0.152), P["gold"], parent=pv)
    tube("TeapotSpout", [tp(0.07, 0, 0.06), tp(0.11, 0, 0.09), tp(0.13, 0, 0.12)], 0.011, P["petal"], seg=8, parent=pv)
    torus("TeapotHandle", 0.04, 0.009, tp(-0.08, 0, 0.07), P["petal"], rot=(PI / 2, 0, yaw_t), seg=(16, 6), parent=pv)
    bloom("TeapotFlower", tp(0, -0.08, 0.08), 0.014, P["rose"], parent=pv)
    cyl("CakeStand", 0.075, 0.01, (tx - 0.12, ty - 0.18, zt + 0.045), P["trim"], seg=28, parent=g)
    cyl("CakeStandFoot", 0.02, 0.04, (tx - 0.12, ty - 0.18, zt + 0.02), P["trim"], seg=12, parent=g)
    cyl("Cake", 0.058, 0.06, (tx - 0.12, ty - 0.18, zt + 0.08), "#FFF5EE", seg=28, parent=g)
    cyl("CakeCream", 0.06, 0.012, (tx - 0.12, ty - 0.18, zt + 0.115), P["rose2"], seg=28, parent=g)
    for k in range(5):
        a = k / 5 * 2 * PI
        sph(f"Strawberry_{k}", 0.013, (tx - 0.12 + 0.035 * math.cos(a), ty - 0.18 + 0.035 * math.sin(a), zt + 0.128), P["red"],
            scale=(1, 1, 1.2), parent=g)
    # scallop-shell armchair in dusty-rose velvet, front-right of the table and facing it. Off the home
    # camera's line to the table so it never hides the tea set; the seated view looks toward the window.
    fdir = Vector((-0.978, 0.208, 0))                       # chair front -> table
    ch = Vector((tx, ty, 0)) - fdir * 0.88                  # chair centre on the floor
    cyaw = math.atan2(fdir.x, -fdir.y)                      # local -Y (front) -> fdir

    def cl(lx, ly, lz):   # chair-local -> world
        return (ch.x + lx * math.cos(cyaw) - ly * math.sin(cyaw), ch.y + lx * math.sin(cyaw) + ly * math.cos(cyaw), lz)
    m_vel = mat("#E8A3B8", rough=0.95, name="m_velvet")
    m_vel2 = mat("#F5C6D2", rough=0.95, name="m_velvet2")
    for k, (sx, sy) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1)]):
        cyl(f"ChairLeg_{k}", 0.011, 0.19, cl(sx * 0.22, sy * 0.17, 0.095), P["gold"], r2=0.02, seg=10, parent=g,
            rot=(sy * 0.12, -sx * 0.12, cyaw))                   # feet splay outward
    cyl("ChairBase", 0.34, 0.13, cl(0, 0.02, 0.255), "#E8A3B8", seg=40, sy=0.86, bevel=0.04, parent=g, rot=(0, 0, cyaw), m=m_vel)
    cyl("ChairTrim", 0.345, 0.014, cl(0, 0.02, 0.195), P["gold"], seg=40, sy=0.86, bevel=0.004, parent=g, rot=(0, 0, cyaw))
    cyl("ChairCushion", 0.31, 0.09, cl(0, -0.02, 0.36), "#F5C6D2", seg=40, sy=0.8, bevel=0.035, parent=g, rot=(0, 0, cyaw), m=m_vel2)
    for k in range(9):                                       # channel-tufted shell back: 9 ribs fanned round the seat
        phi = math.radians(-100 + 25 * k)
        top = 0.58 + 0.4 * max(0.0, math.cos(phi * 0.9)) ** 1.5
        hh = (top - 0.3) / 2
        sph(f"ChairRib_{k}", 1.0, cl(0.27 * math.sin(phi), 0.27 * math.cos(phi) + 0.02, 0.3 + hh), "#E8A3B8",
            scale=(0.078, 0.05, hh), sub=3, parent=g, rot=(-0.2, 0, cyaw - phi), m=m_vel)
    bow("ChairBow", cl(0, 0.42, 0.88), 0.09, P["petal"], parent=g, yaw=cyaw)
    sph("ChairPillow", 0.11, cl(0.1, 0.13, 0.5), P["lilac"], scale=(1, 0.45, 0.85), sub=3, parent=g, rot=(-0.3, 0, cyaw + 0.25))
    # where the seated camera's eye is and what it looks at (read by main.js; empties carry no geometry)
    empty("Seat_Eye", cl(0, 0.06, 1.05))
    empty("Seat_Look", (tx + fdir.x * 0.9, ty + fdir.y * 0.9, 0.40))   # past the table: tea set low, room above
    prism("FloorHeart", heart_pts(0.56), 0.13, (-0.55, -1.3, 0.046), P["rose"], rot=(0, 0, 0.45), bevel=0.05)
    cyl("Pouf", 0.24, 0.3, (1.6, -0.15, 0.17), P["sage"], seg=32, bevel=0.07)
    for k in range(12):
        a = k / 12 * 2 * PI
        box(f"PoufRib_{k}", (0.012, 0.012, 0.22), (1.6 + 0.243 * math.cos(a), -0.15 + 0.243 * math.sin(a), 0.17), "#A3BE98", bevel=0.004, rot=(0, 0, a))
    # wicker flower basket, front-right floor (kept low so it never hides the bed)
    fbx, fby = 2.05, -2.05
    cyl("Basket", 0.17, 0.2, (fbx, fby, 0.12), "#D9B68A", r2=0.2, seg=28, bevel=0.01)
    for k in range(5):
        torus(f"BasketWeave_{k}", 0.172 + k * 0.007, 0.006, (fbx, fby, 0.04 + k * 0.042), "#C9A271", seg=(32, 5))
    tube("BasketHandle", [(fbx - 0.19 * math.cos(a), fby - 0.19 * math.sin(a) * 0.15, 0.22 + 0.22 * math.sin(a)) for a in [k / 16 * PI for k in range(17)]],
         0.01, "#C9A271", seg=6)
    for k in range(9):
        a, rr = k / 9 * 2 * PI, 0.1 if k % 2 else 0.05
        bloom(f"BasketBloom_{k}", (fbx + rr * math.cos(a), fby + rr * math.sin(a), 0.25 + random.uniform(0, 0.05)), 0.042,
              [P["rose2"], P["white"], P["blos3"], P["lilac"]][k % 4])
    for k in range(6):
        a = k / 6 * 2 * PI + 0.3
        sph(f"BasketLeaf_{k}", 0.05, (fbx + 0.15 * math.cos(a), fby + 0.15 * math.sin(a), 0.24), P["leaf"], scale=(1, 0.45, 0.2), rot=(0, 0.3, a))
    for k in range(12):
        sph(f"FloorPetal_{k}", 0.025, (random.uniform(-2.3, -0.9), random.uniform(-0.2, 1.7), 0.024), [P["blos1"], P["blos2"], P["white"]][k % 3],
            scale=(1, 0.65, 0.15), sub=1, rot=(0, 0, random.uniform(0, PI)))

    # ---------------- travel suitcases + instant camera (Trips), right side of the room by the bed
    # Everything sits in a local frame (x along the cases, -y = front) turned by syaw. No random() here, so the
    # rest of the room is unchanged. Tag_0..2 are luggage tags the site labels per trip (not baked).
    sx0, sy0, syaw = 2.33, 1.05, -0.28
    g = empty("Click_Trips", (sx0, sy0, 0.25))

    def tl(x, y, z, yaw=syaw, ox=sx0, oy=sy0):   # local -> world position
        v = Matrix.Rotation(yaw, 3, 'Z') @ Vector((x, y, 0))
        return (ox + v.x, oy + v.y, z)

    def tr(e=(0, 0, 0), yaw=syaw):   # local euler -> world euler
        return (Matrix.Rotation(yaw, 3, 'Z') @ Euler(e).to_matrix()).to_euler()

    def case(pfx, L, D, H, z0, col, strap_col, yaw, ox, oy, straps):
        zc, zs = z0 + H / 2, z0 + H * 0.72

        def at(x, y, z):
            return tl(x, y, z, yaw, ox, oy)
        R = tr((0, 0, 0), yaw)
        box(f"{pfx}Body", (L, D, H), at(0, 0, zc), col, bevel=0.03, rot=R, parent=g)
        box(f"{pfx}Seam", (L + 0.008, D + 0.008, 0.012), at(0, 0, zs), P["ivory"], bevel=0.005, rot=R, parent=g)
        for k, x in enumerate(straps):
            box(f"{pfx}StrapTop_{k}", (0.045, D + 0.012, 0.006), at(x, 0, z0 + H + 0.003), strap_col, bevel=0.002, rot=R, parent=g)
            for sgn, nm in ((-1, "F"), (1, "B")):
                box(f"{pfx}Strap{nm}_{k}", (0.045, 0.006, H + 0.012), at(x, sgn * (D / 2 + 0.003), zc), strap_col, bevel=0.002, rot=R, parent=g)
            box(f"{pfx}Buckle_{k}", (0.052, 0.01, 0.036), at(x, -D / 2 - 0.007, zs), P["gold"], bevel=0.003, rot=R, parent=g)
        for i, (cx, cy, cz) in enumerate([(a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (0, 1)]):
            sph(f"{pfx}Corner_{i}", 0.021, at(cx * (L / 2 - 0.01), cy * (D / 2 - 0.01), z0 + 0.012 + cz * (H - 0.024)), P["gold"],
                scale=(1, 1, 0.9), sub=2, parent=g)
        for k, x in enumerate((-L * 0.42, L * 0.42)):
            box(f"{pfx}Latch_{k}", (0.03, 0.012, 0.03), at(x, -D / 2 - 0.006, zs), P["gold"], bevel=0.003, rot=R, parent=g)
        # handle on the lid, hanging flat against the front face
        zm, yf = z0 + H * 0.86, -D / 2 - 0.012
        tube(f"{pfx}Handle", [at(-0.075, yf, zm), at(-0.062, yf, zm - 0.033), at(0.062, yf, zm - 0.033), at(0.075, yf, zm)],
             0.0065, strap_col, seg=6, parent=g)
        for k, x in enumerate((-0.075, 0.075)):
            box(f"{pfx}HandleMount_{k}", (0.022, 0.012, 0.02), at(x, -D / 2 - 0.006, zm), P["gold"], bevel=0.003, rot=R, parent=g)
        return zm - 0.033, yf

    # big dusty-rose case on the floor, a cream one on top
    BL, BD, BH = 0.66, 0.44, 0.21
    hz, hy = case("SuitBig", BL, BD, BH, 0.02, "#DE9AAE", "#B98D6C", syaw, sx0, sy0, (-BL * 0.3, BL * 0.3))
    syaw2 = syaw + 0.14
    so = tl(0.03, 0.03, 0)
    SL, SD, SH, sz0 = 0.48, 0.33, 0.15, 0.236
    case("SuitSmall", SL, SD, SH, sz0, "#F6E8D7", P["rose"], syaw2, so[0], so[1], (-SL * 0.32,))

    def ts(x, y, z):   # small-case local -> world
        return tl(x, y, z, syaw2, so[0], so[1])

    # stickers: a heart on the big case, a star on the small one
    prism("SuitSticker_Heart", heart_pts(0.034), 0.003, tl(0.12, -BD / 2 - 0.0035, 0.085), P["hot"], rot=tr((PI / 2, 0, 0.15)), parent=g)
    prism("SuitSticker_Star", star_pts(0.024), 0.003, ts(0.12, -SD / 2 - 0.0035, sz0 + 0.07), "#FFE59E", rot=tr((PI / 2, 0, 0.3), syaw2), parent=g)
    cyl("SuitSticker_Dot", 0.026, 0.003, tl(-0.12, -BD / 2 - 0.0035, 0.075), P["lilac"], seg=24, rot=tr((PI / 2, 0, 0)), bevel=0, parent=g)

    # lilac instant camera standing on the small case
    ctop = sz0 + SH
    cyaw = syaw2 - 0.3
    cc = ts(-0.02, -0.01, 0)
    CW, CD, CH = 0.12, 0.075, 0.14

    def tc(x, y, z):   # camera local -> world
        return tl(x, y, z, cyaw, cc[0], cc[1])
    Rc = tr((0, 0, 0), cyaw)
    box("CamBody", (CW, CD, CH), tc(0, 0, ctop + CH / 2), "#CDB4EC", bevel=0.018, rot=Rc, parent=g)
    box("CamTop", (CW - 0.02, CD - 0.02, 0.006), tc(0, 0, ctop + CH + 0.001), "#E3D3F4", bevel=0.003, rot=Rc, parent=g)
    box("CamSlot", (0.07, 0.004, 0.003), tc(0, 0.012, ctop + CH + 0.004), P["dark"], bevel=0, rot=Rc, parent=g)
    lz = ctop + CH * 0.42
    cyl("CamLens", 0.037, 0.03, tc(0, -CD / 2 - 0.012, lz), "#CDB4EC", seg=32, rot=tr((PI / 2, 0, 0), cyaw), parent=g)
    cyl("CamLensRing", 0.03, 0.008, tc(0, -CD / 2 - 0.029, lz), "#F7F2FB", seg=32, rot=tr((PI / 2, 0, 0), cyaw), parent=g)
    cyl("CamLensGlass", 0.019, 0.004, tc(0, -CD / 2 - 0.034, lz), P["black"], seg=28, rot=tr((PI / 2, 0, 0), cyaw), bevel=0.001, parent=g)
    sph("CamLensShine", 0.005, tc(-0.007, -CD / 2 - 0.036, lz + 0.007), P["white"], sub=1, parent=g)
    box("CamFlash", (0.034, 0.006, 0.022), tc(CW / 2 - 0.026, -CD / 2 - 0.002, ctop + CH - 0.022), "#FBFAFD", bevel=0.002, rot=Rc, parent=g)
    box("CamFinder", (0.02, 0.006, 0.015), tc(-CW / 2 + 0.022, -CD / 2 - 0.002, ctop + CH - 0.02), P["black"], bevel=0.002, rot=Rc, parent=g)
    cyl("CamButton", 0.009, 0.008, tc(CW / 2 - 0.022, -CD / 2 - 0.004, ctop + CH * 0.42), "#F7F2FB", seg=16, rot=tr((PI / 2, 0, 0), cyaw), parent=g)

    # two instant prints with trip photos (Pic_T01 flat on the small case, Pic_T02 leaning on the big case)
    PW, PH, IW, IH = 0.064, 0.1, 0.054, 0.073

    def instant_print(slot, loc, e, yaw):
        E = tr(e, yaw)
        M = Matrix.Rotation(yaw, 3, 'Z') @ Euler(e).to_matrix()
        box(f"Print{slot}", (PW, PH, 0.0016), loc, P["white"], bevel=0.0006, rot=E, parent=g)
        plane(f"Pic_{slot}", IW, IH, Vector(loc) + M @ Vector((0, 0.007, 0.0012)), m_pic, rot=E, parent=g)
    instant_print("T01", ts(0.1, 0.02, ctop + 0.0012), (0, 0, -0.35), syaw2)
    th = 0.3
    instant_print("T02", tl(0.27, -BD / 2 - 0.006 - PH / 2 * math.sin(th), 0.02 + PH / 2 * math.cos(th)), (PI / 2 - th, 0, 0), syaw)

    # straw sun hat leaning on the big case, a starfish on its lid
    hn = Matrix.Rotation(syaw, 3, 'Z') @ Vector((math.sin(0.35), 0, math.cos(0.35)))
    hc = Vector(tl(-BL / 2 - 0.17 * math.cos(0.35), -0.08, 0.02 + 0.17 * math.sin(0.35)))
    cyl("HatBrim", 0.17, 0.008, hc, "#EBD5A8", seg=40, r2=0.168, rot=tr((0, 0.35, 0)), bevel=0.003, parent=g)
    sph("HatCrown", 0.085, hc + hn * 0.03, "#EBD5A8", scale=(1, 1, 0.72), sub=2, rot=tr((0, 0.35, 0)), parent=g)
    torus("HatRibbon", 0.084, 0.011, hc + hn * 0.016, P["rose"], rot=tr((0, 0.35, 0)), seg=(32, 6), parent=g)
    bow("HatBow", tuple(hc + hn * 0.02 + Matrix.Rotation(syaw, 3, 'Z') @ Vector((0, -0.088, 0))), 0.05, P["rose"], parent=g, yaw=syaw)
    prism("Starfish", star_pts(0.032, ri=0.42), 0.011, tl(-0.27, -0.14, 0.02 + BH + 0.0055), P["peach"], rot=tr((0, 0, 0.4)), bevel=0.004, parent=g)

    # luggage tags on the big case handle (the site writes one per trip; unused ones are hidden)
    tag_pts = [(-0.029, -0.1), (0.029, -0.1), (0.029, -0.017), (0.015, 0), (-0.015, 0), (-0.029, -0.017)]
    for k, (x, tilt, dy) in enumerate(((-0.02, 0.1, 0.0), (0.035, -0.16, 0.004), (-0.05, 0.28, 0.008))):
        top = Vector(tl(x, hy - 0.012 - dy, hz - 0.012))
        outline_plane(f"Tag_{k}", tag_pts, top, m_pic, rot=tr((PI / 2, tilt, 0)), parent=g)
        tube(f"Tag_{k}_Str", [tl(x * 0.6, hy - 0.004, hz + 0.002), tuple(top + Vector((0, 0, -0.006)))], 0.0022, P["cream"], seg=5, parent=g)

    # ---------------- lights
    def light(name, kind, loc, energy, color, size=None, rot=None, soft=None):
        L = bpy.data.lights.new(name, kind)
        L.energy, L.color = energy, color
        if size is not None:
            if kind == 'AREA':
                if isinstance(size, tuple):
                    L.shape, L.size, L.size_y = 'RECTANGLE', size[0], size[1]
                else:
                    L.shape, L.size = 'DISK', size
        if soft is not None:
            L.shadow_soft_size = soft
        o = bpy.data.objects.new(name, L)
        o.location = loc
        if rot is not None:
            o.rotation_euler = rot
        try:
            o.visible_camera = False
        except AttributeError:
            pass
        coll.objects.link(o)
        return o
    sun = light("Sun", 'SUN', (0, 0, 5), 4.0, (1.0, 0.88, 0.78))
    sun.data.angle = math.radians(3)
    sun.rotation_euler = Vector((0.74, -0.07, -0.67)).to_track_quat('-Z', 'Y').to_euler()
    light("Fill", 'AREA', (0.3, 0.2, 4.2), 120, (1.0, 0.9, 0.92), size=4.5)
    light("LampMush", 'POINT', (lx - 0.08, ly + 0.04, 0.72), 3, (1.0, 0.72, 0.68), soft=0.08)
    light("NeonGlow", 'AREA', (-1.75, 2.86, 2.5), 10, (1.0, 0.45, 0.68), size=(2.0, 0.45), rot=(-PI / 2, 0, 0))
    light("VanityGlow", 'AREA', (-2.9, yv, 1.42), 8, (1.0, 0.88, 0.75), size=(0.8, 0.9), rot=(0, -PI / 2, 0))
    light("RingGlow", 'AREA', (bx0 + rdir.x * 0.05, by0 + rdir.y * 0.05, 1.62), 5, (1.0, 0.93, 0.96), size=0.36,
          rot=rdir.to_track_quat('-Z', 'Y').to_euler())
    light("CurtainGlow", 'AREA', (-2.86, yc, 2.05), 2, (1.0, 0.82, 0.62), size=(1.2, 1.6), rot=(0, -PI / 2, 0))
    for k, (x, z) in enumerate(((bx - 0.35, 2.3), (bx + 0.35, 2.05), (bx + 0.85, 2.3))):
        light(f"Fairy_{k}", 'POINT', (x, 2.85, z), 1, (1.0, 0.78, 0.55), soft=0.15)

    w = bpy.data.worlds.new("World")
    w.use_nodes = True
    bpy.context.scene.world = w
    cam = bpy.data.cameras.new("Cam")
    cam.lens = 38
    co = bpy.data.objects.new("Cam", cam)
    co.location = (8.4, -8.4, 6.9)
    co.rotation_euler = (Vector((0, 0, 1.1)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(co)
    bpy.context.scene.camera = co

    # apply modifiers / convert text to meshes, then one UV atlas for the baked meshes
    bpy.ops.object.select_all(action='DESELECT')
    for ob in coll.objects:
        if ob.type in ('MESH', 'FONT'):
            ob.select_set(True)
    bpy.context.view_layer.objects.active = next(o for o in coll.objects if o.type == 'MESH')
    bpy.ops.object.convert(target='MESH')
    unwrap()
    print("BUILT", len([o for o in coll.objects if o.type == 'MESH']), "meshes")


def is_nobake(o):
    return o.name.startswith(NOBAKE)


def bake_objects():
    return [o for o in coll.objects if o.type == 'MESH' and not is_nobake(o)]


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
    bpy.ops.uv.pack_islands(rotate=True, margin=0.0022)
    bpy.ops.object.mode_set(mode='OBJECT')


# ---------------------------------------------------------------- lighting modes
def set_mode(mode):
    sc = bpy.context.scene
    night = mode == "night"
    L = bpy.data.lights
    L["Sun"].energy = 0.5 if night else 4.2
    L["Sun"].color = (0.6, 0.68, 1.0) if night else (1.0, 0.88, 0.78)
    L["Fill"].energy = 22 if night else 115
    L["Fill"].color = (0.78, 0.64, 1.0) if night else (1.0, 0.9, 0.93)
    L["LampMush"].energy = 26 if night else 2
    L["NeonGlow"].energy = 34 if night else 4
    L["VanityGlow"].energy = 38 if night else 6
    L["RingGlow"].energy = 16 if night else 4
    L["CurtainGlow"].energy = 18 if night else 1
    for k in range(3):
        L[f"Fairy_{k}"].energy = 9 if night else 0.8
    bg = sc.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.06, 0.045, 0.12, 1) if night else (0.95, 0.85, 0.9, 1)
    bg.inputs[1].default_value = 0.4 if night else 0.8
    boost_n = {"m_bulb": 2.4, "m_vbulb": 1.6, "m_neon": 1.3, "m_neon2": 1.3, "m_neonheart": 1.3, "m_ring": 1.5, "m_lampcap": 3.2}
    boost_d = {"m_bulb": 0.5, "m_lampcap": 0.5, "m_vbulb": 0.8, "m_neon": 0.85, "m_neon2": 0.85, "m_neonheart": 0.85}
    for m in bpy.data.materials:
        e = m.get("emit_base", 0)
        if e:
            p = m.node_tree.nodes["Principled BSDF"]
            p.inputs["Emission Strength"].default_value = e * ((boost_n if night else boost_d).get(m.name, 1.0))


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
    sc.view_settings.look = 'None'


def preview(mode="day"):
    set_mode(mode)
    cycles(48)
    sc = bpy.context.scene
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1400, 940
    sc.render.filepath = os.path.join(IMAGES, f"sweet-tingling_v01_blender-preview-{mode}_{DATE}.png")
    bpy.ops.render.render(write_still=True)


def preview_seat():
    """What she sees from the armchair (checks the Tea for Two composition)."""
    sc = bpy.context.scene
    co, eye, look = sc.camera, bpy.data.objects["Seat_Eye"], bpy.data.objects["Seat_Look"]
    old = (co.location.copy(), co.rotation_euler.copy(), co.data.lens)
    co.location = wloc(eye)
    co.rotation_euler = (wloc(look) - co.location).to_track_quat('-Z', 'Y').to_euler()
    co.data.lens = 22
    set_mode("day")
    cycles(48)
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1400, 940
    sc.render.filepath = os.path.join(IMAGES, f"sweet-tingling_v01_blender-preview-seat_{DATE}.png")
    bpy.ops.render.render(write_still=True)
    co.location, co.rotation_euler, co.data.lens = old


def preview_trips():
    """Close-up of the travel suitcases (Trips), day and night."""
    sc = bpy.context.scene
    co = sc.camera
    old = (co.location.copy(), co.rotation_euler.copy(), co.data.lens)
    tgt = wloc(bpy.data.objects["Click_Trips"]) + Vector((0, 0, -0.05))
    co.location = tgt + Vector((0.55, -1.25, 0.95))
    co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
    co.data.lens = 40
    for mode in ("day", "night"):
        set_mode(mode)
        cycles(48)
        sc.cycles.use_denoising = True
        sc.render.resolution_x, sc.render.resolution_y = 1200, 900
        sc.render.filepath = os.path.join(IMAGES, f"sweet-tingling_v01_blender-preview-trips-{mode}_{DATE}.png")
        bpy.ops.render.render(write_still=True)
    co.location, co.rotation_euler, co.data.lens = old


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
    hidden = [o for o in coll.objects if o.type == 'MESH' and is_nobake(o) and o.name != "Sky"]
    for o in hidden:
        o.hide_render = True
    for m in {s.material for o in obs for s in o.material_slots if s.material}:
        nt = m.node_tree
        n = nt.nodes.get("BakeTarget") or nt.nodes.new("ShaderNodeTexImage")
        n.name = "BakeTarget"
        n.image = img
        nt.nodes.active = n
    # bake one joined copy (minutes) instead of hundreds of separate objects (hours)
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
    for o in obs + hidden:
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
    # half-size copy for phones (main.js picks it on small or touch screens)
    small = out.copy()
    small.scale(size // 2, size // 2)
    path2 = os.path.join(ASSETS, f"bake-{mode}-2k.jpg")
    small.file_format = 'JPEG'
    small.filepath_raw = path2
    try:
        small.save(filepath=path2, quality=88)
    except TypeError:
        small.save()
    print("BAKED", mode, path, path2)


def export():
    bpy.ops.object.select_all(action='DESELECT')
    for o in coll.objects:
        if o.type in ('MESH', 'EMPTY'):
            o.select_set(True)
    path = os.path.join(ASSETS, "room.glb")
    kw = dict(filepath=path, export_format='GLB', use_selection=True, export_materials='NONE', export_normals=False,
              export_texcoords=True, export_apply=True, export_yup=True, export_cameras=False, export_lights=False)
    try:
        bpy.ops.export_scene.gltf(**kw, export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
                                  export_draco_position_quantization=14, export_draco_texcoord_quantization=14)
    except TypeError as e:
        print("Draco args rejected, exporting plain:", e)
        bpy.ops.export_scene.gltf(**kw)
    print("EXPORTED", round(os.path.getsize(path) / 1e6, 2), "MB")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts = dict(a.split("=") for a in argv if "=" in a)
    size = int(opts.get("size", 4096))
    samples = int(opts.get("samples", 128))
    os.makedirs(ASSETS, exist_ok=True)
    os.makedirs(IMAGES, exist_ok=True)
    for st in [a for a in argv if "=" not in a]:
        if st == "build":
            build()
        elif st == "preview":
            preview("day")
        elif st == "previewnight":
            preview("night")
        elif st == "previewseat":
            preview_seat()
        elif st == "previewtrips":
            preview_trips()
        elif st == "bake":
            bake("day", size, samples, float(opts.get("expday", 1.0)))
            bake("night", size, samples, float(opts.get("expnight", 1.4)))
        elif st == "bakeday":
            bake("day", size, samples, float(opts.get("expday", 1.0)))
        elif st == "bakenight":
            bake("night", size, samples, float(opts.get("expnight", 1.4)))
        elif st == "export":
            export()
        elif st == "save":
            bpy.ops.wm.save_as_mainfile(filepath=BLEND)


if __name__ == "__main__":
    main()
