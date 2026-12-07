# Bright "animated 3D" walkthrough scene for the pig barn v01 (kandang babi).
# 1) In FreeCAD:  g={}; exec(open(r"C:\le\3d\kandang\blender\kandang-babi_v01_export.py", encoding="utf-8").read(), g); g["export"](OBJ)
# 2) In Blender:  g={}; exec(open(r"C:\le\3d\kandang\blender\kandang-babi_v01_blender.py", encoding="utf-8").read(), g); g["build"](OBJ); g["save"]()
# Procedural materials (world-space coordinates, metres), sky + sun + soft fill lights inside the barn,
# a 48 s camera walk: aerial -> gate -> along the barn -> down the feeding aisle -> waste line -> aerial.
# Render headless:  blender -b kandang-babi_v01.blend -P kandang-babi_v01_render.py -- final
import bpy, math, os
from mathutils import Vector

BLEND = r"C:\le\3d\kandang\blender\kandang-babi_v01.blend"
FPS = 24


# ======================================================================= node helpers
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


def N(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        if k.startswith('_'):
            setattr(n, k[1:], v)
        else:
            n.inputs[k].default_value = v
    return n


def link(nt, a, b):
    nt.links.new(a, b)


def coord(nt):
    return N(nt, 'ShaderNodeTexCoord').outputs['Object']


def noise(nt, scale, detail=6.0, rough=0.55, co=None):
    n = N(nt, 'ShaderNodeTexNoise', Scale=scale, Detail=detail, Roughness=rough)
    link(nt, co or coord(nt), n.inputs['Vector'])
    return n


def ramp(nt, fac, c1, c2, p1=0.3, p2=0.7):
    r = nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = p1, c1
    r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = p2, c2
    link(nt, fac, r.inputs['Fac'])
    return r.outputs['Color']


def bsdf(nt, out, **kw):
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    for k, v in kw.items():
        if k in b.inputs:
            b.inputs[k].default_value = v
    link(nt, b.outputs[0], out.inputs['Surface'])
    return b


def bump(nt, b, height, strength=0.3, distance=0.02):
    bp = N(nt, 'ShaderNodeBump', Strength=strength, Distance=distance)
    link(nt, height, bp.inputs['Height'])
    link(nt, bp.outputs['Normal'], b.inputs['Normal'])
    return bp


def math_(nt, op, a, b=None, val=None):
    m = nt.nodes.new('ShaderNodeMath')
    m.operation = op
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            m.inputs[i].default_value = x
        else:
            link(nt, x, m.inputs[i])
    return m.outputs[0]


def axis(nt, i):
    s = nt.nodes.new('ShaderNodeSeparateXYZ')
    link(nt, coord(nt), s.inputs[0])
    return s.outputs[i]


def C(h):
    h = h.lstrip('#')
    lin = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        lin.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*lin, 1.0)


# ======================================================================= materials
def m_textured(name, c1, c2, scale=3.0, fine=60.0, rough=0.7, bump_s=0.15, metal=0.0, coat=0.0):
    """Two-tone noise base + fine bump: concrete, plaster, painted surfaces, soil."""
    m, nt, out = new_mat(name)
    n1 = noise(nt, scale, 5, 0.6)
    col = ramp(nt, n1.outputs['Fac'], c1, c2, 0.35, 0.65)
    b = bsdf(nt, out, Roughness=rough, Metallic=metal)
    if coat:
        b.inputs['Coat Weight'].default_value = coat
    link(nt, col, b.inputs['Base Color'])
    if bump_s:
        n2 = noise(nt, fine, 8, 0.7)
        bump(nt, b, n2.outputs['Fac'], bump_s, 0.01)
    return m


def m_concrete(name, base='#b8b5ad', var='#9d9a92', joint=0.0):
    m, nt, out = new_mat(name)
    n1 = noise(nt, 1.2, 6, 0.6)
    n2 = noise(nt, 9.0, 8, 0.7)
    mix = N(nt, 'ShaderNodeMix', _data_type='RGBA', _blend_type='OVERLAY', Factor=0.35)
    link(nt, ramp(nt, n1.outputs['Fac'], C(var), C(base), 0.38, 0.62), mix.inputs['A'])
    link(nt, n2.outputs['Color'], mix.inputs['B'])
    b = bsdf(nt, out, Roughness=0.82)
    col = mix.outputs['Result']
    n3 = noise(nt, 140, 8, 0.75)
    h = n3.outputs['Fac']
    if joint:
        jx = math_(nt, 'LESS_THAN', math_(nt, 'FRACT', math_(nt, 'MULTIPLY', axis(nt, 0), 1 / joint)), 0.015 / joint)
        jy = math_(nt, 'LESS_THAN', math_(nt, 'FRACT', math_(nt, 'MULTIPLY', axis(nt, 1), 1 / joint)), 0.015 / joint)
        j = math_(nt, 'MAXIMUM', jx, jy)
        mj = N(nt, 'ShaderNodeMix', _data_type='RGBA', _blend_type='MIX', B=C('#6e6b65'))
        link(nt, j, mj.inputs['Factor']); link(nt, col, mj.inputs['A'])
        col = mj.outputs['Result']
        h = math_(nt, 'SUBTRACT', h, math_(nt, 'MULTIPLY', j, 0.6))
    # dirt / wet patches
    n4 = noise(nt, 0.6, 3, 0.5)
    md = N(nt, 'ShaderNodeMix', _data_type='RGBA', _blend_type='MULTIPLY', B=C('#9a9488'))
    link(nt, math_(nt, 'MULTIPLY', ramp(nt, n4.outputs['Fac'], (0, 0, 0, 1), (1, 1, 1, 1), 0.55, 0.75), 0.8), md.inputs['Factor'])
    link(nt, col, md.inputs['A'])
    link(nt, md.outputs['Result'], b.inputs['Base Color'])
    bump(nt, b, h, 0.3, 0.004)
    return m


def m_grass(name='KB_Grass'):
    m, nt, out = new_mat(name)
    n1 = noise(nt, 0.35, 4, 0.5)
    n2 = noise(nt, 6.0, 8, 0.65)
    c = ramp(nt, n1.outputs['Fac'], C('#2c5f1c'), C('#5f9230'), 0.35, 0.7)
    mix = N(nt, 'ShaderNodeMix', _data_type='RGBA', _blend_type='MULTIPLY', Factor=0.45)
    link(nt, c, mix.inputs['A'])
    link(nt, ramp(nt, n2.outputs['Fac'], C('#6f8f3c'), C('#ffffff'), 0.3, 0.75), mix.inputs['B'])
    b = bsdf(nt, out, Roughness=0.9)
    b.inputs['Sheen Weight'].default_value = 0.4
    b.inputs['Sheen Tint'].default_value = C('#c8e6a0')
    link(nt, mix.outputs['Result'], b.inputs['Base Color'])
    n3 = noise(nt, 220, 4, 0.8)
    bump(nt, b, n3.outputs['Fac'], 0.45, 0.02)
    return m


def m_metal(name, base='#c8ccd0', rough=0.35, spots=True):
    m, nt, out = new_mat(name)
    b = bsdf(nt, out, Metallic=1.0, Roughness=rough)
    if spots:  # galvanised spangle
        n = noise(nt, 18, 3, 0.4)
        link(nt, ramp(nt, n.outputs['Fac'], C(base), tuple(min(1, x * 1.25) for x in C(base)[:3]) + (1,), 0.4, 0.6), b.inputs['Base Color'])
        r = noise(nt, 30, 2, 0.5)
        rr = ramp(nt, r.outputs['Fac'], (rough * 0.7,) * 3 + (1,), (rough * 1.3,) * 3 + (1,), 0.3, 0.7)
        link(nt, rr, b.inputs['Roughness'])
    else:
        b.inputs['Base Color'].default_value = C(base)
    return m


def m_paint(name, base, rough=0.45, coat=0.2):
    m, nt, out = new_mat(name)
    b = bsdf(nt, out, Roughness=rough, **{'Base Color': C(base)})
    b.inputs['Coat Weight'].default_value = coat
    n = noise(nt, 80, 6, 0.6)
    bump(nt, b, n.outputs['Fac'], 0.05, 0.003)
    return m


def m_plastic(name, base, rough=0.35, sss=0.0):
    m, nt, out = new_mat(name)
    b = bsdf(nt, out, Roughness=rough, **{'Base Color': C(base)})
    b.inputs['Specular IOR Level'].default_value = 0.5
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
    return m


def m_roof(name, c1, c2, period=0.25, along_x=True):
    """Trapezoid-rib metal sheet: ribs run down the slope."""
    m, nt, out = new_mat(name)
    ax = axis(nt, 0 if along_x else 1)
    s = math_(nt, 'SINE', math_(nt, 'MULTIPLY', ax, 2 * math.pi / period))
    rib = math_(nt, 'POWER', math_(nt, 'ABSOLUTE', s), 3.0)
    n = noise(nt, 2.5, 4, 0.5)
    b = bsdf(nt, out, Metallic=0.55, Roughness=0.38)
    b.inputs['Coat Weight'].default_value = 0.3
    link(nt, ramp(nt, n.outputs['Fac'], C(c1), C(c2), 0.35, 0.65), b.inputs['Base Color'])
    bump(nt, b, rib, 0.6, 0.03)
    return m


def m_wire(name, wire='#b9bec2', period=0.05, width=0.10, period_z=None):
    """Welded wire mesh: grid from (x+y) and z bands, holes transparent."""
    m, nt, out = new_mat(name)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    link(nt, coord(nt), sep.inputs[0])
    xy = math_(nt, 'ADD', sep.outputs[0], sep.outputs[1])
    a = math_(nt, 'LESS_THAN', math_(nt, 'FRACT', math_(nt, 'MULTIPLY', xy, 1 / period)), width)
    bz = math_(nt, 'LESS_THAN', math_(nt, 'FRACT', math_(nt, 'MULTIPLY', sep.outputs[2], 1 / (period_z or period))), width)
    fac = math_(nt, 'MAXIMUM', a, bz)
    met = nt.nodes.new('ShaderNodeBsdfPrincipled')
    met.inputs['Base Color'].default_value = C(wire)
    met.inputs['Metallic'].default_value = 0.9
    met.inputs['Roughness'].default_value = 0.35
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    link(nt, fac, mix.inputs[0])
    link(nt, tr.outputs[0], mix.inputs[1])
    link(nt, met.outputs[0], mix.inputs[2])
    link(nt, mix.outputs[0], out.inputs['Surface'])
    m.surface_render_method = 'DITHERED'
    return m


def m_glass(name, tint='#cfe6ee'):
    m, nt, out = new_mat(name)
    b = bsdf(nt, out, Roughness=0.03, **{'Base Color': C(tint)})
    b.inputs['Transmission Weight'].default_value = 1.0
    b.inputs['IOR'].default_value = 1.45
    return m


def m_water(name, base, rough=0.05):
    m, nt, out = new_mat(name)
    b = bsdf(nt, out, Roughness=rough, **{'Base Color': C(base)})
    b.inputs['Specular IOR Level'].default_value = 0.7
    n = noise(nt, 3.0, 4, 0.5)
    bump(nt, b, n.outputs['Fac'], 0.12, 0.02)
    return m


def m_emit(name, col, strength):
    m, nt, out = new_mat(name)
    e = N(nt, 'ShaderNodeEmission', Color=C(col), Strength=strength)
    link(nt, e.outputs[0], out.inputs['Surface'])
    return m


def m_pig(name, base='#efa49b', dark='#d9867f'):
    m, nt, out = new_mat(name)
    n = noise(nt, 14, 5, 0.6)
    b = bsdf(nt, out, Roughness=0.5)
    link(nt, ramp(nt, n.outputs['Fac'], C(dark), C(base), 0.3, 0.7), b.inputs['Base Color'])
    b.inputs['Subsurface Weight'].default_value = 0.15
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.25)
    b.inputs['Subsurface Scale'].default_value = 0.03
    b.inputs['Sheen Weight'].default_value = 0.35
    b.inputs['Sheen Tint'].default_value = C('#fff1ea')
    n2 = noise(nt, 260, 6, 0.7)
    bump(nt, b, n2.outputs['Fac'], 0.12, 0.002)
    return m


def m_slat(name, base='#2f8a4e', period=0.03):
    m, nt, out = new_mat(name)
    s = math_(nt, 'SINE', math_(nt, 'MULTIPLY', axis(nt, 0), 2 * math.pi / period))
    b = bsdf(nt, out, Roughness=0.4, **{'Base Color': C(base)})
    bump(nt, b, math_(nt, 'GREATER_THAN', s, 0.6), 0.8, 0.01)
    return m


def build_materials():
    M = {}
    M['grass'] = m_grass()
    M['concrete'] = m_concrete('KB_Concrete', '#b3afa6', '#97938a', 2.0)
    M['floor'] = m_concrete('KB_Floor', '#c4c0b6', '#a9a59b', 1.4)
    M['aisle'] = m_concrete('KB_Aisle', '#cfcbc2', '#b5b1a8', 1.5)
    M['plaster'] = m_textured('KB_Plaster', C('#ece7dc'), C('#d9d2c3'), 2.5, 120, 0.85, 0.2)
    M['plaster_cream'] = m_textured('KB_Plaster_Cream', C('#efdcb6'), C('#dcc69a'), 2.5, 120, 0.85, 0.2)
    M['steel_paint'] = m_paint('KB_Steel_Paint', '#3b4652', 0.4)
    M['fence_paint'] = m_paint('KB_Fence_Paint', '#2f5a3c', 0.45)
    M['galv'] = m_metal('KB_Galvanised', '#c9cdd1', 0.3)
    M['truss'] = m_metal('KB_Light_Steel', '#d4d8dc', 0.28)
    M['stainless'] = m_metal('KB_Stainless', '#e0e2e4', 0.18, spots=False)
    M['roof'] = m_roof('KB_Roof_Blue', '#2f5f80', '#3a6d8f')
    M['roof_red'] = m_roof('KB_Roof_Red', '#9a3324', '#a83c2b', 0.2)
    M['wire'] = m_wire('KB_Wire_Mesh', period=0.05, width=0.08)
    M['brc'] = m_wire('KB_BRC_Fence', '#2f6b45', period=0.15, width=0.06, period_z=0.2)
    M['tarp'] = m_textured('KB_Tarp', C('#1d5fae'), C('#2368b8'), 4, 300, 0.55, 0.05)
    M['feed'] = m_textured('KB_Feed', C('#b8863a'), C('#8a5f22'), 40, 400, 0.85, 0.5)
    M['drain'] = m_water('KB_Slurry', '#4a3a26', 0.25)
    M['grate'] = m_paint('KB_Grate', '#2b2d2f', 0.5, 0.0)
    M['pvc_blue'] = m_plastic('KB_PVC_Blue', '#1f5bbd', 0.3)
    M['pvc'] = m_plastic('KB_PVC', '#ecebe6', 0.3)
    M['gas'] = m_plastic('KB_Gas_Pipe', '#f2c40f', 0.35)
    M['heat'] = m_emit('KB_Heat_Lamp', '#ff6a2a', 25.0)
    M['led'] = m_emit('KB_LED', '#fff6e4', 18.0)
    M['creep'] = m_plastic('KB_Creep_Box', '#f5c518', 0.35)
    M['slat'] = m_slat('KB_Slat')
    M['fan'] = m_plastic('KB_Fan', '#2a2c30', 0.4)
    M['pig'] = m_pig('KB_Pig')
    M['boar'] = m_pig('KB_Boar_Duroc', '#9b5a3c', '#7c4430')
    M['snout'] = m_pig('KB_Snout', '#e8928c', '#d97a76')
    M['disinf'] = m_water('KB_Disinfectant', '#5fb4d8', 0.03)
    M['pond_ana'] = m_water('KB_Pond_Anaerobic', '#4d4128', 0.08)
    M['pond_aer'] = m_water('KB_Pond_Aerobic', '#3e6e5a', 0.03)
    M['compost'] = m_textured('KB_Compost', C('#4a3220'), C('#6b4a2c'), 6, 120, 0.95, 0.9)
    M['machine'] = m_paint('KB_Machine', '#3e7d4a', 0.35)
    M['dome'] = m_textured('KB_Dome', C('#bdb9b0'), C('#a9a49a'), 3, 80, 0.85, 0.15)
    M['bark'] = m_textured('KB_Bark', C('#4a3524'), C('#6a4c33'), 8, 60, 0.9, 0.8)
    M['leaf'] = m_textured('KB_Leaves', C('#2f6b23'), C('#4f8e2e'), 4, 35, 0.75, 0.9)
    M['leaf2'] = m_textured('KB_Leaves_Light', C('#3f7f2a'), C('#6aa23a'), 4, 35, 0.75, 0.9)
    M['wood'] = m_textured('KB_Wood_Door', C('#6b4a2e'), C('#8a6240'), 3, 200, 0.55, 0.1)
    M['glass'] = m_glass('KB_Glass')
    M['rolldoor'] = m_roof('KB_Rolling_Door', '#a9adb2', '#b9bdc2', 0.08)
    M['sack'] = m_textured('KB_Sack', C('#e8e1cc'), C('#d6ccb0'), 30, 500, 0.95, 0.4)
    M['tank'] = m_plastic('KB_Tank', '#1c57b5', 0.3)
    M['sign'] = m_paint('KB_Sign_Yellow', '#f2c40f', 0.4)
    M['trough'] = m_concrete('KB_Trough', '#a9a69e', '#94918a')
    return M


RULES = [  # (prefix / exact label, material key); first match wins
    ('Tanah', 'grass'), ('Rumput_Lahan', 'grass'),
    ('Lantai_Lorong_Pakan', 'aisle'), ('Lantai_Pen', 'floor'), ('Lantai_Slat_Sapih', 'slat'),
    ('Palung_Pakan_Beton', 'trough'), ('Pakan', 'feed'),
    ('Kawat_Ram', 'wire'), ('Pagar_BRC', 'brc'), ('Pagar_Tiang', 'fence_paint'),
    ('Tirai_Gulung', 'tarp'), ('Atap_Sandwich_Panel', 'roof'), ('Atap_Monitor', 'roof'),
    ('Karantina_Atap', 'roof'), ('Rumah_Kompos_Atap', 'roof'),
    ('Kuda_Kuda', 'truss'), ('Gording', 'truss'), ('Talang', 'galv'),
    ('Kolom_Baja', 'steel_paint'), ('Balok_Ring', 'steel_paint'), ('Karantina_Tiang', 'steel_paint'),
    ('Rumah_Kompos_Tiang', 'steel_paint'), ('Menara_Air', 'steel_paint'),
    ('Dinding_Rendah_Bata', 'plaster'), ('Sekat_Pen_Bata', 'plaster'), ('Dinding_Belakang_Pen', 'plaster'),
    ('Karantina_Dinding', 'plaster'), ('Rumah_Kompos_Dinding', 'plaster'),
    ('Kantor_Ruang_Ganti_Dinding', 'plaster_cream'), ('Gudang_Pakan_Dinding', 'plaster_cream'),
    ('Rumah_Genset_Panel_Dinding', 'plaster_cream'),
    ('Kantor_Ruang_Ganti_Atap', 'roof_red'), ('Gudang_Pakan_Atap', 'roof_red'), ('Rumah_Genset_Panel_Atap', 'roof_red'),
    ('Kantor_Ruang_Ganti_Pintu', 'wood'), ('Rumah_Genset_Panel_Pintu', 'wood'),
    ('Kantor_Ruang_Ganti_Jendela', 'glass'), ('Gudang_Pakan_Jendela', 'glass'), ('Gudang_Pakan_Rolling_Door', 'rolldoor'),
    ('Selokan_Kotoran', 'drain'), ('Penutup_Selokan', 'grate'), ('Bak_Penampung_Penutup', 'grate'),
    ('Bak_Penampung_Isi', 'drain'), ('Bak_Outlet_Isi', 'drain'),
    ('Pipa_Air_Minum', 'pvc_blue'), ('Pipa_Air_Bersih', 'pvc_blue'), ('Pipa_Gas', 'gas'), ('Pipa', 'pvc'),
    ('Nipel_Minum', 'stainless'), ('Nozel_Kabut', 'stainless'), ('Lampu_Pemanas', 'heat'), ('Lampu_LED', 'led'),
    ('Kotak_Penghangat_Anak', 'creep'), ('Kipas_Sirkulasi', 'fan'), ('Baling_Kipas', 'galv'),
    ('Babi_Pejantan', 'boar'), ('Babi_Pink', 'pig'), ('Moncong', 'snout'),
    ('Kolam_Celup_Roda_Disinfektan', 'disinf'), ('Bak_Celup_Kaki', 'disinf'),
    ('Kolam_Anaerob', 'pond_ana'), ('Kolam_Aerob', 'pond_aer'), ('Tumpukan_Kompos', 'compost'),
    ('Separator_Padatan', 'machine'), ('Digester_Biogas_Kubah', 'dome'), ('Digester_Manhole', 'steel_paint'),
    ('Pohon_Batang', 'bark'), ('Pohon_Daun_A', 'leaf'), ('Pohon_Daun_B', 'leaf2'),
    ('Karung_Pakan', 'sack'), ('Palet', 'wood'), ('Toren', 'tank'), ('Papan_Biosekuriti', 'sign'),
    ('Roda_Gerobak', 'fan'),
    ('Pintu', 'galv'), ('Gerbang', 'galv'), ('Sekat_Makan', 'galv'), ('Crate', 'galv'), ('Feeder', 'galv'),
    ('Gerobak', 'galv'), ('Pagar_Ramp', 'galv'), ('Karantina_Pintu', 'galv'),
]


def pick(label):
    for p, k in RULES:
        if label == p or label.startswith(p):
            return k
    return 'concrete'


# ======================================================================= scene
def import_obj(path):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for blk in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
        for d in list(blk):
            if d.users == 0:
                blk.remove(d)
    bpy.ops.wm.obj_import(filepath=path, global_scale=0.001, forward_axis='Y', up_axis='Z',
                          use_split_objects=True, use_split_groups=False)


def coll(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def assign_materials():
    M = build_materials()
    model = coll('KB_Model')
    n = 0
    for o in list(bpy.context.scene.objects):
        if o.type != 'MESH':
            continue
        for c in list(o.users_collection):
            c.objects.unlink(o)
        model.objects.link(o)
        mat = M[pick(o.name)]
        o.data.materials.clear()
        o.data.materials.append(mat)
        for p in o.data.polygons:
            p.material_index = 0
        n += 1
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)
    return n


def shade():
    for o in bpy.data.collections['KB_Model'].objects:
        if any(o.name.startswith(p) for p in ('Babi', 'Moncong', 'Pohon', 'Digester_Biogas', 'Tumpukan', 'Pipa', 'Toren',
                                               'Lampu_Pemanas', 'Kipas', 'Nipel')):
            o.data.shade_smooth()
        else:
            o.data.shade_flat()


def ground():
    """Large grass field beyond the plot, slightly below the model ground."""
    bpy.ops.mesh.primitive_plane_add(size=6000, location=(15, 15, -0.105))
    g = bpy.context.active_object
    g.name = 'KB_Field'
    for c in list(g.users_collection):
        c.objects.unlink(g)
    coll('KB_Model').objects.link(g)
    g.data.materials.append(bpy.data.materials['KB_Grass'])
    # the opened barn doors: keep their shadow, hide them from the camera so the walk can pass
    for n in ('Pintu_Ujung_Lorong',):
        o = bpy.data.objects.get(n)
        if o:
            o.visible_camera = False


def world():
    w = bpy.data.worlds.get('KB_Sky') or bpy.data.worlds.new('KB_Sky')
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputWorld')
    sky = nt.nodes.new('ShaderNodeTexSky')
    for t in ('MULTIPLE_SCATTERING', 'NISHITA', 'SINGLE_SCATTERING', 'HOSEK_WILKIE'):
        try:
            sky.sky_type = t
            break
        except Exception:
            pass
    try:
        sky.sun_elevation = math.radians(52)
        sky.sun_rotation = math.radians(145)
        sky.sun_disc = False
        sky.altitude = 50
        sky.air_density = 1.0
        sky.aerosol_density = 0.25
    except Exception:
        pass
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = 0.35
    nt.links.new(sky.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])
    return sky.sky_type


def light(name, kind, loc, energy, color=(1, 1, 1), rot=(0, 0, 0), size=1.0, size_y=None, shape='RECTANGLE', cam=False):
    o = bpy.data.objects.get(name)
    if o:
        bpy.data.objects.remove(o, do_unlink=True)
    d = bpy.data.lights.new(name, kind)
    d.energy = energy
    d.color = color
    if kind == 'AREA':
        d.shape = shape
        d.size = size
        d.size_y = size_y or size
    if kind == 'SUN':
        d.angle = math.radians(1.2)
    o = bpy.data.objects.new(name, d)
    o.location = loc
    o.rotation_euler = rot
    o.visible_camera = cam
    o.visible_glossy = False
    coll('KB_Lights').objects.link(o)
    return o


def build_lights():
    # sun from the north-east-ish high sky (southern-hemisphere-free tropical noon look), warm
    light('KB_Sun', 'SUN', (15, 15, 30), 4.2, (1.0, 0.96, 0.9), rot=(math.radians(38), 0, math.radians(145)))
    # soft fill under the main roof (barn interior stays bright)
    light('KB_Fill_Barn', 'AREA', (12.5, 14.0, 3.05), 1300, (1.0, 0.98, 0.95), size=21.0, size_y=10.5)
    # small fills under the support-building roofs and the compost house
    light('KB_Fill_Compost', 'AREA', (27.1, 19.1, 2.9), 300, size=4.5, size_y=4.5)
    light('KB_Fill_Quar', 'AREA', (4.5, 25.5, 2.6), 250, size=6.5, size_y=5.5)


# ======================================================================= camera walk
# (time s, camera location, look target). Eye height 1.65 m above the floor (barn floor +0.30).
E = 1.65
SHOTS = [
    (0.0, (44.0, -22.0, 26.0), (15.0, 14.0, 0.0)),        # aerial, south-east
    (6.0, (24.0, -16.0, 9.0), (13.0, 8.0, 1.0)),          # swoop down to the entrance
    (10.0, (12.0, -6.0, 1.75), (12.0, 6.0, 1.6)),         # eye level in front of the gate
    (14.0, (12.0, 1.5, 1.75), (11.0, 10.0, 1.5)),         # through the gate, past the wheel dip
    (17.5, (8.5, 6.6, 1.75), (2.0, 9.0, 1.4)),            # turn west along the barn
    (21.0, (-0.6, 9.5, 1.85), (6.0, 14.0, 1.6)),          # west end, foot bath
    (24.0, (0.2, 14.0, 0.3 + E), (8.0, 14.0, 1.2)),       # into the feeding aisle
    (27.5, (4.5, 14.0, 0.3 + E), (6.0, 17.5, 0.6)),       # boars + gestation (left / north)
    (31.0, (9.5, 13.9, 0.3 + E), (9.0, 10.5, 0.6)),       # finishers (right / south)
    (34.5, (15.0, 14.0, 0.3 + E), (18.0, 17.0, 0.5)),     # farrowing crates, heat lamps
    (38.0, (19.5, 14.0, 0.3 + E), (20.5, 10.8, 0.6)),     # nursery on raised slats
    (41.0, (24.4, 14.0, 0.3 + E), (27.5, 12.0, 0.6)),     # out the east door -> waste line
    (44.0, (27.0, 6.0, 4.5), (27.0, 17.0, 0.5)),          # pit, digester, compost house
    (48.0, (-10.0, 42.0, 28.0), (14.0, 13.0, 0.0)),       # rise to the aerial north-west view
]
END = int(SHOTS[-1][0] * FPS) + 1


def _fcurves(obj):
    ad = obj.animation_data
    fcs = getattr(ad.action, 'fcurves', None)
    if fcs is None:
        fcs = [fc for layer in ad.action.layers for strip in layer.strips for cb in strip.channelbags for fc in cb.fcurves]
    return fcs


def build_camera():
    col = coll('KB_Camera')
    for n in ('KB_Cam', 'KB_Look'):
        o = bpy.data.objects.get(n)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)
    look = bpy.data.objects.new('KB_Look', None)
    look.empty_display_size = 0.3
    col.objects.link(look)
    cd = bpy.data.cameras.new('KB_Cam')
    cd.lens = 22
    cd.sensor_width = 36
    cd.clip_start = 0.05
    cd.clip_end = 1000
    cam = bpy.data.objects.new('KB_Cam', cd)
    col.objects.link(cam)
    for t, p, q in SHOTS:
        f = 1 + int(round(t * FPS))
        cam.location = p
        cam.keyframe_insert('location', frame=f)
        look.location = q
        look.keyframe_insert('location', frame=f)
    for o in (cam, look):
        for fc in _fcurves(o):
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'
                kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
    # gentle hand-held sway at eye level (tiny, keeps it alive)
    for fc in _fcurves(cam):
        if fc.data_path == 'location' and fc.array_index == 2:
            m = fc.modifiers.new('NOISE')
            m.scale = 40
            m.strength = 0.03
    tr = cam.constraints.new('TRACK_TO')
    tr.target = look
    tr.track_axis = 'TRACK_NEGATIVE_Z'
    tr.up_axis = 'UP_Y'
    bpy.context.scene.camera = cam
    return cam


def render_settings(engine='CYCLES', samples=64, pct=100):
    s = bpy.context.scene
    s.render.engine = 'BLENDER_EEVEE_NEXT' if engine == 'EEVEE' and 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else ('BLENDER_EEVEE' if engine == 'EEVEE' else 'CYCLES')
    s.frame_start, s.frame_end = 1, END
    s.render.fps = FPS
    s.render.resolution_x, s.render.resolution_y = 1920, 1080
    s.render.resolution_percentage = pct
    s.view_settings.view_transform = 'AgX'
    for l in ('AgX - Punchy', 'Punchy', 'AgX - Medium High Contrast'):
        try:
            s.view_settings.look = l
            break
        except TypeError:
            pass
    s.view_settings.exposure = -0.15
    if s.render.engine == 'CYCLES':
        s.cycles.device = 'GPU'
        s.cycles.samples = samples
        s.cycles.use_adaptive_sampling = True
        s.cycles.adaptive_threshold = 0.03
        s.cycles.use_denoising = True
        s.cycles.denoiser = 'OPTIX'
        s.cycles.max_bounces = 6
        s.cycles.diffuse_bounces = 3
        s.cycles.glossy_bounces = 2
        s.cycles.transmission_bounces = 4
        s.cycles.transparent_max_bounces = 16
        s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
        s.cycles.sample_clamp_indirect = 8.0
        s.render.use_persistent_data = True
    else:
        e = s.eevee
        e.taa_render_samples = samples
        for a, v in (('use_raytracing', True), ('use_shadows', True), ('use_gtao', True), ('use_fast_gi', True)):
            if hasattr(e, a):
                setattr(e, a, v)
    s.render.image_settings.file_format = 'PNG'
    return s.render.engine


def build(obj_path):
    import_obj(obj_path)
    n = assign_materials()
    shade()
    ground()
    sky = world()
    build_lights()
    build_camera()
    eng = render_settings()
    return {'objects': n, 'sky': sky, 'engine': eng, 'frames': END}


def save():
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    return BLEND
