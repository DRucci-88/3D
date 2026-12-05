# Content-creator flat-lay desk (top-down photo) built entirely in Blender.
# Run from the command line (keeps the MCP Blender free):
#   blender -b -P desk-setup-profession_v01_blender.py -- build preview   -> builds, saves .blend, quick preview
#   blender -b desk-setup-profession_v01.blend -P desk-setup-profession_v01_blender.py -- final
# Or inside Blender: g={}; exec(open(r"...py", encoding="utf-8").read(), g); g["build"]()
# Everything is procedural: meshes from bmesh, materials from nodes, screen UIs painted with numpy.
import bpy, bmesh, math, random, os, sys, colorsys, time
import numpy as np
from mathutils import Vector

PROJ = r"C:\le\3d\desk-setup-profession"
NAME = "desk-setup-profession_v01"
DATE = "2026-12-05"
FONTS = {'hand': r"C:\Windows\Fonts\Inkfree.ttf", 'print': r"C:\Windows\Fonts\segoepr.ttf",
         'sans': r"C:\Windows\Fonts\segoeui.ttf", 'sansb': r"C:\Windows\Fonts\segoeuib.ttf",
         'mono': r"C:\Windows\Fonts\consola.ttf", 'printb': r"C:\Windows\Fonts\segoeprb.ttf"}
RND = random.Random(11)
Z_MAT = 0.003
D = math.radians

# =================================================================== basics

def coll(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def clear_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for blk in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.lights,
                bpy.data.cameras, bpy.data.images, bpy.data.node_groups):
        for d in list(blk):
            try:
                blk.remove(d)
            except Exception:
                pass


def smooth(o):
    me = o.data
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.update()


def bevel(o, w, seg=3, angle=35):
    m = o.modifiers.new('Bevel', 'BEVEL')
    m.width = w
    m.segments = seg
    m.limit_method = 'ANGLE'
    m.angle_limit = D(angle)
    m.harden_normals = True
    m.use_clamp_overlap = True
    return m


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, col='CC_Props'):
    o = bpy.data.objects.new(name, None)
    o.empty_display_size = 0.02
    coll(col).objects.link(o)
    o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    return o


def mk(name, bm, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), col='CC_Props', sm=True, bev=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    coll(col).objects.link(o)
    if mat:
        me.materials.append(mat)
    o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    if sm:
        smooth(o)
    if bev:
        bevel(o, *bev) if isinstance(bev, tuple) else bevel(o, bev)
    return o


def bm_box(sx, sy, sz):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz + sz / 2))
    return bm


def bm_cyl(r, h, seg=64, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg,
                          radius1=r, radius2=r if r2 is None else r2, depth=h)
    for v in bm.verts:
        v.co.z += h / 2
    return bm


def bm_sphere(r, u=48, v=24):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r)
    return bm


def bm_poly(pts, t):
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, 0)) for x, y in pts]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    nv = [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=nv, vec=(0, 0, t))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def rrect_pts(w, h, r, n=8):
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
                       (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            a = D(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def bm_rrect(w, h, t, r, n=8):
    return bm_poly(rrect_pts(w, h, r, n), t)


def bm_lathe(profile, seg=96, closed=False):
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r < 1e-7:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg),
                                        r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    pairs = list(zip(rings, rings[1:]))
    if closed:
        pairs.append((rings[-1], rings[0]))
    for a, b in pairs:
        if len(a) == 1 and len(b) == 1:
            continue
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1:
                bm.faces.new((a[0], b[j], b[i]))
            elif len(b) == 1:
                bm.faces.new((a[i], a[j], b[0]))
            else:
                bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bm_torus(R, r, seg=96, rseg=24):
    bm = bmesh.new()
    rings = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        ca, sa = math.cos(a), math.sin(a)
        ring = []
        for j in range(rseg):
            b = 2 * math.pi * j / rseg
            rr = R + r * math.cos(b)
            ring.append(bm.verts.new((rr * ca, rr * sa, r * math.sin(b))))
        rings.append(ring)
    for i in range(seg):
        A, B = rings[i], rings[(i + 1) % seg]
        for j in range(rseg):
            k = (j + 1) % rseg
            bm.faces.new((A[j], B[j], B[k], A[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def uv_plane(name, w, h, mat, parent, loc, rot=(0, 0, 0), col='CC_Props'):
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    vs = [bm.verts.new(p) for p in ((-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0))]
    f = bm.faces.new(vs)
    for loop, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uvl].uv = uv
    return mk(name, bm, mat, parent, loc, rot, col=col, sm=False)


def curve(name, pts, mat, parent=None, bev=0.0004, closed=False, kind='POLY', res=12, col='CC_Props'):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = bev
    cu.bevel_resolution = 3
    cu.use_fill_caps = True
    cu.resolution_u = res
    sp = cu.splines.new(kind)
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (q[0], q[1], q[2] if len(q) > 2 else 0.0, 1.0)
    sp.use_cyclic_u = closed
    if kind == 'NURBS':
        sp.order_u = 4
        sp.use_endpoint_u = not closed
    o = bpy.data.objects.new(name, cu)
    coll(col).objects.link(o)
    cu.materials.append(mat)
    o.parent = parent
    return o


_fonts = {}


def font(k):
    if k not in _fonts:
        _fonts[k] = bpy.data.fonts.load(FONTS[k], check_existing=True)
    return _fonts[k]


def text(name, body, size, fk, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), align='LEFT',
         valign='CENTER', col='CC_Props', spacing=1.0):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.font = font(fk)
    cu.size = size
    cu.align_x = align
    cu.align_y = valign
    cu.space_line = spacing
    cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu)
    coll(col).objects.link(o)
    o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    return o


def ring_text(prefix, s, radius, size, z, mat, parent, a_center=90, fk='mono', adv=0.62):
    step = size * adv / radius
    a0 = D(a_center) + step * (len(s) - 1) / 2
    for i, ch in enumerate(s):
        if ch == ' ':
            continue
        a = a0 - i * step
        text(f'{prefix}_{i:02d}', ch, size, fk, mat, parent,
             (radius * math.cos(a), radius * math.sin(a), z), (0, 0, a - math.pi / 2), align='CENTER')


def circle_pts(cx, cy, r, n=28, jit=0.0, z=0.0, a0=0.0, a1=360.0):
    pts = []
    for i in range(n + 1):
        a = D(a0 + (a1 - a0) * i / n)
        rr = r * (1 + RND.uniform(-jit, jit))
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a), z))
    return pts

# =================================================================== materials

def srgb(h):
    out = []
    for i in (0, 2, 4):
        v = int(h[i:i + 2], 16) / 255.0
        out.append(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)


def new_mat(name):
    m = bpy.data.materials.get(name)
    if m:
        bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    return m, nt, out


def principled(nt, out, **kw):
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    for k, v in kw.items():
        b.inputs[k.replace('_', ' ')].default_value = v
    nt.links.new(b.outputs[0], out.inputs['Surface'])
    return b


def node(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k.replace('_', ' ')].default_value = v
    return n


def coords(nt, which='Object', scale=(1, 1, 1)):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = scale
    nt.links.new(tc.outputs[which], mp.inputs['Vector'])
    return mp.outputs['Vector']


def math_node(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def ramp(nt, fac, stops):
    r = nt.nodes.new('ShaderNodeValToRGB')
    els = r.color_ramp.elements
    while len(els) < len(stops):
        els.new(0.5)
    for e, (p, c) in zip(els, stops):
        e.position = p
        e.color = c if len(c) == 4 else (*c, 1.0)
    nt.links.new(fac, r.inputs['Fac'])
    return r.outputs['Color']


def mix_rgb(nt, fac, a, b, blend='MIX'):
    n = nt.nodes.new('ShaderNodeMix')
    n.data_type = 'RGBA'
    n.blend_type = blend
    for sock, v in ((n.inputs[0], fac), (n.inputs[6], a), (n.inputs[7], b)):
        if isinstance(v, (int, float)):
            sock.default_value = v
        elif isinstance(v, tuple):
            sock.default_value = v
        else:
            nt.links.new(v, sock)
    return n.outputs[2]


def bump(nt, b, height, strength=0.2, dist=0.001, normal=None):
    bp = node(nt, 'ShaderNodeBump', Strength=strength, Distance=dist)
    nt.links.new(height, bp.inputs['Height'])
    if normal is not None:
        nt.links.new(normal, bp.inputs['Normal'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return bp.outputs['Normal']


def noise(nt, vec, scale, detail=6.0, rough=0.5, dist=0.0):
    n = node(nt, 'ShaderNodeTexNoise', Scale=scale, Detail=detail, Roughness=rough, Distortion=dist)
    nt.links.new(vec, n.inputs['Vector'])
    return n


MATS = {}


def plain(name, hexc, rough=0.5, metal=0.0, nscale=0.0, nstr=0.1, **kw):
    m, nt, out = new_mat(name)
    b = principled(nt, out, Base_Color=srgb(hexc), Roughness=rough, Metallic=metal, **kw)
    if nscale:
        v = coords(nt)
        n = noise(nt, v, nscale, 8)
        bump(nt, b, n.outputs['Fac'], nstr, 0.0005)
        rr = math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', n.outputs['Fac'], rough * 0.4), rough * 0.8)
        nt.links.new(rr, b.inputs['Roughness'])
    MATS[name] = m
    return m


def m_wood():
    m, nt, out = new_mat('CC_Wood_Oak')
    b = principled(nt, out, Roughness=0.42, Coat_Weight=0.35, Coat_Roughness=0.22)
    v = coords(nt, scale=(1.0, 5.0, 1.0))
    warp = noise(nt, coords(nt, scale=(1.0, 3.0, 1.0)), 1.5, 3)
    vw = nt.nodes.new('ShaderNodeMix'); vw.data_type = 'VECTOR'; vw.inputs[0].default_value = 0.35
    nt.links.new(v, vw.inputs[4]); nt.links.new(warp.outputs['Color'], vw.inputs[5])
    wv = node(nt, 'ShaderNodeTexWave', Scale=1.3, Distortion=9.0, Detail=6.0, Detail_Scale=0.7, Detail_Roughness=0.6)
    wv.wave_type = 'BANDS'
    wv.bands_direction = 'Y'
    nt.links.new(vw.outputs[1], wv.inputs['Vector'])
    streak = noise(nt, coords(nt, scale=(1.5, 70.0, 1.5)), 3.0, 12, 0.68)
    big = noise(nt, coords(nt, scale=(0.8, 3.0, 0.8)), 2.5, 4)
    fig = ramp(nt, wv.outputs['Fac'], [(0.0, srgb('A47A52')), (0.55, srgb('C29A6E')), (1.0, srgb('CCA77C'))])
    stk = ramp(nt, streak.outputs['Fac'], [(0.30, srgb('9E744C')), (0.50, srgb('C49C70')), (0.70, srgb('D2AE84'))])
    c = mix_rgb(nt, 0.75, fig, stk)
    var = ramp(nt, big.outputs['Fac'], [(0.25, srgb('C8A47C')), (0.75, srgb('F2DDBC'))])
    c = mix_rgb(nt, 0.45, c, var, 'MULTIPLY')
    c = mix_rgb(nt, 0.25, c, fig)
    fl = math_node(nt, 'GREATER_THAN', streak.outputs['Fac'], 0.66)
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', fl, 0.25), c, srgb('7A5434'))
    # pores / fine streaks
    pores = noise(nt, coords(nt, scale=(1.0, 60.0, 1.0)), 90.0, 4)
    pr = math_node(nt, 'GREATER_THAN', pores.outputs['Fac'], 0.62)
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', pr, 0.25), c, srgb('4A2E1A'))
    # old coffee-ring stain from earlier in the week
    obj = nt.nodes.new('ShaderNodeTexCoord').outputs['Object']
    sub = nt.nodes.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'
    sub.inputs[1].default_value = (0.215, -0.282, 0.0)
    nt.links.new(obj, sub.inputs[0])
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
    nt.links.new(sub.outputs[0], ln.inputs[0])
    ring = math_node(nt, 'ABSOLUTE', math_node(nt, 'SUBTRACT', ln.outputs['Value'], 0.0385))
    ringm = nt.nodes.new('ShaderNodeMapRange')
    nt.links.new(ring, ringm.inputs['Value'])
    ringm.inputs['From Min'].default_value = 0.0
    ringm.inputs['From Max'].default_value = 0.0016
    ringm.inputs['To Min'].default_value = 1.0
    ringm.inputs['To Max'].default_value = 0.0
    brk = noise(nt, coords(nt), 60.0, 3)
    brkm = math_node(nt, 'GREATER_THAN', brk.outputs['Fac'], 0.42)
    inner = math_node(nt, 'LESS_THAN', ln.outputs['Value'], 0.0385)
    stain = math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', ringm.outputs['Result'], brkm),
                      math_node(nt, 'MULTIPLY', inner, 0.12))
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', stain, 0.45, clamp=True), c, srgb('5A3A22'), 'MULTIPLY')
    # dust specks
    vor = node(nt, 'ShaderNodeTexVoronoi', Scale=420.0)
    nt.links.new(coords(nt), vor.inputs['Vector'])
    dust = math_node(nt, 'LESS_THAN', vor.outputs['Distance'], 0.045)
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', dust, 0.55), c, srgb('E8E2D8'))
    nt.links.new(c, b.inputs['Base Color'])
    # roughness: lacquer wear + smudges
    sm = noise(nt, coords(nt), 6.0, 3)
    rr = math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', sm.outputs['Fac'], 0.25), 0.30)
    rr = math_node(nt, 'ADD', rr, math_node(nt, 'MULTIPLY', dust, 0.4))
    nt.links.new(rr, b.inputs['Roughness'])
    cr = math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', sm.outputs['Fac'], 0.3), 0.08)
    nt.links.new(cr, b.inputs['Coat Roughness'])
    scr = noise(nt, coords(nt, scale=(40.0, 1.0, 1.0)), 120.0, 2)
    h = math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', streak.outputs['Fac'], 0.4),
                  math_node(nt, 'MULTIPLY', pr, -0.5))
    h = math_node(nt, 'ADD', h, math_node(nt, 'MULTIPLY', scr.outputs['Fac'], 0.15))
    bump(nt, b, h, 0.05, 0.002)
    MATS['wood'] = m
    return m


def m_felt():
    m, nt, out = new_mat('CC_Felt_Mat')
    b = principled(nt, out, Base_Color=srgb('2E3034'), Roughness=1.0, Sheen_Weight=0.8, Sheen_Roughness=0.45)
    fib = noise(nt, coords(nt, scale=(1, 1, 1)), 2600.0, 6, 0.7)
    blot = noise(nt, coords(nt), 18.0, 4)
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', blot.outputs['Fac'], 0.25), srgb('35373B'), srgb('45484D'))
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', fib.outputs['Fac'], 0.35), c, srgb('26272A'))
    vor = node(nt, 'ShaderNodeTexVoronoi', Scale=300.0)
    nt.links.new(coords(nt), vor.inputs['Vector'])
    lint = math_node(nt, 'LESS_THAN', vor.outputs['Distance'], 0.03)
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', lint, 0.6), c, srgb('9A9A96'))
    nt.links.new(c, b.inputs['Base Color'])
    bump(nt, b, fib.outputs['Fac'], 0.35, 0.0004)
    MATS['felt'] = m
    return m


def m_knurl(name, hexc, rough=0.7, count=110, strength=0.5, metal=0.0):
    m, nt, out = new_mat(name)
    b = principled(nt, out, Base_Color=srgb(hexc), Roughness=rough, Metallic=metal)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'], sep.inputs[0])
    ang = math_node(nt, 'ARCTAN2', sep.outputs['Y'], sep.outputs['X'])
    s = math_node(nt, 'SINE', math_node(nt, 'MULTIPLY', ang, float(count)))
    sq = math_node(nt, 'GREATER_THAN', s, 0.0)
    bump(nt, b, sq, strength, 0.0004)
    MATS[name] = m
    return m


def m_leatherette():
    m, nt, out = new_mat('CC_Leatherette')
    b = principled(nt, out, Base_Color=srgb('161618'), Roughness=0.62)
    vor = node(nt, 'ShaderNodeTexVoronoi', Scale=1400.0)
    nt.links.new(coords(nt), vor.inputs['Vector'])
    vor.feature = 'DISTANCE_TO_EDGE'
    bump(nt, b, vor.outputs['Distance'], 0.45, 0.0003)
    MATS['leatherette'] = m
    return m


def m_glass_coated():
    m, nt, out = new_mat('CC_Lens_Glass')
    principled(nt, out, Base_Color=(1, 1, 1, 1), Roughness=0.0, IOR=1.72, Transmission_Weight=1.0,
               Thin_Film_Thickness=380.0, Thin_Film_IOR=1.38)
    MATS['glass'] = m
    return m


def m_ceramic():
    m, nt, out = new_mat('CC_Ceramic_Stoneware')
    b = principled(nt, out, Base_Color=srgb('E6E0D4'), Roughness=0.3, Coat_Weight=0.8, Coat_Roughness=0.04)
    vor = node(nt, 'ShaderNodeTexVoronoi', Scale=900.0)
    nt.links.new(coords(nt), vor.inputs['Vector'])
    sp = math_node(nt, 'LESS_THAN', vor.outputs['Distance'], 0.06)
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', sp, 0.8), srgb('E6E0D4'), srgb('5C5248'))
    nt.links.new(c, b.inputs['Base Color'])
    MATS['ceramic'] = m
    return m


def m_coffee():
    m, nt, out = new_mat('CC_Coffee')
    b = principled(nt, out, Roughness=0.08, Coat_Weight=0.0)
    n = noise(nt, coords(nt), 160.0, 8, 0.6, 0.3)
    c = ramp(nt, n.outputs['Fac'], [(0.35, srgb('3A2112')), (0.6, srgb('7A4A26')), (0.75, srgb('A06C3E'))])
    nt.links.new(c, b.inputs['Base Color'])
    bump(nt, b, n.outputs['Fac'], 0.05, 0.0005)
    MATS['coffee'] = m
    return m


def m_paper(name, hexc):
    m, nt, out = new_mat(name)
    b = principled(nt, out, Base_Color=srgb(hexc), Roughness=0.82, Sheen_Weight=0.15,
                   Subsurface_Weight=0.05)
    n = noise(nt, coords(nt), 1500.0, 5, 0.7)
    blot = noise(nt, coords(nt), 40.0, 3)
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', blot.outputs['Fac'], 0.12), srgb(hexc), srgb('FFFFFF'))
    nt.links.new(c, b.inputs['Base Color'])
    bump(nt, b, n.outputs['Fac'], 0.12, 0.0002)
    return m


def m_grille():
    m, nt, out = new_mat('CC_Mic_Grille')
    b = principled(nt, out, Metallic=0.9, Roughness=0.35)
    vor = node(nt, 'ShaderNodeTexVoronoi', Scale=700.0, Randomness=0.05)
    nt.links.new(coords(nt), vor.inputs['Vector'])
    hole = math_node(nt, 'LESS_THAN', vor.outputs['Distance'], 0.33)
    c = mix_rgb(nt, hole, srgb('3A3B3F'), (0.003, 0.003, 0.003, 1))
    nt.links.new(c, b.inputs['Base Color'])
    rr = math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', hole, 0.6), 0.35)
    nt.links.new(rr, b.inputs['Roughness'])
    bump(nt, b, vor.outputs['Distance'], 0.5, 0.0003)
    MATS['grille'] = m
    return m


def m_stripes():
    m, nt, out = new_mat('CC_Clapper_Stripes')
    b = principled(nt, out, Roughness=0.25, Coat_Weight=0.3)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'], sep.inputs[0])
    s = math_node(nt, 'ADD', sep.outputs['X'], sep.outputs['Y'])
    f = math_node(nt, 'FRACT', math_node(nt, 'MULTIPLY', s, 1 / 0.036))
    st = math_node(nt, 'GREATER_THAN', f, 0.5)
    c = mix_rgb(nt, st, srgb('111112'), srgb('EDEDEA'))
    nt.links.new(c, b.inputs['Base Color'])
    MATS['stripes'] = m
    return m


def m_screen(name, img, strength=2.2):
    m, nt, out = new_mat(name)
    b = principled(nt, out, Base_Color=(0.0, 0.0, 0.0, 1), Roughness=0.08, Emission_Strength=strength)
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = img
    t.interpolation = 'Cubic'
    nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
    sm = noise(nt, coords(nt), 70.0, 3)
    rr = math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', math_node(nt, 'GREATER_THAN', sm.outputs['Fac'], 0.58), 0.18), 0.05)
    nt.links.new(rr, b.inputs['Roughness'])
    return m


def m_diffuser():
    m, nt, out = new_mat('CC_RingLight_Diffuser')
    principled(nt, out, Base_Color=srgb('F2F2EE'), Roughness=0.35, Subsurface_Weight=0.4,
               Subsurface_Scale=0.003)
    MATS['diffuser'] = m
    return m


def build_materials():
    m_wood(); m_felt(); m_leatherette(); m_glass_coated(); m_ceramic(); m_coffee(); m_grille(); m_stripes(); m_diffuser()
    m_knurl('CC_Rubber_Knurl', '141415', 0.72, 120, 0.6)
    m_knurl('CC_Dial_Knurl', '1E1F21', 0.4, 60, 0.5, metal=0.6)
    m_knurl('CC_Cap_Knurl', '121213', 0.55, 90, 0.4)
    plain('CC_Alu_Silver', 'C3C5C8', 0.3, 1.0, 1800, 0.08)
    plain('CC_Alu_Blue', '44566B', 0.35, 1.0, 1800, 0.08)
    plain('CC_Phone_Frame', '8D8E8C', 0.25, 1.0)
    plain('CC_Keys', '19191B', 0.55, 0.0, 900, 0.05)
    plain('CC_Trackpad', 'A9ABAE', 0.34, 0.9)
    plain('CC_Black_Glass', '050506', 0.04, 0.0, Coat_Weight=0.0)
    plain('CC_Mag_Black', '1F2022', 0.42, 0.35, 1500, 0.1)
    plain('CC_Plastic_Black', '17171A', 0.42)
    plain('CC_Plastic_Gloss', '0C0C0D', 0.12, Coat_Weight=0.4)
    plain('CC_Rubber', '141414', 0.78, 0.0, 1200, 0.15)
    plain('CC_Steel', 'CACBCE', 0.16, 1.0)
    plain('CC_Interior', '070707', 0.75)
    plain('CC_Black_Satin', '111113', 0.38)
    plain('CC_Paint_White', 'EEEEEA', 0.55)
    plain('CC_Ink_Black', '101012', 0.45)
    plain('CC_Ink_Blue', '1A2350', 0.55)
    plain('CC_Chalk', 'E8E8E2', 0.9)
    plain('CC_Headphone_Shell', '2A2B2D', 0.55, 0.0, 1600, 0.06)
    plain('CC_Leather', '1A1A1C', 0.45, 0.0, 2500, 0.25)
    plain('CC_Mic_Body', '27282B', 0.38, 0.85, 1500, 0.06)
    plain('CC_Plastic_White', 'ECECE8', 0.45)
    plain('CC_Gold', 'D4AF6A', 0.25, 1.0)
    plain('CC_Battery', '2C2D31', 0.5)
    plain('CC_Label_Grey', '8C8E92', 0.6)
    plain('CC_Card_Red', 'C8342E', 0.45)
    plain('CC_Card_Blue', '2A5DB0', 0.45)
    plain('CC_Card_Gold', 'C9A24A', 0.4, 0.6)
    plain('CC_LED_Green', '30FF60', 0.3, Emission_Color=srgb('30FF60'), Emission_Strength=6.0)
    plain('CC_Marker_Body', '151515', 0.35)
    plain('CC_Cable_Black', '18181A', 0.55, 0.0, 900, 0.05)
    plain('CC_Cable_White', 'E6E6E2', 0.5, 0.0, 900, 0.05)
    plain('CC_Bounce', 'FFFFFF', 0.9)
    for nm, hx in (('yellow', 'F6DF62'), ('pink', 'F49AB6'), ('blue', '8CCFEF'), ('green', 'B2E287'),
                   ('orange', 'FFB566')):
        MATS['note_' + nm] = m_paper('CC_Note_' + nm.capitalize(), hx)



# =================================================================== painted images (screens)

class Canvas:
    def __init__(self, W, H, bg=(0, 0, 0)):
        self.W, self.H = W, H
        self.a = np.zeros((H, W, 4), np.float32)
        self.a[..., 3] = 1.0
        self.a[..., :3] = bg
        self.yy, self.xx = np.mgrid[0:H, 0:W]

    def rect(self, x0, y0, x1, y1, c):
        x0, x1 = int(max(0, min(x0, x1))), int(min(self.W, max(x0, x1)))
        y0, y1 = int(max(0, min(y0, y1))), int(min(self.H, max(y0, y1)))
        if x1 > x0 and y1 > y0:
            self.a[y0:y1, x0:x1, :3] = c

    def frame(self, x0, y0, x1, y1, c, t=1):
        self.rect(x0, y0, x1, y0 + t, c); self.rect(x0, y1 - t, x1, y1, c)
        self.rect(x0, y0, x0 + t, y1, c); self.rect(x1 - t, y0, x1, y1, c)

    def ellipse(self, cx, cy, rx, ry, c, alpha=1.0):
        m = ((self.xx - cx) / rx) ** 2 + ((self.yy - cy) / ry) ** 2 <= 1.0
        self.a[m, :3] = self.a[m, :3] * (1 - alpha) + np.array(c) * alpha

    def circle(self, cx, cy, r, c, alpha=1.0):
        self.ellipse(cx, cy, r, r, c, alpha)

    def vgrad(self, x0, y0, x1, y1, c0, c1):
        x0, y0, x1, y1 = map(int, (x0, y0, x1, y1))
        t = np.linspace(0, 1, y1 - y0)[:, None, None]
        self.a[y0:y1, x0:x1, :3] = np.array(c0) * (1 - t) + np.array(c1) * t

    def glow(self, cx, cy, r, c, k=1.0, region=None):
        g = np.exp(-(((self.xx - cx) ** 2 + (self.yy - cy) ** 2) / (r * r)))[..., None] * np.array(c) * k
        if region:
            x0, y0, x1, y1 = region
            m = np.zeros((self.H, self.W, 1), np.float32)
            m[y0:y1, x0:x1] = 1
            g = g * m
        self.a[..., :3] = np.clip(self.a[..., :3] + g, 0, 1)

    def words(self, x, y, w, h, c, rng, gap=None):
        gap = gap or max(2, h // 2)
        cx = x
        while cx < x + w:
            ww = int(rng.integers(h * 2, h * 6))
            self.rect(cx, y, min(cx + ww, x + w), y + h, c)
            cx += ww + gap

    def image(self, name):
        img = bpy.data.images.get(name)
        if img:
            bpy.data.images.remove(img)
        img = bpy.data.images.new(name, self.W, self.H, alpha=False)
        img.pixels.foreach_set(np.flipud(np.clip(self.a, 0, 1)).ravel())
        img.update()
        try:
            img.pack()
        except Exception:
            p = os.path.join(PROJ, 'blender', 'tex', name + '.png')
            os.makedirs(os.path.dirname(p), exist_ok=True)
            img.filepath_raw = p
            img.file_format = 'PNG'
            img.save()
        return img


def hsv(h, s, v):
    return colorsys.hsv_to_rgb(h % 1.0, s, v)


def thumb(cv, x, y, w, h, rng, play=False):
    hue = rng.random()
    cv.vgrad(x, y, x + w, y + h, hsv(hue, 0.45, 0.85), hsv(hue + 0.08, 0.6, 0.35))
    kind = rng.integers(0, 4)
    if kind == 0:
        cv.circle(x + w * 0.7, y + h * 0.35, h * 0.16, hsv(hue + 0.5, 0.2, 1.0))
        cv.rect(x, y + h * 0.65, x + w, y + h, hsv(hue + 0.3, 0.5, 0.3))
    elif kind == 1:
        cv.ellipse(x + w * 0.5, y + h * 0.95, w * 0.22, h * 0.45, hsv(hue + 0.55, 0.5, 0.45))
        cv.circle(x + w * 0.5, y + h * 0.42, h * 0.16, (0.86, 0.66, 0.53))
    elif kind == 2:
        for i in range(4):
            cv.rect(x + w * (0.1 + 0.2 * i), y + h * (0.3 + 0.1 * (i % 2)), x + w * (0.25 + 0.2 * i), y + h * 0.9,
                    hsv(hue + 0.15 * i, 0.5, 0.75))
    else:
        cv.ellipse(x + w * 0.5, y + h * 0.6, w * 0.25, h * 0.25, hsv(hue + 0.5, 0.35, 0.95))
    if play:
        for i in range(8):
            cv.rect(x + w / 2 - 6 + i, y + h / 2 - 8 + i, x + w / 2 - 5 + i, y + h / 2 + 8 - i, (1, 1, 1))


def paint_video_frame(cv, x0, y0, w, h):
    cv.vgrad(x0, y0, x0 + w, y0 + h, (0.20, 0.25, 0.29), (0.10, 0.12, 0.15))
    reg = (x0, y0, x0 + w, y0 + h)
    cv.glow(x0 + w * 0.15, y0 + h * 0.35, w * 0.22, (1.0, 0.62, 0.30), 0.55, reg)
    cv.rect(x0 + w * 0.62, y0 + h * 0.34, x0 + w * 0.96, y0 + h * 0.355, (0.32, 0.24, 0.17))
    rng = np.random.default_rng(5)
    bx = x0 + w * 0.64
    while bx < x0 + w * 0.86:
        bw = rng.integers(8, 16)
        bh = rng.integers(28, 48)
        cv.rect(bx, y0 + h * 0.34 - bh, bx + bw, y0 + h * 0.34, hsv(rng.random(), 0.45, 0.55))
        bx += bw + 2
    for i in range(6):
        cv.circle(x0 + w * (0.89 + 0.02 * math.sin(i)), y0 + h * (0.26 - 0.025 * i), 14 - i, (0.22, 0.42, 0.25))
    cv.rect(x0 + w * 0.88, y0 + h * 0.27, x0 + w * 0.92, y0 + h * 0.34, (0.55, 0.42, 0.33))
    cv.rect(x0, y0 + h * 0.84, x0 + w, y0 + h, (0.27, 0.19, 0.14))
    cv.ellipse(x0 + w * 0.5, y0 + h * 1.02, w * 0.18, h * 0.30, (0.60, 0.33, 0.26))
    cv.rect(x0 + w * 0.48, y0 + h * 0.58, x0 + w * 0.52, y0 + h * 0.72, (0.78, 0.58, 0.46))
    cv.ellipse(x0 + w * 0.5, y0 + h * 0.50, w * 0.058, h * 0.10, (0.86, 0.66, 0.53))
    cv.ellipse(x0 + w * 0.5, y0 + h * 0.43, w * 0.062, h * 0.055, (0.15, 0.10, 0.08))
    cv.ellipse(x0 + w * 0.52, y0 + h * 0.52, w * 0.03, h * 0.08, (0.70, 0.52, 0.42), 0.5)
    cv.rect(x0 + w * 0.06, y0 + h * 0.74, x0 + w * 0.42, y0 + h * 0.85, (0.95, 0.95, 0.94))
    cv.rect(x0 + w * 0.06, y0 + h * 0.74, x0 + w * 0.07, y0 + h * 0.85, (0.98, 0.76, 0.18))
    cv.rect(x0 + w * 0.09, y0 + h * 0.765, x0 + w * 0.30, y0 + h * 0.795, (0.12, 0.12, 0.13))
    cv.rect(x0 + w * 0.09, y0 + h * 0.81, x0 + w * 0.36, y0 + h * 0.83, (0.45, 0.45, 0.47))


def paint_laptop():
    W, H = 1600, 1000
    cv = Canvas(W, H, (0.095, 0.095, 0.105))
    rng = np.random.default_rng(3)
    cv.rect(0, 0, W, 30, (0.17, 0.17, 0.18))
    for i, c in enumerate([(0.93, 0.36, 0.33), (0.96, 0.75, 0.25), (0.35, 0.78, 0.38)]):
        cv.circle(18 + i * 22, 15, 6, c)
    for i in range(7):
        cv.rect(110 + i * 80, 11, 110 + i * 80 + int(rng.integers(36, 62)), 19, (0.55, 0.55, 0.57))
    cv.rect(700, 8, 900, 22, (0.24, 0.24, 0.26))
    # media bin
    cv.rect(8, 38, 530, 610, (0.13, 0.13, 0.14))
    cv.rect(8, 38, 530, 62, (0.16, 0.16, 0.17))
    cv.words(18, 46, 120, 9, (0.7, 0.7, 0.72), rng)
    for r in range(4):
        for c in range(3):
            x, y = 22 + c * 170, 74 + r * 132
            thumb(cv, x, y, 156, 88, rng)
            if r == 1 and c == 2:
                cv.frame(x - 3, y - 3, x + 159, y + 91, (0.95, 0.75, 0.2), 2)
            cv.rect(x, y + 96, x + int(rng.integers(60, 140)), y + 103, (0.6, 0.6, 0.62))
            cv.rect(x, y + 109, x + 40, y + 115, (0.42, 0.42, 0.44))
    # program monitor
    cv.rect(542, 38, 1592, 610, (0.13, 0.13, 0.14))
    cv.rect(542, 38, 1592, 62, (0.16, 0.16, 0.17))
    cv.words(552, 46, 160, 9, (0.7, 0.7, 0.72), rng)
    cv.rect(620, 70, 1514, 573, (0, 0, 0))
    paint_video_frame(cv, 627, 74, 880, 495)
    cv.rect(560, 584, 660, 596, (0.85, 0.85, 0.86))
    cv.rect(1474, 584, 1574, 596, (0.55, 0.55, 0.57))
    for i in range(9):
        cv.rect(1060 + i, 582 + i, 1061 + i, 600 - i, (0.9, 0.9, 0.9))
    for dx in (-60, -30, 30, 60):
        cv.rect(1066 + dx, 585, 1076 + dx, 597, (0.6, 0.6, 0.62))
    # timeline
    cv.rect(8, 620, 1592, 995, (0.115, 0.115, 0.125))
    cv.rect(152, 622, 1592, 648, (0.16, 0.16, 0.17))
    for x in range(152, 1592, 20):
        big = (x - 152) % 100 == 0
        cv.rect(x, 640 if big else 643, x + 1, 648, (0.5, 0.5, 0.52))
        if big:
            cv.rect(x + 3, 627, x + 33, 634, (0.5, 0.5, 0.52))
    cv.rect(420, 622, 1330, 627, (0.38, 0.40, 0.62))
    for mx, mc in ((520, (0.3, 0.8, 0.4)), (1105, (0.95, 0.8, 0.2)), (1260, (0.9, 0.3, 0.3))):
        cv.rect(mx, 628, mx + 7, 636, mc)
    tracks = [('title', 653, 40), ('broll', 697, 50), ('main', 751, 62), ('voice', 819, 52),
              ('sfx', 875, 46), ('music', 925, 60)]
    cols = {'title': (0.72, 0.45, 0.85), 'broll': (0.32, 0.52, 0.86), 'main': (0.25, 0.42, 0.80),
            'voice': (0.24, 0.62, 0.42), 'sfx': (0.86, 0.55, 0.25), 'music': (0.20, 0.57, 0.62)}
    for ti, (kind, ty, th) in enumerate(tracks):
        cv.rect(8, ty, 150, ty + th - 2, (0.15, 0.15, 0.16))
        cv.rect(16, ty + 8, 34, ty + 18, (0.55, 0.55, 0.57))
        cv.rect(40, ty + 8, 54, ty + 18, (0.35, 0.35, 0.37))
        cv.rect(62, ty + 8, 62 + int(rng.integers(30, 60)), ty + 16, (0.45, 0.45, 0.47))
        cv.rect(152, ty, 1592, ty + th - 2, (0.10, 0.10, 0.11) if ti % 2 else (0.112, 0.112, 0.122))
        x = 152 + int(rng.integers(0, 40))
        while x < 1592:
            if kind in ('main', 'voice'):
                ln, gap = int(rng.integers(110, 280)), int(rng.integers(0, 5))
            elif kind == 'music':
                ln, gap = int(rng.integers(500, 800)), int(rng.integers(0, 20))
            elif kind == 'broll':
                ln, gap = int(rng.integers(60, 170)), int(rng.integers(40, 200))
            else:
                ln, gap = int(rng.integers(40, 120)), int(rng.integers(120, 380))
            x1 = min(x + ln, 1592)
            c = np.array(cols[kind]) * rng.uniform(0.85, 1.05)
            cv.rect(x, ty + 1, x1, ty + th - 3, tuple(c * 0.75))
            cv.rect(x, ty + 1, x1, ty + 11, tuple(np.clip(c * 1.1, 0, 1)))
            cv.rect(x + 4, ty + 3, min(x1 - 2, x + 4 + int(rng.integers(20, 70))), ty + 9, tuple(c * 0.35))
            if kind in ('main', 'broll'):
                tx = x + 2
                while tx + 50 < x1:
                    thumb(cv, tx, ty + 13, 50, th - 18, rng)
                    tx += 52
            elif kind in ('voice', 'sfx', 'music'):
                cy = ty + 11 + (th - 14) / 2
                amp = np.abs(np.convolve(rng.normal(0, 1, x1 - x + 8), np.ones(8) / 8, 'same'))[: x1 - x]
                env = 0.5 + 0.5 * np.sin(np.linspace(0, rng.uniform(3, 12), x1 - x)) ** 2
                for i, aa in enumerate(amp * env):
                    hh = min((th - 16) / 2, aa * (th - 16) * 0.9 + 1)
                    cv.rect(x + i, cy - hh, x + i + 1, cy + hh, tuple(np.clip(c * 1.35, 0, 1)))
            cv.frame(x, ty + 1, x1, ty + th - 3, tuple(c * 0.4), 1)
            x = x1 + gap
    cv.frame(1105, 752, 1290, 811, (0.95, 0.85, 0.6), 2)
    cv.rect(929, 622, 931, 990, (0.95, 0.27, 0.25))
    for i in range(7):
        cv.rect(924 + i, 622 + i, 936 - i, 623 + i, (0.95, 0.27, 0.25))
    cv.rect(152, 988, 1592, 994, (0.16, 0.16, 0.17))
    cv.rect(300, 989, 820, 993, (0.32, 0.32, 0.34))
    return cv.image('CC_Screen_Laptop')


def paint_phone():
    W, H = 600, 1300
    cv = Canvas(W, H, (0.055, 0.055, 0.06))
    rng = np.random.default_rng(9)
    cv.words(40, 26, 60, 12, (0.95, 0.95, 0.95), rng)
    cv.rect(500, 28, 560, 40, (0.95, 0.95, 0.95))
    cv.ellipse(300, 34, 60, 18, (0, 0, 0))
    cv.words(40, 90, 200, 20, (0.95, 0.95, 0.95), rng)
    for i in range(3):
        cv.rect(470 + i * 0, 92, 530, 108, (0.9, 0.9, 0.9)) if i == 0 else None
    # avatar with gradient ring
    for r, c in ((76, (0.95, 0.35, 0.55)), (70, (0.98, 0.62, 0.25)), (66, (0.055, 0.055, 0.06))):
        cv.circle(110, 215, r, c)
    cv.circle(110, 215, 60, (0.78, 0.55, 0.42))
    cv.ellipse(110, 250, 46, 30, (0.30, 0.34, 0.45))
    cv.circle(110, 200, 24, (0.88, 0.68, 0.55))
    for i in range(3):
        x = 240 + i * 115
        cv.rect(x, 190, x + 60, 214, (0.97, 0.97, 0.97))
        cv.rect(x - 4, 226, x + 64, 238, (0.6, 0.6, 0.62))
    cv.rect(40, 310, 260, 330, (0.97, 0.97, 0.97))
    cv.words(40, 344, 470, 12, (0.75, 0.75, 0.77), rng)
    cv.words(40, 366, 380, 12, (0.75, 0.75, 0.77), rng)
    cv.rect(40, 400, 290, 446, (0.20, 0.45, 0.95))
    cv.rect(300, 400, 560, 446, (0.18, 0.18, 0.2))
    for i in range(5):
        cv.circle(80 + i * 110, 510, 38, (0.3, 0.3, 0.32))
        cv.circle(80 + i * 110, 510, 34, hsv(rng.random(), 0.5, 0.75))
    cv.rect(0, 574, W, 576, (0.25, 0.25, 0.27))
    cv.rect(100, 580, 200, 584, (0.95, 0.95, 0.95))
    y = 592
    while y < 1210:
        for c in range(3):
            x = c * 201
            thumb(cv, x, y, 198, min(246, 1210 - y), rng, play=rng.random() < 0.35)
        y += 249
    cv.rect(0, 1210, W, H, (0.055, 0.055, 0.06))
    for i in range(5):
        cv.rect(50 + i * 115, 1240, 80 + i * 115, 1268, (0.9, 0.9, 0.9) if i != 2 else (0.95, 0.95, 0.95))
    cv.rect(220, 1284, 380, 1290, (0.9, 0.9, 0.9))
    # rounded corners
    r = 70
    for (cx, cy) in ((r, r), (W - r, r), (r, H - r), (W - r, H - r)):
        m = ((cv.xx - cx) ** 2 + (cv.yy - cy) ** 2 > r * r) & \
            (np.abs(cv.xx - cx) <= r) & (np.abs(cv.yy - cy) <= r) & \
            (((cv.xx < r) | (cv.xx > W - r)) & ((cv.yy < r) | (cv.yy > H - r)))
        cv.a[m, :3] = 0
    return cv.image('CC_Screen_Phone')

# =================================================================== props

def P(name):
    return bpy.data.materials['CC_' + name]


def build_desk():
    mk('Desk_Top', bm_box(3.0, 2.0, 0.04), MATS['wood'], loc=(0, 0, -0.04), col='CC_Desk', bev=(0.003, 2))
    mk('Desk_Mat', bm_rrect(0.80, 0.38, Z_MAT, 0.018), MATS['felt'], loc=(0.02, 0.0, 0), rot=(0, 0, D(1.2)),
       col='CC_Desk', bev=(0.0008, 2))


def build_laptop():
    g = empty('Laptop', (-0.062, -0.022, Z_MAT), (0, 0, D(-2.5)))
    mk('Laptop_Base', bm_rrect(0.304, 0.212, 0.011, 0.011), P('Alu_Silver'), g, bev=(0.0016, 3))
    mk('Laptop_KeyWell', bm_rrect(0.281, 0.112, 0.0003, 0.004), P('Interior'), g, (0, 0.036, 0.0108))
    # keys
    bm = bmesh.new()
    rows = [([1] * 14, 0.55), ([1] * 13 + [1.5], 1), ([1.5] + [1] * 13, 1), ([1.8] + [1] * 11 + [1.8], 1),
            ([2.35] + [1] * 10 + [2.35], 1), ([1, 1, 1, 1.25, 5.3, 1.25, 1, 1, 1, 1], 1)]
    gap, width = 0.0024, 0.276
    y = 0.036 + 0.054
    for ws, hf in rows:
        u = (width - gap * (len(ws) - 1)) / sum(ws)
        kh = u * hf * 0.98
        y -= kh / 2
        x = -width / 2
        for w in ws:
            kw = u * w
            r = bmesh.ops.create_cube(bm, size=1.0)
            for v in r['verts']:
                v.co = Vector((x + kw / 2 + v.co.x * (kw - 0.0006), y + v.co.y * (kh - 0.0006), 0.0112 + (v.co.z + 0.5) * 0.0011))
            x += kw + gap
        y -= kh / 2 + gap
    mk('Laptop_Keys', bm, P('Keys'), g, bev=(0.0004, 2))
    mk('Laptop_Trackpad', bm_rrect(0.128, 0.080, 0.0002, 0.005), P('Trackpad'), g, (0, -0.058, 0.0109))
    for sx in (-1, 1):
        mk(f'Laptop_Foot_{sx}', bm_box(0.06, 0.004, 0.0004), P('Interior'), g, (sx * 0.12, 0.104, 0.0108))
    # lid, hinged at the back edge, opened so the screen leans back 42 deg from the desk
    lid = empty('Laptop_Lid', (0, 0.106, 0.0105), (D(42), 0, 0), g)
    mk('Laptop_Lid_Shell', bm_rrect(0.304, 0.208, 0.0048, 0.011), P('Alu_Silver'), lid, (0, 0.104, -0.0048), bev=(0.0015, 3))
    mk('Laptop_Bezel', bm_rrect(0.298, 0.203, 0.0002, 0.009), P('Black_Glass'), lid, (0, 0.104, 0.0))
    scr = m_screen('CC_Screen_Laptop', paint_laptop(), 3.6)
    uv_plane('Laptop_Display', 0.2848, 0.178, scr, lid, (0, 0.1055, 0.00024))
    mk('Laptop_Cam', bm_cyl(0.0012, 0.0001, 16), P('Interior'), lid, (0, 0.2005, 0.00024))
    # post-it on the palm rest
    note(g, 'Note_Laptop', 'yellow', (0.112, -0.062, 0.0111), D(-6), size=0.052,
         lines=[('export 4K', 0.0075, 0.010), ('@ 60fps !', 0.0068, -0.002), ('LUT: warm2', 0.0058, -0.0135)])
    return g


def build_lens(g, rear_cap=False, hood=False):
    """Lens along local +z, mount at z=0."""
    mk(g.name + '_Mount', bm_lathe([(0.0, 0.0), (0.0275, 0.0), (0.0275, 0.0035), (0.031, 0.0035), (0.031, 0.007), (0.0, 0.007)]),
       P('Steel'), g, bev=(0.0003, 2))
    mk(g.name + '_Barrel', bm_lathe([(0.0, 0.007), (0.032, 0.007), (0.0338, 0.011), (0.0338, 0.030), (0.0, 0.030)]),
       P('Black_Satin'), g, bev=(0.0005, 2))
    mk(g.name + '_FocusRing', bm_lathe([(0.0336, 0.030), (0.0356, 0.0315), (0.0356, 0.0535), (0.0336, 0.055)]),
       P('Rubber_Knurl'), g)
    mk(g.name + '_SilverLine', bm_torus(0.0339, 0.00045, 96, 8), P('Steel'), g, (0, 0, 0.0298))
    mk(g.name + '_FrontRing', bm_lathe([(0.0336, 0.055), (0.0340, 0.0655), (0.0326, 0.0718), (0.0292, 0.0718),
                                        (0.0292, 0.0702), (0.0262, 0.0665), (0.0242, 0.0625), (0.0242, 0.058)]),
       P('Plastic_Gloss'), g, bev=(0.0003, 2))
    mk(g.name + '_Inner', bm_lathe([(0.0242, 0.058), (0.0242, 0.031), (0.0, 0.031)]), P('Interior'), g)
    prof = [(0.0, 0.0588), (0.0244, 0.0588), (0.0244, 0.0612)]
    for i in range(1, 9):
        t = i / 8
        r = 0.0244 * (1 - t)
        prof.append((max(r, 0.0), 0.0612 + 0.0036 * (1 - (r / 0.0244) ** 2)))
    mk(g.name + '_FrontGlass', bm_lathe(prof[:-1] + [(0.0, 0.0648)]), MATS['glass'], g)
    mk(g.name + '_InnerGlass', bm_lathe([(0.0, 0.044), (0.018, 0.044), (0.018, 0.046), (0.0, 0.0485)]), MATS['glass'], g)
    ring_text(g.name + '_Txt', '35mm 1:1.8  ' + '\u00d8' + '58', 0.0309, 0.0021, 0.0719, P('Paint_White'), g, a_center=90)
    ring_text(g.name + '_TxtB', 'OPTICAL  STABILIZER', 0.0309, 0.0018, 0.0719, P('Paint_White'), g, a_center=-90)
    if rear_cap:
        mk(g.name + '_RearCap', bm_lathe([(0.0, -0.012), (0.0300, -0.012), (0.0310, -0.010), (0.0310, -0.001), (0.0290, 0.0), (0.0, 0.0)]),
           P('Cap_Knurl'), g, bev=(0.0005, 2))


def build_camera():
    g = empty('CameraBody', (0.305, -0.015, Z_MAT), (0, 0, D(-28)))
    mk('Cam_Body', bm_rrect(0.126, 0.040, 0.056, 0.008), MATS['leatherette'], g, bev=(0.0015, 3))
    mk('Cam_Top', bm_rrect(0.126, 0.040, 0.018, 0.008), P('Mag_Black'), g, (0, 0, 0.056), bev=(0.002, 3))
    mk('Cam_Grip', bm_rrect(0.034, 0.028, 0.068, 0.011), MATS['leatherette'], g, (0.044, -0.026, 0.0), bev=(0.004, 4))
    mk('Cam_Hump', bm_box(0.046, 0.040, 0.016), P('Mag_Black'), g, (-0.006, 0.001, 0.072), bev=(0.005, 4))
    mk('Cam_HotShoe', bm_box(0.020, 0.019, 0.0016), P('Steel'), g, (-0.006, 0.002, 0.088), bev=(0.0004, 2))
    mk('Cam_HotShoeSlot', bm_box(0.014, 0.017, 0.0004), P('Interior'), g, (-0.006, 0.002, 0.0896))
    mk('Cam_ModeDial', bm_cyl(0.0125, 0.009), P('Dial_Knurl'), g, (-0.044, 0.003, 0.074), bev=(0.0006, 2))
    ring_text('Cam_ModeTxt', 'M A S P', 0.0088, 0.0026, 0.0832, P('Paint_White'), g, a_center=60, fk='sansb')
    ring_text('Cam_ModeTxt2', 'C1 C2', 0.0088, 0.0022, 0.0832, P('Paint_White'), g, a_center=230, fk='sansb')
    # remove the mode text from its ring parent offset: ring_text centers on the parent origin, shift them
    for o in list(g.children):
        if o.name.startswith('Cam_ModeTxt'):
            o.location.x += -0.044
            o.location.y += 0.003
    mk('Cam_ExpDial', bm_cyl(0.0105, 0.007), P('Dial_Knurl'), g, (0.030, 0.008, 0.074), bev=(0.0006, 2))
    mk('Cam_Shutter_Ring', bm_cyl(0.0092, 0.0022), P('Mag_Black'), g, (0.045, -0.028, 0.068), bev=(0.0005, 2))
    mk('Cam_Shutter', bm_cyl(0.0058, 0.0042), P('Steel'), g, (0.045, -0.028, 0.068), bev=(0.0008, 3))
    mk('Cam_RecDot', bm_cyl(0.0022, 0.0012), P('Card_Red'), g, (0.018, -0.006, 0.074), bev=(0.0004, 2))
    mk('Cam_Eyecup', bm_box(0.040, 0.012, 0.026), P('Rubber'), g, (-0.006, 0.024, 0.052), bev=(0.004, 4))
    mk('Cam_Lug_L', bm_box(0.004, 0.008, 0.010), P('Steel'), g, (-0.064, 0.004, 0.060), bev=(0.0012, 2))
    mk('Cam_Lug_R', bm_box(0.004, 0.008, 0.010), P('Steel'), g, (0.064, 0.004, 0.060), bev=(0.0012, 2))
    mk('Cam_LensMount', bm_cyl(0.031, 0.003), P('Steel'), g, (-0.006, -0.020, 0.038), (D(90), 0, 0))
    ln = empty('Cam_Lens', (-0.006, -0.023, 0.038), (D(90), 0, 0), g)
    build_lens(ln)
    text('Cam_Label', 'FX-7 MkII', 0.0042, 'sansb', P('Paint_White'), g, (-0.040, -0.0205, 0.064), (D(90), 0, 0), align='CENTER')
    # strap: flat ribbon off to the side
    strap = [(-0.066, 0.004, 0.062), (-0.078, 0.01, 0.03), (-0.095, 0.03, 0.002), (-0.12, 0.05, 0.0007),
             (-0.14, 0.09, 0.0007), (-0.12, 0.13, 0.0007), (-0.07, 0.125, 0.0007), (-0.035, 0.095, 0.0007)]
    o = curve('Cam_Strap', strap, P('Rubber'), g, bev=0.0, kind='NURBS', res=24)
    o.data.extrude = 0.0
    o.data.bevel_mode = 'OBJECT'
    prof = curve('Cam_Strap_Profile', [(0, -0.009, 0), (0.0012, -0.009, 0), (0.0012, 0.009, 0), (0, 0.009, 0)],
                 P('Rubber'), None, bev=0.0, closed=True)
    prof.hide_render = True
    prof.hide_viewport = True
    o.data.bevel_object = prof
    o.data.twist_mode = 'Z_UP'
    return g


def build_upright_lens():
    g = empty('SpareLens', (0.432, 0.236, 0.012), (0, 0, D(17)))
    build_lens(g, rear_cap=True)
    cap = empty('LensCap', (0.488, 0.088, 0.0), (0, 0, D(-33)))
    mk('LensCap_Body', bm_lathe([(0.0, 0.0), (0.0298, 0.0), (0.0308, 0.0015), (0.0308, 0.0072), (0.0290, 0.0085), (0.0, 0.0085)]),
       P('Plastic_Black'), cap, bev=(0.0005, 2))
    mk('LensCap_Center', bm_lathe([(0.0, 0.0085), (0.0175, 0.0085), (0.0170, 0.0092), (0.0, 0.0092)]), P('Plastic_Gloss'), cap)
    for sx in (-1, 1):
        mk(f'LensCap_Pinch_{sx}', bm_box(0.004, 0.022, 0.0012), P('Plastic_Black'), cap, (sx * 0.024, 0, 0.0085), bev=(0.0005, 2))
    text('LensCap_Txt', 'Ø58', 0.0045, 'sansb', P('Paint_White'), cap, (0, 0.0115, 0.0093), align='CENTER')


def build_ringlight():
    g = empty('RingLight', (-0.565, 0.318, 0.0), (0, 0, D(10)))
    mk('Ring_Housing', bm_lathe([(0.150, 0.0), (0.180, 0.0), (0.184, 0.006), (0.184, 0.026), (0.180, 0.030),
                                 (0.150, 0.030), (0.146, 0.026), (0.146, 0.006)], 160, closed=True), P('Plastic_White'), g)
    mk('Ring_Diffuser', bm_lathe([(0.151, 0.030), (0.179, 0.030), (0.1785, 0.0318), (0.1515, 0.0318)], 160, closed=True),
       MATS['diffuser'], g)
    pod = empty('Ring_Control', (0.0, -0.187, 0.0), (0, 0, 0), g)
    mk('Ring_CtrlBox', bm_rrect(0.050, 0.022, 0.020, 0.005), P('Plastic_White'), pod, bev=(0.002, 3))
    for i, dx in enumerate((-0.014, 0.0, 0.014)):
        mk(f'Ring_Btn_{i}', bm_cyl(0.0035, 0.0018), P('Plastic_Black'), pod, (dx, -0.002, 0.020), bev=(0.0005, 2))
    # USB cable trailing off frame
    curve('Ring_Cable', [(-0.565 + 0.02, 0.318 - 0.20, 0.002), (-0.50, 0.08, 0.0018), (-0.53, 0.0, 0.0018),
                         (-0.60, -0.05, 0.0018), (-0.70, -0.02, 0.0018)], P('Cable_White'), None, bev=0.0018, kind='NURBS')


def note(parent, name, color, loc, rotz, size=0.076, lines=(), sketch=None, fk='hand', ink='Ink_Black'):
    """Sticky note: glued along the top edge, bottom edge curls up slightly."""
    g = empty(name, loc, (0, 0, rotz), parent)
    half = size / 2

    def lift(y):
        t = (half - y) / size
        return 0.0016 * max(0.0, (t - 0.45) / 0.55) ** 2

    bm = bmesh.new()
    n = 12
    verts = []
    for j in range(n + 1):
        row = []
        for i in range(n + 1):
            x = -half + size * i / n
            y = -half + size * j / n
            row.append(bm.verts.new((x, y, 0.00012 + lift(y))))
        verts.append(row)
    for j in range(n):
        for i in range(n):
            bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
    o = mk(name + '_Paper', bm, MATS['note_' + color], g)
    so = o.modifiers.new('Solidify', 'SOLIDIFY')
    so.thickness = 0.00012
    inkm = P(ink)
    for i, (s, sz, yy) in enumerate(lines):
        text(f'{name}_L{i}', s, sz, ('printb' if i == 0 and fk == 'hand' else ('print' if fk == 'hand' else fk)), inkm, g, (RND.uniform(-0.0012, 0.0012), yy, 0.00028 + lift(yy)),
             (0, 0, D(RND.uniform(-2.5, 2.5))), align='CENTER')
    if sketch:
        for k, pts in enumerate(sketch):
            pts3 = [(x + RND.uniform(-0.0002, 0.0002), y + RND.uniform(-0.0002, 0.0002), 0.00028 + lift(y)) for x, y, *_ in pts]
            curve(f'{name}_S{k}', pts3, inkm, g, bev=0.00042)
    return g


def rect_pts(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0 - 0.0006)]


def build_notes():
    F = rect_pts(-0.031, -0.004, 0.031, 0.031)
    # 1 hook: surprised face
    s1 = [F, circle_pts(-0.006, 0.0135, 0.0095, 30, 0.04), circle_pts(-0.0095, 0.016, 0.0007, 8),
          circle_pts(-0.0025, 0.016, 0.0007, 8), circle_pts(-0.006, 0.009, 0.0022, 14, 0.05),
          [(0.010, 0.026), (0.0095, 0.012)], [(0.015, 0.026), (0.0145, 0.012)],
          circle_pts(0.0095, 0.0085, 0.0006, 6), circle_pts(0.0145, 0.0085, 0.0006, 6)]
    # 2 b-roll: cup with steam
    s2 = [F, [(-0.010, 0.020), (-0.008, 0.002), (0.006, 0.002), (0.008, 0.020), (-0.010, 0.020)],
          circle_pts(0.010, 0.012, 0.004, 14, 0.0, a0=-90, a1=90),
          [(-0.004 + 0.0015 * math.sin(i), 0.022 + 0.0011 * i) for i in range(7)],
          [(0.002 + 0.0015 * math.sin(i + 1), 0.022 + 0.0011 * i) for i in range(7)],
          [(-0.026, 0.0), (-0.016, 0.0)], [(0.016, 0.0), (0.026, 0.0)]]
    # 3 talk: person + zoom arrows
    s3 = [F, circle_pts(0.0, 0.019, 0.0045, 20, 0.03), circle_pts(0.0, -0.002, 0.012, 20, 0.02, a0=20, a1=160),
          [(-0.027, 0.028), (-0.018, 0.021)], [(-0.018, 0.021), (-0.0215, 0.0212)], [(-0.018, 0.021), (-0.0185, 0.0245)],
          [(0.027, 0.028), (0.018, 0.021)], [(0.018, 0.021), (0.0215, 0.0212)], [(0.018, 0.021), (0.0185, 0.0245)]]
    # 4 call to action: subscribe button + cursor
    s4 = [F, rect_pts(-0.019, 0.008, 0.015, 0.020),
          [(0.010, 0.006), (0.010, -0.002), (0.012, 0.0005), (0.0145, -0.002), (0.0155, -0.001), (0.013, 0.0015),
           (0.016, 0.0015), (0.010, 0.006)]]
    n1 = note(None, 'Note_1_Hook', 'yellow', (-0.258, 0.075, Z_MAT), D(4), lines=[('1. HOOK', 0.0098, -0.0145), ('"wait for it..." 3s', 0.0060, -0.0275)], sketch=s1)
    n2 = note(None, 'Note_2_Broll', 'pink', (-0.333, 0.068, Z_MAT + 0.0002), D(-7), lines=[('2. B-ROLL', 0.0098, -0.0145), ('pour, slow-mo 120', 0.0060, -0.0275)], sketch=s2)
    n3 = note(None, 'Note_3_Talk', 'blue', (-0.262, -0.012, Z_MAT), D(-3), lines=[('3. TALK', 0.0098, -0.0145), ('mid shot, 35mm', 0.0060, -0.0275)], sketch=s3)
    n4 = note(None, 'Note_4_CTA', 'green', (-0.336, -0.020, Z_MAT + 0.0002), D(6), lines=[('4. CTA', 0.0098, -0.0145), ('end screen 20s', 0.0060, -0.0275)], sketch=s4)
    text('Note_4_SUB', 'SUBSCRIBE', 0.0042, 'hand', P('Ink_Black'), n4, (-0.002, 0.0138, 0.0004), align='CENTER')
    text('Note_1_Bang', 'WOW', 0.0038, 'hand', P('Ink_Black'), n1, (-0.006, 0.0255, 0.0004), (0, 0, D(-8)), align='CENTER')
    # to-do note on the bare wood
    note(None, 'Note_5_Todo', 'orange', (-0.468, -0.040, 0.0), D(-12), lines=[
        ('UPLOAD FRI 7PM', 0.0078, 0.025), ('- thumbnail x3', 0.0068, 0.0115), ('- captions EN/ID', 0.0068, 0.0005),
        ('- color grade', 0.0068, -0.0105), ('- reply comments', 0.0068, -0.0215)],
        sketch=[[(-0.033, 0.0185), (0.033, 0.0185)], [(-0.027, -0.009), (-0.004, -0.0115)]], ink='Ink_Blue')
    # marker
    pen = empty('Marker', (-0.455, 0.120, 0.0074), (0, D(90), D(-118)))
    mk('Marker_Body', bm_lathe([(0.0, 0.0), (0.0058, 0.0), (0.0068, 0.003), (0.0068, 0.092), (0.0, 0.092)]), P('Marker_Body'), pen, bev=(0.0004, 2))
    mk('Marker_Band', bm_lathe([(0.0, 0.040), (0.0069, 0.040), (0.0069, 0.068), (0.0, 0.068)]), P('Paint_White'), pen)
    mk('Marker_Cap', bm_lathe([(0.0, 0.088), (0.0074, 0.088), (0.0074, 0.128), (0.0065, 0.132), (0.0, 0.132)]), P('Marker_Body'), pen, bev=(0.0005, 2))
    mk('Marker_Clip', bm_box(0.002, 0.004, 0.032), P('Marker_Body'), pen, (0.0076, 0.0, 0.095), bev=(0.0006, 2))
    text('Marker_Txt', 'PERMANENT', 0.0042, 'sansb', P('Ink_Black'), pen, (-0.00705, 0.0, 0.054), (0, D(-90), 0), align='CENTER')


def build_mug():
    sau = empty('Saucer', (0.128, -0.258, 0.0))
    mk('Saucer_Body', bm_lathe([(0.0, 0.0), (0.040, 0.0), (0.043, 0.002), (0.065, 0.0095), (0.0665, 0.0108), (0.064, 0.0112),
                                (0.046, 0.0052), (0.034, 0.0042), (0.0, 0.0042)], 128), MATS['ceramic'], sau, bev=(0.0005, 2))
    g = empty('Mug', (0.0, 0.0, 0.0042), (0, 0, D(118)), sau)
    mk('Mug_Body', bm_lathe([(0.0, 0.003), (0.034, 0.0), (0.0385, 0.0015), (0.0408, 0.008), (0.0412, 0.088), (0.0405, 0.0915),
                             (0.0384, 0.0915), (0.0374, 0.086), (0.0372, 0.012), (0.0, 0.009)], 128), MATS['ceramic'], g, bev=(0.0006, 2))
    mk('Mug_Coffee', bm_lathe([(0.0, 0.0775), (0.0371, 0.0775), (0.0373, 0.0782), (0.0, 0.0782)], 128), MATS['coffee'], g)
    curve('Mug_Handle', [(0.038, 0, 0.078), (0.060, 0, 0.078), (0.067, 0, 0.060), (0.066, 0, 0.038), (0.056, 0, 0.022), (0.038, 0, 0.020)],
          MATS['ceramic'], g, bev=0.0052, kind='NURBS', res=24)
    sp = empty('Spoon', (0.0, -0.050, 0.0108), (0, 0, D(-24)), sau)
    bowl = mk('Spoon_Bowl', bm_sphere(0.010, 32, 16), P('Steel'), sp, (0.0, 0.0, 0.0015))
    bowl.scale = (1.0, 1.45, 0.22)
    hd = curve('Spoon_Handle', [(0.0, 0.012, 0.0016), (0.0, 0.040, 0.0035), (0.0, 0.070, 0.0030)], P('Steel'), sp, bev=0.0016, kind='NURBS')
    hd.scale = (1.0, 1.0, 0.5)


def build_headphones():
    g = empty('Headphones', (0.212, 0.250, 0.0), (0, 0, D(-8)))
    for sx in (-1, 1):
        cup = empty(f'HP_Cup_{sx}', (sx * 0.083, 0.0, 0.0), (0, 0, D(sx * 8)), g)
        cup.scale = (1.0, 1.18, 1.0)
        mk(f'HP_Cushion_{sx}', bm_torus(0.031, 0.011, 96, 24), P('Leather'), cup, (0, 0, 0.011))
        mk(f'HP_Shell_{sx}', bm_lathe([(0.0, 0.037), (0.028, 0.0365), (0.039, 0.032), (0.043, 0.024), (0.043, 0.013), (0.0, 0.013)], 96),
           P('Headphone_Shell'), cup, bev=(0.0008, 2))
        mk(f'HP_Plate_{sx}', bm_lathe([(0.0, 0.0368), (0.026, 0.0368), (0.0255, 0.0374), (0.0, 0.0374)], 96), P('Mag_Black'), cup)
        mk(f'HP_Yoke_{sx}', bm_torus(0.046, 0.0028, 64, 10), P('Steel'), cup, (0, 0, 0.022))
    band = [(-0.083, 0.054, 0.022), (-0.090, 0.090, 0.016), (-0.058, 0.130, 0.010), (0.0, 0.146, 0.008),
            (0.058, 0.130, 0.010), (0.090, 0.090, 0.016), (0.083, 0.054, 0.022)]
    b = curve('HP_Band', band, P('Headphone_Shell'), g, bev=0.0075, kind='NURBS', res=24)
    b.scale = (1.0, 1.0, 1.0)
    b.data.bevel_mode = 'OBJECT'
    prof = curve('HP_Band_Profile', rect_pts(-0.0035, -0.016, 0.0035, 0.016)[:-1], P('Headphone_Shell'), None, bev=0.0, closed=True, kind='NURBS')
    prof.hide_render = True
    prof.hide_viewport = True
    b.data.bevel_object = prof
    b.data.twist_mode = 'Z_UP'
    b.data.use_fill_caps = True
    pad = [(-0.060, 0.115, 0.004), (-0.030, 0.134, 0.0035), (0.0, 0.138, 0.0035), (0.030, 0.134, 0.0035), (0.060, 0.115, 0.004)]
    curve('HP_BandPad', pad, P('Leather'), g, bev=0.0055, kind='NURBS', res=24)
    for sx in (-1, 1):
        curve(f'HP_Arm_{sx}', [(sx * 0.083, 0.046, 0.022), (sx * 0.084, 0.056, 0.022)], P('Steel'), g, bev=0.003)


def build_mic():
    g = empty('Mic', (-0.392, -0.262, 0.0275), (0, D(90), D(24)))
    mk('Mic_Body', bm_lathe([(0.0, 0.0), (0.020, 0.0), (0.0248, 0.003), (0.0252, 0.096), (0.0, 0.096)], 96), P('Mic_Body'), g, bev=(0.0006, 2))
    mk('Mic_Grille', bm_lathe([(0.0, 0.096), (0.0272, 0.096), (0.0275, 0.150), (0.0245, 0.163), (0.016, 0.171), (0.0, 0.1735)], 96),
       MATS['grille'], g)
    mk('Mic_Ring', bm_torus(0.0265, 0.0013, 96, 10), P('Steel'), g, (0, 0, 0.096))
    mk('Mic_Knob', bm_cyl(0.0065, 0.004), P('Dial_Knurl'), g, (-0.0245, 0.0, 0.050), (0, D(-90), 0))
    mk('Mic_LED', bm_cyl(0.0012, 0.0008, 16), P('LED_Green'), g, (-0.0251, 0.0, 0.066), (0, D(-90), 0))
    mk('Mic_USB', bm_box(0.009, 0.004, 0.006), P('Steel'), g, (0, 0, -0.004))
    # cable from the mic base off to the bottom-left
    curve('Mic_Cable', [(-0.398, -0.2645, 0.026), (-0.410, -0.272, 0.012), (-0.425, -0.295, 0.0023), (-0.42, -0.325, 0.0022), (-0.45, -0.36, 0.0022), (-0.50, -0.34, 0.0022), (-0.53, -0.29, 0.0022),
                        (-0.58, -0.30, 0.0022), (-0.66, -0.38, 0.0022)], P('Cable_Black'), None, bev=0.0022, kind='NURBS')


def build_phone():
    g = empty('Phone', (-0.128, -0.270, 0.0), (0, 0, D(83)))
    mk('Phone_Body', bm_rrect(0.0715, 0.1470, 0.0080, 0.0095, 12), P('Phone_Frame'), g, bev=(0.0016, 4))
    mk('Phone_Glass', bm_rrect(0.0700, 0.1455, 0.0002, 0.009, 12), P('Black_Glass'), g, (0, 0, 0.0080))
    scr = m_screen('CC_Screen_Phone', paint_phone(), 3.0)
    uv_plane('Phone_Display', 0.0676, 0.1431, scr, g, (0, 0, 0.00824))
    for i, dy in enumerate((0.025, 0.040)):
        mk(f'Phone_Btn_{i}', bm_box(0.0012, 0.010, 0.0035), P('Phone_Frame'), g, (-0.0362, dy, 0.0022), bev=(0.0004, 2))
    # mini tripod with phone clamp
    t = empty('MiniTripod', (0.004, -0.348, 0.0085), (D(-90), 0, D(5)))
    for i, dx in enumerate((-0.0118, 0.0, 0.0118)):
        mk(f'Tripod_Leg_{i}', bm_lathe([(0.0, 0.0), (0.0055, 0.0), (0.0058, 0.003), (0.0058, 0.096), (0.0, 0.098)], 32),
           P('Rubber'), t, (dx, 0.0, 0.0), bev=(0.0004, 2))
        mk(f'Tripod_Tip_{i}', bm_sphere(0.0080, 24, 12), P('Rubber'), t, (dx, 0.0, 0.0))
    mk('Tripod_Hub', bm_cyl(0.0084, 0.012, 48), P('Mag_Black'), t, (0.0, 0.0, 0.098), bev=(0.0015, 2))
    mk('Tripod_Ball', bm_sphere(0.0080, 32, 16), P('Steel'), t, (0.0, 0.0, 0.116))
    mk('Tripod_Clamp', bm_box(0.064, 0.012, 0.016), P('Plastic_Black'), t, (0.0, 0.0, 0.122), bev=(0.003, 3))
    for sx in (-1, 1):
        mk(f'Tripod_Jaw_{sx}', bm_box(0.006, 0.012, 0.012), P('Rubber'), t, (sx * 0.033, 0.0, 0.134), bev=(0.002, 3))


def sd_card(name, loc, rotz, labmat, cap='64GB'):
    g = empty(name, loc, (0, 0, rotz))
    pts = [(-0.012, -0.016), (0.012, -0.016), (0.012, 0.012), (0.008, 0.016), (-0.012, 0.016)]
    mk(name + '_Body', bm_poly(pts, 0.0021), P('Plastic_Black'), g, bev=(0.0003, 2))
    mk(name + '_Label', bm_box(0.0215, 0.020, 0.0001), labmat, g, (0.0, -0.003, 0.0021))
    text(name + '_Cap', cap, 0.0050, 'sansb', P('Paint_White'), g, (-0.009, -0.0045, 0.00222), align='LEFT')
    text(name + '_V', 'V30  U3', 0.0026, 'sansb', P('Paint_White'), g, (-0.009, -0.0105, 0.00222), align='LEFT')
    text(name + '_SD', 'SDXC', 0.0028, 'sansb', P('Paint_White'), g, (-0.009, 0.0045, 0.00222), align='LEFT')
    mk(name + '_Lock', bm_box(0.0012, 0.004, 0.0012), P('Paint_White'), g, (-0.0124, 0.006, 0.0005))
    return g


def build_small_gear():
    sd_card('SD_1', (0.282, -0.226, 0.0), D(-14), P('Card_Red'))
    sd_card('SD_2', (0.316, -0.250, 0.0), D(21), P('Card_Blue'), '128GB')
    sd_card('SD_3', (0.300, -0.288, 0.0), D(-62), P('Card_Gold'), '256GB')
    # card reader with a card half inserted
    rd = empty('CardReader', (0.372, -0.300, 0.0), (0, 0, D(-30)))
    mk('Reader_Body', bm_rrect(0.062, 0.028, 0.0095, 0.004), P('Battery'), rd, bev=(0.0012, 3))
    mk('Reader_Plug', bm_box(0.009, 0.010, 0.0035), P('Steel'), rd, (0.035, 0.0, 0.003))
    sd_card('SD_4', (0.0, 0.0, 0.0), 0, P('Card_Red'), '64GB').parent = rd
    bpy.data.objects['SD_4'].location = (-0.030, 0.0, 0.0035)
    bpy.data.objects['SD_4'].rotation_euler = (0, 0, D(90))
    # batteries
    for i, (x, y, r) in enumerate(((0.478, -0.118, D(8)), (0.470, -0.196, D(-11)))):
        b = empty(f'Battery_{i}', (x, y, 0.0), (0, 0, r))
        mk(f'Battery_{i}_Body', bm_rrect(0.038, 0.056, 0.0158, 0.003), P('Battery'), b, bev=(0.0012, 3))
        mk(f'Battery_{i}_Label', bm_box(0.032, 0.034, 0.0001), P('Label_Grey'), b, (0.0, -0.004, 0.0158))
        text(f'Battery_{i}_T1', 'Li-ion  7.2V', 0.0033, 'sansb', P('Ink_Black'), b, (0.0, 0.004, 0.0160), align='CENTER')
        text(f'Battery_{i}_T2', '2280mAh  16.4Wh', 0.0025, 'sans', P('Ink_Black'), b, (0.0, -0.002, 0.0160), align='CENTER')
        text(f'Battery_{i}_T3', 'NP-F70' if i == 0 else 'NP-F70  #2', 0.0028, 'sansb', P('Ink_Black'), b, (0.0, -0.012, 0.0160), align='CENTER')
        for k, dx in enumerate((-0.010, -0.004, 0.004, 0.010)):
            mk(f'Battery_{i}_Pin{k}', bm_box(0.0025, 0.0012, 0.004), P('Gold'), b, (dx, 0.0281, 0.006))
    # external SSD and cable to the laptop
    s = empty('SSD', (-0.300, -0.128, Z_MAT), (0, 0, D(-6)))
    mk('SSD_Body', bm_rrect(0.096, 0.054, 0.0092, 0.007), P('Alu_Blue'), s, bev=(0.0016, 3))
    mk('SSD_Port', bm_rrect(0.0090, 0.0028, 0.002, 0.0012), P('Interior'), s, (0.0481, 0.0, 0.0034), (0, D(90), 0))
    mk('SSD_LED', bm_cyl(0.0008, 0.0004, 12), P('LED_Green'), s, (0.040, 0.020, 0.0092))
    text('SSD_Txt', '2TB  NVMe', 0.0040, 'sansb', P('Steel'), s, (-0.030, -0.018, 0.0093), align='LEFT')
    curve('SSD_Cable', [(-0.252, -0.132, Z_MAT + 0.0045), (-0.235, -0.135, Z_MAT + 0.0022), (-0.222, -0.120, Z_MAT + 0.0022),
                        (-0.238, -0.095, Z_MAT + 0.0022), (-0.232, -0.072, Z_MAT + 0.0022), (-0.214, -0.062, Z_MAT + 0.005)],
          P('Cable_Black'), None, bev=0.0019, kind='NURBS')


def lav_unit(name, loc, rotz, receiver=False):
    g = empty(name, (loc[0], loc[1], Z_MAT), (0, 0, rotz))
    mk(name + '_Body', bm_rrect(0.031, 0.042, 0.0165, 0.0075, 10), P('Plastic_Black'), g, bev=(0.0025, 4))
    mk(name + '_Band', bm_rrect(0.0312, 0.0422, 0.0016, 0.0076, 10), P('Mag_Black'), g, (0, 0, 0.0115))
    if receiver:
        mk(name + '_Screen', bm_rrect(0.020, 0.011, 0.0002, 0.0015), P('Black_Glass'), g, (0, 0.006, 0.0165))
        for k in range(4):
            mk(f'{name}_Bar{k}', bm_box(0.0016, 0.0012 + 0.0012 * k, 0.00005), P('LED_Green'), g,
               (-0.007 + 0.0024 * k, 0.0026, 0.01672))
        mk(name + '_Jack', bm_cyl(0.0032, 0.004), P('Steel'), g, (0.0, 0.021, 0.008), (D(-90), 0, 0))
    else:
        mk(name + '_Grille', bm_cyl(0.0058, 0.0006, 48), MATS['grille'], g, (0.0, 0.010, 0.0165))
        mk(name + '_LED', bm_cyl(0.0009, 0.0004, 12), P('LED_Green'), g, (0.009, -0.014, 0.0165))
    mk(name + '_Clip', bm_rrect(0.022, 0.030, 0.0015, 0.004), P('Mag_Black'), g, (0, -0.002, -0.0004))
    return g


def build_lav_kit():
    lav_unit('Lav_TX1', (0.322, 0.112), D(-9))
    lav_unit('Lav_TX2', (0.360, 0.120), D(4))
    lav_unit('Lav_RX', (0.395, 0.087), D(-17), receiver=True)


def build_clapper():
    g = empty('Clapper', (-0.262, 0.300, 0.0), (0, 0, D(-11)))
    mk('Clap_Slate', bm_rrect(0.200, 0.160, 0.006, 0.004), P('Plastic_Gloss'), g, bev=(0.0008, 2))
    W = P('Chalk')
    z = 0.0061
    for y in (0.035, 0.0, -0.035):
        mk(f'Clap_HLine_{y}', bm_box(0.188, 0.0012, 0.0001), W, g, (0.0, y, z))
    mk('Clap_VLine_1', bm_box(0.0012, 0.035, 0.0001), W, g, (-0.03, 0.0175, z))
    mk('Clap_VLine_2', bm_box(0.0012, 0.035, 0.0001), W, g, (0.035, 0.0175, z))
    for lbl, x, y in (('PROD.', -0.092, 0.066), ('ROLL', -0.092, 0.031), ('SCENE', -0.025, 0.031), ('TAKE', 0.040, 0.031),
                      ('DIRECTOR', -0.092, -0.004), ('CAMERA', -0.092, -0.039), ('DATE', 0.030, -0.039)):
        text('Clap_L_' + lbl, lbl, 0.0045, 'sansb', W, g, (x, y, z + 0.0001), align='LEFT')
    for s, x, y, sz in (('my channel - VLOG #24', -0.060, 0.052, 0.0095), ('A', -0.072, 0.014, 0.012), ('04', -0.005, 0.014, 0.012),
                        ('2', 0.064, 0.014, 0.012), ('me :)', -0.050, -0.021, 0.010), ('FX-7 / 35mm', -0.060, -0.056, 0.0075),
                        ('05.12', 0.052, -0.056, 0.0075)):
        text('Clap_H_' + s, s, sz, 'hand', W, g, (x, y, z + 0.0001), (0, 0, D(RND.uniform(-2, 2))), align='LEFT')
    for i, y in enumerate((0.0955, 0.1275)):
        mk(f'Clap_Stick_{i}', bm_box(0.200, 0.028, 0.0075 if i == 0 else 0.0072), MATS['stripes'], g, (0.0, y - 0.004 * i, 0.0 if i == 0 else 0.0004), bev=(0.0006, 2))
    mk('Clap_Hinge', bm_cyl(0.0035, 0.010), P('Steel'), g, (-0.097, 0.110, 0.004), (0, D(90), 0))


def build_all():
    build_desk()
    build_laptop()
    build_camera()
    build_upright_lens()
    build_ringlight()
    build_notes()
    build_mug()
    build_headphones()
    build_mic()
    build_phone()
    build_small_gear()
    build_clapper()
    build_lav_kit()

# =================================================================== light, camera, render

def build_lights():
    col = 'CC_Lights'
    ld = bpy.data.lights.new('Window', 'AREA')
    ld.shape = 'RECTANGLE'
    ld.size, ld.size_y = 1.3, 0.9
    ld.energy = 380
    ld.color = (1.0, 0.975, 0.95)
    o = bpy.data.objects.new('Light_Window', ld)
    coll(col).objects.link(o)
    o.location = (-1.9, 0.75, 1.25)
    o.rotation_euler = (Vector((0.05, 0.0, 0.0)) - o.location).to_track_quat('-Z', 'Y').to_euler()
    # slatted blinds just in front of the window -> soft stripes
    # bounce card on the right
    b = mk('Bounce_Card', bm_box(1.2, 1.2, 0.01), P('Bounce'), None, (1.25, 0.0, 0.5), (0, D(-70), 0), col=col, sm=False)
    b.visible_camera = False
    w = bpy.data.worlds.get('CC_World') or bpy.data.worlds.new('CC_World')
    bpy.context.scene.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    wo = [n for n in w.node_tree.nodes if n.type == 'OUTPUT_WORLD']
    if wo and not wo[0].inputs['Surface'].is_linked:
        w.node_tree.links.new(bg.outputs[0], wo[0].inputs['Surface'])
    bg.inputs['Color'].default_value = (0.62, 0.70, 0.85, 1)
    bg.inputs['Strength'].default_value = 0.15


def build_camera_obj():
    cd = bpy.data.cameras.new('CAM_TopDown')
    cd.lens = 50
    cd.sensor_width = 36
    cd.sensor_fit = 'HORIZONTAL'
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = 4.5
    cd.dof.aperture_blades = 7
    cd.dof.aperture_rotation = D(12)
    cd.dof.focus_distance = 1.435
    cd.clip_start = 0.05
    o = bpy.data.objects.new('CAM_TopDown', cd)
    coll('CC_Camera').objects.link(o)
    o.location = (0.0, 0.0, 1.47)
    o.rotation_euler = (D(0.9), D(-0.6), D(0.5))
    bpy.context.scene.camera = o
    return o


def gpu():
    try:
        p = bpy.context.preferences.addons['cycles'].preferences
        p.compute_device_type = 'OPTIX'
        p.get_devices()
        for d in p.devices:
            d.use = d.type == 'OPTIX'
    except Exception as e:
        print('GPU setup failed', e)


def render_settings(samples=1024, res=(3000, 2000), pct=100):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'GPU'
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.01
    s.cycles.use_denoising = True
    s.cycles.denoiser = 'OPTIX'
    s.cycles.max_bounces = 12
    s.cycles.diffuse_bounces = 4
    s.cycles.glossy_bounces = 6
    s.cycles.transmission_bounces = 12
    s.cycles.transparent_max_bounces = 12
    s.cycles.caustics_reflective = False
    s.cycles.caustics_refractive = False
    s.cycles.blur_glossy = 0.5
    s.cycles.sample_clamp_indirect = 8.0
    s.render.resolution_x, s.render.resolution_y = res
    s.render.resolution_percentage = pct
    s.render.film_transparent = False
    s.view_settings.view_transform = 'AgX'
    for look in ('AgX - Medium High Contrast', 'Medium High Contrast'):
        try:
            s.view_settings.look = look
            break
        except Exception:
            pass
    s.view_settings.exposure = -0.6
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_depth = '16'


def setup_compositor():
    s = bpy.context.scene
    ng = bpy.data.node_groups.get('CC_Comp') or bpy.data.node_groups.new('CC_Comp', 'CompositorNodeTree')
    for n in list(ng.nodes):
        ng.nodes.remove(n)
    for it in list(ng.interface.items_tree):
        ng.interface.remove(it)
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = ng.nodes.new('CompositorNodeRLayers')
    ld = ng.nodes.new('CompositorNodeLensdist')
    for k, v in (('Distortion', -0.004), ('Dispersion', 0.004)):
        try:
            ld.inputs[k].default_value = v
        except Exception:
            pass
    gl = ng.nodes.new('CompositorNodeGlare')
    for k, v in (('Type', 'Bloom'), ('Quality', 'High'), ('Threshold', 1.2), ('Strength', 0.12), ('Size', 0.5)):
        try:
            gl.inputs[k].default_value = v
        except Exception:
            pass
    out = ng.nodes.new('NodeGroupOutput')
    ng.links.new(rl.outputs['Image'], ld.inputs['Image'])
    ng.links.new(ld.outputs['Image'], gl.inputs['Image'])
    ng.links.new(gl.outputs['Image'], out.inputs[0])
    s.compositing_node_group = ng
    s.render.use_compositing = True


def post(src, dst, vignette=0.24, grain=0.011, seed=4):
    """Real-camera finish: vignette + luminance grain (numpy)."""
    img = bpy.data.images.load(src, check_existing=False)
    img.colorspace_settings.name = 'Non-Color'
    W, H = img.size
    a = np.empty(W * H * 4, np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(H, W, 4)
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / math.sqrt(2)
    v = 1.0 - vignette * np.clip(r, 0, 1) ** 2.2
    a[..., :3] *= v[..., None]
    rng = np.random.default_rng(seed)
    lum = a[..., :3].mean(axis=2, keepdims=True)
    g = rng.normal(0, 1, (H, W, 1)).astype(np.float32)
    g = (g + np.roll(g, 1, 0) + np.roll(g, 1, 1)) / 1.7
    gc = rng.normal(0, 0.35, (H, W, 3)).astype(np.float32)
    amp = grain * (1.25 - 0.7 * lum)
    a[..., :3] = np.clip(a[..., :3] + (g + gc) * amp, 0, 1)
    out = bpy.data.images.new('post_out', W, H, alpha=False)
    out.pixels.foreach_set(a.ravel())
    out.filepath_raw = dst
    out.file_format = 'PNG'
    out.save()
    bpy.data.images.remove(out)
    bpy.data.images.remove(img)


def build():
    clear_scene()
    build_materials()
    build_all()
    build_lights()
    build_camera_obj()
    render_settings()
    setup_compositor()
    return {'objects': len(bpy.data.objects)}


def render_to(path, samples, pct):
    s = bpy.context.scene
    s.cycles.samples = samples
    s.render.resolution_percentage = pct
    s.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f'RENDERED {path} in {time.time() - t:.1f}s')


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if argv:
        gpu()
        blend = os.path.join(PROJ, 'blender', NAME + '.blend')
        if 'build' in argv:
            print(build())
            bpy.ops.wm.save_as_mainfile(filepath=blend)
        scratch = os.environ.get('CC_SCRATCH', os.path.join(PROJ, 'blender'))
        if 'preview' in argv:
            p = os.path.join(scratch, 'preview.png')
            render_to(p, 96, 32)
        if 'mid' in argv:
            p = os.path.join(scratch, 'mid.png')
            render_to(p, 256, 60)
        if 'final' in argv:
            raw = os.path.join(scratch, NAME + '_raw.png')
            render_to(raw, 1024, 100)
            dst = os.path.join(PROJ, 'images', f'{NAME}_content-creator-topdown_{DATE}.png')
            post(raw, dst)
            print('FINAL', dst)
