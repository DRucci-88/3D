# Pharmacist flat-lay desk (top-down photo), built entirely in Blender.
# Reuses the helpers (meshes, materials, notes, lights, camera, render, post) from the content-creator script.
#   blender -b -P desk-setup-profession_pharmacist_v01_blender.py -- build preview|mid|final
import bpy, bmesh, math, random, os, sys, time
import numpy as np
from mathutils import Vector

_LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'desk-setup-profession_v01_blender.py')
if not os.path.exists(_LIB):
    _LIB = r"C:\le\3d\desk-setup-profession\blender\desk-setup-profession_v01_blender.py"
_ns = {'__name__': 'cc_lib'}
exec(open(_LIB, encoding='utf-8').read(), _ns)
globals().update({k: v for k, v in _ns.items() if not k.startswith('__')})

NAME = 'desk-setup-profession_pharmacist_v01'
VIEW = 'topdown'
RNG = random.Random(23)
D = math.radians

# =================================================================== extra helpers

def bm_cyl_patch(r, z0, z1, a0, a1, nu=40):
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    rows = []
    for z in (z0, z1):
        rows.append([bm.verts.new((r * math.cos(a0 + (a1 - a0) * i / nu), r * math.sin(a0 + (a1 - a0) * i / nu), z))
                     for i in range(nu + 1)])
    for i in range(nu):
        f = bm.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
        for loop, uv in zip(f.loops, ((i / nu, 0), ((i + 1) / nu, 0), ((i + 1) / nu, 1), (i / nu, 1))):
            loop[uvl].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def img_mat(name, img, rough=0.6, **kw):
    m, nt, out = new_mat(name)
    b = principled(nt, out, Roughness=rough, **kw)
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = img
    t.interpolation = 'Cubic'
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m


def mat_new(name, hexc, rough=0.5, metal=0.0, **kw):
    m, nt, out = new_mat(name)
    principled(nt, out, Base_Color=srgb(hexc), Roughness=rough, Metallic=metal, **kw)
    return m

# =================================================================== materials

PM = {}


def film(name, gloss=0.12, tint=(1, 1, 1, 1)):
    """Thin clear plastic: see-through without refraction (blister domes, holders, lenses)."""
    m, nt, out = new_mat(name)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    tr.inputs['Color'].default_value = tint
    gl = nt.nodes.new('ShaderNodeBsdfGlossy')
    gl.inputs['Roughness'].default_value = 0.06
    mx = nt.nodes.new('ShaderNodeMixShader')
    mx.inputs[0].default_value = gloss
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    return m


def build_ph_materials():
    # white quartz counter
    m, nt, out = new_mat('PH_Quartz')
    b = principled(nt, out, Roughness=0.3)
    n = noise(nt, coords(nt), 7.0, 4)
    c = ramp(nt, n.outputs['Fac'], [(0.3, srgb('E4E4E0')), (0.7, srgb('F1F1EE'))])
    for sc, th, hx, k in ((260.0, 0.07, 'B5B3AE', 0.55), (110.0, 0.04, '8C8984', 0.6), (600.0, 0.10, 'D2D0CB', 0.5)):
        vor = node(nt, 'ShaderNodeTexVoronoi', Scale=sc)
        nt.links.new(coords(nt), vor.inputs['Vector'])
        sp = math_node(nt, 'LESS_THAN', vor.outputs['Distance'], th)
        c = mix_rgb(nt, math_node(nt, 'MULTIPLY', sp, k), c, srgb(hx))
    nt.links.new(c, b.inputs['Base Color'])
    sm = noise(nt, coords(nt), 5.0, 3)
    nt.links.new(math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', sm.outputs['Fac'], 0.25), 0.18), b.inputs['Roughness'])
    fine = noise(nt, coords(nt), 2500.0, 4)
    bump(nt, b, fine.outputs['Fac'], 0.04, 0.0003)
    PM['quartz'] = m
    # tablets (chalky) and capsules (glossy gelatin)
    for nm, hx in (('white', 'F2F1EC'), ('pink', 'F0B9C4'), ('yellow', 'F3E2A0'), ('blue', 'A9C4E6')):
        m, nt, out = new_mat('PH_Tablet_' + nm)
        b = principled(nt, out, Base_Color=srgb(hx), Roughness=0.62, Subsurface_Weight=0.25, Subsurface_Scale=0.001)
        bump(nt, b, noise(nt, coords(nt), 3000.0, 4).outputs['Fac'], 0.25, 0.0002)
        PM['tab_' + nm] = m
    for nm, hx in (('maroon', '7A1F2B'), ('ivory', 'EFE8D8'), ('teal', '2E8C8A'), ('yellow', 'F0C93A'),
                   ('blue', '2F5DA8'), ('white', 'F4F2EC')):
        PM['cap_' + nm] = mat_new('PH_Capsule_' + nm, hx, 0.12, Coat_Weight=0.6, Coat_Roughness=0.05)
    PM['amber'] = mat_new('PH_Amber', 'C9701F', 0.08, Transmission_Weight=1.0, IOR=1.49)
    PM['clear'] = film('PH_ClearFilm', 0.08)
    PM['clear_solid'] = mat_new('PH_ClearPlastic', 'FFFFFF', 0.04, Transmission_Weight=1.0, IOR=1.45)
    PM['pp_cup'] = mat_new('PH_Cup', 'F4F4F2', 0.25, Transmission_Weight=0.85, IOR=1.46)
    PM['syrup'] = mat_new('PH_Syrup', 'C8304A', 0.03, Transmission_Weight=0.9, IOR=1.4)
    PM['tray'] = mat_new('PH_Tray', 'A8BCD1', 0.38)
    PM['tray_lid'] = mat_new('PH_TrayLid', 'D7E8F5', 0.05, Transmission_Weight=0.9, IOR=1.49)
    PM['foil'] = plain('PH_Foil', 'D0D2D6', 0.42, 1.0, 900, 0.35)
    PM['porcelain'] = mat_new('PH_Porcelain', 'F2F1ED', 0.42, Subsurface_Weight=0.1, Subsurface_Scale=0.002)
    PM['porcelain_in'] = plain('PH_Porcelain_Unglazed', 'ECEAE4', 0.85, 0.0, 2500, 0.2)
    PM['powder'] = plain('PH_Powder', 'F6F5F1', 1.0, 0.0, 400, 0.5)
    PM['cap_white'] = m_knurl('PH_VialCap', 'F3F3F0', 0.45, 72, 0.4)
    PM['cover'] = plain('PH_BookCover', '1F3557', 0.55, 0.0, 1800, 0.2)
    PM['pages'] = plain('PH_Pages', 'EFEBE1', 0.9, 0.0, 400, 0.3)
    PM['gold'] = mat_new('PH_GoldFoil', 'D2AE62', 0.3, 1.0)
    PM['ribbon'] = mat_new('PH_Ribbon', '9C1F2B', 0.5, Sheen_Weight=0.6)
    PM['teal'] = mat_new('PH_Teal', '127C80', 0.5, Sheen_Weight=0.5)
    PM['carton'] = m_paper('PH_Carton', 'F6F6F3')
    PM['paper'] = m_paper('PH_Paper', 'FAFAF7')
    PM['paper2'] = m_paper('PH_Paper_Green', 'E6F1E8')
    PM['ink_red'] = mat_new('PH_Ink_Red', 'B3242E', 0.6)
    PM['ink_grey'] = mat_new('PH_Ink_Grey', '8A8C90', 0.6)
    PM['lcd'] = mat_new('PH_LCD', 'AEB8A2', 0.25)
    PM['soil'] = plain('PH_Soil', '3A2A1E', 1.0, 0.0, 600, 0.8)
    m, nt, out = new_mat('PH_Leaf')
    b = principled(nt, out, Roughness=0.45, Subsurface_Weight=0.2, Subsurface_Scale=0.004, Coat_Weight=0.2)
    g = nt.nodes.new('ShaderNodeTexCoord').outputs['Generated']
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(g, sep.inputs[0])
    c = ramp(nt, sep.outputs['X'], [(0.0, srgb('8FAE8B')), (0.85, srgb('6E9273')), (1.0, srgb('B27A86'))])
    nt.links.new(c, b.inputs['Base Color'])
    PM['leaf'] = m
    for nm, hx in (('blue', '2D6CB5'), ('green', '2E9459'), ('red', 'C83A3A'), ('orange', 'E98A2B'), ('purple', '7B4FA8')):
        PM['print_' + nm] = mat_new('PH_Print_' + nm, hx, 0.5)
    PM['yellow_hl'] = mat_new('PH_Highlighter', 'F2E93B', 0.4)
    PM['frame'] = mat_new('PH_GlassesFrame', '2A1E1A', 0.25, Coat_Weight=0.6)
    PM['lens'] = film('PH_GlassesLens', 0.07, tint=(0.92, 0.97, 0.95, 1))
    for nm, hx in (('S', 'E2504C'), ('M', 'F08C35'), ('T', 'F2C83A'), ('W', '57B65A'), ('Th', '3E9BD6'), ('F', '5B63C7'), ('Sa', 'A35BC2')):
        PM['lid_' + nm] = mat_new('PH_Lid_' + nm, hx, 0.18, Transmission_Weight=0.65, IOR=1.49)
    PM['pp_white'] = mat_new('PH_PP_White', 'F3F3F0', 0.35, Subsurface_Weight=0.15, Subsurface_Scale=0.002)
    PM['gravel'] = mat_new('PH_Gravel', 'D9D2C4', 0.8)

# =================================================================== painted labels

def paint_vial_label(seed, hue_col):
    cv = Canvas(512, 384, (0.97, 0.97, 0.95))
    rng = np.random.default_rng(seed)
    cv.rect(0, 0, 512, 52, hue_col)
    cv.rect(20, 16, 220, 34, (1, 1, 1))
    for y in range(78, 360, 26):
        cv.words(24, y, int(rng.integers(260, 460)), 10, (0.25, 0.25, 0.27), rng)
    cv.rect(380, 300, 490, 360, (0.15, 0.15, 0.15))
    for x in range(384, 488, 4):
        if rng.random() < 0.55:
            cv.rect(x, 302, x + 2, 358, (1, 1, 1))
    return cv.image(f'PH_VialLabel_{seed}')


def paint_badge():
    cv = Canvas(432, 688, (0.98, 0.98, 0.97))
    rng = np.random.default_rng(2)
    cv.rect(0, 0, 432, 120, (0.07, 0.49, 0.50))
    cv.rect(0, 640, 432, 688, (0.07, 0.49, 0.50))
    cv.rect(126, 160, 306, 380, (0.80, 0.86, 0.90))
    cv.ellipse(216, 400, 85, 70, (0.95, 0.95, 0.96))
    cv.ellipse(216, 232, 56, 44, (0.12, 0.10, 0.10))
    cv.circle(216, 268, 46, (0.82, 0.64, 0.52))
    cv.ellipse(216, 236, 50, 18, (0.12, 0.10, 0.10))
    cv.ellipse(216, 380, 80, 60, (0.95, 0.95, 0.96))
    cv.rect(126, 380, 306, 384, (0.8, 0.86, 0.9))
    cv.rect(156, 600, 276, 620, (0.2, 0.2, 0.2))
    for x in range(160, 272, 5):
        if rng.random() < 0.5:
            cv.rect(x, 602, x + 3, 618, (1, 1, 1))
    cv.rect(0, 120, 432, 124, (0.85, 0.85, 0.85))
    return cv.image('PH_Badge')

# =================================================================== props

def tablet(name, loc, rotz, mat, r=0.0045, t=0.0032, sx=1.0, parent=None, score=True):
    prof = [(0.0, 0.0), (r * 0.82, 0.0), (r, t * 0.28), (r, t * 0.72), (r * 0.82, t)]
    for i in range(1, 5):
        rr = r * 0.82 * (1 - i / 5)
        prof.append((rr, t + 0.0006 * (1 - (rr / (r * 0.82)) ** 2)))
    prof.append((0.0, t + 0.0006))
    o = mk(name, bm_lathe(prof, 32), mat, parent, loc, (0, 0, rotz))
    o.scale = (sx, 1.0, 1.0)
    return o


def capsule(name, loc, rotz, c1, c2, L=0.0195, r=0.0034, parent=None, z=None):
    g = empty(name, (loc[0], loc[1], r if z is None else z), (0, D(90), rotz), parent)
    half = L / 2

    def shell(rad, z0, z1, cap_at_top):
        prof = []
        n = 8
        if cap_at_top:
            prof.append((0.0, z0))
            prof.append((rad, z0))
            for i in range(n + 1):
                a = math.pi / 2 * i / n
                prof.append((rad * math.cos(a), z1 + rad * math.sin(a)))
        else:
            for i in range(n, -1, -1):
                a = math.pi / 2 * i / n
                prof.append((rad * math.cos(a), z0 - rad * math.sin(a)))
            prof.append((rad, z1))
            prof.append((0.0, z1))
        return bm_lathe(prof, 32)

    mk(name + '_A', shell(r, -half + r, 0.0015, False), c1, g)
    mk(name + '_B', shell(r * 1.04, -0.0015, half - r, True), c2, g)
    return g


def scatter(n, cx, cy, rx, ry, mind, existing=None, tries=4000):
    pts = list(existing or [])
    out = []
    for _ in range(tries):
        if len(out) >= n:
            break
        x = cx + RNG.uniform(-rx, rx)
        y = cy + RNG.uniform(-ry, ry)
        if all((x - a) ** 2 + (y - b) ** 2 > mind ** 2 for a, b in pts):
            pts.append((x, y))
            out.append((x, y))
    return out


def build_counter():
    mk('Counter_Top', bm_box(3.0, 2.0, 0.04), PM['quartz'], loc=(0, 0, -0.04), col='CC_Desk', bev=(0.003, 2))


def build_tray():
    g = empty('CountingTray', (0.018, -0.022, 0.0), (0, 0, D(-4)))
    body = mk('Tray_Body', bm_rrect(0.225, 0.128, 0.011, 0.012), PM['tray'], g, bev=(0.0015, 3))
    cut = mk('Tray_Cut', bm_rrect(0.160, 0.110, 0.02, 0.008), None, g, (-0.024, 0.0, 0.003), sm=False)
    cut2 = mk('Tray_Cut2', bm_rrect(0.030, 0.110, 0.02, 0.006), None, g, (0.084, 0.0, 0.002), sm=False)
    for c in (cut, cut2):
        c.hide_render = True
        c.hide_viewport = True
        c.display_type = 'WIRE'
        bo = body.modifiers.new('Cut_' + c.name, 'BOOLEAN')
        bo.object = c
        bo.operation = 'DIFFERENCE'
        bo.solver = 'EXACT'
    # move bevel after the booleans
    body.modifiers.move(body.modifiers.find('Bevel'), len(body.modifiers) - 1)
    # trough lid, hinged open
    lid = empty('Tray_LidHinge', (0.069, 0.0, 0.011), (0, D(-60), 0), g)
    mk('Tray_Lid', bm_rrect(0.034, 0.112, 0.0015, 0.005), PM['tray_lid'], lid, (0.017, 0.0, 0.0), bev=(0.0004, 2))
    # spatula
    sp = empty('Spatula', (-0.024, -0.043, 0.0032), (0, 0, D(-90)), g)
    blade = [(-0.004, 0.0), (0.004, 0.0), (0.0065, 0.050), (0.0058, 0.062), (-0.0058, 0.062), (-0.0065, 0.050)]
    mk('Spatula_Blade', bm_poly(blade, 0.0009), P('Steel'), sp, (0, -0.002, 0.0), bev=(0.0003, 2))
    mk('Spatula_Handle', bm_rrect(0.0095, 0.060, 0.0045, 0.0035), P('Plastic_Black'), sp, (0, -0.032, 0.0), bev=(0.0015, 3))
    # tablets: a loose pile on the left, counted rows of five on the right, a few in the trough
    pile = scatter(26, -0.065, 0.012, 0.030, 0.034, 0.0093)
    for i, (x, y) in enumerate(pile):
        tablet(f'Tab_Pile_{i}', (x, y, 0.003 + (0.0028 if RNG.random() < 0.12 else 0.0)), D(RNG.uniform(0, 180)),
               PM['tab_white'], parent=g)
    k = 0
    for row in range(3):
        for col in range(5):
            if row == 2 and col > 2:
                continue
            x = -0.004 + col * 0.0098 + RNG.uniform(-0.0006, 0.0006)
            y = 0.038 - row * 0.0125 + RNG.uniform(-0.0006, 0.0006)
            tablet(f'Tab_Count_{k}', (x, y, 0.003), D(RNG.uniform(0, 180)), PM['tab_white'], parent=g)
            k += 1
    for i, y in enumerate((-0.03, -0.018, -0.004, 0.012, 0.03, 0.042)):
        tablet(f'Tab_Trough_{i}', (0.084 + RNG.uniform(-0.004, 0.004), y, 0.002), D(RNG.uniform(0, 180)), PM['tab_white'], parent=g)
    return g


def vial_body(g, cap=True, label_seed=1, label_col=(0.1, 0.5, 0.5)):
    r, L = 0.0165, 0.074
    prof = [(0.0, 0.0), (r - 0.002, 0.0), (r, 0.002), (r, L - 0.004), (r + 0.0012, L - 0.003), (r + 0.0012, L),
            (r - 0.0008, L), (r - 0.0008, 0.003), (0.0, 0.0022)]
    mk(g.name + '_Body', bm_lathe(prof, 64), PM['amber'], g, bev=(0.0004, 2))
    lab = img_mat(f'PH_VialLabelMat_{label_seed}', paint_vial_label(label_seed, label_col), 0.5)
    mk(g.name + '_Label', bm_cyl_patch(r + 0.00012, 0.010, 0.060, D(80), D(280)), lab, g, sm=True)
    if cap:
        vial_cap(g.name + '_Cap', g, (0, 0, L - 0.010))


def vial_cap(name, parent, loc, rot=(0, 0, 0)):
    c = empty(name, loc, rot, parent)
    mk(name + '_Shell', bm_lathe([(0.0, 0.0175), (0.0186, 0.0175), (0.0196, 0.016), (0.0198, 0.002), (0.0190, 0.0),
                                  (0.0172, 0.0), (0.0172, 0.0155), (0.0, 0.0155)], 72), PM['cap_white'], c, bev=(0.0004, 2))
    ring_text(name + '_T', 'PUSH DOWN & TURN', 0.0142, 0.0021, 0.01755, PM['ink_grey'], c, a_center=90, fk='sansb')
    for i in range(3):
        a = D(-50 - i * 28)
        curve(f'{name}_Arrow{i}', [(0.0112 * math.cos(a), 0.0112 * math.sin(a), 0.01758),
                                   (0.0112 * math.cos(a - D(18)), 0.0112 * math.sin(a - D(18)), 0.01758)],
              PM['ink_grey'], c, bev=0.00025)
    return c


def build_vials():
    # two standing vials (seen from the top: caps)
    for i, (x, y) in enumerate(((0.418, 0.128), (0.462, 0.068))):
        g = empty(f'Vial_Stand_{i}', (x, y, 0.0), (0, 0, D(RNG.uniform(0, 360))))
        vial_body(g, True, 10 + i, (0.07, 0.49, 0.50))
    # an open vial lying on its side with capsules spilling toward the tray
    g = empty('Vial_Open', (0.405, -0.012, 0.0165), (0, D(90), D(186)))
    vial_body(g, False, 3, (0.07, 0.49, 0.50))
    vial_texts(g, ['Amoxicillin 500 mg', 'Take 1 capsule 3x daily', 'Qty 21  -  Rx 004218'])
    for i in range(4):
        capsule(f'Cap_In_{i}', (0.0, 0.0), 0, PM['cap_maroon'], PM['cap_ivory'], parent=g, z=0.0)
        o = bpy.data.objects[f'Cap_In_{i}']
        o.location = (0.010 - 0.004 * i, RNG.uniform(-0.006, 0.006), 0.030 + 0.012 * i)
        o.rotation_euler = (D(RNG.uniform(-20, 20)), D(RNG.uniform(70, 110)), 0)
    spill = scatter(9, 0.300, -0.010, 0.030, 0.034, 0.012)
    for i, (x, y) in enumerate(spill):
        capsule(f'Cap_Spill_{i}', (x, y), D(RNG.uniform(0, 360)), PM['cap_maroon'], PM['cap_ivory'])
    vial_cap('Vial_Open_Cap', None, (0.452, -0.075, 0.0175), (D(180), 0, 0))
    # a closed vial lying down
    g2 = empty('Vial_Closed', (0.352, -0.118, 0.0198), (0, D(90), D(12)))
    vial_body(g2, True, 4, (0.18, 0.36, 0.66))
    vial_texts(g2, ['Metformin 850 mg', 'Take 1 tablet twice daily', 'with meals'])


def vial_texts(g, lines):
    r = 0.0167
    for i, s in enumerate(lines):
        y = (i - 1) * 0.0058
        x = -math.sqrt(r * r - y * y) - 0.00008
        tilt = math.asin(y / r)
        text(f'{g.name}_Tx{i}', s, 0.0040 if i == 0 else 0.0031, 'sansb' if i == 0 else 'sans', P('Ink_Black'), g,
             (x, y, 0.035), (tilt, D(-90), 0), align='CENTER')


def blister(name, loc, rotz, tab_mat, used=(), caps=False, label='Amoxicillin 500 mg'):
    g = empty(name, loc, (0, 0, rotz))
    mk(name + '_Foil', bm_rrect(0.102, 0.050, 0.0006, 0.003), PM['foil'], g, bev=(0.0002, 1))
    for j in range(2):
        for i in range(5):
            x = -0.040 + i * 0.020
            y = -0.012 + j * 0.024
            idx = j * 5 + i
            prof = [(0.0060, 0.0006), (0.0062, 0.0012), (0.0058, 0.0030), (0.0042, 0.0042), (0.0, 0.0047)]
            if caps:
                prof = [(0.0050, 0.0006), (0.0052, 0.0012), (0.0050, 0.0050), (0.0036, 0.0064), (0.0, 0.0068)]
            b = mk(f'{name}_Bub{idx}', bm_lathe(prof, 40), PM['clear'], g, (x, y, 0.0))
            if caps:
                b.scale = (2.2, 1.0, 1.0)
            if idx in used:
                b.scale = (b.scale[0], 1.0, 0.35)
                b.location.y += 0.0015
                mk(f'{name}_Hole{idx}', bm_cyl(0.0040 if not caps else 0.0035, 0.0001, 24), P('Mag_Black'), g, (x, y, 0.00062))
                bpy.data.objects[f'{name}_Hole{idx}'].scale = (2.0 if caps else 1.0, 1.0, 1.0)
            elif caps:
                capsule(f'{name}_Cap{idx}', (x, y), 0, PM['cap_teal'], PM['cap_white'], L=0.017, r=0.003, parent=g, z=0.0036)
            else:
                tablet(f'{name}_Tab{idx}', (x, y, 0.0007), D(RNG.uniform(0, 180)), tab_mat, r=0.0047, t=0.0026, parent=g)
    for k, y in enumerate((-0.0225, 0.0225)):
        text(f'{name}_Txt{k}', label + '      ' + label, 0.0024, 'sansb', PM['ink_grey'], g, (0, y, 0.00062), align='CENTER')
    return g


def build_blisters():
    blister('Blister_1', (-0.392, -0.252, 0.0), D(9), PM['tab_white'], used=(0, 1, 5))
    blister('Blister_2', (-0.272, -0.212, 0.0), D(-14), None, used=(9,), caps=True, label='Omeprazole 20 mg')


def build_prescriptions():
    s2 = empty('Rx_Slip_2', (-0.205, 0.140, 0.0), (0, 0, D(11)))
    mk('Rx2_Paper', bm_box(0.105, 0.148, 0.00015), PM['paper2'], s2)
    text('Rx2_Head', 'CITY GENERAL HOSPITAL', 0.0052, 'sansb', PM['print_green'], s2, (0, 0.064, 0.0002), align='CENTER')
    for i in range(7):
        mk(f'Rx2_Rule{i}', bm_box(0.090, 0.00035, 0.00005), PM['ink_grey'], s2, (0, 0.045 - i * 0.012, 0.00016))
    for i, s in enumerate(['Amlodipine 5mg  #30', '1 dd 1', 'Simvastatin 20mg #30', '1 dd 1 (night)']):
        text(f'Rx2_H{i}', s, 0.0068, 'hand', PM['ink_blue'] if 'ink_blue' in PM else P('Ink_Blue'), s2,
             (-0.040, 0.040 - i * 0.012, 0.0002), (0, 0, D(RNG.uniform(-2, 2))), align='LEFT')
    s1 = empty('Rx_Slip_1', (-0.178, 0.098, 0.0003), (0, 0, D(-7)))
    mk('Rx1_Paper', bm_box(0.105, 0.148, 0.00015), PM['paper'], s1)
    ink = P('Ink_Blue')
    text('Rx1_Head', 'GREENFIELD MEDICAL CLINIC', 0.0052, 'sansb', PM['print_blue'], s1, (0, 0.065, 0.0002), align='CENTER')
    text('Rx1_Addr', 'Jl. Melati 12  -  tel. 0812 555 0192', 0.0030, 'sans', PM['ink_grey'], s1, (0, 0.058, 0.0002), align='CENTER')
    mk('Rx1_HeadRule', bm_box(0.094, 0.0006, 0.00005), PM['print_blue'], s1, (0, 0.0535, 0.00016))
    text('Rx1_Name', 'Patient:', 0.0034, 'sans', PM['ink_grey'], s1, (-0.046, 0.046, 0.0002))
    text('Rx1_NameH', 'Mr. B. Santoso   54 y', 0.0062, 'hand', ink, s1, (-0.030, 0.0465, 0.0002))
    text('Rx1_Date', 'Date:', 0.0034, 'sans', PM['ink_grey'], s1, (-0.046, 0.038, 0.0002))
    text('Rx1_DateH', '05 / 12 / 2026', 0.0060, 'hand', ink, s1, (-0.030, 0.0385, 0.0002))
    text('Rx1_Rx', 'Rx', 0.016, 'printb', PM['print_blue'], s1, (-0.040, 0.022, 0.0002))
    for i, (s, sz) in enumerate([('Amoxicillin 500 mg  caps', 0.0068), ('#21  (twenty one)', 0.0062),
                                 ('S. 3 dd 1 caps p.c.', 0.0066), ('Paracetamol 500 mg  #10', 0.0068), ('S. prn  3 dd 1', 0.0062)]):
        text(f'Rx1_L{i}', s, sz, 'hand', ink, s1, (-0.020 if i in (1, 2, 4) else -0.026, 0.020 - i * 0.0105, 0.0002),
             (0, 0, D(RNG.uniform(-3, 1))), align='LEFT')
    for i in (0, 3):
        curve(f'Rx1_Bracket{i}', [(-0.031, 0.024 - i * 0.0105, 0.0002), (-0.034, 0.019 - i * 0.0105, 0.0002),
                                  (-0.031, 0.002 - i * 0.0105 + (0.012 if i == 3 else 0), 0.0002)], ink, s1, bev=0.0003)
    sig = [(0.010 + 0.034 * t, -0.052 + 0.006 * math.sin(t * 19) + 0.004 * t, 0.0002) for t in np.linspace(0, 1, 40)]
    curve('Rx1_Sig', sig, ink, s1, bev=0.00035, kind='NURBS')
    text('Rx1_Doc', 'dr. A. Wirawan, Sp.PD', 0.0034, 'sans', PM['ink_grey'], s1, (0.027, -0.061, 0.0002), align='CENTER')
    # pharmacist's red stamp + check marks
    st = empty('Rx1_Stamp', (-0.022, -0.050, 0.00022), (0, 0, D(-14)), s1)
    curve('Rx1_StampRing', circle_pts(0, 0, 0.0145, 48, 0.01), PM['ink_red'], st, bev=0.0005)
    curve('Rx1_StampRing2', circle_pts(0, 0, 0.0118, 48, 0.01), PM['ink_red'], st, bev=0.0003)
    text('Rx1_StampT', 'DISPENSED', 0.0042, 'sansb', PM['ink_red'], st, (0, 0.0012, 0.0), align='CENTER')
    text('Rx1_StampD', '05 DEC 26', 0.0030, 'sansb', PM['ink_red'], st, (0, -0.0048, 0.0), align='CENTER')
    for i in (0, 3):
        y = 0.0215 - i * 0.0105
        curve(f'Rx1_Tick{i}', [(0.040, y, 0.0002), (0.0425, y - 0.003, 0.0002), (0.048, y + 0.004, 0.0002)], PM['ink_red'], s1, bev=0.0004)
    # ballpoint pen across the prescription
    pen = empty('Pen', (-0.138, 0.040, 0.0052), (0, D(90), D(118)))
    mk('Pen_Body', bm_lathe([(0.0, 0.0), (0.0016, 0.0), (0.0045, 0.010), (0.0050, 0.020), (0.0050, 0.128), (0.0042, 0.136), (0.0, 0.138)], 40),
       P('Plastic_White'), pen, bev=(0.0003, 2))
    mk('Pen_Grip', bm_lathe([(0.0, 0.012), (0.0052, 0.012), (0.0052, 0.040), (0.0, 0.040)], 40), PM['print_blue'], pen)
    mk('Pen_Tip', bm_lathe([(0.0, -0.002), (0.0008, -0.002), (0.0016, 0.001), (0.0, 0.001)], 16), P('Steel'), pen)
    mk('Pen_Clip', bm_box(0.0016, 0.0032, 0.045), PM['print_blue'], pen, (-0.0052, 0.0, 0.088), bev=(0.0006, 2))


def build_book():
    g = empty('Formulary', (-0.402, 0.205, 0.0), (0, 0, D(7)))
    mk('Book_Pages', bm_rrect(0.170, 0.240, 0.034, 0.002), PM['pages'], g, (0.002, 0, 0.002), bev=(0.0008, 2))
    mk('Book_CoverBack', bm_rrect(0.176, 0.246, 0.0025, 0.003), PM['cover'], g, bev=(0.001, 2))
    mk('Book_CoverFront', bm_rrect(0.176, 0.246, 0.0025, 0.003), PM['cover'], g, (0, 0, 0.0355), bev=(0.001, 2))
    mk('Book_Spine', bm_box(0.006, 0.246, 0.038), PM['cover'], g, (-0.087, 0, 0.0), bev=(0.002, 3))
    z = 0.0381
    gold = PM['gold']
    text('Book_T1', 'PHARMACOTHERAPY', 0.0115, 'sansb', gold, g, (0.003, 0.060, z), align='CENTER')
    text('Book_T2', 'DRUG INFORMATION HANDBOOK', 0.0058, 'sans', gold, g, (0.003, 0.044, z), align='CENTER')
    mk('Book_Rule', bm_box(0.120, 0.0008, 0.0001), gold, g, (0.003, 0.034, z - 0.0001))
    text('Book_T3', '34th Edition  -  2026', 0.0050, 'sans', gold, g, (0.003, -0.085, z), align='CENTER')
    curve('Book_Caduceus', circle_pts(0.003, -0.015, 0.018, 40), gold, g, bev=0.0006)
    text('Book_Rx', 'Rx', 0.020, 'printb', gold, g, (0.003, -0.015, z), align='CENTER')
    # sticky index flags out of the fore-edge and a ribbon bookmark
    for i, (y, cm) in enumerate(((0.07, 'print_orange'), (0.03, 'print_green'), (-0.02, 'print_blue'), (-0.065, 'print_purple'))):
        mk(f'Book_Flag{i}', bm_box(0.022, 0.012, 0.0002), PM[cm], g, (0.091, y, 0.012 + 0.006 * i))
    curve('Book_Ribbon', [(0.02, -0.118, 0.0352), (0.024, -0.130, 0.020), (0.030, -0.145, 0.0008), (0.040, -0.165, 0.0006)],
          PM['ribbon'], g, bev=0.0, kind='NURBS')
    rb = bpy.data.objects['Book_Ribbon']
    rb.data.extrude = 0.0035
    rb.data.bevel_depth = 0.0002
    # highlighter on the book
    hl = empty('Highlighter', (-0.370, 0.140, 0.0385 + 0.0075), (0, D(90), D(-24)))
    mk('HL_Body', bm_lathe([(0.0, 0.0), (0.0075, 0.0), (0.0078, 0.004), (0.0078, 0.085), (0.0, 0.085)], 40),
       PM['yellow_hl'], hl, bev=(0.0006, 2))
    mk('HL_Cap', bm_lathe([(0.0, 0.080), (0.0083, 0.080), (0.0083, 0.118), (0.0070, 0.123), (0.0, 0.123)], 40),
       PM['yellow_hl'], hl, bev=(0.0008, 2))
    mk('HL_Band', bm_lathe([(0.0, 0.030), (0.0079, 0.030), (0.0079, 0.060), (0.0, 0.060)], 40), P('Plastic_Black'), hl)


def carton(name, loc, rotz, z, col, title, sub, dims=(0.100, 0.052, 0.024)):
    g = empty(name, (loc[0], loc[1], z), (0, 0, rotz))
    w, h, t = dims
    mk(name + '_Box', bm_box(w, h, t), PM['carton'], g, bev=(0.0005, 2))
    mk(name + '_Band', bm_box(w * 0.36, h + 0.0002, 0.0002), PM[col], g, (w * 0.32, 0, t - 0.0001))
    mk(name + '_Stripe', bm_box(w * 0.98, 0.003, 0.0002), PM[col], g, (0, -h * 0.30, t - 0.0001))
    text(name + '_T', title, 0.0072, 'sansb', P('Ink_Black'), g, (-w * 0.46, h * 0.18, t + 0.0002), align='LEFT')
    text(name + '_S', sub, 0.0040, 'sans', PM['ink_grey'], g, (-w * 0.46, h * 0.01, t + 0.0002), align='LEFT')
    text(name + '_N', '20 tablets', 0.0036, 'sans', P('Paint_White'), g, (w * 0.32, -h * 0.05, t + 0.0003), (0, 0, D(90)), align='CENTER')
    return g


def build_cartons():
    carton('Carton_1', (-0.010, 0.218), D(4), 0.0, 'print_blue', 'Paracetamol', '500 mg  film-coated tablets')
    carton('Carton_2', (0.004, 0.226), D(-8), 0.0242, 'print_green', 'Cetirizine', '10 mg  tablets  -  antihistamine')
    carton('Carton_3', (0.128, 0.255), D(15), 0.0, 'print_red', 'Ibuprofen', '400 mg  -  take with food', (0.090, 0.048, 0.022))


def build_mortar():
    g = empty('Mortar', (0.283, 0.205, 0.0), (0, 0, D(30)))
    mk('Mortar_Bowl', bm_lathe([(0.0, 0.0), (0.033, 0.0), (0.036, 0.002), (0.042, 0.022), (0.0465, 0.040), (0.0475, 0.0455),
                                (0.0465, 0.047), (0.0435, 0.047), (0.0420, 0.044), (0.036, 0.030), (0.024, 0.017), (0.0, 0.0145)], 96),
       PM['porcelain'], g, bev=(0.0006, 2))
    mk('Mortar_Inner', bm_lathe([(0.0420, 0.0442), (0.036, 0.0302), (0.024, 0.0172), (0.0, 0.0147)], 96), PM['porcelain_in'], g)
    mk('Mortar_Powder', bm_lathe([(0.0, 0.0175), (0.016, 0.0172), (0.0215, 0.0185), (0.020, 0.0165), (0.0, 0.016)], 64),
       PM['powder'], g)
    mk('Mortar_Spout', bm_sphere(0.006, 24, 12), PM['porcelain'], g, (0.046, 0.0, 0.044))
    bpy.data.objects['Mortar_Spout'].scale = (1.0, 1.4, 0.4)
    p = empty('Pestle', (0.318, 0.108, 0.0135), (0, D(94), D(196)))
    mk('Pestle_Body', bm_lathe([(0.0, -0.0135), (0.0085, -0.0120), (0.0128, -0.006), (0.0135, 0.0), (0.0120, 0.008), (0.0085, 0.020),
                                (0.0068, 0.040), (0.0066, 0.085), (0.0078, 0.094), (0.0060, 0.100), (0.0, 0.101)], 64), PM['porcelain'], p)
    for i in range(14):
        a, rr = RNG.uniform(0, 6.28), RNG.uniform(0.050, 0.075)
        mk(f'Powder_Dust{i}', bm_sphere(0.0008 + RNG.uniform(0, 0.0007), 10, 6), PM['powder'], None,
           (0.283 + rr * math.cos(a), 0.205 + rr * math.sin(a), 0.0))
        bpy.data.objects[f'Powder_Dust{i}'].scale = (1, 1, 0.3)


def build_calculator():
    g = empty('Calculator', (-0.128, -0.238, 0.0), (0, 0, D(6)))
    mk('Calc_Body', bm_rrect(0.078, 0.136, 0.010, 0.007), P('Mag_Black'), g, bev=(0.0018, 3))
    mk('Calc_Window', bm_rrect(0.066, 0.026, 0.0004, 0.003), P('Black_Glass'), g, (0, 0.045, 0.010))
    mk('Calc_LCD', bm_rrect(0.058, 0.018, 0.0002, 0.0015), PM['lcd'], g, (0, 0.044, 0.0104))
    text('Calc_Digits', '0.375', 0.0115, 'mono', P('Ink_Black'), g, (0.026, 0.0435, 0.0107), align='RIGHT')
    text('Calc_Unit', 'mg/kg', 0.0026, 'sansb', P('Ink_Black'), g, (-0.026, 0.0395, 0.0107), align='LEFT')
    mk('Calc_Solar', bm_box(0.026, 0.007, 0.0003), P('Interior'), g, (0.017, 0.0645, 0.010))
    keys = [['MC', 'MR', 'M-', 'M+'], ['7', '8', '9', '÷'], ['4', '5', '6', '×'], ['1', '2', '3', '-'], ['0', '.', '=', '+']]
    for j, row in enumerate(keys):
        for i, k in enumerate(row):
            x = -0.0255 + i * 0.017
            y = 0.018 - j * 0.0175
            kc = P('Card_Red') if k == '=' else (P('Battery') if j == 0 else P('Label_Grey'))
            mk(f'Calc_Key_{j}_{i}', bm_rrect(0.0135, 0.0115, 0.0022, 0.002), kc, g, (x, y, 0.010), bev=(0.0007, 2))
            text(f'Calc_KT_{j}_{i}', k, 0.0050 if len(k) == 1 else 0.0032, 'sansb', P('Paint_White'), g, (x, y, 0.01225), align='CENTER')


def build_syringe_cup():
    c = empty('MedCup', (0.072, -0.236, 0.0))
    mk('Cup_Body', bm_lathe([(0.0, 0.0), (0.0175, 0.0), (0.0178, 0.0012), (0.0215, 0.030), (0.0225, 0.0315), (0.0215, 0.0315),
                             (0.0205, 0.030), (0.0168, 0.0016), (0.0, 0.0012)], 72), PM['pp_cup'], c)
    mk('Cup_Syrup', bm_lathe([(0.0, 0.0014), (0.0168, 0.0016), (0.0186, 0.0140), (0.0, 0.0140)], 72), PM['syrup'], c)
    for i, z in enumerate((0.008, 0.014, 0.020, 0.026)):
        rr = 0.0175 + (0.0215 - 0.0175) * z / 0.030
        mk(f'Cup_Line{i}', bm_torus(rr + 0.0002, 0.00018, 72, 6), PM['ink_grey'], c, (0, 0, z))
    s = empty('Syringe', (0.168, -0.212, 0.0062), (0, D(90), D(28)))
    mk('Syr_Barrel', bm_lathe([(0.0042, 0.0), (0.0055, 0.0), (0.0055, 0.070), (0.0030, 0.074), (0.0016, 0.075), (0.0016, 0.080),
                               (0.0010, 0.080), (0.0010, 0.075), (0.0042, 0.070)], 48, closed=True), PM['clear'], s)
    mk('Syr_Flange', bm_rrect(0.012, 0.022, 0.0016, 0.004), PM['clear'], s, (0, 0, -0.0016), bev=(0.0004, 2))
    mk('Syr_Plunger', bm_lathe([(0.0, 0.030), (0.0042, 0.030), (0.0042, 0.036), (0.0020, 0.036), (0.0020, -0.026), (0.0, -0.026)], 40),
       PM['print_purple'], s)
    mk('Syr_Thumb', bm_cyl(0.0060, 0.0016, 40), PM['print_purple'], s, (0, 0, -0.0276))
    mk('Syr_Medicine', bm_lathe([(0.0, 0.036), (0.0041, 0.036), (0.0041, 0.070), (0.0, 0.070)], 40), PM['syrup'], s)
    for i in range(11):
        z = 0.008 + i * 0.006
        mk(f'Syr_Grad{i}', bm_box(0.0002, 0.0035 if i % 2 == 0 else 0.002, 0.0003), P('Ink_Black'), s,
           (-0.00555, 0.0, z))


def build_glasses():
    g = empty('Glasses', (-0.300, -0.030, 0.0), (0, 0, D(-9)))
    for sx in (-1, 1):
        pts = rrect_pts(0.050, 0.036, 0.013, 6)
        rim = [(sx * 0.031 + x, y, 0.014) for x, y in pts]
        curve(f'Gl_Rim{sx}', rim, PM['frame'], g, bev=0.0013, closed=True, kind='NURBS')
        lb = bm_poly(rrect_pts(0.048, 0.034, 0.012, 6), 0.0012)
        mk(f'Gl_Lens{sx}', lb, PM['lens'], g, (sx * 0.031, 0, 0.0128))
        curve(f'Gl_Temple{sx}', [(sx * 0.057, 0.010, 0.014), (sx * 0.058, 0.010, 0.006), (sx * 0.035, 0.006, 0.0025),
                                 (-sx * 0.035, 0.004, 0.0022), (-sx * 0.048, 0.0, 0.0024)], PM['frame'], g, bev=0.0012, kind='NURBS')
        curve(f'Gl_Pad{sx}', [(sx * 0.008, -0.004, 0.012), (sx * 0.010, -0.010, 0.008)], P('Plastic_White'), g, bev=0.0012)
    curve('Gl_Bridge', [(-0.0065, 0.008, 0.014), (0.0, 0.0115, 0.0145), (0.0065, 0.008, 0.014)], PM['frame'], g, bev=0.0013, kind='NURBS')


def build_badge():
    g = empty('Badge', (0.430, -0.240, 0.0), (0, 0, D(-17)))
    mk('Badge_Holder', bm_rrect(0.060, 0.094, 0.0016, 0.004), PM['clear'], g, bev=(0.0004, 2))
    mk('Badge_Card', bm_rrect(0.054, 0.086, 0.0006, 0.003), None, g, (0, -0.002, 0.0004))
    face = img_mat('PH_BadgeMat', paint_badge(), 0.35)
    uv_plane('Badge_Face', 0.054, 0.086, face, g, (0, -0.002, 0.00105))
    z = 0.00115
    text('Badge_Org', 'CITY PHARMACY', 0.0042, 'sansb', P('Paint_White'), g, (0, 0.0335, z), align='CENTER')
    text('Badge_Name', 'Dina Rahma', 0.0055, 'sansb', P('Ink_Black'), g, (0, -0.023, z), align='CENTER')
    text('Badge_Role', 'APOTEKER / PHARMACIST', 0.0030, 'sansb', PM['teal'], g, (0, -0.031, z), align='CENTER')
    text('Badge_Lic', 'SIPA 503/0412/2026', 0.0024, 'sans', PM['ink_grey'], g, (0, -0.037, z), align='CENTER')
    mk('Badge_Slot', bm_rrect(0.014, 0.003, 0.0004, 0.0012), P('Interior'), g, (0, 0.042, 0.0016))
    mk('Badge_Clip', bm_rrect(0.012, 0.016, 0.0018, 0.003), P('Steel'), g, (0, 0.051, 0.0004), bev=(0.0005, 2))
    lan = [(0.0, 0.058, 0.0012), (0.004, 0.08, 0.0008), (0.03, 0.11, 0.0006), (0.07, 0.115, 0.0006), (0.10, 0.09, 0.0006),
           (0.12, 0.05, 0.0006), (0.16, 0.03, 0.0006)]
    o = curve('Badge_Lanyard', lan, PM['teal'], g, bev=0.0, kind='NURBS', res=24)
    o.data.bevel_mode = 'OBJECT'
    prof = curve('Badge_Lanyard_Profile', [(0, -0.0075, 0), (0.0008, -0.0075, 0), (0.0008, 0.0075, 0), (0, 0.0075, 0)],
                 PM['teal'], None, bev=0.0, closed=True)
    prof.hide_render = True
    prof.hide_viewport = True
    o.data.bevel_object = prof
    o.data.twist_mode = 'Z_UP'


def build_plant():
    g = empty('Succulent', (0.470, 0.300, 0.0))
    mk('Pot', bm_lathe([(0.0, 0.0), (0.040, 0.0), (0.044, 0.004), (0.050, 0.052), (0.0505, 0.056), (0.0465, 0.056), (0.0445, 0.050),
                        (0.0, 0.050)], 96), PM['porcelain'], g, bev=(0.0006, 2))
    mk('Soil', bm_cyl(0.0455, 0.001, 64), PM['soil'], g, (0, 0, 0.049))
    for i in range(18):
        a, rr = RNG.uniform(0, 6.28), RNG.uniform(0.02, 0.043)
        pb = mk(f'Pebble{i}', bm_sphere(0.0028, 12, 8), PM['gravel'], g, (rr * math.cos(a), rr * math.sin(a), 0.0505))
        pb.scale = (1.2, 0.9, 0.6)
    k = 0
    for ring, (n, L, tilt, z) in enumerate(((12, 0.060, 58, 0.054), (9, 0.048, 45, 0.060), (7, 0.034, 30, 0.066), (5, 0.020, 15, 0.072))):
        for i in range(n):
            a = 2 * math.pi * (i + 0.5 * ring) / n
            lf = empty(f'Leaf_{k}', (0, 0, z), (0, 0, a), g)
            leaf = mk(f'LeafMesh_{k}', bm_sphere(0.5, 24, 12), PM['leaf'], lf, (L * 0.5 * math.cos(D(tilt)), 0, L * 0.5 * math.sin(D(tilt))),
                      (0, D(-tilt), 0))
            leaf.scale = (L, L * 0.42, L * 0.16)
            k += 1


def build_mug_tea():
    g = empty('TeaMug', (0.300, -0.262, 0.0), (0, 0, D(-40)))
    mk('Tea_Body', bm_lathe([(0.0, 0.003), (0.034, 0.0), (0.0385, 0.0015), (0.0408, 0.008), (0.0412, 0.088), (0.0405, 0.0915),
                             (0.0384, 0.0915), (0.0374, 0.086), (0.0372, 0.012), (0.0, 0.009)], 128), PM['porcelain'], g, bev=(0.0006, 2))
    mk('Tea_Liquid', bm_lathe([(0.0, 0.0705), (0.0371, 0.0705), (0.0373, 0.0712), (0.0, 0.0712)], 128), MATS['coffee'], g)
    curve('Tea_Handle', [(0.038, 0, 0.078), (0.060, 0, 0.078), (0.067, 0, 0.060), (0.066, 0, 0.038), (0.056, 0, 0.022), (0.038, 0, 0.020)],
          PM['porcelain'], g, bev=0.0052, kind='NURBS', res=24)
    curve('Tea_String', [(-0.030, 0.012, 0.0915), (-0.040, 0.016, 0.085), (-0.0445, 0.018, 0.060)], P('Paint_White'), g, bev=0.0003)
    mk('Tea_Tag', bm_box(0.0005, 0.016, 0.020), PM['print_green'], g, (-0.0420, 0.019, 0.042), (0, 0, D(0)))


def build_note():
    note(None, 'Note_Pharm', 'yellow', (-0.205, -0.098, 0.0), D(5), lines=[
        ('CALL Dr. Wirawan', 0.0066, 0.024), ('Mr. Santoso:', 0.0062, 0.011), ('warfarin + aspirin?', 0.0062, 0.0),
        ('check INR first!', 0.0062, -0.011), ('ext. 214', 0.0055, -0.024)],
        sketch=[[(-0.030, 0.017), (0.030, 0.0175)], [(-0.024, -0.016), (0.022, -0.0175)]], ink='Ink_Blue')


def build_organizer():
    g = empty('PillOrganizer', (0.122, 0.120, 0.0), (0, 0, D(-8)))
    body = mk('Org_Body', bm_rrect(0.164, 0.036, 0.016, 0.004), PM['pp_white'], g)
    days = ['S', 'M', 'T', 'W', 'Th', 'F', 'Sa']
    for i, d in enumerate(days):
        x = -0.0705 + i * 0.0235
        c = mk(f'Org_Cut{i}', bm_rrect(0.0205, 0.031, 0.02, 0.003), None, g, (x, 0.0, 0.0018), sm=False)
        c.hide_render = True
        c.hide_viewport = True
        bo = body.modifiers.new(f'Cut{i}', 'BOOLEAN')
        bo.object = c
        bo.operation = 'DIFFERENCE'
        bo.solver = 'EXACT'
        opened = d in ('T', 'W')
        hinge = empty(f'Org_Hinge{i}', (x, 0.0175, 0.016), (D(-118) if opened else 0, 0, 0), g)
        mk(f'Org_Lid{i}', bm_rrect(0.0225, 0.036, 0.0016, 0.003), PM['lid_' + d], hinge, (0, -0.018, 0.0), bev=(0.0005, 2))
        text(f'Org_Day{i}', {'S': 'SUN', 'M': 'MON', 'T': 'TUE', 'W': 'WED', 'Th': 'THU', 'F': 'FRI', 'Sa': 'SAT'}[d],
             0.0042, 'sansb', P('Paint_White'), hinge, (0, -0.020, 0.0017), align='CENTER')
        if d not in ('S', 'M'):
            for k, (dx, dy, mt) in enumerate(((-0.004, -0.007, 'tab_white'), (0.004, 0.002, 'tab_pink'), (-0.003, 0.009, 'tab_yellow'))):
                tablet(f'Org_Tab{i}_{k}', (x + dx, dy, 0.0019), D(RNG.uniform(0, 180)), PM[mt], r=0.004, t=0.0028, parent=g)


def build_all_ph():
    build_organizer()
    build_counter()
    build_tray()
    build_vials()
    build_blisters()
    build_prescriptions()
    build_book()
    build_cartons()
    build_mortar()
    build_calculator()
    build_syringe_cup()
    build_glasses()
    build_badge()
    build_plant()
    build_mug_tea()
    build_note()


def build_ph():
    clear_scene()
    build_materials()
    build_ph_materials()
    build_all_ph()
    build_lights()
    L = bpy.data.objects['Light_Window']
    L.data.color = (0.97, 0.985, 1.0)
    L.data.energy = 280
    w = bpy.context.scene.world
    bg = w.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.70, 0.78, 0.92, 1)
    bg.inputs['Strength'].default_value = 0.45
    build_camera_obj()
    render_settings()
    bpy.context.scene.view_settings.exposure = -1.55
    setup_compositor()
    return {'objects': len(bpy.data.objects)}


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if argv:
        gpu()
        blend = os.path.join(PROJ, 'blender', NAME + '.blend')
        if 'build' in argv:
            print(build_ph())
            bpy.ops.wm.save_as_mainfile(filepath=blend)
        scratch = os.environ.get('CC_SCRATCH', os.path.join(PROJ, 'blender'))
        if 'preview' in argv:
            render_to(os.path.join(scratch, 'ph_preview.png'), 96, 32)
        if 'mid' in argv:
            render_to(os.path.join(scratch, 'ph_mid.png'), 256, 60)
        if 'final' in argv:
            raw = os.path.join(scratch, NAME + '_raw.png')
            render_to(raw, 1024, 100)
            dst = os.path.join(PROJ, 'images', f'{NAME}_{VIEW}_{DATE}.png')
            post(raw, dst)
            print('FINAL', dst)
