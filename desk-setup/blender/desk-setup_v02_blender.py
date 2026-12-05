# Build the Blender look for desk-setup v02 on top of the OBJ exported by desk-setup_v02_export.py.
# Run inside Blender:  g={}; exec(open(r"C:\le\3d\desk-setup\blender\desk-setup_v02_blender.py", encoding="utf-8").read(), g)
#   g["import_obj"](r"<export>.obj"); g["build"]()
# Materials are procedural (no image textures). Lights, cameras and render settings are made here too.
import bpy, math, re
from mathutils import Vector, Color

# ----------------------------------------------------------------- helpers

def srgb(hexstr):
    c = Color()
    c.r, c.g, c.b = (int(hexstr[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    lin = []
    for v in c:
        lin.append(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
    return (*lin, 1.0)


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
    out.location = (600, 0)
    return m, nt, out


def principled(nt, out, **kw):
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    for k, v in kw.items():
        b.inputs[k].default_value = v
    nt.links.new(b.outputs[0], out.inputs['Surface'])
    return b


def texcoord(nt):
    return nt.nodes.new('ShaderNodeTexCoord')


def bump_from(nt, bsdf, socket, strength=0.2, distance=0.01):
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = strength
    bp.inputs['Distance'].default_value = distance
    nt.links.new(socket, bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], bsdf.inputs['Normal'])
    return bp


def ramp_between(nt, fac_socket, c1, c2, p1=0.3, p2=0.7):
    r = nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].position = p1
    r.color_ramp.elements[0].color = c1
    r.color_ramp.elements[1].position = p2
    r.color_ramp.elements[1].color = c2
    nt.links.new(fac_socket, r.inputs['Fac'])
    return r


def scale_col(c, k):
    return (c[0] * k, c[1] * k, c[2] * k, 1.0)

# ----------------------------------------------------------------- material library

def m_wood(name, base, scale=1.0, rough=0.45, coat=0.15, planks=False):
    """Procedural wood: stretched noise + wave rings, optional plank tiling for the floor."""
    m, nt, out = new_mat(name)
    b = principled(nt, out, Roughness=rough)
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = 0.25
    tc = texcoord(nt)
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0 * scale, 12.0 * scale, 1.0 * scale)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    vec = mp.outputs['Vector']
    if planks:
        # plank variation: brick texture gives per-plank random tone
        br = nt.nodes.new('ShaderNodeTexBrick')
        br.inputs['Scale'].default_value = 1.0
        br.inputs['Mortar Size'].default_value = 0.0015
        br.inputs['Brick Width'].default_value = 1.2
        br.inputs['Row Height'].default_value = 0.16
        br.offset = 0.37
        br.inputs['Color1'].default_value = (0.75, 0.75, 0.75, 1)
        br.inputs['Color2'].default_value = (1.1, 1.1, 1.1, 1)
        br.inputs['Mortar'].default_value = (0.25, 0.25, 0.25, 1)
        mp2 = nt.nodes.new('ShaderNodeMapping')
        mp2.inputs['Rotation'].default_value = (0, 0, math.pi / 2)
        nt.links.new(tc.outputs['Object'], mp2.inputs['Vector'])
        nt.links.new(mp2.outputs['Vector'], br.inputs['Vector'])
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 6.0
    noise.inputs['Detail'].default_value = 8.0
    noise.inputs['Distortion'].default_value = 1.5
    nt.links.new(vec, noise.inputs['Vector'])
    wave = nt.nodes.new('ShaderNodeTexWave')
    wave.wave_type = 'RINGS'
    wave.inputs['Scale'].default_value = 3.0
    wave.inputs['Distortion'].default_value = 6.0
    wave.inputs['Detail'].default_value = 3.0
    nt.links.new(vec, wave.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'FLOAT'
    mix.inputs['Factor'].default_value = 0.5
    nt.links.new(noise.outputs['Fac'], mix.inputs['A'])
    nt.links.new(wave.outputs['Fac'], mix.inputs['B'])
    r = ramp_between(nt, mix.outputs['Result'], scale_col(base, 0.6), scale_col(base, 1.35), 0.35, 0.75)
    col = r.outputs['Color']
    if planks:
        mul = nt.nodes.new('ShaderNodeMix')
        mul.data_type = 'RGBA'
        mul.blend_type = 'MULTIPLY'
        mul.inputs['Factor'].default_value = 1.0
        nt.links.new(col, mul.inputs['A'])
        nt.links.new(br.outputs['Color'], mul.inputs['B'])
        col = mul.outputs['Result']
        bump_from(nt, b, br.outputs['Fac'], 0.25, 0.002)
    else:
        bump_from(nt, b, mix.outputs['Result'], 0.05, 0.002)
    nt.links.new(col, b.inputs['Base Color'])
    # roughness varies a bit with grain
    rr = ramp_between(nt, mix.outputs['Result'], (rough + 0.12,) * 3 + (1,), (rough - 0.1,) * 3 + (1,), 0.3, 0.8)
    nt.links.new(rr.outputs['Color'], b.inputs['Roughness'])
    return m


def m_simple(name, base, rough=0.5, metal=0.0, coat=0.0, spec=0.5, noise_bump=0.0, noise_scale=200.0, sheen=0.0):
    m, nt, out = new_mat(name)
    b = principled(nt, out, Roughness=rough, Metallic=metal)
    b.inputs['Base Color'].default_value = base
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Specular IOR Level'].default_value = spec
    if sheen:
        b.inputs['Sheen Weight'].default_value = sheen
        b.inputs['Sheen Roughness'].default_value = 0.4
    if noise_bump:
        tc = texcoord(nt)
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = noise_scale
        nz.inputs['Detail'].default_value = 6
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        bump_from(nt, b, nz.outputs['Fac'], noise_bump, 0.001)
    return m


def m_metal(name, base, rough=0.3, brushed=False):
    m, nt, out = new_mat(name)
    b = principled(nt, out, Metallic=1.0, Roughness=rough)
    b.inputs['Base Color'].default_value = base
    tc = texcoord(nt)
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 40.0
    nz.inputs['Detail'].default_value = 10
    if brushed:
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (400, 2, 2)
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    else:
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    rr = ramp_between(nt, nz.outputs['Fac'], (rough - 0.08,) * 3 + (1,), (rough + 0.12,) * 3 + (1,), 0.35, 0.7)
    nt.links.new(rr.outputs['Color'], b.inputs['Roughness'])
    return m


def m_glass(name, tint=(0.95, 0.98, 0.98, 1), rough=0.02, thin=False):
    m, nt, out = new_mat(name)
    b = principled(nt, out, Roughness=rough, IOR=1.45 if not thin else 1.05)
    b.inputs['Base Color'].default_value = tint
    b.inputs['Transmission Weight'].default_value = 1.0
    return m


def m_emit(name, col, strength, base=None):
    m, nt, out = new_mat(name)
    b = principled(nt, out, Roughness=0.35)
    b.inputs['Base Color'].default_value = base or (0.02, 0.02, 0.02, 1)
    b.inputs['Emission Color'].default_value = col
    b.inputs['Emission Strength'].default_value = strength
    return m


def m_screen(name, col, strength):
    """Screen pixels: emission plus a glossy dark coat so they catch reflections."""
    m, nt, out = new_mat(name)
    b = principled(nt, out, Roughness=0.15)
    b.inputs['Base Color'].default_value = (0.005, 0.005, 0.006, 1)
    b.inputs['Emission Color'].default_value = col
    b.inputs['Emission Strength'].default_value = strength
    return m


def m_leaf(name, base):
    m, nt, out = new_mat(name)
    b = principled(nt, out, Roughness=0.42)
    tc = texcoord(nt)
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 30
    nz.inputs['Detail'].default_value = 4
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    r = ramp_between(nt, nz.outputs['Fac'], scale_col(base, 0.75), scale_col(base, 1.25), 0.35, 0.7)
    nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Subsurface Weight'].default_value = 0.15
    b.inputs['Subsurface Radius'].default_value = (0.02, 0.05, 0.01)
    b.inputs['Coat Weight'].default_value = 0.2
    b.inputs['Coat Roughness'].default_value = 0.35
    return m


def m_fabric(name, base, scale=900.0, rough=0.9):
    m, nt, out = new_mat(name)
    b = principled(nt, out, Roughness=rough)
    b.inputs['Sheen Weight'].default_value = 0.6
    b.inputs['Sheen Roughness'].default_value = 0.35
    b.inputs['Sheen Tint'].default_value = scale_col(base, 2.0)
    tc = texcoord(nt)
    wv = nt.nodes.new('ShaderNodeTexWave')
    wv.inputs['Scale'].default_value = scale
    wv.inputs['Distortion'].default_value = 1.0
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 25
    nz.inputs['Detail'].default_value = 5
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    r = ramp_between(nt, nz.outputs['Fac'], scale_col(base, 0.8), scale_col(base, 1.15), 0.3, 0.7)
    nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    bump_from(nt, b, wv.outputs['Fac'], 0.15, 0.001)
    return m


def m_leather(name, base):
    m, nt, out = new_mat(name)
    b = principled(nt, out, Roughness=0.45)
    b.inputs['Coat Weight'].default_value = 0.25
    b.inputs['Coat Roughness'].default_value = 0.3
    tc = texcoord(nt)
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 180
    vor.feature = 'DISTANCE_TO_EDGE'
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 8
    nz.inputs['Detail'].default_value = 6
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    r = ramp_between(nt, nz.outputs['Fac'], scale_col(base, 0.6), scale_col(base, 1.3), 0.3, 0.75)
    nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    rr = ramp_between(nt, nz.outputs['Fac'], (0.32,) * 3 + (1,), (0.6,) * 3 + (1,), 0.3, 0.75)
    nt.links.new(rr.outputs['Color'], b.inputs['Roughness'])
    bump_from(nt, b, vor.outputs['Distance'], 0.12, 0.001)
    return m


def m_plaster(name, base):
    m, nt, out = new_mat(name)
    b = principled(nt, out, Roughness=0.85)
    tc = texcoord(nt)
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 3
    nz.inputs['Detail'].default_value = 8
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    r = ramp_between(nt, nz.outputs['Fac'], scale_col(base, 0.85), scale_col(base, 1.1), 0.3, 0.7)
    nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    nz2 = nt.nodes.new('ShaderNodeTexNoise')
    nz2.inputs['Scale'].default_value = 120
    nz2.inputs['Detail'].default_value = 10
    nt.links.new(tc.outputs['Object'], nz2.inputs['Vector'])
    bump_from(nt, b, nz2.outputs['Fac'], 0.08, 0.002)
    return m


def m_steam(name):
    """Volume-only material: wispy steam driven by stretched noise."""
    m, nt, out = new_mat(name)
    tc = texcoord(nt)
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (60, 60, 18)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.noise_dimensions = '4D'
    nz.inputs['Detail'].default_value = 6
    nz.inputs['Distortion'].default_value = 2.5
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    # animate drift
    nz.inputs['W'].default_value = 0.0
    fc = nz.inputs['W'].driver_add('default_value')
    fc.driver.expression = 'frame/40'
    r = ramp_between(nt, nz.outputs['Fac'], (0, 0, 0, 1), (1, 1, 1, 1), 0.5, 0.78)
    # fade out towards the top of the wisp (object Z, generated coords 0..1)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
    fade = nt.nodes.new('ShaderNodeMapRange')
    fade.inputs['From Min'].default_value = 1.0
    fade.inputs['From Max'].default_value = 0.0
    nt.links.new(sep.outputs['Z'], fade.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    nt.links.new(r.outputs['Color'], mul.inputs[0])
    nt.links.new(fade.outputs['Result'], mul.inputs[1])
    mul2 = nt.nodes.new('ShaderNodeMath')
    mul2.operation = 'MULTIPLY'
    mul2.inputs[1].default_value = 45.0
    nt.links.new(mul.outputs[0], mul2.inputs[0])
    vol = nt.nodes.new('ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value = (0.9, 0.9, 0.92, 1)
    vol.inputs['Anisotropy'].default_value = 0.3
    nt.links.new(mul2.outputs[0], vol.inputs['Density'])
    nt.links.new(vol.outputs[0], out.inputs['Volume'])
    return m


def m_steam2(name='DS_Steam_Wisps'):
    """Steam inside a cylinder (origin at its bottom centre, radius R, height H in object space).
    Thin bands of twisted noise give filaments; density fades with height and radius."""
    m, nt, out = new_mat(name)
    N = nt.nodes
    tc = N.new('ShaderNodeTexCoord')
    # twist: rotate xy by z
    sep = N.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    vr = N.new('ShaderNodeVectorRotate')
    vr.rotation_type = 'Z_AXIS'
    ang = N.new('ShaderNodeMath'); ang.operation = 'MULTIPLY'; ang.inputs[1].default_value = 12.0
    nt.links.new(sep.outputs['Z'], ang.inputs[0])
    nt.links.new(tc.outputs['Object'], vr.inputs['Vector'])
    nt.links.new(ang.outputs[0], vr.inputs['Angle'])
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (16, 16, 4.5)
    nt.links.new(vr.outputs['Vector'], mp.inputs['Vector'])
    # rising motion: offset z with frame
    mp.inputs['Location'].default_value = (0, 0, 0)
    fc = mp.inputs['Location'].driver_add('default_value', 2)
    fc.driver.expression = '-frame*0.03'
    nz = N.new('ShaderNodeTexNoise')
    nz.noise_dimensions = '4D'
    nz.inputs['Detail'].default_value = 1.5
    nz.inputs['Roughness'].default_value = 0.4
    nz.inputs['Distortion'].default_value = 0.6
    fw = nz.inputs['W'].driver_add('default_value')
    fw.driver.expression = 'frame/90'
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    # band around 0.5 -> filaments
    d = N.new('ShaderNodeMath'); d.operation = 'SUBTRACT'; d.inputs[1].default_value = 0.5
    nt.links.new(nz.outputs['Fac'], d.inputs[0])
    a = N.new('ShaderNodeMath'); a.operation = 'ABSOLUTE'
    nt.links.new(d.outputs[0], a.inputs[0])
    band = N.new('ShaderNodeMapRange')
    band.inputs['From Min'].default_value = 0.07
    band.inputs['From Max'].default_value = 0.0
    nt.links.new(a.outputs[0], band.inputs['Value'])
    # radial falloff
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
    cxy = N.new('ShaderNodeCombineXYZ')
    nt.links.new(sep.outputs['X'], cxy.inputs['X'])
    nt.links.new(sep.outputs['Y'], cxy.inputs['Y'])
    nt.links.new(cxy.outputs['Vector'], ln.inputs[0])
    rad = N.new('ShaderNodeMapRange')
    rad.inputs['From Min'].default_value = 0.0
    rad.inputs['From Max'].default_value = 0.024
    rad.inputs['To Min'].default_value = 1.0
    rad.inputs['To Max'].default_value = 0.0
    rad.interpolation_type = 'SMOOTHSTEP'
    nt.links.new(ln.outputs['Value'], rad.inputs['Value'])
    # height: fade in over 1 cm, out by 16 cm
    hin = N.new('ShaderNodeMapRange')
    hin.inputs['From Min'].default_value = 0.0
    hin.inputs['From Max'].default_value = 0.015
    nt.links.new(sep.outputs['Z'], hin.inputs['Value'])
    hout = N.new('ShaderNodeMapRange')
    hout.inputs['From Min'].default_value = 0.03
    hout.inputs['From Max'].default_value = 0.17
    hout.inputs['To Min'].default_value = 1.0
    hout.inputs['To Max'].default_value = 0.0
    nt.links.new(sep.outputs['Z'], hout.inputs['Value'])
    acc = band.outputs['Result']
    for f in (rad.outputs['Result'], hin.outputs['Result'], hout.outputs['Result']):
        mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'
        nt.links.new(acc, mm.inputs[0]); nt.links.new(f, mm.inputs[1])
        acc = mm.outputs[0]
    k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = 55.0
    nt.links.new(acc, k.inputs[0])
    vol = N.new('ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value = (0.92, 0.92, 0.95, 1)
    vol.inputs['Anisotropy'].default_value = 0.45
    nt.links.new(k.outputs[0], vol.inputs['Density'])
    nt.links.new(vol.outputs[0], out.inputs['Volume'])
    return m


def make_steam():
    m = m_steam2()
    made = []
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_Steam')]:
        if True:
            ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
            cx = sum(w.x for w in ws) / 8; cy = sum(w.y for w in ws) / 8
            z0 = min(w.z for w in ws)
            o.hide_render = True
            o.hide_viewport = True
            name = 'DSX_' + o.name + '_Vol'
            old = bpy.data.objects.get(name)
            if old:
                bpy.data.objects.remove(old, do_unlink=True)
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.035, depth=0.2, location=(cx, cy, z0 + 0.1))
            v = bpy.context.active_object
            v.name = name
            # origin at bottom centre so object-space z = height above the cup
            v.data.transform(__import__('mathutils').Matrix.Translation((0, 0, 0.1)))
            v.location.z = z0 - 0.005
            v.data.materials.append(m)
            v.visible_shadow = False
            made.append(name)
    return made


# ----------------------------------------------------------------- assignment rules

EMIT_LED = srgb('ff9438')


def build_materials():
    L = {}
    L['floor'] = m_wood('DS_Wood_Floor', srgb('5a3a22'), scale=0.6, rough=0.5, coat=0.1, planks=True)
    L['walnut'] = m_wood('DS_Wood_Walnut', srgb('8f5a30'), scale=1.2, rough=0.45, coat=0.12)
    L['darkwood'] = m_wood('DS_Wood_Dark', srgb('3e2412'), scale=1.5, rough=0.45, coat=0.2)
    L['door'] = m_wood('DS_Wood_Door', srgb('5a341c'), scale=1.5, rough=0.45, coat=0.2)
    L['seam'] = m_simple('DS_Seam', srgb('1a0e06'), rough=0.8)
    L['wall'] = m_plaster('DS_Plaster', srgb('2c2a2a'))
    L['copper'] = m_metal('DS_Copper', (0.93, 0.55, 0.38, 1), rough=0.28)
    L['copper_paint'] = m_simple('DS_Copper_Print', srgb('cc6e38'), rough=0.6)
    L['steel'] = m_simple('DS_Steel', (0.78, 0.78, 0.78, 1), rough=0.2, metal=1.0)
    L['alu'] = m_metal('DS_Aluminium', (0.62, 0.63, 0.65, 1), rough=0.32, brushed=True)
    L['powder'] = m_simple('DS_Powder_Black', srgb('141416'), rough=0.45, metal=0.0, coat=0.1, noise_bump=0.05, noise_scale=800)
    L['plastic_dark'] = m_simple('DS_Plastic_Graphite', srgb('2a2a2d'), rough=0.38, spec=0.5)
    L['plastic_black'] = m_simple('DS_Plastic_Black', srgb('121214'), rough=0.35)
    L['rubber'] = m_simple('DS_Rubber', srgb('141416'), rough=0.7)
    L['bone'] = m_simple('DS_Plastic_Bone', srgb('dbd4c2'), rough=0.35)
    L['paper'] = m_simple('DS_Paper_Bone', srgb('dbd4c2'), rough=0.9)
    L['ceramic_white'] = m_simple('DS_Ceramic_Cream', srgb('ece3d0'), rough=0.08, coat=0.6)
    L['ceramic_black'] = m_simple('DS_Ceramic_Black', srgb('101010'), rough=0.12, coat=0.6)
    L['ceramic_copper'] = m_simple('DS_Ceramic_Copper', srgb('b85f30'), rough=0.15, coat=0.6)
    L['terracotta'] = m_simple('DS_Terracotta', srgb('9a5237'), rough=0.85, noise_bump=0.2, noise_scale=150)
    L['glass'] = m_glass('DS_Glass')
    L['glass_window'] = m_glass('DS_Glass_Window', (0.92, 0.95, 1.0, 1), thin=True)
    L['glass_smoke'] = m_glass('DS_Glass_Smoke', (0.45, 0.5, 0.55, 1))
    L['glass_amber'] = m_glass('DS_Glass_Amber_Hopper', (0.35, 0.28, 0.24, 1), rough=0.1)
    L['mesh_fabric'] = m_simple('DS_Pop_Mesh', srgb('15120f'), rough=0.8)
    L['coffee'] = m_simple('DS_Coffee_Liquid', (0.035, 0.016, 0.006, 1), rough=0.04, spec=0.6)
    L['crema'] = m_simple('DS_Crema', srgb('7a4520'), rough=0.3)
    L['beans'] = m_simple('DS_Coffee_Beans', srgb('3a1d0c'), rough=0.35, coat=0.3, noise_bump=0.3, noise_scale=400)
    L['soil'] = m_simple('DS_Soil', srgb('1e120a'), rough=0.95, noise_bump=0.5, noise_scale=300)
    L['kraft'] = m_simple('DS_Kraft_Paper', srgb('9e7a52'), rough=0.85, noise_bump=0.15, noise_scale=60)
    L['leather'] = m_leather('DS_Leather_Cognac', srgb('8c451f'))
    L['leather_dark'] = m_leather('DS_Leather_Dark', srgb('2a1a12'))
    L['fabric_chair'] = m_fabric('DS_Fabric_Chair', srgb('333336'))
    L['rug'] = m_fabric('DS_Rug_Rust', srgb('5c2114'), scale=300)
    L['rug_border'] = m_fabric('DS_Rug_Navy', srgb('1a1f2e'), scale=300)
    L['rug_med'] = m_fabric('DS_Rug_Medallion', srgb('7a3620'), scale=300)
    L['rug_teal'] = m_fabric('DS_Rug_Teal', srgb('144d52'), scale=300)
    L['pillow'] = m_fabric('DS_Velvet_Teal', srgb('144d52'), scale=600, rough=0.7)
    L['felt'] = m_fabric('DS_Felt_Mat', srgb('22160f'), scale=1200)
    L['chalk'] = m_simple('DS_Chalkboard', srgb('161c19'), rough=0.9, noise_bump=0.1, noise_scale=80)
    L['chalk_text'] = m_simple('DS_Chalk', srgb('d8d2c4'), rough=0.95)
    L['duck'] = m_simple('DS_Duck_Yellow', srgb('ffd11a'), rough=0.3, coat=0.3)
    L['duck_beak'] = m_simple('DS_Duck_Orange', srgb('ff730d'), rough=0.3)
    L['trunk'] = m_simple('DS_Bark', srgb('4d3826'), rough=0.85, noise_bump=0.4, noise_scale=120)
    L['rope'] = m_fabric('DS_Jute', srgb('9e7a52'), scale=150)
    L['steam'] = m_steam('DS_Steam')
    L['screen_bg'] = m_screen('DS_Screen_BG', srgb('0b0e14'), 1.2)
    # emissive
    L['led_warm'] = m_emit('DS_LED_Warm', EMIT_LED, 25)
    L['bulb'] = m_emit('DS_Bulb', (1.0, 0.45, 0.12, 1), 4, base=(0.9, 0.7, 0.4, 1))
    L['filament'] = m_emit('DS_Filament', srgb('ff9438'), 60)
    L['neon_blue'] = m_emit('DS_Neon_Blue', srgb('26a6ff'), 30)
    L['neon_amber'] = m_emit('DS_Neon_Amber', srgb('ff9438'), 30)
    L['moon'] = m_emit('DS_Moon', srgb('f2ebd1'), 6)
    L['stars'] = m_emit('DS_Stars', srgb('f2ebd1'), 4)
    L['sky'] = m_emit('DS_Night_Sky', srgb('0a1430'), 0.6)
    L['sky_glow'] = m_emit('DS_Sky_Glow', srgb('3a1d4a'), 0.5)
    L['city_warm'] = m_emit('DS_City_Warm', srgb('ffb859'), 4)
    L['city_cool'] = m_emit('DS_City_Cool', srgb('8cbfff'), 3)
    L['buildings'] = m_simple('DS_Buildings', srgb('050508'), rough=0.8)
    L['backplate'] = m_glass('DS_Acrylic', (0.9, 0.95, 0.95, 1), rough=0.15)
    return L


SCREEN_STRENGTH = 3.0


def pick(o, mats_cache, L):
    """Return the material for object o, from its name and its FreeCAD colour key."""
    n = o.name
    key = o.material_slots[0].material.name if o.material_slots and o.material_slots[0].material else 'c_000000_00'
    hx = key[2:8]

    # removals are handled elsewhere
    def emit_from_key(strength):
        k = 'DS_E_%s_%d' % (hx, strength)
        if k not in mats_cache:
            mats_cache[k] = m_emit(k, srgb(hx), strength)
        return mats_cache[k]

    def screen_from_key(strength=SCREEN_STRENGTH):
        k = 'DS_S_%s' % hx
        if k not in mats_cache:
            mats_cache[k] = m_screen(k, srgb(hx), strength)
        return mats_cache[k]

    def flat(rough=0.5, coat=0.0, metal=0.0):
        k = 'DS_P_%s_%d' % (hx, int(rough * 100))
        if k not in mats_cache:
            mats_cache[k] = m_simple(k, srgb(hx), rough=rough, coat=coat, metal=metal)
        return mats_cache[k]

    if n.endswith('_Steam'):
        return L['steam']
    if n.startswith('SCR_') or n.startswith('SD_Keys') or n in ('Phone_Wall_1', 'Phone_Wall_2', 'Phone_Wall_3', 'Phone_Clock'):
        return screen_from_key(SCREEN_STRENGTH if not n.startswith('SD_') else 6)
    if n in ('UW_Screen', 'ML_Screen', 'MR_Screen', 'Laptop_Display', 'Phone_Screen'):
        return L['screen_bg']
    if n.startswith('City_'):
        return {'City_Sky': L['sky'], 'City_Sky_Glow': L['sky_glow'], 'City_Moon': L['moon'], 'City_Stars': L['stars'],
                'City_Buildings': L['buildings'], 'City_Windows_Warm': L['city_warm'], 'City_Windows_Cool': L['city_cool'],
                'City_Mask': L['wall']}[n]
    if n.endswith('_Bulb'):
        return L['bulb']
    if n.endswith('_Filament'):
        return L['filament']
    if n.startswith('LED_') or n == 'Light_Bar_LED' or n == 'PC_AIO_Ring' or n == 'EM_Power_LED' or n == 'PC_Power_Button':
        return emit_from_key(25 if n.startswith('LED_') or n == 'Light_Bar_LED' else 12)
    if n.startswith(('KB_Underglow', 'PC_Fan_Ring', 'PC_RAM_Light', 'PC_GPU_Strip', 'PC_Rear_Fan')):
        return emit_from_key(15)
    if n.endswith('Power_LED') or n.startswith('AI_Halo') or n == 'Scale_Display':
        return emit_from_key(8)
    if n == 'Neon_Code':
        return L['neon_blue']
    if n == 'Neon_Tagline':
        return L['neon_amber']
    if n == 'Neon_Backplate':
        return L['backplate']
    if n.startswith('Menu_Line'):
        return L['chalk_text']

    # structure
    if n == 'Floor':
        return L['floor']
    if n in ('Floor_Seams',) or n.startswith('Desk_Seam'):
        return L['seam']
    if n.startswith(('Wall_',)):
        return L['wall']
    if n in ('Desk_Top_Main', 'Desk_Top_Return', 'Credenza_Top'):
        return L['walnut']
    if n.startswith('Credenza_Door'):
        return L['door']
    if n == 'Win_Glass':
        return L['glass_window']
    if n == 'PC_Glass':
        return L['glass_smoke']
    if n == 'GR_Hopper':
        return L['glass_amber']
    if n == 'Pop_Filter_Mesh':
        return L['mesh_fabric']
    if hx in ('bfdbdb',):
        return L['glass']

    # liquids, beans, soil, plants
    if n.endswith('_Coffee') or n == 'V60_Brew':
        return L['coffee']
    if 'Beans' in n or n == 'Beans_Scatter':
        return L['beans']
    if n.endswith('_Soil'):
        return L['soil']
    if 'Leaves' in n or n.startswith(('Snake_Blades', 'Cactus_Body', 'Succulent_sage', 'Lounge_Succulent_sage')):
        k = 'DS_Leaf_%s' % hx
        if k not in mats_cache:
            mats_cache[k] = m_leaf(k, srgb(hx))
        return mats_cache[k]
    if n.startswith('Fig_Trunk'):
        return L['trunk']
    if n.startswith(('Hanging_Rope', 'Hanging_Cord')):
        return L['rope']
    if n in ('Cactus_Pot', 'Snake_Pot', 'Snake_Pot_Rim'):
        return L['terracotta']

    # fabrics and leather
    if n.startswith('Armchair_') and hx == '8c451f':
        return L['leather']
    if n == 'Armchair_Pillow':
        return L['pillow']
    if n in ('Chair_Seat_Cushion', 'Chair_Back_Shell', 'Chair_Arm_Pad_L', 'Chair_Arm_Pad_R'):
        return L['fabric_chair']
    if n in ('Rug', 'Rug_Field'):
        return L['rug']
    if n == 'Rug_Border':
        return L['rug_border']
    if n == 'Rug_Medallion':
        return L['rug_med']
    if n == 'Lounge_Rug':
        return L['rug_teal']
    if n in ('Desk_Mat', 'Tamping_Mat'):
        return L['felt']
    if n in ('HP_Pad_L', 'HP_Pad_R', 'HP_Band_Pad', 'Notebook_Cover'):
        return L['leather_dark']
    if n == 'Chalkboard_Board':
        return L['chalk']
    if n.startswith('Bean_Bag') and not n.endswith('Label') or n == 'Coffee_Bag_Counter':
        return L['kraft']
    if n.startswith('Duck_'):
        return L['duck_beak'] if n == 'Duck_Beak' else (L['plastic_black'] if 'Eye' in n else L['duck'])

    # cups and mugs: glazed ceramic
    if re.search(r'(Mug|Cup)_\d?_?(Body|Handle)|Mug_(Body|Handle)|Cup_(Body|Handle)', n) or n.startswith(('V60_Dripper',)):
        return {'cc6e38': L['ceramic_copper'], '0f0f0f': L['ceramic_black']}.get(hx, L['ceramic_white'])
    if n in ('Hanging_Pot', 'Lounge_Succulent_Pot'):
        return L['ceramic_white']
    if n == 'Succulent_Pot':
        return L['ceramic_copper']
    if n in ('Fig_Pot', 'Shelf_Plant_Left_Pot', 'Shelf_Plant_Right_Pot'):
        return L['ceramic_black']

    # copper: metal unless it is printed/painted detail
    if hx == 'cc6e38':
        if n.endswith(('Label', 'Band')) or n.startswith(('Art_Contours', 'Mat_Stitch', 'Coffee_Sign', 'Lounge_Rug_Band', 'KB_Keycaps_Accent', 'Turntable_Label', 'SCR_')):
            return L['copper_paint'] if not n.startswith('KB_') else flat(0.35)
        return L['copper']
    if hx == 'bdbfc4':
        return L['steel']
    if hx == '8c8f94':
        return L['alu']
    if hx in ('381f0f', '54301a', '4d3826', '754a26'):
        return L['darkwood']
    if n.startswith(('Book', 'Side_Table_Book')):
        return flat(0.75)
    if hx in ('dbd4c2', 'e6dbc7', 'ebe6d9', 'd1c29e'):
        return L['paper'] if n.startswith(('Art_', 'Jar_Labels', 'Sticky')) else L['bone']
    if n.startswith(('Leg_', 'Rail_', 'Foot_', 'Cable_Tray', 'Credenza_Leg', 'Shelf_', 'Win_', 'Arm_', 'UW_Arm', 'Mic_Boom', 'Mic_Clamp',
                     'Mic_Riser', 'Skirting', 'Side_Table_Foot', 'Arc_Lamp', 'Art_Frame', 'HP_Post', 'ML_VESA', 'MR_VESA', 'Knock_Bar')):
        return L['powder']
    if n.startswith(('Cable', 'KB_Cable', 'PC_Cable', 'Mic_Cable', 'AI_Cable', 'Pendant_') ) and hx in ('17171a',):
        return L['rubber']
    if n.startswith('Chair_Wheel') or n.startswith('Mic_Shock') or n.endswith('Iso_Pad') or n.startswith('Pop_Gooseneck'):
        return L['rubber']
    if hx in ('121214', '0d0d0f', '0f0f0f', '0a0a0a', '090a0e', '17171a', '1f1f1f'):
        return L['plastic_black']
    if hx in ('2b2b2e', '363638'):
        return L['plastic_dark']
    if n == 'AI_Body':
        return flat(0.3, coat=0.4)
    return flat(0.5)


# ----------------------------------------------------------------- scene steps

DELETE_SUFFIX = ('_Halo',)
DELETE_PREFIX = ('Neon_Glow_', 'Backlight_Glow_')


def clean_scene():
    gone = []
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and (o.name.endswith(DELETE_SUFFIX) or o.name.startswith(DELETE_PREFIX)):
            gone.append(o.name)
            bpy.data.objects.remove(o, do_unlink=True)
    return gone


def organise():
    groups = [('Room', ('Floor', 'Wall_', 'Skirting', 'Slat_Wall', 'Beam_', 'Rug', 'Win_', 'City_')),
              ('Lights_Fixtures', ('Pendant_', 'LED_', 'Light_Bar', 'Arc_Lamp', 'Neon_')),
              ('Coffee_Station', ('Credenza', 'EM_', 'GR_', 'Bean', 'Jar_', 'Small_Jar', 'Chalkboard', 'Menu_', 'Mug_', 'Rack_Mug', 'Coffee_',
                                  'V60', 'Scale', 'French_', 'Moka', 'Kettle', 'Chemex', 'Milk', 'Tamp', 'Knock')),
              ('Lounge', ('Armchair', 'Side_Table', 'Lounge_')),
              ('Plants', ('Fig_', 'Snake_', 'Succulent', 'Shelf_Plant', 'Hanging_', 'Cactus')),
              ('Chair', ('Chair_',)),
              ('PC', ('PC_',)),
              ('Shelves_Art', ('Shelf_', 'Book', 'Art_', 'Turntable')),
              ]
    root = bpy.context.scene.collection
    cols = {}
    for cname, _ in groups + [('Desk', ())]:
        c = bpy.data.collections.get('DS_' + cname) or bpy.data.collections.new('DS_' + cname)
        if c.name not in root.children:
            root.children.link(c)
        cols[cname] = c
    for o in list(bpy.data.objects):
        if o.type != 'MESH':
            continue
        target = 'Desk'
        for cname, pre in groups:
            if o.name.startswith(pre):
                target = cname
                break
        for c in list(o.users_collection):
            c.objects.unlink(o)
        cols[target].objects.link(o)


def assign_materials():
    L = build_materials()
    cache = {}
    plan = {}
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith('DSX_'):
            continue
        plan[o.name] = pick(o, cache, L)
    for name, m in plan.items():
        o = bpy.data.objects[name]
        o.data.materials.clear()
        o.data.materials.append(m)
        for p in o.data.polygons:
            p.material_index = 0
    # drop the imported OBJ colour materials
    for m in list(bpy.data.materials):
        if m.name.startswith('c_') and m.users == 0:
            bpy.data.materials.remove(m)
    return len(plan), len(cache)


def shade():
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        o.data.shade_smooth()
        if o.name.startswith(('Snake_Blades', 'Hanging_Leaves', 'Fig_Leaves', 'Shelf_Plant')) and len(o.data.polygons) > 60000:
            md = o.modifiers.get('DS_Decimate') or o.modifiers.new('DS_Decimate', 'DECIMATE')
            md.ratio = 0.3
    for n in ('City_Sky', 'City_Sky_Glow', 'City_Buildings', 'City_Mask', 'City_Moon', 'City_Stars', 'City_Windows_Warm', 'City_Windows_Cool'):
        o = bpy.data.objects.get(n)
        if o:
            o.visible_shadow = False
    for o in bpy.data.objects:
        if o.name.endswith('_Steam'):
            o.visible_shadow = False


def add_box(name, loc, size, mat, camera=False):
    o = bpy.data.objects.get(name)
    if o:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    o.data.materials.append(mat)
    o.visible_camera = camera
    bpy.data.collections['DS_Room'].objects.link(o)
    for c in list(o.users_collection):
        if c.name != 'DS_Room':
            c.objects.unlink(o)
    return o


def close_room():
    """Ceiling plus right and front walls that block light but stay invisible to the camera."""
    wall = bpy.data.materials['DS_Plaster']
    add_box('DSX_Ceiling', (2.1, 1.8, 2.75), (4.6, 4.0, 0.1), wall, camera=True)
    add_box('DSX_Wall_Right', (4.25, 1.8, 1.35), (0.1, 4.0, 2.8), wall, camera=True)
    add_box('DSX_Wall_Front', (2.1, -0.05, 1.35), (4.6, 0.1, 2.8), wall, camera=True)


def light(name, kind, loc, energy, color, size=0.05, rot=None, spot=None, shape=None, size_y=None):
    o = bpy.data.objects.get(name)
    if o:
        bpy.data.objects.remove(o, do_unlink=True)
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = color
    if kind in ('POINT', 'SPOT'):
        ld.shadow_soft_size = size
    if kind == 'AREA':
        ld.shape = shape or 'RECTANGLE'
        ld.size = size
        ld.size_y = size_y or size
    if kind == 'SUN':
        ld.angle = math.radians(1.0)
    if spot:
        ld.spot_size = math.radians(spot)
        ld.spot_blend = 0.5
    o = bpy.data.objects.new(name, ld)
    o.location = loc
    if rot:
        o.rotation_euler = [math.radians(a) for a in rot]
    col = bpy.data.collections.get('DS_Lights') or bpy.data.collections.new('DS_Lights')
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    col.objects.link(o)
    return o


WARM = (1.0, 0.62, 0.32)
BLUE = (0.25, 0.6, 1.0)
MOON = (0.55, 0.68, 1.0)


def bb_center(n):
    o = bpy.data.objects[n]
    ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return sum(ws, Vector()) / 8.0


def build_lights():
    for o in list(bpy.data.objects):
        if o.type == 'LIGHT':
            bpy.data.objects.remove(o, do_unlink=True)
    for n in ('Pendant_Desk_1', 'Pendant_Desk_2', 'Pendant_Desk_3', 'Pendant_Coffee_1', 'Pendant_Coffee_2'):
        c = bb_center(n + '_Bulb')
        light('L_' + n, 'POINT', c, 18, WARM, size=0.025)
        bpy.data.objects[n + '_Bulb'].visible_shadow = False
    c = bb_center('Arc_Lamp_Bulb')
    light('L_Arc_Lamp', 'SPOT', c, 100, WARM, size=0.04, rot=(0, 0, 0), spot=110)
    light('L_Arc_Lamp_Fill', 'POINT', c + Vector((0, 0, 0.02)), 6, WARM, size=0.04)
    bpy.data.objects['Arc_Lamp_Bulb'].visible_shadow = False
    # monitor backlight wash on the slat wall
    light('L_Monitor_Bias', 'AREA', (2.05, 3.5, 1.15), 25, BLUE, size=1.0, size_y=0.25, rot=(-90, 0, 0))
    # screens: soft cool fill towards the keyboard/chair
    light('L_Screens', 'AREA', (2.05, 3.15, 1.1), 14, (0.55, 0.72, 1.0), size=0.8, size_y=0.35, rot=(80, 0, 180))
    # neon sign spill on the back wall
    light('L_Neon', 'AREA', (3.82, 3.45, 1.58), 18, BLUE, size=0.55, size_y=0.3, rot=(-90, 0, 0))
    # under-desk amber strip
    light('L_Under_Desk', 'AREA', (2.05, 3.3, 0.66), 12, WARM, size=1.8, size_y=0.05, rot=(180, 0, 0))
    light('L_Credenza_Toe', 'AREA', (0.4, 2.5, 0.06), 6, WARM, size=0.05, size_y=1.5, rot=(180, 0, 0))
    # moonlight + city glow through the window
    sun = light('L_Moon', 'SUN', (-2, 0.7, 3), 0.35, MOON, rot=(55, 0, -70))
    light('L_Window_Fill', 'AREA', (0.05, 0.75, 1.5), 8, MOON, size=1.0, size_y=1.35, rot=(0, 90, 0))
    # world
    w = bpy.context.scene.world or bpy.data.worlds.new('World')
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.004, 0.006, 0.012, 1)
    bg.inputs['Strength'].default_value = 1.0


def camera(name, loc, target, lens=35, fstop=2.8, focus=None):
    o = bpy.data.objects.get(name)
    if o:
        bpy.data.objects.remove(o, do_unlink=True)
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = fstop
    cd.dof.focus_distance = focus or (Vector(target) - Vector(loc)).length
    cd.clip_start = 0.02
    o = bpy.data.objects.new(name, cd)
    o.location = loc
    d = Vector(target) - Vector(loc)
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    col = bpy.data.collections.get('DS_Cameras') or bpy.data.collections.new('DS_Cameras')
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    col.objects.link(o)
    return o


def build_cameras():
    camera('CAM_Hero', (3.6, 0.5, 1.55), (2.02, 3.3, 0.98), lens=20, fstop=4.0)
    camera('CAM_Desk', (3.02, 2.68, 0.97), (2.1, 2.97, 0.81), lens=42, fstop=2.8)
    camera('CAM_Coffee', (1.35, 1.35, 1.45), (0.3, 2.15, 1.35), lens=26, fstop=2.8)
    camera('CAM_Lounge', (2.6, 1.5, 1.45), (0.4, 0.85, 0.95), lens=24, fstop=3.2)


def setup_compositor():
    """Soft bloom on bulbs, neon and screens."""
    s = bpy.context.scene
    ng = bpy.data.node_groups.get('DS_Comp') or bpy.data.node_groups.new('DS_Comp', 'CompositorNodeTree')
    for n in list(ng.nodes):
        ng.nodes.remove(n)
    for it in list(ng.interface.items_tree):
        ng.interface.remove(it)
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = ng.nodes.new('CompositorNodeRLayers')
    gl = ng.nodes.new('CompositorNodeGlare')
    for k, v in (('Type', 'Bloom'), ('Quality', 'High')):
        try:
            gl.inputs[k].default_value = v
        except Exception:
            pass
    for k, v in (('Threshold', 1.5), ('Strength', 0.35), ('Size', 0.6)):
        try:
            gl.inputs[k].default_value = v
        except Exception:
            pass
    out = ng.nodes.new('NodeGroupOutput')
    ng.links.new(rl.outputs['Image'], gl.inputs['Image'])
    ng.links.new(gl.outputs['Image'], out.inputs[0])
    s.compositing_node_group = ng
    s.render.use_compositing = True
    return [i.name for i in gl.inputs]


def render_settings(samples=256, res=(1920, 1080)):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'GPU'
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.02
    s.cycles.use_denoising = True
    s.cycles.denoiser = 'OPTIX'
    s.cycles.max_bounces = 8
    s.cycles.diffuse_bounces = 3
    s.cycles.glossy_bounces = 4
    s.cycles.transmission_bounces = 8
    s.cycles.volume_bounces = 1
    s.cycles.transparent_max_bounces = 8
    s.cycles.caustics_reflective = False
    s.cycles.caustics_refractive = False
    s.cycles.blur_glossy = 1.0
    s.cycles.sample_clamp_indirect = 10.0
    s.cycles.volume_step_rate = 4.0
    s.render.resolution_x, s.render.resolution_y = res
    s.render.resolution_percentage = 100
    s.render.film_transparent = False
    s.view_settings.view_transform = 'AgX'
    s.view_settings.exposure = 0.0
    s.render.image_settings.file_format = 'PNG'


def import_obj(path):
    """Clear the scene and import the OBJ written by desk-setup_v02_export.py (mm, Z up)."""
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


def build():
    gone = clean_scene()
    organise()
    n = assign_materials()
    shade()
    close_room()
    make_steam()
    build_lights()
    build_cameras()
    render_settings()
    setup_compositor()
    bpy.context.scene.view_settings.exposure = 0.4
    return {'removed': gone, 'materials': n}
