# Livestock farmer ("Farmer Animal") flat-lay desk (top-down photo), built entirely in Blender.
# Reuses helpers from the content-creator and pharmacist scripts (keep all three together).
#   blender -b -P desk-setup-profession_farmer-animal_v01_blender.py -- build preview|mid|final
import bpy, bmesh, math, random, os, sys
import numpy as np
from mathutils import Vector, Matrix, Euler

_HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else r"C:\le\3d\desk-setup-profession\blender"
_PH = os.path.join(_HERE, 'desk-setup-profession_pharmacist_v01_blender.py')
_ns = {'__name__': 'ph_lib', '__file__': _PH}
exec(open(_PH, encoding='utf-8').read(), _ns)
globals().update({k: v for k, v in _ns.items() if not k.startswith('__')})

NAME = 'desk-setup-profession_farmer-animal_v01'
VIEW = 'topdown'
RF = random.Random(31)
D = math.radians
FM = {}

# =================================================================== helpers

def merged(name, pieces, mat, parent=None, col='CC_Props'):
    """pieces: list of (bmesh_factory_result, Matrix) merged into one mesh."""
    me = bpy.data.meshes.new(name)
    out = bmesh.new()
    for bm, mtx in pieces:
        bm.transform(mtx)
        tmp = bpy.data.meshes.new('_tmp')
        bm.to_mesh(tmp)
        bm.free()
        out.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
    return mk(name, out, mat, parent, col=col)


def M(loc, rot=(0, 0, 0), scale=(1, 1, 1)):
    return Matrix.LocRotScale(Vector(loc), Euler(rot), Vector(scale))

# =================================================================== materials

def m_barnwood():
    m, nt, out = new_mat('FM_BarnWood')
    b = principled(nt, out, Roughness=0.78)
    rnd = nt.nodes.new('ShaderNodeObjectInfo').outputs['Random']
    v = coords(nt, scale=(1.0, 5.0, 1.0))
    streak = noise(nt, coords(nt, scale=(1.2, 60.0, 1.2)), 3.0, 12, 0.7)
    fig = node(nt, 'ShaderNodeTexWave', Scale=1.6, Distortion=8.0, Detail=6.0, Detail_Scale=0.8)
    fig.wave_type = 'BANDS'
    fig.bands_direction = 'Y'
    nt.links.new(v, fig.inputs['Vector'])
    c1 = ramp(nt, streak.outputs['Fac'], [(0.30, srgb('5E4A38')), (0.5, srgb('8C735A')), (0.72, srgb('B39A7C'))])
    c2 = ramp(nt, fig.outputs['Fac'], [(0.0, srgb('6B5644')), (1.0, srgb('A58C70'))])
    c = mix_rgb(nt, 0.4, c1, c2)
    # per-plank tone (object random)
    tone = ramp(nt, rnd, [(0.0, srgb('C9B49A')), (0.5, srgb('E6D7C2')), (1.0, srgb('B89F86'))])
    c = mix_rgb(nt, 1.0, c, tone, 'MULTIPLY')
    c = mix_rgb(nt, 0.0, c, c)
    # knots
    vor = node(nt, 'ShaderNodeTexVoronoi', Scale=3.0)
    nt.links.new(coords(nt, scale=(1.0, 2.5, 1.0)), vor.inputs['Vector'])
    knot = math_node(nt, 'LESS_THAN', vor.outputs['Distance'], 0.05)
    ring = math_node(nt, 'LESS_THAN', vor.outputs['Distance'], 0.09)
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', ring, 0.35), c, srgb('4A3626'))
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', knot, 0.7), c, srgb('2E2117'))
    # grey weathering + dirt specks
    wz = noise(nt, coords(nt, scale=(1.0, 9.0, 1.0)), 3.0, 6)
    wm = nt.nodes.new('ShaderNodeMapRange')
    nt.links.new(wz.outputs['Fac'], wm.inputs['Value'])
    wm.inputs['From Min'].default_value = 0.5
    wm.inputs['From Max'].default_value = 0.7
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', wm.outputs['Result'], 0.22), c, srgb('A39E94'))
    dv = node(nt, 'ShaderNodeTexVoronoi', Scale=300.0)
    nt.links.new(coords(nt), dv.inputs['Vector'])
    dirt = math_node(nt, 'LESS_THAN', dv.outputs['Distance'], 0.05)
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', dirt, 0.6), c, srgb('3B2D22'))
    nt.links.new(c, b.inputs['Base Color'])
    h = math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', streak.outputs['Fac'], 1.0), math_node(nt, 'MULTIPLY', ring, -0.3))
    bump(nt, b, h, 0.35, 0.002)
    FM['wood'] = m


def m_burlap():
    m, nt, out = new_mat('FM_Burlap')
    b = principled(nt, out, Roughness=0.95, Sheen_Weight=0.7, Sheen_Roughness=0.5)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'], sep.inputs[0])
    wx = math_node(nt, 'SINE', math_node(nt, 'MULTIPLY', sep.outputs['X'], 1700.0))
    wy = math_node(nt, 'SINE', math_node(nt, 'MULTIPLY', sep.outputs['Y'], 1500.0))
    weave = math_node(nt, 'MULTIPLY', wx, wy)
    nz = noise(nt, coords(nt), 60.0, 5)
    c = ramp(nt, nz.outputs['Fac'], [(0.3, srgb('9C8159')), (0.7, srgb('C2A577'))])
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', math_node(nt, 'GREATER_THAN', weave, 0.25), 0.3), c, srgb('5E4A30'))
    nt.links.new(c, b.inputs['Base Color'])
    bump(nt, b, weave, 0.6, 0.0008)
    return m


def build_fm_materials():
    m_barnwood()
    FM['gap'] = mat_new('FM_Gap', '120D0A', 0.9)
    m, nt, out = new_mat('FM_Eggshell')
    b = principled(nt, out, Roughness=0.42, Subsurface_Weight=0.15, Subsurface_Scale=0.003)
    rnd = nt.nodes.new('ShaderNodeObjectInfo').outputs['Random']
    base = ramp(nt, rnd, [(0.0, srgb('9C5E36')), (0.45, srgb('B87A4E')), (0.8, srgb('C99A6E')), (0.85, srgb('EDE6DA')), (1.0, srgb('F2EDE4'))])
    sp = node(nt, 'ShaderNodeTexVoronoi', Scale=900.0)
    nt.links.new(coords(nt), sp.inputs['Vector'])
    dots = math_node(nt, 'LESS_THAN', sp.outputs['Distance'], 0.08)
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', dots, 0.35), base, srgb('5A3520'))
    mot = noise(nt, coords(nt), 40.0, 4)
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', mot.outputs['Fac'], 0.25), c, srgb('7A4A2B'), 'MULTIPLY')
    nt.links.new(c, b.inputs['Base Color'])
    bump(nt, b, noise(nt, coords(nt), 2500.0, 4).outputs['Fac'], 0.18, 0.0002)
    FM['egg'] = m
    FM['pulp'] = plain('FM_Pulp', 'B8AD9B', 1.0, 0.0, 1500, 0.6)
    m, nt, out = new_mat('FM_Feather')
    b = principled(nt, out, Roughness=0.7, Sheen_Weight=0.6, Subsurface_Weight=0.2, Subsurface_Scale=0.002)
    rnd = nt.nodes.new('ShaderNodeObjectInfo').outputs['Random']
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'], sep.inputs[0])
    bars = math_node(nt, 'SINE', math_node(nt, 'MULTIPLY', sep.outputs['Y'], 900.0))
    bars = math_node(nt, 'GREATER_THAN', bars, 0.2)
    dark = ramp(nt, rnd, [(0.0, srgb('B88A5C')), (0.12, srgb('C9A07A')), (0.16, srgb('EFEAE0')), (1.0, srgb('F7F4EE'))])
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', bars, 0.12), dark, srgb('6A4428'))
    nt.links.new(c, b.inputs['Base Color'])
    fib = noise(nt, coords(nt, scale=(8.0, 1.0, 1.0)), 600.0, 4)
    bump(nt, b, fib.outputs['Fac'], 0.3, 0.0002)
    FM['feather'] = m
    FM['paper'] = m_paper('FM_LedgerPaper', 'F1EAD8')
    FM['cover'] = plain('FM_LedgerCover', '2F4A35', 0.6, 0.0, 1500, 0.3)
    FM['rule'] = mat_new('FM_Rule', '8FA9C8', 0.6)
    FM['margin'] = mat_new('FM_Margin', 'D9888A', 0.6)
    FM['graphite'] = mat_new('FM_Graphite', '3A3A3C', 0.35, 0.4)
    FM['pencil'] = plain('FM_PencilRed', 'B8312A', 0.45)
    FM['woodraw'] = mat_new('FM_RawWood', 'D9B98C', 0.7)
    FM['tag'] = mat_new('FM_TagYellow', 'F2C21B', 0.38, Subsurface_Weight=0.2, Subsurface_Scale=0.003)
    FM['tag_dirty'] = plain('FM_TagDirty', 'D8AE1F', 0.55, 0.0, 400, 0.2)
    FM['glass'] = mat_new('FM_VialGlass', 'FFFFFF', 0.02, Transmission_Weight=1.0, IOR=1.5)
    FM['vaccine'] = mat_new('FM_Vaccine', 'F2D6E0', 0.05, Transmission_Weight=0.6, IOR=1.34, Subsurface_Weight=0.3)
    FM['alu'] = plain('FM_Crimp', 'C9CCD0', 0.3, 1.0, 1200, 0.2)
    FM['flip_blue'] = mat_new('FM_FlipBlue', '2B66C2', 0.35)
    FM['flip_red'] = mat_new('FM_FlipRed', 'C2312B', 0.35)
    FM['rubber_grey'] = mat_new('FM_RubberGrey', '5A5A5C', 0.7)
    FM['leather'] = plain('FM_GloveLeather', 'A87C50', 0.72, 0.0, 220, 0.9, Sheen_Weight=0.3)
    FM['leather_dirt'] = plain('FM_GloveLeatherWorn', '8A6643', 0.8, 0.0, 220, 0.9)
    FM['canvas'] = plain('FM_CuffCanvas', '9A8F7A', 0.9, 0.0, 2500, 0.5, Sheen_Weight=0.4)
    FM['pan'] = plain('FM_RubberPan', '1C1C1D', 0.7, 0.0, 800, 0.2)
    FM['pellet'] = plain('FM_Pellet', '9C7A4E', 0.85, 0.0, 3000, 0.6)
    FM['corn'] = mat_new('FM_Corn', 'E8AE2E', 0.35, Subsurface_Weight=0.3, Subsurface_Scale=0.002)
    FM['burlap'] = m_burlap()
    FM['sack_red'] = mat_new('FM_SackRed', 'A8322A', 0.85)
    FM['sack_green'] = mat_new('FM_SackGreen', '2F5E36', 0.85)
    FM['twine'] = plain('FM_Twine', 'D9621E', 0.8, 0.0, 5000, 1.2, Sheen_Weight=0.8)
    FM['enamel'] = mat_new('FM_Enamel', 'F2F0EA', 0.1, Coat_Weight=0.8, Coat_Roughness=0.03)
    FM['enamel_rim'] = mat_new('FM_EnamelRim', '1F3B6B', 0.12, Coat_Weight=0.8)
    FM['chip'] = mat_new('FM_EnamelChip', '15120F', 0.6)
    FM['straw'] = plain('FM_Straw', 'D9B56A', 0.6, 0.0, 900, 0.3, Subsurface_Weight=0.1)
    m, nt, out = new_mat('FM_StrawHat')
    b = principled(nt, out, Roughness=0.65, Sheen_Weight=0.3)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'], sep.inputs[0])
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
    nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'], ln.inputs[0])
    ang = math_node(nt, 'ARCTAN2', sep.outputs['Y'], sep.outputs['X'])
    rings = math_node(nt, 'SINE', math_node(nt, 'MULTIPLY', ln.outputs['Value'], 900.0))
    weave = math_node(nt, 'SINE', math_node(nt, 'MULTIPLY', ang, 260.0))
    w = math_node(nt, 'MULTIPLY', rings, weave)
    nz = noise(nt, coords(nt), 30.0, 4)
    c = ramp(nt, nz.outputs['Fac'], [(0.3, srgb('C9A35C')), (0.7, srgb('E2C584'))])
    c = mix_rgb(nt, math_node(nt, 'MULTIPLY', math_node(nt, 'GREATER_THAN', w, 0.3), 0.25), c, srgb('9C7A3E'))
    nt.links.new(c, b.inputs['Base Color'])
    bump(nt, b, w, 0.4, 0.0006)
    FM['hat'] = m
    FM['hatband'] = mat_new('FM_HatBand', '3B2A20', 0.55, Sheen_Weight=0.4)
    FM['knife_wood'] = plain('FM_KnifeWood', '6B3F22', 0.35, 0.0, 400, 0.3, Coat_Weight=0.4)
    FM['brass'] = mat_new('FM_Brass', 'C9A15A', 0.3, 1.0)
    FM['steel'] = bpy.data.materials['CC_Steel']
    FM['ink'] = bpy.data.materials['CC_Ink_Blue']
    FM['pencil_ink'] = mat_new('FM_PencilMark', '4A4A50', 0.6, 0.3)
    FM['tag_ink'] = mat_new('FM_TagInk', '111111', 0.5)

# =================================================================== props

def build_table():
    y = -0.60
    i = 0
    while y < 0.62:
        w = 0.135 + RF.uniform(-0.01, 0.012)
        o = mk(f'Plank_{i}', bm_box(3.0, w - 0.005, 0.04), FM['wood'], None,
               (RF.uniform(-0.3, 0.3), y + w / 2, -0.04 + RF.uniform(-0.0006, 0.0004)), (D(RF.uniform(-0.15, 0.15)), 0, D(RF.uniform(-0.15, 0.15))),
               col='CC_Desk', bev=(0.003, 3))
        y += w
        i += 1
    mk('Plank_Under', bm_box(3.0, 2.0, 0.01), FM['gap'], None, (0, 0, -0.05), col='CC_Desk', sm=False)


def egg_profile(L=0.057, R=0.0215, n=18):
    pts = [(0.0, 0.0)]
    for i in range(1, n):
        t = i / n
        # narrow end at the bottom (t=0), blunt end at top
        r = R * math.sin(math.pi * t) ** 0.75 * (0.86 + 0.14 * t) * (1.0 + 0.08 * math.sin(math.pi * t))
        pts.append((r, L * t))
    pts.append((0.0, L))
    return pts


def egg(name, loc, rot, parent=None):
    o = mk(name, bm_lathe(egg_profile(), 40), FM['egg'], parent, loc, rot)
    return o


def build_eggs():
    g = empty('EggFlat', (0.215, 0.092, 0.0), (0, 0, D(5)))
    cols, rows, p = 5, 6, 0.050
    W, H = cols * p + 0.012, rows * p + 0.012
    nx, ny = 150, 180
    base, cupd, post = 0.020, 0.016, 0.015
    bm = bmesh.new()
    vs = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            x = -W / 2 + W * i / nx
            y = -H / 2 + H * j / ny
            cx = (x + cols * p / 2) / p - 0.5
            cy = (y + rows * p / 2) / p - 0.5
            dx, dy = (cx - round(cx)) * p, (cy - round(cy)) * p
            r = math.hypot(dx, dy)
            z = base
            if r < 0.020:
                z -= cupd * (1 - (r / 0.020) ** 2)
            ex, ey = (cx + 0.5 - round(cx + 0.5)) * p, (cy + 0.5 - round(cy + 0.5)) * p
            rp = math.hypot(ex, ey)
            if rp < 0.011:
                z += post * (1 - rp / 0.011) ** 1.2
            if abs(x) > cols * p / 2 or abs(y) > rows * p / 2:
                z = base * 0.55
            row.append(bm.verts.new((x, y, z)))
        vs.append(row)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    flat = mk('EggFlat_Pulp', bm, FM['pulp'], g)
    so = flat.modifiers.new('Solidify', 'SOLIDIFY')
    so.thickness = 0.0022
    so.offset = -1
    k = 0
    empty_cells = {(0, 5), (1, 5), (4, 0), (2, 3), (3, 5), (4, 5)}
    for j in range(rows):
        for i in range(cols):
            if (i, j) in empty_cells:
                continue
            x = -cols * p / 2 + p * (i + 0.5)
            y = -rows * p / 2 + p * (j + 0.5)
            egg(f'Egg_{k}', (x + RF.uniform(-0.002, 0.002), y + RF.uniform(-0.002, 0.002), base - cupd + 0.0035),
                (D(RF.uniform(-8, 8)), D(RF.uniform(-8, 8)), D(RF.uniform(0, 360))), g)
            k += 1
    # loose eggs lying on the table
    for n, (x, y, rz) in enumerate(((0.395, -0.075, 30), (0.060, -0.108, -70))):
        e = empty(f'LooseEgg_{n}', (x, y, 0.0205), (0, D(90), D(rz)))
        egg(f'LooseEggMesh_{n}', (0, 0, -0.027), (0, 0, D(RF.uniform(0, 360))), e)


def feather(name, loc, rotz, L=0.075, Wd=0.018, curl=0.006):
    g = empty(name, loc, (0, 0, rotz))
    pts = []
    n = 26
    for i in range(n + 1):
        t = i / n
        w = Wd * math.sin(math.pi * t ** 0.7) * (1.0 + 0.35 * (1 - t))
        notch = 0.45 if RF.random() < 0.15 else 1.0
        pts.append((-w * notch * (0.85 + RF.uniform(-0.15, 0.1)), L * t + RF.uniform(-0.0015, 0.0015)))
    for i in range(n, -1, -1):
        t = i / n
        w = Wd * math.sin(math.pi * t ** 0.7) * (1.0 + 0.35 * (1 - t))
        notch = 0.5 if RF.random() < 0.15 else 1.0
        pts.append((w * notch * (0.75 + RF.uniform(-0.15, 0.1)), L * t + 0.0001 + RF.uniform(-0.0015, 0.0015)))
    bm = bmesh.new()
    vv = [bm.verts.new((x, y, 0.0)) for x, y in pts[1:-1]]
    bm.faces.new(vv)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    for v in bm.verts:
        v.co.z = 0.0006 + curl * (v.co.y / L) ** 2 + 0.002 * abs(v.co.x) / Wd
    mk(name + '_Vane', bm, FM['feather'], g)
    curve(name + '_Rachis', [(0, -0.012, 0.0008), (0, L * 0.3, 0.0012 + curl * 0.09), (0, L * 0.7, 0.0012 + curl * 0.49),
                             (0.0005, L * 0.98, 0.0012 + curl * 0.96)], FM['feather'], g, bev=0.0006, kind='NURBS')
    # fluffy down at the base
    for i in range(16):
        a = D(RF.uniform(-70, 70) + (180 if i % 2 else 0))
        y0 = 0.001 + i * 0.0012
        curve(f'{name}_Down{i}', [(0, y0, 0.0008), (0.006 * math.cos(a), y0 + 0.004 * abs(math.sin(a)), 0.0016),
                                  (0.012 * math.cos(a), y0 + 0.009 * abs(math.sin(a)) + 0.003, 0.0012)],
              FM['feather'], g, bev=0.0005, kind='NURBS')
    return g


def build_feathers():
    for i, (x, y, r, L) in enumerate(((0.405, 0.020, -40, 0.095), (0.035, 0.250, 95, 0.085), (-0.290, 0.225, 20, 0.08),
                                      (0.330, -0.140, 150, 0.09), (-0.020, -0.050, -120, 0.06))):
        feather(f'Feather_{i}', (x, y, 0.0), D(r), L=L, Wd=L * 0.2)


def build_straw():
    for i in range(70):
        x, y = RF.uniform(-0.55, 0.55), RF.uniform(-0.38, 0.38)
        a = RF.uniform(0, math.pi)
        L = RF.uniform(0.025, 0.09)
        bend = RF.uniform(-0.006, 0.006)
        pts = [(x - L / 2 * math.cos(a), y - L / 2 * math.sin(a), 0.0009),
               (x - bend * math.sin(a), y + bend * math.cos(a), 0.0012),
               (x + L / 2 * math.cos(a), y + L / 2 * math.sin(a), 0.0009)]
        o = curve(f'Straw_{i}', pts, FM['straw'], None, bev=RF.uniform(0.0006, 0.0011), kind='NURBS')
        o.data.bevel_resolution = 2
        o.scale = (1, 1, 0.7)


def build_ledger():
    g = empty('Ledger', (-0.130, 0.075, 0.0), (0, 0, D(-4)))
    mk('Ledger_Cover', bm_rrect(0.318, 0.222, 0.003, 0.004), FM['cover'], g, bev=(0.001, 2))
    for sx in (-1, 1):
        pg = empty(f'Ledger_Page{sx}', (sx * 0.0775, 0.0, 0.003), (0, D(-sx * 2.0), 0), g)
        mk(f'Ledger_Stack{sx}', bm_box(0.150, 0.210, 0.007), FM['paper'], pg, bev=(0.0008, 2))
    z = 0.0132
    L = empty('Ledger_Left', (-0.0775, 0.0, 0.0), (0, D(2.0), 0), g)
    R = empty('Ledger_Right', (0.0775, 0.0, 0.0), (0, D(-2.0), 0), g)
    for P_, nm in ((L, 'L'), (R, 'R')):
        for i in range(17):
            y = 0.080 - i * 0.0105
            mk(f'Ledger_{nm}_Rule{i}', bm_box(0.142, 0.0004, 0.00005), FM['rule'], P_, (0, y, z))
        mk(f'Ledger_{nm}_Margin', bm_box(0.0005, 0.205, 0.00005), FM['margin'], P_, (-0.050, 0, z))
    ink = FM['ink']
    text('Ledger_L_Title', 'EGG LOG  -  DEC 2026', 0.0085, 'printb', ink, L, (0.005, 0.092, z + 0.0001), align='CENTER')
    hdr = ['Date', 'Pen A', 'Pen B', 'Total', 'Feed kg']
    xs = [-0.066, -0.040, -0.010, 0.020, 0.048]
    for k, h in enumerate(hdr):
        text(f'Ledger_L_H{k}', h, 0.0052, 'printb', ink, L, (xs[k], 0.0835, z + 0.0001), align='LEFT')
    rows = [('1/12', 118, 96), ('2/12', 121, 94), ('3/12', 115, 99), ('4/12', 119, 97), ('5/12', 122, 95)]
    for r, (d, a, b_) in enumerate(rows):
        y = 0.0730 - r * 0.0105
        vals = [d, str(a), str(b_), str(a + b_), '32' if r % 2 else '31.5']
        for k, v in enumerate(vals):
            text(f'Ledger_L_{r}_{k}', v, 0.0060, 'hand', ink, L, (xs[k] + RF.uniform(-0.001, 0.001), y, z + 0.0001),
                 (0, 0, D(RF.uniform(-2, 2))), align='LEFT')
    for i, s in enumerate(['Pen B - 2 hens off feed, watch', 'mortality: 1 (Pen A)  -  sold 12 trays',
                           'egg price  Rp 27.500 / kg']):
        text(f'Ledger_L_N{i}', s, 0.0056, 'hand', ink, L, (-0.046, 0.010 - i * 0.0105, z + 0.0001), (0, 0, D(RF.uniform(-1.5, 1))))
    text('Ledger_R_Title', 'VACCINES  &  HERD', 0.0085, 'printb', ink, R, (0.0, 0.092, z + 0.0001), align='CENTER')
    lines = ['ND-IB  (day 21)  eye drop   done', 'Gumboro booster  ->  12 Dec', 'Fowl pox  wing-web  ->  20 Dec',
             '', 'Cattle:', 'A-117  calving due 18 Dec', 'A-118  ear tag replaced', 'A-121  hoof check / limping',
             '', 'BUY:  layer feed 4 sacks', '         sawdust,  vitamins', '         new ear tags (25)']
    for i, s in enumerate(lines):
        if not s:
            continue
        text(f'Ledger_R_{i}', s, 0.0060, 'hand', ink, R, (-0.046, 0.0730 - i * 0.0105, z + 0.0001), (0, 0, D(RF.uniform(-1.5, 1.5))))
    for i in (0, 6):
        y = 0.0730 - i * 0.0105
        curve(f'Ledger_R_Tick{i}', [(0.050, y, z + 0.0001), (0.053, y - 0.003, z + 0.0001), (0.059, y + 0.004, z + 0.0001)],
              FM['margin'], R, bev=0.0004)
    curve('Ledger_R_Circle', circle_pts(0.004, 0.0730 - 5 * 0.0105, 0.032, 30, 0.04), FM['margin'], R, bev=0.00035)
    bpy.data.objects['Ledger_R_Circle'].scale = (1.0, 0.25, 1.0)
    # carpenter pencil lying across the right page
    p = empty('Pencil', (-0.040, 0.100, 0.0105), (0, D(-2), D(-22)))
    mk('Pencil_Body', bm_rrect(0.170, 0.012, 0.0065, 0.0025), FM['pencil'], p, bev=(0.0012, 3))
    mk('Pencil_Wood', bm_poly([(0.085, -0.0055), (0.104, -0.0012), (0.104, 0.0012), (0.085, 0.0055)], 0.0055), FM['woodraw'], p, (0, 0, 0.0005))
    mk('Pencil_Lead', bm_box(0.006, 0.0025, 0.0016), FM['graphite'], p, (0.105, 0, 0.0025))
    text('Pencil_Txt', 'FARM SUPPLY CO.', 0.0042, 'sansb', P('Paint_White'), p, (-0.030, 0, 0.0066), align='CENTER')


def ear_tag(name, loc, rotz, num, mat):
    g = empty(name, loc, (0, 0, rotz))
    outline = []
    for i in range(13):
        a = D(200 + 140 * i / 12)
        outline.append((0.026 * math.cos(a), -0.012 + 0.032 * math.sin(a)))
    outline += [(0.026, -0.010), (0.024, 0.020), (0.010, 0.030), (0.010, 0.040)]
    for i in range(1, 12):
        a = D(i * 180 / 12)
        outline.append((0.010 * math.cos(a), 0.040 + 0.010 * math.sin(a)))
    outline += [(-0.010, 0.030), (-0.024, 0.020), (-0.026, -0.010)]
    mk(name + '_Panel', bm_poly(outline, 0.0016), mat, g, bev=(0.0005, 2))
    mk(name + '_Neck', bm_cyl(0.0065, 0.0055, 32), mat, g, (0, 0.040, 0.0))
    mk(name + '_Hole', bm_cyl(0.0022, 0.0003, 16), FM['gap'], g, (0, 0.040, 0.0055))
    text(name + '_Num', num, 0.0145, 'sansb', FM['tag_ink'], g, (0, -0.010, 0.0017), align='CENTER')
    text(name + '_Farm', 'SARI TANI FARM', 0.0036, 'sansb', FM['tag_ink'], g, (0, 0.012, 0.0017), align='CENTER')
    # male button lying next to it
    b = empty(name + '_Button', (0.034, 0.030, 0.0), (0, 0, 0), g)
    mk(name + '_BtnDisc', bm_cyl(0.0105, 0.0016, 40), mat, b, bev=(0.0005, 2))
    mk(name + '_BtnPin', bm_lathe([(0.0, 0.0016), (0.0022, 0.0016), (0.0022, 0.010), (0.0040, 0.011), (0.0, 0.0165)], 24), mat, b)
    return g


def build_tags():
    ear_tag('EarTag_1', (-0.385, -0.150, 0.0), D(18), 'A-121', FM['tag'])
    ear_tag('EarTag_2', (-0.300, -0.205, 0.0), D(-12), 'A-122', FM['tag'])
    ear_tag('EarTag_3', (-0.460, -0.255, 0.0), D(40), 'A-118', FM['tag_dirty'])
    # tag applicator (pliers)
    g = empty('TagApplicator', (-0.205, -0.290, 0.008), (0, 0, D(14)))
    for s in (-1, 1):
        arm = [(0.0, 0.0, 0.0), (-0.040, s * 0.010, 0.0), (-0.090, s * 0.022, 0.0), (-0.135, s * 0.030, 0.0)]
        curve(f'Applicator_Arm{s}', arm, FM['steel'], g, bev=0.0045, kind='NURBS')
        grip = [(-0.075, s * 0.019, 0.0), (-0.105, s * 0.026, 0.0), (-0.140, s * 0.031, 0.0)]
        curve(f'Applicator_Grip{s}', grip, FM['flip_red'], g, bev=0.0065, kind='NURBS')
    mk('Applicator_Pivot', bm_cyl(0.007, 0.012, 32), FM['steel'], g, (0.0, 0.0, -0.006), bev=(0.001, 2))
    mk('Applicator_Head', bm_rrect(0.040, 0.018, 0.010, 0.006), FM['steel'], g, (0.026, 0.0, -0.005), bev=(0.0015, 3))
    mk('Applicator_Pin', bm_cyl(0.0018, 0.012, 16), FM['steel'], g, (0.036, 0.0, -0.002), (0, D(90), 0))


def vaccine_vial(name, loc, rot, flip, lying=False, texts=()):
    g = empty(name, loc, rot)
    r, L = 0.0115, 0.034
    mk(name + '_Glass', bm_lathe([(0.0, 0.0), (r - 0.0015, 0.0), (r, 0.0015), (r, L - 0.008), (0.0075, L - 0.004), (0.0075, L - 0.0005),
                                  (0.0068, L - 0.0005), (0.0068, L - 0.004), (r - 0.0008, L - 0.008), (r - 0.0008, 0.0015), (0.0, 0.0012)], 48),
       FM['glass'], g)
    mk(name + '_Liquid', bm_lathe([(0.0, 0.0013), (r - 0.0009, 0.0016), (r - 0.0009, 0.016), (0.0, 0.016)], 48), FM['vaccine'], g)
    mk(name + '_Stopper', bm_cyl(0.0068, 0.004, 32), FM['rubber_grey'], g, (0, 0, L - 0.004))
    mk(name + '_Crimp', bm_lathe([(0.0, L + 0.001), (0.0082, L + 0.001), (0.0085, L - 0.0005), (0.0085, L - 0.006), (0.0076, L - 0.0065),
                                  (0.0076, L - 0.005), (0.0, L - 0.005)], 40), FM['alu'], g, bev=(0.0003, 2))
    mk(name + '_Flip', bm_cyl(0.0088, 0.0025, 40), flip, g, (0, 0, L + 0.001), bev=(0.0006, 2))
    lab = img_mat(f'FM_VialLabel_{name}', paint_vial_label(hash(name) % 97 + 50, (0.75, 0.15, 0.15) if flip is FM['flip_red'] else (0.15, 0.35, 0.7)), 0.5)
    mk(name + '_Label', bm_cyl_patch(r + 0.0001, 0.004, 0.020, D(90), D(270)), lab, g)
    for i, s in enumerate(texts):
        y = (i - (len(texts) - 1) / 2) * 0.0042
        x = -math.sqrt((r + 0.0001) ** 2 - y * y) - 0.00008
        text(f'{name}_Tx{i}', s, 0.0030 if i == 0 else 0.0022, 'sansb', P('Ink_Black'), g, (x, y, 0.012),
             (math.asin(y / r), D(-90), 0), align='CENTER')
    return g


def build_vet():
    vaccine_vial('Vaccine_1', (-0.020, -0.200, 0.0), (0, 0, 0), FM['flip_blue'])
    vaccine_vial('Vaccine_2', (0.012, -0.226, 0.0), (0, 0, D(40)), FM['flip_red'])
    vaccine_vial('Vaccine_3', (-0.075, -0.255, 0.0118), (0, D(90), D(200)), FM['flip_blue'], True,
                 ['ND-IB LIVE VACCINE', '1000 doses  -  eye drop / water', 'store 2-8 C'])
    # disposable 10 ml syringe with capped needle
    s = empty('VetSyringe', (-0.110, -0.205, 0.0085), (0, D(90), D(160)))
    mk('VS_Barrel', bm_lathe([(0.0068, 0.0), (0.0080, 0.0), (0.0080, 0.070), (0.0040, 0.074), (0.0018, 0.075), (0.0018, 0.080),
                              (0.0012, 0.080), (0.0012, 0.075), (0.0068, 0.070)], 48, closed=True), PM['clear'], s)
    mk('VS_Flange', bm_rrect(0.016, 0.030, 0.0018, 0.005), PM['clear'], s, (0, 0, -0.0018), bev=(0.0004, 2))
    mk('VS_Plunger', bm_lathe([(0.0, 0.030), (0.0066, 0.030), (0.0066, 0.036), (0.0022, 0.036), (0.0022, -0.028), (0.0, -0.028)], 40),
       P('Plastic_White'), s)
    mk('VS_Tip', bm_cyl(0.0067, 0.004, 40), P('Interior'), s, (0, 0, 0.031))
    mk('VS_Thumb', bm_cyl(0.0085, 0.0018, 40), P('Plastic_White'), s, (0, 0, -0.0298))
    mk('VS_Dose', bm_lathe([(0.0, 0.035), (0.0067, 0.035), (0.0067, 0.069), (0.0, 0.069)], 40), FM['vaccine'], s)
    mk('VS_Hub', bm_lathe([(0.0, 0.080), (0.0040, 0.080), (0.0035, 0.090), (0.0, 0.090)], 32), PM['tray_lid'], s)
    mk('VS_Cap', bm_lathe([(0.0, 0.088), (0.0034, 0.088), (0.0026, 0.126), (0.0, 0.127)], 32), PM['print_orange'], s)
    for i in range(11):
        mk(f'VS_Grad{i}', bm_box(0.0002, 0.004 if i % 2 == 0 else 0.0024, 0.0003), P('Ink_Black'), s, (-0.00805, 0.0, 0.006 + i * 0.006))


def build_gloves():
    def glove(name, loc, rotz, mirror=1, worn=False):
        g = empty(name, loc, (0, 0, rotz))
        g.scale = (mirror, 1, 1)
        lm = FM['leather_dirt'] if worn else FM['leather']
        mk(name + '_Palm', bm_rrect(0.094, 0.108, 0.015, 0.024, 12), lm, g, (0, -0.004, 0.0), bev=(0.0065, 6, 60))
        for i, (dx, L, ang) in enumerate(((-0.033, 0.070, 6), (-0.011, 0.082, 1), (0.011, 0.079, -3), (0.032, 0.064, -9))):
            ff = empty(f'{name}_FR{i}', (dx, 0.034, 0.0), (0, 0, D(ang)), g)
            fin = empty(f'{name}_FF{i}', (0, 0, 0.0075), (D(-90), 0, 0), ff)
            fing = mk(f'{name}_Finger{i}', capsule_bm(0.0105, L), lm, fin)
            fing.scale = (1.0, 0.72, 1.0)
            mk(f'{name}_Seam{i}', bm_box(0.0006, 0.0006, L * 0.8), PM['ink_grey'], fin, (0.0, -0.0075, L * 0.1))
        thr = empty(name + '_ThumbR', (-0.050, 0.000, 0.0), (0, 0, D(48)), g)
        th = empty(name + '_Thumb', (0, 0, 0.0070), (D(-90), 0, 0), thr)
        t = mk(name + '_ThumbMesh', capsule_bm(0.0115, 0.064), lm, th)
        t.scale = (1.0, 0.72, 1.0)
        mk(name + '_Cuff', bm_rrect(0.108, 0.062, 0.016, 0.012, 10), FM['canvas'], g, (0.004, -0.082, 0.0), bev=(0.006, 6, 60))
        mk(name + '_Hem', bm_rrect(0.113, 0.006, 0.0185, 0.003), FM['leather'], g, (0.004, -0.050, 0.0), bev=(0.002, 2))
        return g
    g = empty('FeedSack', (0.470, -0.285, 0.0), (0, 0, D(16)))
    bm = bm_box(0.36, 0.25, 0.07)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=14, use_grid_fill=True)
    for v in bm.verts:
        nx, ny = v.co.x / 0.18, v.co.y / 0.125
        puff = max(0.0, 1 - nx ** 4) * max(0.0, 1 - ny ** 4)
        v.co.z = v.co.z * (0.25 + 0.75 * puff) + 0.003 * math.sin(v.co.x * 90) * puff
    sack = mk('Sack_Body', bm, FM['burlap'], g)
    sack.modifiers.new('Subsurf', 'SUBSURF').levels = 2
    zt = 0.0705
    text('Sack_T1', 'LAYER FEED', 0.022, 'sansb', FM['sack_red'], g, (-0.085, 0.060, zt), (0, 0, D(1)), align='CENTER')
    text('Sack_T2', 'complete pellet  -  17% protein', 0.0085, 'sansb', FM['sack_green'], g, (-0.085, 0.036, zt), align='CENTER')
    text('Sack_T3', 'NET 50 kg', 0.016, 'sansb', FM['sack_green'], g, (-0.085, 0.010, zt - 0.0005), align='CENTER')
    curve('Sack_Stitch', [(-0.17, 0.11 - 0.0, 0.03), (0.17, 0.112, 0.03)], FM['twine'], g, bev=0.0015)


def capsule_bm(r, L):
    prof = [(0.0, 0.0)]
    for i in range(1, 7):
        a = math.pi / 2 * i / 6
        prof.append((r * math.sin(a), r - r * math.cos(a)))
    prof.append((r, L - r))
    for i in range(1, 7):
        a = math.pi / 2 * i / 6
        prof.append((r * math.cos(a), L - r + r * math.sin(a)))
    prof[-1] = (0.0, L)
    return bm_lathe(prof, 24)


def build_feed():
    g = empty('FeedPan', (0.195, -0.238, 0.0), (0, 0, D(10)))
    mk('Pan_Body', bm_lathe([(0.0, 0.0), (0.082, 0.0), (0.090, 0.004), (0.098, 0.040), (0.104, 0.046), (0.100, 0.049),
                             (0.093, 0.044), (0.085, 0.008), (0.0, 0.005)], 96), FM['pan'], g, bev=(0.0008, 2))
    pieces = []
    for i in range(420):
        a, rr = RF.uniform(0, 6.283), 0.086 * math.sqrt(RF.random())
        z = 0.022 + RF.uniform(0, 0.010) - 0.010 * (rr / 0.086) ** 2
        pieces.append((bm_cyl(0.0026, RF.uniform(0.005, 0.008), 8),
                       M((rr * math.cos(a), rr * math.sin(a), z), (D(RF.uniform(0, 180)), D(RF.uniform(0, 180)), 0))))
    mk('Pan_FeedBed', bm_cyl(0.088, 0.024, 64), FM['pellet'], g)
    merged('Pan_Pellets', pieces, FM['pellet'], g)
    # spilled pellets and corn
    sp = []
    ok = lambda x, y: math.hypot(x - 0.195, y + 0.238) > 0.112 and not (x < 0.035 and y < -0.17) and math.hypot(x - 0.06, y + 0.108) > 0.03
    for (x, y) in [q for q in scatter(110, 0.10, -0.12, 0.10, 0.05, 0.006) if ok(*q)][:70]:
        sp.append((bm_cyl(0.0026, RF.uniform(0.005, 0.008), 8), M((x, y, 0.0026), (D(90), 0, D(RF.uniform(0, 180))))))
    merged('Spilled_Pellets', sp, FM['pellet'])
    corn = []
    for (x, y) in [q for q in scatter(90, 0.06, -0.150, 0.12, 0.05, 0.008) if ok(*q)][:45]:
        b = bm_sphere(0.004, 12, 8)
        corn.append((b, M((x, y, 0.0022), (0, 0, D(RF.uniform(0, 180))), (1.0, 1.25, 0.55))))
    merged('Spilled_Corn', corn, FM['corn'])


def build_twine():
    g = empty('Twine', (0.468, 0.268, 0.0), (0, 0, D(20)))
    pts = []
    turns, n = 15, 15 * 40
    for i in range(n):
        t = i / n
        a = 2 * math.pi * turns * t
        r = 0.050 + 0.032 * t + 0.004 * math.sin(a * 0.37) + 0.0025 * math.sin(a * 3.1)
        pts.append((r * math.cos(a), r * math.sin(a), 0.0026 + 0.0045 * (i % 40 < 20) * 0 + 0.0040 * math.sin(t * 9) ** 2))
    curve('Twine_Coil', pts, FM['twine'], g, bev=0.0016, kind='NURBS', res=4)
    tail = [(0.082, 0.0, 0.003), (0.060, -0.050, 0.0026), (0.010, -0.085, 0.0026), (-0.050, -0.110, 0.0026), (-0.110, -0.105, 0.0026)]
    curve('Twine_Tail', tail, FM['twine'], g, bev=0.0016, kind='NURBS')


def build_mug_enamel():
    g = empty('EnamelMug', (-0.418, 0.020, 0.0), (0, 0, D(-130)))
    mk('Mug_Enamel', bm_lathe([(0.0, 0.0), (0.040, 0.0), (0.0412, 0.003), (0.0412, 0.078), (0.0398, 0.078), (0.0398, 0.004), (0.0, 0.004)], 128),
       FM['enamel'], g, bev=(0.0005, 2))
    mk('Mug_Rim', bm_torus(0.0405, 0.0016, 128, 12), FM['enamel_rim'], g, (0, 0, 0.078))
    mk('Mug_Foot', bm_torus(0.0408, 0.0012, 128, 10), FM['enamel_rim'], g, (0, 0, 0.0014))
    mk('Mug_Coffee', bm_cyl(0.0399, 0.001, 96), MATS['coffee'], g, (0, 0, 0.062))
    curve('Mug_Handle', [(0.040, 0, 0.070), (0.062, 0, 0.068), (0.064, 0, 0.040), (0.058, 0, 0.022), (0.040, 0, 0.020)],
          FM['enamel'], g, bev=0.0040, kind='NURBS', res=24)
    for i in range(3):
        a = D(RF.uniform(0, 360))
        c = mk(f'Mug_Chip{i}', bm_cyl(0.0025 + RF.uniform(0, 0.002), 0.0005, 16), FM['chip'], g,
               (0.0408 * math.cos(a), 0.0408 * math.sin(a), 0.0775))
        c.scale = (1.0, 1.4, 1.0)


def build_hat():
    g = empty('StrawHat', (-0.505, 0.300, 0.0), (0, 0, D(25)))
    brim = []
    for i in range(16):
        r = 0.095 + 0.13 * i / 15
        brim.append((r, 0.006 + 0.012 * (i / 15) ** 2 + 0.002 * math.sin(i)))
    brim += [(0.226, 0.016), (0.226, 0.020)]
    for i in range(15, -1, -1):
        r = 0.095 + 0.13 * i / 15
        brim.append((r, 0.010 + 0.012 * (i / 15) ** 2 + 0.002 * math.sin(i)))
    mk('Hat_Brim', bm_lathe(brim, 128, closed=True), FM['hat'], g)
    crown = [(0.095, 0.008), (0.094, 0.060), (0.090, 0.085), (0.075, 0.100), (0.040, 0.104), (0.0, 0.098), (0.0, 0.090),
             (0.088, 0.085), (0.091, 0.008)]
    mk('Hat_Crown', bm_lathe(crown, 128, closed=True), FM['hat'], g)
    mk('Hat_Band', bm_lathe([(0.0955, 0.010), (0.0965, 0.010), (0.0962, 0.030), (0.0950, 0.030)], 128, closed=True), FM['hatband'], g)


def build_knife_keys():
    k = empty('PocketKnife', (-0.215, -0.110, 0.0), (0, 0, D(-20)))
    mk('Knife_Scale', bm_rrect(0.095, 0.022, 0.0125, 0.010), FM['knife_wood'], k, bev=(0.002, 3))
    for sx in (-1, 1):
        mk(f'Knife_Bolster{sx}', bm_rrect(0.012, 0.0225, 0.0128, 0.006), FM['steel'], k, (sx * 0.042, 0, 0.0), bev=(0.0015, 2))
    mk('Knife_Pin', bm_cyl(0.0016, 0.0003, 16), FM['brass'], k, (-0.020, 0.0, 0.0125))
    mk('Knife_Pin2', bm_cyl(0.0016, 0.0003, 16), FM['brass'], k, (0.022, 0.0, 0.0125))
    mk('Knife_Spine', bm_box(0.080, 0.002, 0.003), FM['steel'], k, (0.0, 0.0108, 0.004))
    kr = empty('Keys', (-0.330, -0.070, 0.0), (0, 0, D(35)))
    mk('Key_Ring', bm_torus(0.013, 0.0011, 64, 8), FM['steel'], kr, (0, 0, 0.0011))
    keyshape = [(-0.009, 0.0), (0.009, 0.0), (0.011, 0.012), (0.0035, 0.020), (0.0035, 0.060), (0.001, 0.062), (0.001, 0.056),
                (-0.002, 0.054), (-0.002, 0.048), (0.0005, 0.046), (-0.002, 0.041), (-0.002, 0.034), (-0.0035, 0.031), (-0.0035, 0.020),
                (-0.011, 0.012)]
    for i, (a, mtl) in enumerate(((D(-20), FM['brass']), (D(40), FM['steel']))):
        e = empty(f'Key_{i}', (0.012 * math.cos(a + D(90)), 0.012 * math.sin(a + D(90)), 0.0005 + 0.0015 * i), (0, 0, a), kr)
        mk(f'Key_{i}_Body', bm_poly(keyshape, 0.0018), mtl, e, (0, 0.002, 0), bev=(0.0004, 2))
        mk(f'Key_{i}_Hole', bm_cyl(0.0025, 0.0004, 16), FM['gap'], e, (0, 0.009, 0.0016))
    fob = empty('Key_Fob', (-0.010, -0.026, 0.0012), (0, 0, D(-160)), kr)
    mk('Key_FobLeather', bm_rrect(0.022, 0.050, 0.003, 0.009), FM['hatband'], fob, (0, 0.016, 0.0), bev=(0.001, 2))
    text('Key_FobTxt', 'TRACTOR', 0.0036, 'sansb', FM['brass'], fob, (0, 0.020, 0.0032), (0, 0, D(90)), align='CENTER')


def build_all_fm():
    build_table()
    build_eggs()
    build_feathers()
    build_ledger()
    build_tags()
    build_vet()
    build_gloves()
    build_feed()
    build_twine()
    build_mug_enamel()
    build_hat()
    build_knife_keys()
    build_straw()


def build_fm():
    clear_scene()
    build_materials()
    build_ph_materials()
    build_fm_materials()
    build_all_fm()
    build_lights()
    # late-afternoon sun through an open barn door + soft sky fill
    L = bpy.data.objects['Light_Window']
    L.data.energy = 120
    L.data.color = (1.0, 0.93, 0.85)
    sd = bpy.data.lights.new('Sun', 'SUN')
    sd.energy = 3.2
    sd.angle = D(2.5)
    sd.color = (1.0, 0.86, 0.68)
    so = bpy.data.objects.new('Light_Sun', sd)
    coll('CC_Lights').objects.link(so)
    so.rotation_euler = (D(42), D(0), D(-125))
    w = bpy.context.scene.world
    bg = w.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.55, 0.68, 0.9, 1)
    bg.inputs['Strength'].default_value = 0.5
    build_camera_obj()
    render_settings()
    bpy.context.scene.view_settings.exposure = -0.7
    setup_compositor()
    return {'objects': len(bpy.data.objects)}


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if argv:
        gpu()
        blend = os.path.join(PROJ, 'blender', NAME + '.blend')
        if 'build' in argv:
            print(build_fm())
            bpy.ops.wm.save_as_mainfile(filepath=blend)
        scratch = os.environ.get('CC_SCRATCH', os.path.join(PROJ, 'blender'))
        if 'preview' in argv:
            render_to(os.path.join(scratch, 'fm_preview.png'), 96, 32)
        if 'mid' in argv:
            render_to(os.path.join(scratch, 'fm_mid.png'), 256, 60)
        if 'final' in argv:
            raw = os.path.join(scratch, NAME + '_raw.png')
            render_to(raw, 1024, 100)
            dst = os.path.join(PROJ, 'images', f'{NAME}_{VIEW}_{DATE}.png')
            post(raw, dst)
            print('FINAL', dst)
