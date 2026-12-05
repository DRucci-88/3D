# Farmer Animal v02: photoreal pass on top of v01.
# What changes vs v01: real HDRI world (Blender's bundled courtyard.exr) + low sun with dappled leaf shadows,
# displaced weathered planks with nails and grain grooves (geometry, not just bump), barb-by-barb feathers,
# flat straw strands by the hundred, fibrous twisted twine, heaped feed pellets, dirtier/varied eggs,
# a curved ledger with dog-ear and coffee ring where the writing follows the paper.
#   blender -b -P desk-setup-profession_farmer-animal_v02_blender.py -- build preview|mid|final
import bpy, bmesh, math, random, os, sys
import numpy as np
from mathutils import Vector, Matrix, Euler
from mathutils import noise as mn

_HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else r"C:\le\3d\desk-setup-profession\blender"
_V1 = os.path.join(_HERE, 'desk-setup-profession_farmer-animal_v01_blender.py')
_ns = {'__name__': 'fm_lib', '__file__': _V1}
exec(open(_V1, encoding='utf-8').read(), _ns)
globals().update({k: v for k, v in _ns.items() if not k.startswith('__')})

NAME = 'desk-setup-profession_farmer-animal_v02'
VIEW = 'topdown'
R2 = random.Random(77)
D = math.radians
HDRI = r"C:\Program Files\Blender Foundation\Blender 5.3\5.3\datafiles\studiolights\world\courtyard.exr"

# =================================================================== utilities

def to_mesh_on(o, target, offset=0.00018):
    """Turn a text/curve object into a mesh that is shrink-wrapped onto a (curved) paper surface."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    if not me.materials and o.data.materials:
        me.materials.append(o.data.materials[0])
    m = bpy.data.objects.new(o.name + '_M', me)
    coll('CC_Props').objects.link(m)
    m.parent = o.parent
    m.matrix_parent_inverse = o.matrix_parent_inverse.copy()
    m.location, m.rotation_euler, m.scale = o.location.copy(), o.rotation_euler.copy(), o.scale.copy()
    if o.type == 'MESH':
        sd = m.modifiers.new('Dense', 'SUBSURF')
        sd.subdivision_type = 'SIMPLE'
        sd.levels = sd.render_levels = 6
    sw = m.modifiers.new('Wrap', 'SHRINKWRAP')
    sw.target = target
    sw.wrap_method = 'PROJECT'
    sw.use_project_z = True
    sw.use_negative_direction = True
    sw.use_positive_direction = True
    sw.offset = offset
    bpy.data.objects.remove(o, do_unlink=True)
    return m

# =================================================================== materials

def build_v2_materials():
    # weathered barn wood driven by the per-vertex 'grain' attribute baked from the displacement
    m, nt, out = new_mat('FM2_BarnWood')
    b = principled(nt, out, Roughness=0.8)
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'grain'
    ed = nt.nodes.new('ShaderNodeAttribute'); ed.attribute_name = 'edge'
    rnd = nt.nodes.new('ShaderNodeObjectInfo').outputs['Random']
    streak = noise(nt, coords(nt, scale=(1.0, 50.0, 1.0)), 3.0, 12, 0.72)
    big = noise(nt, coords(nt, scale=(1.0, 6.0, 1.0)), 2.0, 6)
    c = ramp(nt, streak.outputs['Fac'], [(0.32, srgb('6B5A49')), (0.5, srgb('8E7B66')), (0.68, srgb('A8977F'))])
    silver = ramp(nt, big.outputs['Fac'], [(0.35, srgb('9C9483')), (0.65, srgb('B5AE9F'))])
    wmix = nt.nodes.new('ShaderNodeMapRange')
    nt.links.new(big.outputs['Fac'], wmix.inputs['Value'])
    wmix.inputs['From Min'].default_value = 0.45
    wmix.inputs['From Max'].default_value = 0.65
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', wmix.outputs['Result'], 0.55), c, silver)
    tone = ramp(nt, rnd, [(0.0, srgb('D9CBB6')), (0.5, srgb('F2E8D8')), (1.0, srgb('C8B8A2'))])
    c = mix_rgb(nt, 1.0, c, tone, 'MULTIPLY')
    groove = nt.nodes.new('ShaderNodeMapRange')
    nt.links.new(at.outputs['Fac'], groove.inputs['Value'])
    groove.inputs['From Min'].default_value = 0.15
    groove.inputs['From Max'].default_value = 1.0
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', groove.outputs['Result'], 0.85), c, srgb('2B2119'))
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', ed.outputs['Fac'], 0.35), c, srgb('C2B8A6'))
    vor = node(nt, 'ShaderNodeTexVoronoi', Scale=3.0)
    nt.links.new(coords(nt, scale=(1.0, 3.0, 1.0)), vor.inputs['Vector'])
    knot = math_node(nt, 'LESS_THAN', vor.outputs['Distance'], 0.04)
    ring = math_node(nt, 'LESS_THAN', vor.outputs['Distance'], 0.075)
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', ring, 0.3), c, srgb('4A3626'))
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', knot, 0.75), c, srgb('231912'))
    lich = node(nt, 'ShaderNodeTexVoronoi', Scale=70.0)
    nt.links.new(coords(nt), lich.inputs['Vector'])
    lmask = math_node(nt, 'MULTIPLY', math_node(nt, 'LESS_THAN', lich.outputs['Distance'], 0.10),
                      math_node(nt, 'GREATER_THAN', noise(nt, coords(nt), 6.0, 3).outputs['Fac'], 0.62))
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', lmask, 0.5), c, srgb('B7B59A'))
    dv = node(nt, 'ShaderNodeTexVoronoi', Scale=380.0)
    nt.links.new(coords(nt), dv.inputs['Vector'])
    dirt = math_node(nt, 'LESS_THAN', dv.outputs['Distance'], 0.06)
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', dirt, 0.55), c, srgb('3A2D22'))
    nt.links.new(c, b.inputs['Base Color'])
    rr = math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', groove.outputs['Result'], 0.15), 0.72)
    nt.links.new(rr, b.inputs['Roughness'])
    fine = noise(nt, coords(nt, scale=(1.0, 40.0, 1.0)), 40.0, 8, 0.7)
    bump(nt, b, fine.outputs['Fac'], 0.25, 0.0006)
    FM['wood'] = m
    FM['plank_side'] = mat_new('FM2_PlankSide', '3A2E24', 0.9)
    # rust
    m, nt, out = new_mat('FM2_Rust')
    b = principled(nt, out, Roughness=0.85, Metallic=0.2)
    n = noise(nt, coords(nt), 900.0, 6)
    nt.links.new(ramp(nt, n.outputs['Fac'], [(0.35, srgb('4A2414')), (0.55, srgb('8A4A22')), (0.7, srgb('5C3A2A'))]), b.inputs['Base Color'])
    bump(nt, b, n.outputs['Fac'], 0.6, 0.0003)
    FM['rust'] = m
    m, nt, out = new_mat('FM2_RustStain')
    b = principled(nt, out, Base_Color=srgb('3F2414'), Roughness=0.9)
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
    nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'], ln.inputs[0])
    nz = noise(nt, coords(nt), 300.0, 4)
    a = math_node(nt, 'SUBTRACT', 1.0, math_node(nt, 'DIVIDE', ln.outputs['Value'], 0.012))
    a = math_node(nt, 'MULTIPLY', math_node(nt, 'MULTIPLY', a, nz.outputs['Fac']), 1.1, clamp=True)
    nt.links.new(a, b.inputs['Alpha'])
    FM['ruststain'] = m
    # eggs: matte bloom, speckles, a few muck smudges
    m, nt, out = new_mat('FM2_Eggshell')
    b = principled(nt, out, Roughness=0.55, Subsurface_Weight=0.2, Subsurface_Scale=0.004, Sheen_Weight=0.15)
    rnd = nt.nodes.new('ShaderNodeObjectInfo').outputs['Random']
    base = ramp(nt, rnd, [(0.0, srgb('8E5433')), (0.4, srgb('B07248')), (0.75, srgb('C79A72')), (0.80, srgb('E7DFD2')), (1.0, srgb('F1EBE1'))])
    sp = node(nt, 'ShaderNodeTexVoronoi', Scale=1100.0)
    nt.links.new(coords(nt), sp.inputs['Vector'])
    dots = math_node(nt, 'LESS_THAN', sp.outputs['Distance'], 0.07)
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', dots, 0.3), base, srgb('5A3520'))
    mot = noise(nt, coords(nt), 55.0, 5)
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', mot.outputs['Fac'], 0.3), c, srgb('7A4A2B'), 'MULTIPLY')
    sm = noise(nt, coords(nt), 90.0, 6, 0.6, 0.4)
    smr = nt.nodes.new('ShaderNodeMapRange')
    nt.links.new(sm.outputs['Fac'], smr.inputs['Value'])
    smr.inputs['From Min'].default_value = 0.62
    smr.inputs['From Max'].default_value = 0.75
    muck = math_node(nt, 'MULTIPLY', smr.outputs['Result'], math_node(nt, 'GREATER_THAN', rnd, 0.55))
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', muck, 0.65), c, srgb('4B3A25'))
    nt.links.new(c, b.inputs['Base Color'])
    nt.links.new(math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', muck, 0.3), 0.55), b.inputs['Roughness'])
    bump(nt, b, noise(nt, coords(nt), 2800.0, 4).outputs['Fac'], 0.25, 0.00015)
    FM['egg'] = m
    # feathers
    FM['feather_ginger'] = mat_new('FM2_FeatherGinger', 'B0602A', 0.55, Sheen_Weight=1.0, Sheen_Roughness=0.4,
                                   Subsurface_Weight=0.3, Subsurface_Scale=0.002)
    FM['feather_white'] = mat_new('FM2_FeatherWhite', 'EEE9DF', 0.55, Sheen_Weight=1.0, Sheen_Roughness=0.4,
                                  Subsurface_Weight=0.4, Subsurface_Scale=0.002)
    FM['feather_cream'] = mat_new('FM2_FeatherCream', 'D9B98A', 0.55, Sheen_Weight=1.0, Subsurface_Weight=0.3, Subsurface_Scale=0.002)
    FM['quill'] = mat_new('FM2_Quill', 'E8DCC4', 0.35, Subsurface_Weight=0.5, Subsurface_Scale=0.002)
    # straw shades
    for k, hx in (('a', 'D2AC5A'), ('b', 'C39A45'), ('c', 'E1CC92'), ('d', 'A69C82'), ('e', 'B88E3E')):
        FM['straw_' + k] = plain('FM2_Straw_' + k, hx, 0.5, 0.0, 3000, 0.6, Subsurface_Weight=0.25, Subsurface_Scale=0.003)
    FM['twine'] = plain('FM2_Twine', 'FF7A14', 0.9, 0.0, 9000, 1.2, Sheen_Weight=1.0, Sheen_Roughness=0.35)
    FM['pellet'] = plain('FM2_Pellet', '957148', 0.88, 0.0, 4000, 0.8)
    FM['fines'] = plain('FM2_FeedDust', 'B39770', 1.0, 0.0, 2000, 0.4)
    m, nt, out = new_mat('FM2_CoffeeBlack')
    b = principled(nt, out, Base_Color=srgb('1A0E07'), Roughness=0.03)
    FM['coffee'] = m
    # coffee ring decal for the ledger page
    m, nt, out = new_mat('FM2_CoffeeRing')
    b = principled(nt, out, Base_Color=srgb('8A5A2E'), Roughness=0.8)
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
    nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'], ln.inputs[0])
    ringv = math_node(nt, 'ABSOLUTE', math_node(nt, 'SUBTRACT', ln.outputs['Value'], 0.036))
    rm = nt.nodes.new('ShaderNodeMapRange')
    nt.links.new(ringv, rm.inputs['Value'])
    rm.inputs['From Min'].default_value = 0.0
    rm.inputs['From Max'].default_value = 0.0018
    rm.inputs['To Min'].default_value = 0.32
    rm.inputs['To Max'].default_value = 0.0
    inner = math_node(nt, 'MULTIPLY', math_node(nt, 'LESS_THAN', ln.outputs['Value'], 0.036), 0.04)
    brk = noise(nt, coords(nt), 70.0, 3)
    a = math_node(nt, 'MULTIPLY', math_node(nt, 'ADD', rm.outputs['Result'], inner), brk.outputs['Fac'])
    nt.links.new(math_node(nt, 'MULTIPLY', a, 1.4, clamp=True), b.inputs['Alpha'])
    FM['coffeering'] = m
    FM['paper2'] = plain('FM2_LedgerPaper', 'EDE4CF', 0.85, 0.0, 1800, 0.25, Sheen_Weight=0.2)
    FM['cover2'] = plain('FM2_LedgerCloth', '2C4433', 0.85, 0.0, 2600, 0.6, Sheen_Weight=0.6)
    FM['ink2'] = mat_new('FM2_Ballpoint', '141A40', 0.75)
    # molded pulp: grey-beige recycled fibre, blotchy, with muck and a feather-dust tint
    m, nt, out = new_mat('FM2_Pulp')
    b = principled(nt, out, Roughness=1.0, Sheen_Weight=0.3)
    blot = noise(nt, coords(nt), 60.0, 6)
    c = ramp(nt, blot.outputs['Fac'], [(0.35, srgb('857D70')), (0.5, srgb('9C9384')), (0.65, srgb('ABA392'))])
    fib = noise(nt, coords(nt), 1800.0, 8, 0.75)
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', math_node(nt, 'GREATER_THAN', fib.outputs['Fac'], 0.66), 0.5), c, srgb('5F574C'))
    fl = node(nt, 'ShaderNodeTexVoronoi', Scale=500.0)
    nt.links.new(coords(nt), fl.inputs['Vector'])
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', math_node(nt, 'LESS_THAN', fl.outputs['Distance'], 0.05), 0.6), c, srgb('3C3226'))
    nt.links.new(c, b.inputs['Base Color'])
    bump(nt, b, fib.outputs['Fac'], 0.6, 0.0004)
    FM['pulp'] = m
    FM['leaf_gobo'] = mat_new('FM2_GoboLeaf', '233018', 0.8)

# =================================================================== table

def plank(name, L, W, y0, seed, x0):
    res_x, res_y = 0.0028, 0.0007
    nx, ny = int(L / res_x), int(W / res_y)
    bm = bmesh.new()
    grain_l = bm.verts.layers.float.new('grain')
    edge_l = bm.verts.layers.float.new('edge')
    rows = []
    cracks = [(R2.uniform(-0.5, 0.5), R2.uniform(-W / 2 + 0.01, W / 2 - 0.01), R2.uniform(0.05, 0.25)) for _ in range(3)]
    for j in range(ny + 1):
        y = -W / 2 + W * j / ny
        row = []
        for i in range(nx + 1):
            x = -L / 2 + L * i / nx
            p = Vector((x * 1.6 + seed, y * 85.0, seed * 1.7))
            g = mn.fractal(p, 0.65, 2.1, 4)
            grv = max(0.0, mn.noise(Vector((x * 0.9 + seed * 3, y * 240.0, seed))) - 0.30) / 0.7
            z = 0.00045 * g - 0.0016 * grv ** 1.5
            for cx, cy, cl in cracks:
                if abs(x - cx) < cl and abs(y - cy) < 0.0012:
                    k = 1 - abs(x - cx) / cl
                    z -= 0.003 * k * (1 - abs(y - cy) / 0.0012)
                    grv = max(grv, k)
            d = W / 2 - abs(y)
            e = 0.0
            if d < 0.006:
                t = 1 - d / 0.006
                chip = 0.5 + 0.5 * mn.noise(Vector((x * 30 + seed, y * 30, 2.0)))
                z -= 0.0045 * t ** 2 * (0.6 + 0.8 * chip)
                e = t * chip
            v = bm.verts.new((x, y, z))
            v[grain_l] = min(1.0, grv)
            v[edge_l] = e
            row.append(v)
        rows.append(row)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    # copy the bmesh float layers into mesh attributes the shader can read
    o = bpy.data.objects.new(name, me)
    coll('CC_Desk').objects.link(o)
    me.materials.append(FM['wood'])
    smooth(o)
    o.location = (x0, y0, 0.0)
    o.rotation_euler = (0, 0, D(R2.uniform(-0.2, 0.2)))
    side = mk(name + '_Body', bm_box(L, W - 0.002, 0.035), FM['plank_side'], o, (0, 0, -0.0355), sm=False)
    return o


def build_table_v2():
    y = -0.62
    i = 0
    while y < 0.64:
        w = 0.138 + R2.uniform(-0.012, 0.012)
        o = plank(f'Plank_{i}', 1.36, w - 0.006, y + w / 2, R2.uniform(0, 100), R2.uniform(-0.05, 0.05))
        # nails at the two battens underneath
        for bx in (-0.43, 0.41):
            for k, dy in enumerate((-w * 0.25, w * 0.25)):
                nx = bx + R2.uniform(-0.006, 0.006)
                ny = dy + R2.uniform(-0.004, 0.004)
                mk(f'Nail_{i}_{bx}_{k}', bm_lathe([(0.0, 0.0012), (0.0042, 0.0006), (0.0044, -0.0004), (0.0, -0.0004)], 24),
                   FM['rust'], o, (nx, ny, -0.0004))
                st = mk(f'NailStain_{i}_{bx}_{k}', bm_cyl(0.012, 0.00005, 24), FM['ruststain'], o, (nx, ny, 0.00002), sm=False)
                st.scale = (1.0 + R2.uniform(0, 0.6), 1.0, 1.0)
        y += w
        i += 1
    mk('Plank_Under', bm_box(3.0, 2.0, 0.01), FM['gap'], None, (0, 0, -0.06), col='CC_Desk', sm=False)

# =================================================================== feathers

def feather2(name, loc, rotz, L, mat, curl=0.005, fluff=1.0):
    g = empty(name, loc, (0, 0, rotz))
    cu = bpy.data.curves.new(name + '_Barbs', 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = 0.00026
    cu.bevel_resolution = 0
    cu.resolution_u = 4

    def rach(t):
        return Vector((0.0012 * math.sin(t * 2.6), L * t, 0.0007 + curl * t * t))

    n = int(L / 0.00045)
    for side in (-1, 1):
        split = 0.0
        for i in range(n):
            t = 0.04 + 0.95 * i / n
            if R2.random() < 0.025:
                split = R2.uniform(6, 16) * R2.choice((-1, 1))
            elif R2.random() < 0.08:
                split = 0.0
            w = L * 0.20 * math.sin(math.pi * min(1.0, t ** 0.65)) * (1.0 + 0.35 * (1 - t)) * (0.9 + 0.2 * R2.random())
            base = rach(t)
            fl = t < 0.22
            ang = D(52 - 22 * t + split + (R2.uniform(-25, 25) if fl else R2.uniform(-2, 2)))
            pts = []
            for k in range(5):
                u = k / 4
                bend = D(10 * u * u)
                wob = (R2.uniform(-0.0015, 0.0015) * fluff if fl else 0.0)
                px = base.x + side * w * u * math.sin(ang - bend)
                py = base.y + w * u * math.cos(ang - bend) + wob
                pz = base.z + 0.0012 * u * (1.0 + (2.5 if fl else 0.0) * u) + abs(px) * 0.04
                pts.append((px, py, pz))
            sp = cu.splines.new('POLY')
            sp.points.add(len(pts) - 1)
            for pnt, q in zip(sp.points, pts):
                pnt.co = (*q, 1.0)
                pnt.radius = 1.0 - 0.6 * (q is pts[-1])
    cu.materials.append(mat)
    o = bpy.data.objects.new(name + '_Barbs', cu)
    coll('CC_Props').objects.link(o)
    o.parent = g
    rp = [(0.0, -0.010, 0.0008)] + [tuple(rach(t)) for t in (0.2, 0.5, 0.8, 0.99)]
    q = curve(name + '_Rachis', rp, FM['quill'], g, bev=0.0007, kind='NURBS')
    q.data.splines[0].points[-1].radius = 0.25
    q.data.splines[0].points[-2].radius = 0.55
    return g


def build_feathers_v2():
    specs = ((0.405, 0.020, -40, 0.10, 'feather_ginger'), (0.035, 0.252, 95, 0.085, 'feather_ginger'),
             (-0.290, 0.222, 20, 0.075, 'feather_white'), (0.330, -0.140, 150, 0.095, 'feather_ginger'),
             (-0.020, -0.052, -120, 0.055, 'feather_cream'), (0.150, -0.120, 60, 0.035, 'feather_white'),
             (0.430, 0.150, 200, 0.05, 'feather_cream'))
    for i, (x, y, r, L, mk_) in enumerate(specs):
        feather2(f'Feather_{i}', (x, y, 0.0), D(r), L, FM[mk_], fluff=1.5 if L < 0.06 else 1.0)
    # tiny down tufts stuck in the egg flat and on the table
    for i, (x, y) in enumerate(((0.12, 0.20), (0.30, 0.02), (-0.06, -0.14), (0.36, 0.20), (0.26, -0.10))):
        feather2(f'Down_{i}', (x, y, 0.0 if i > 1 else 0.034), D(R2.uniform(0, 360)), 0.018, FM['feather_white'], curl=0.004, fluff=3.0)

# =================================================================== straw, twine, feed

def build_straw_v2():
    prof = curve('Straw_Profile', [(0.0011 * math.cos(a), 0.00042 * math.sin(a), 0.0) for a in np.linspace(0, 2 * math.pi, 13)[:-1]],
                 FM['straw_a'], None, bev=0.0, closed=True)
    prof.hide_render = True
    prof.hide_viewport = True
    cu = bpy.data.curves.new('Straw_All', 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_mode = 'OBJECT'
    cu.bevel_object = prof
    cu.use_fill_caps = True
    cu.twist_mode = 'Z_UP'
    cu.resolution_u = 6
    keys = ['straw_a', 'straw_b', 'straw_c', 'straw_d', 'straw_e']
    for k in keys:
        cu.materials.append(FM[k])
    centers = [(0.2, 0.1, 0.25), (0.15, -0.2, 0.18), (-0.4, 0.3, 0.2), (0.0, 0.0, 0.6), (0.45, -0.05, 0.12)]
    for i in range(760):
        cx, cy, sprd = centers[i % len(centers)]
        x, y = cx + R2.gauss(0, sprd), cy + R2.gauss(0, sprd * 0.7)
        if abs(x) > 0.6 or abs(y) > 0.42:
            continue
        a = R2.uniform(0, math.pi)
        Lh = R2.choice((R2.uniform(0.004, 0.015), R2.uniform(0.01, 0.045), R2.uniform(0.02, 0.06)))
        r = R2.choice((R2.uniform(0.3, 0.6), R2.uniform(0.6, 1.1), R2.uniform(1.0, 1.9)))
        curv = R2.gauss(0, 0.35)
        kink = R2.uniform(-0.6, 0.6) if R2.random() < 0.25 else 0.0
        n = 7
        sp = cu.splines.new('NURBS')
        sp.points.add(n - 1)
        px, py = x - Lh * math.cos(a), y - Lh * math.sin(a)
        ang = a - curv / 2
        step = 2 * Lh / (n - 1)
        for k, pnt in enumerate(sp.points):
            z = 0.00045 * r + 0.0006 * math.sin(math.pi * k / (n - 1)) * R2.random()
            pnt.co = (px, py, z, 1.0)
            u = k / (n - 1)
            pnt.radius = r * (1.0 - 0.45 * u if R2.random() < 0.5 else 1.0) * R2.uniform(0.9, 1.1)
            pnt.tilt = R2.uniform(-0.25, 0.25)
            ang += curv / (n - 1) + (kink if k == n // 2 else 0.0)
            px += step * math.cos(ang)
            py += step * math.sin(ang)
        sp.use_endpoint_u = True
        sp.order_u = 3
        sp.material_index = R2.randrange(len(keys))
    o = bpy.data.objects.new('Straw_All', cu)
    coll('CC_Props').objects.link(o)


def build_twine_v2():
    g = empty('Twine', (0.468, 0.268, 0.0), (0, 0, D(20)))
    prof = curve('Twine_Profile', [(-0.0018, -0.0004, 0), (0.0018, -0.0004, 0), (0.0018, 0.0004, 0), (-0.0018, 0.0004, 0)],
                 FM['twine'], None, bev=0.0, closed=True)
    prof.hide_render = True
    prof.hide_viewport = True
    for strand in range(2):
        pts = []
        turns = 13
        n = turns * 36
        ph = strand * 0.9
        for i in range(n):
            t = i / n
            a = 2 * math.pi * turns * t + ph
            r = 0.050 + 0.033 * t + 0.004 * math.sin(a * 0.37 + strand) + 0.0025 * math.sin(a * 3.1)
            pts.append((r * math.cos(a), r * math.sin(a), 0.0012 + 0.0035 * math.sin(t * 9 + strand) ** 2 + 0.001 * strand))
        o = curve(f'Twine_Coil{strand}', pts, FM['twine'], g, bev=0.0, kind='NURBS', res=3)
        o.data.bevel_mode = 'OBJECT'
        o.data.bevel_object = prof
        o.data.twist_mode = 'MINIMUM'
        for i, p in enumerate(o.data.splines[0].points):
            p.tilt = math.sin(i * 0.7) * 1.2 + R2.uniform(-0.3, 0.3)
    tail = [(0.082, 0.0, 0.0016), (0.060, -0.050, 0.0012), (0.010, -0.085, 0.0012), (-0.050, -0.110, 0.0012), (-0.110, -0.105, 0.0012),
            (-0.14, -0.12, 0.0012)]
    o = curve('Twine_Tail', tail, FM['twine'], g, bev=0.0, kind='NURBS', res=16)
    o.data.bevel_mode = 'OBJECT'
    o.data.bevel_object = prof
    o.data.twist_mode = 'MINIMUM'
    for i, p in enumerate(o.data.splines[0].points):
        p.tilt = i * 2.1
    # frayed end
    for k in range(9):
        a = D(R2.uniform(-35, 35)) + math.atan2(-0.015, -0.03)
        curve(f'Twine_Fray{k}', [(-0.14, -0.12, 0.0012), (-0.14 + 0.012 * math.cos(a), -0.12 + 0.012 * math.sin(a), 0.001)],
              FM['twine'], g, bev=0.00025)


def build_feed_v2():
    g = empty('FeedPan', (0.195, -0.238, 0.0), (0, 0, D(10)))
    mk('Pan_Body', bm_lathe([(0.0, 0.0), (0.082, 0.0), (0.090, 0.004), (0.098, 0.040), (0.104, 0.046), (0.100, 0.049),
                             (0.093, 0.044), (0.085, 0.008), (0.0, 0.005)], 128), FM['pan'], g, bev=(0.0008, 2))
    mk('Pan_Fines', bm_cyl(0.086, 0.018, 64), FM['fines'], g, (0, 0, 0.004))
    pieces = []
    for i in range(2200):
        a, rr = R2.uniform(0, 2 * math.pi), 0.087 * math.sqrt(R2.random())
        z = 0.016 + 0.017 * (1 - (rr / 0.092) ** 2) + R2.uniform(-0.003, 0.002)
        pieces.append((bm_cyl(0.0026, R2.uniform(0.004, 0.009), 7),
                       M((rr * math.cos(a), rr * math.sin(a), z), (D(R2.uniform(0, 180)), D(R2.uniform(0, 180)), 0))))
    merged('Pan_Pellets', pieces, FM['pellet'], g)
    ok = lambda x, y: math.hypot(x - 0.195, y + 0.238) > 0.112 and not (x < 0.035 and y < -0.17) and math.hypot(x - 0.06, y + 0.108) > 0.03
    sp = []
    for (x, y) in [q for q in scatter(130, 0.10, -0.12, 0.10, 0.05, 0.006) if ok(*q)][:80]:
        sp.append((bm_cyl(0.0026, R2.uniform(0.004, 0.009), 7), M((x, y, 0.0026), (D(90), 0, D(R2.uniform(0, 180))))))
    merged('Spilled_Pellets', sp, FM['pellet'])
    corn = []
    for (x, y) in [q for q in scatter(110, 0.06, -0.150, 0.12, 0.05, 0.008) if ok(*q)][:55]:
        b = bm_sphere(0.004, 12, 8)
        for v in b.verts:
            if v.co.y > 0:
                v.co.x *= 0.75
        corn.append((b, M((x, y, 0.0021), (D(R2.uniform(-10, 10)), 0, D(R2.uniform(0, 180))), (1.0, 1.3, 0.55))))
    merged('Spilled_Corn', corn, FM['corn'])
    dust = []
    for (x, y) in scatter(260, 0.12, -0.15, 0.16, 0.09, 0.002):
        if ok(x, y):
            dust.append((bm_sphere(R2.uniform(0.0004, 0.0011), 6, 4), M((x, y, 0.0002), (0, 0, 0), (1, 1, 0.4))))
    merged('Feed_Dust', dust, FM['fines'])

# =================================================================== ledger (curved pages, wrapped writing)

def page_sheet(name, parent, side, dog=False):
    Wp, Hp = 0.153, 0.208
    nx, ny = 90, 60
    bm = bmesh.new()
    vs = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            u = i / nx
            x = side * (0.0015 + Wp * u)
            y = -Hp / 2 + Hp * j / ny
            ax = abs(x)
            z = 0.0035 + 0.0080 * (1 - math.exp(-ax / 0.010)) + 0.0009 * math.sin(ax * 33 + y * 9) * min(1, ax / 0.03)
            z += 0.0012 * (ax / Wp) ** 3
            if dog:
                n = Vector((side * 0.7071, 0.7071))
                c0 = n.dot(Vector((side * 0.150, 0.101))) - 0.026
                p = Vector((x, y))
                d = n.dot(p) - c0
                if d > 0:
                    p = p - 2 * d * n
                    x, y = p.x, p.y
                    z += 0.0006 + 0.8 * 0.0004
            row.append(bm.verts.new((x, y, z)))
        vs.append(row)
    for j in range(ny):
        for i in range(nx):
            f = (vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i])
            bm.faces.new(f if side > 0 else tuple(reversed(f)))
    o = mk(name, bm, FM['paper2'], parent)
    so = o.modifiers.new('Solidify', 'SOLIDIFY')
    so.thickness = 0.00015
    blk = o.copy()
    blk.data = o.data.copy()
    blk.name = name + '_Block'
    coll('CC_Props').objects.link(blk)
    blk.location = (0, 0, -0.0006)
    blk.modifiers['Solidify'].thickness = 0.008
    blk.modifiers['Solidify'].offset = -1
    return o


def build_ledger_v2():
    g = empty('Ledger', (-0.130, 0.075, 0.0), (0, 0, D(-4)))
    mk('Ledger_Cover', bm_rrect(0.322, 0.224, 0.003, 0.004), FM['cover2'], g, bev=(0.0012, 2))
    left = page_sheet('Ledger_PageL', g, -1)
    right = page_sheet('Ledger_PageR', g, 1)
    for o in (left, right):
        o.location.z = 0.0002
    texts = []
    ink = FM['ink2']
    zt = 0.03

    def T(nm, s, size, fk, x, y, rot=0.0, al='LEFT', mat=None):
        texts.append((text(nm, s, size, fk, mat or ink, g, (x, y, zt), (0, 0, D(rot)), align=al), x))

    for i in range(18):
        y = 0.081 - i * 0.0102
        for side, x0 in ((-1, -0.150), (1, 0.008)):
            texts.append((mk(f'Ledger_Rule{side}_{i}', bm_box(0.142, 0.00035, 0.00004), FM['rule'], g,
                             (x0 + 0.071, y, zt)), x0 + 0.071))
    for side, x0 in ((-1, -0.122), (1, 0.036)):
        texts.append((mk(f'Ledger_Margin{side}', bm_box(0.00045, 0.205, 0.00004), FM['margin'], g, (x0, 0.0, zt)), x0))
    T('L_Title', 'EGG LOG  -  DEC 2026', 0.0082, 'printb', -0.078, 0.091, -0.8, 'CENTER')
    xs = [-0.146, -0.118, -0.090, -0.060, -0.032]
    for k, h in enumerate(['Date', 'Pen A', 'Pen B', 'Total', 'Feed']):
        T(f'L_H{k}', h, 0.0050, 'printb', xs[k], 0.0815)
    rows = [('1/12', 118, 96), ('2/12', 121, 94), ('3/12', 115, 99), ('4/12', 119, 97), ('5/12', 122, 95)]
    for r, (d, a, b_) in enumerate(rows):
        y = 0.0712 - r * 0.0102
        for k, v in enumerate([d, str(a), str(b_), str(a + b_), '32' if r % 2 else '31.5']):
            T(f'L_{r}_{k}', v, 0.0058 + R2.uniform(-0.0004, 0.0004), 'hand' if R2.random() < 0.7 else 'print',
              xs[k] + R2.uniform(-0.0012, 0.0012), y + R2.uniform(-0.0006, 0.0006), R2.uniform(-3, 3))
    for i, s in enumerate(['Pen B - 2 hens off feed, watch', 'mortality: 1 (Pen A)', 'sold 12 trays to Bu Siti', 'egg  Rp 27.500 / kg']):
        T(f'L_N{i}', s, 0.0056, 'hand', -0.118, 0.0100 - i * 0.0102, R2.uniform(-1.5, 1.5))
    T('R_Title', 'VACCINES & HERD', 0.0082, 'printb', 0.082, 0.091, 0.6, 'CENTER')
    lines = ['ND-IB (day 21) eye drop  - done', 'Gumboro booster  -> 12 Dec', 'Fowl pox wing-web -> 20 Dec', '',
             'Cattle:', 'A-117  calving due 18 Dec', 'A-118  tag replaced', 'A-121  limping, check hoof', '',
             'BUY:  layer feed 4 sacks', '         sawdust, vitamins', '         ear tags (25)']
    for i, s in enumerate(lines):
        if s:
            T(f'R_{i}', s, 0.0058, 'hand' if i % 3 else 'print', 0.040, 0.0712 - i * 0.0102, R2.uniform(-1.5, 1.5))
    for i in (0, 6):
        y = 0.0712 - i * 0.0102
        texts.append((curve(f'R_Tick{i}', [(0.140, y, zt), (0.143, y - 0.003, zt), (0.149, y + 0.004, zt)], FM['margin'], g, bev=0.0004), 0.14))
    c = curve('R_Circle', circle_pts(0.090, 0.0712 - 5 * 0.0102, 0.034, 32, 0.04, z=zt), FM['margin'], g, bev=0.00035)
    c.scale = (1.0, 0.26, 1.0)
    c.location = (0.090 * (1 - 1.0), 0.0712 - 5 * 0.0102 - (0.0712 - 5 * 0.0102) * 0.26, 0.0)
    texts.append((c, 0.09))
    bpy.context.view_layer.update()
    for o, x in texts:
        to_mesh_on(o, left if x < 0 else right)
    ring = mk('Ledger_CoffeeRing', bm_cyl(0.042, 0.00005, 48), FM['coffeering'], g, (0.118, -0.068, zt), sm=False)
    to_mesh_on(ring, right, 0.0001)
    # carpenter pencil resting on the right page
    p = empty('Pencil', (-0.040, 0.100, 0.0110), (0, D(-2.5), D(-22)))
    mk('Pencil_Body', bm_rrect(0.170, 0.012, 0.0065, 0.0025), FM['pencil'], p, bev=(0.0012, 3))
    mk('Pencil_Wood', bm_poly([(0.085, -0.0055), (0.104, -0.0012), (0.104, 0.0012), (0.085, 0.0055)], 0.0055), FM['woodraw'], p, (0, 0, 0.0005))
    mk('Pencil_Lead', bm_box(0.006, 0.0025, 0.0016), FM['graphite'], p, (0.105, 0, 0.0025))
    text('Pencil_Txt', 'FARM SUPPLY CO.', 0.0042, 'sansb', P('Paint_White'), p, (-0.030, 0, 0.0066), align='CENTER')

# =================================================================== light, camera

def build_light_v2():
    s = bpy.context.scene
    w = bpy.data.worlds.get('CC_World') or bpy.data.worlds.new('CC_World')
    s.world = w
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(HDRI, check_existing=True)
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0, 0, D(140))
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    nt.links.new(env.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 0.9
    nt.links.new(bg.outputs[0], out.inputs['Surface'])
    sd = bpy.data.lights.new('Sun', 'SUN')
    sd.energy = 4.2
    sd.angle = D(1.2)
    sd.color = (1.0, 0.87, 0.70)
    so = bpy.data.objects.new('Light_Sun', sd)
    coll('CC_Lights').objects.link(so)
    so.rotation_euler = (D(46), 0, D(-128))
    bpy.context.view_layer.update()
    sun_dir = (so.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()   # direction light travels
    # leaf canopy that throws dappled shade over the upper-right part of the table
    pieces = []
    for i in range(520):
        tx, ty = R2.uniform(0.05, 0.85), R2.uniform(-0.05, 0.60)
        h = R2.uniform(0.9, 1.25)
        t = h / -sun_dir.z
        px, py = tx - sun_dir.x * t, ty - sun_dir.y * t
        lf = bmesh.new()
        vv = [lf.verts.new((0.5 * math.cos(a) * (1.0 if math.sin(a) >= 0 else 0.9), 0.22 * math.sin(a), 0.0))
              for a in np.linspace(0, 2 * math.pi, 14)[:-1]]
        lf.faces.new(vv)
        sz = R2.uniform(0.045, 0.085)
        pieces.append((lf, M((px, py, h), (D(R2.uniform(-40, 40)), D(R2.uniform(-40, 40)), D(R2.uniform(0, 180))), (sz, sz, sz))))
    canopy = merged('Gobo_Leaves', pieces, FM['leaf_gobo'], None, col='CC_Lights')
    canopy.visible_camera = False
    canopy.visible_glossy = False
    # warm bounce from the right, dim fill from the barn
    b = mk('Bounce_Card', bm_box(1.2, 1.2, 0.01), P('Bounce'), None, (1.25, -0.2, 0.5), (0, D(-70), 0), col='CC_Lights', sm=False)
    b.visible_camera = False


def build_camera_v2():
    o = build_camera_obj()
    o.location = (0.012, -0.010, 1.47)
    o.rotation_euler = (D(1.6), D(-1.2), D(1.1))
    o.data.dof.aperture_fstop = 4.0
    o.data.dof.focus_distance = 1.448
    return o

# =================================================================== build

def tweak_eggs():
    for o in bpy.data.objects:
        if o.name.startswith('Egg_') or o.name.startswith('LooseEggMesh_'):
            s = R2.uniform(0.93, 1.06)
            o.scale = (s * R2.uniform(0.98, 1.02), s * R2.uniform(0.98, 1.02), s * R2.uniform(0.97, 1.07))


def build_fm2():
    clear_scene()
    build_materials()
    build_ph_materials()
    build_fm_materials()
    build_v2_materials()
    MATS['coffee'] = FM['coffee']
    build_table_v2()
    build_eggs()
    tweak_eggs()
    build_feathers_v2()
    build_ledger_v2()
    build_tags()
    build_vet()
    build_gloves()          # v01 swapped the gloves for the feed sack
    sack = bpy.data.objects['Sack_Body']
    for nm in ('Sack_T1', 'Sack_T2', 'Sack_T3'):
        to_mesh_on(bpy.data.objects[nm], sack, 0.0002)
    build_feed_v2()
    build_twine_v2()
    build_mug_enamel()
    build_hat()
    build_knife_keys()
    build_straw_v2()
    build_light_v2()
    build_camera_v2()
    render_settings()
    s = bpy.context.scene
    s.cycles.max_bounces = 16
    s.cycles.transparent_max_bounces = 32
    s.view_settings.exposure = -0.4
    for look in ('AgX - Base Contrast', 'AgX - Medium Contrast'):
        try:
            s.view_settings.look = look
            break
        except Exception:
            pass
    setup_compositor()
    return {'objects': len(bpy.data.objects)}


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if argv:
        gpu()
        blend = os.path.join(PROJ, 'blender', NAME + '.blend')
        if 'build' in argv:
            print(build_fm2())
            bpy.ops.wm.save_as_mainfile(filepath=blend)
        scratch = os.environ.get('CC_SCRATCH', os.path.join(PROJ, 'blender'))
        if 'preview' in argv:
            render_to(os.path.join(scratch, 'fm2_preview.png'), 96, 32)
        if 'mid' in argv:
            render_to(os.path.join(scratch, 'fm2_mid.png'), 256, 60)
        if 'final' in argv:
            raw = os.path.join(scratch, NAME + '_raw.png')
            render_to(raw, 2048, 100)
            dst = os.path.join(PROJ, 'images', f'{NAME}_{VIEW}_{DATE}.png')
            post(raw, dst, vignette=0.28, grain=0.013)
            print('FINAL', dst)
