# Seated POV "look around" shot for desk-setup v02 (10 s, 24 fps).
# Run inside Blender with desk-setup_v02.blend open:
#   g={}; exec(open(r"C:\le\3d\desk-setup\blender\desk-setup_v02_pov.py", encoding="utf-8").read(), g); g["build_pov"]()
# A Head empty pivots at the neck and tracks a Look target; the camera sits at eye offset as its child,
# so turning the head also moves the eye like a real head. Breathing and a light hand-held drift come
# from F-curve noise. A separate Focus empty does the rack focus.
import bpy, math, random
import bmesh
from mathutils import Vector

FPS = 24
END = 240
NECK = Vector((2.05, 2.12, 1.06))      # seated, chair seat top at z 0.48
EYE_OFFSET = Vector((0.0, 0.09, 0.11))  # eye relative to neck, in head space (Y forward, Z up)

# (frame, look target, focus point, neck offset)  -- the "amazed" look-around
CODE = ((2.04, 3.25, 0.99), (2.05, 3.2, 1.05))
ESPRESSO = ((0.27, 2.15, 1.3), (0.28, 2.1, 1.15))
SHELF = ((0.3, 2.45, 1.75), (0.15, 2.25, 1.62))
PEND_L = ((1.5, 3.3, 2.05), (1.5, 3.15, 1.95))
PEND_R = ((2.6, 3.3, 2.0), (2.5, 3.15, 1.95))
NEON = ((3.85, 3.5, 1.62), (3.9, 3.58, 1.62))
MUG = ((2.68, 2.92, 0.87), (2.65, 2.89, 0.92))
HOME = ((2.0, 3.25, 1.05), (2.0, 3.2, 1.1))
# (frame, (look, focus), neck offset). Repeated targets are holds: the eyes rest on what amazes them.
LOOK = [
    (1,   CODE, (0, 0, 0)),
    (26,  ((2.02, 3.25, 1.01), CODE[1]), (0, -0.012, 0.004)),   # settle back, breath in
    (60,  ESPRESSO, (-0.03, -0.01, 0.01)),
    (74,  ((0.27, 2.17, 1.33), ESPRESSO[1]), (-0.03, -0.01, 0.012)),
    (94,  SHELF, (-0.03, -0.01, 0.02)),
    (104, ((0.32, 2.47, 1.77), SHELF[1]), (-0.03, -0.01, 0.02)),
    (126, PEND_L, (-0.01, 0.0, 0.03)),
    (140, PEND_R, (0.01, 0.0, 0.03)),
    (160, NEON, (0.03, 0.0, 0.01)),
    (172, ((3.83, 3.5, 1.6), NEON[1]), (0.03, 0.0, 0.01)),
    (190, MUG, (0.03, 0.03, -0.012)),
    (204, ((2.67, 2.92, 0.88), MUG[1]), (0.03, 0.035, -0.012)),
    (230, HOME, (0.0, 0.07, 0.0)),
    (240, ((2.0, 3.25, 1.055), HOME[1]), (0.0, 0.075, 0.0)),
]


def _empty(name, loc, col):
    o = bpy.data.objects.get(name)
    if o:
        bpy.data.objects.remove(o, do_unlink=True)
    o = bpy.data.objects.new(name, None)
    o.empty_display_size = 0.05
    o.location = loc
    col.objects.link(o)
    return o


def _ease(obj, path):
    ad = obj.animation_data
    if not ad or not ad.action:
        return
    fcs = getattr(ad.action, 'fcurves', None)
    if fcs is None:  # layered actions (Blender 4.4+)
        fcs = [fc for layer in ad.action.layers for strip in layer.strips
               for cb in strip.channelbags for fc in cb.fcurves]
    for fc in fcs:
        if fc.data_path != path:
            continue
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
    return fcs


def _fcurves(obj):
    ad = obj.animation_data
    fcs = getattr(ad.action, 'fcurves', None)
    if fcs is None:
        fcs = [fc for layer in ad.action.layers for strip in layer.strips
               for cb in strip.channelbags for fc in cb.fcurves]
    return fcs


def build_camera():
    col = bpy.data.collections['DS_Cameras']
    for n in ('POV_Cam',):
        o = bpy.data.objects.get(n)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)
    look = _empty('POV_Look', LOOK[0][1][0], col)
    focus = _empty('POV_Focus', LOOK[0][1][1], col)
    head = _empty('POV_Head', NECK, col)
    for f, (t, fo), off in LOOK:
        look.location = t
        look.keyframe_insert('location', frame=f)
        head.location = NECK + Vector(off)
        head.keyframe_insert('location', frame=f)
    # focus lags the eyes a few frames, like a real rack focus
    for f, (t, fo), off in LOOK:
        focus.location = fo
        focus.keyframe_insert('location', frame=min(END, f + 4))
    tr = head.constraints.new('TRACK_TO')
    tr.target = look
    tr.track_axis = 'TRACK_Y'
    tr.up_axis = 'UP_Z'

    cd = bpy.data.cameras.new('POV_Cam')
    cd.lens = 26
    cd.sensor_width = 36
    cd.clip_start = 0.02
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = 2.0
    cd.dof.aperture_blades = 7
    cd.dof.aperture_rotation = math.radians(12)
    cd.dof.focus_object = focus
    cam = bpy.data.objects.new('POV_Cam', cd)
    col.objects.link(cam)
    cam.parent = head
    cam.location = EYE_OFFSET
    cam.rotation_euler = (math.radians(90), 0, 0)  # camera looks down -Z: turn it to the head's +Y

    # breathing + hand-held drift: noise on the camera's local rotation and location
    cam.keyframe_insert('rotation_euler', frame=1)
    cam.keyframe_insert('location', frame=1)
    for fc in _fcurves(cam):
        if fc.data_path == 'rotation_euler':
            m = fc.modifiers.new('NOISE')
            m.scale = 55
            m.strength = math.radians(0.55)
            m.phase = 11 * (fc.array_index + 1)
            m2 = fc.modifiers.new('NOISE')
            m2.scale = 9
            m2.strength = math.radians(0.12)
            m2.phase = 3 * (fc.array_index + 2)
        if fc.data_path == 'location' and fc.array_index == 2:
            m = fc.modifiers.new('FNGENERATOR')
            m.function_type = 'SIN'
            m.amplitude = 0.004
            m.phase_multiplier = 2 * math.pi / (FPS * 3.6)  # one breath every 3.6 s
            m.use_additive = True
        if fc.data_path == 'location' and fc.array_index == 1:
            m = fc.modifiers.new('NOISE')
            m.scale = 70
            m.strength = 0.006
    for o in (look, head, focus):
        _ease(o, 'location')
    # slow down into each look a little more: soften handles on the look target
    return cam


def build_dust(count=2200, seed=7):
    """Floating dust motes in the air around the chair and desk, catching the light."""
    rng = random.Random(seed)
    o = bpy.data.objects.get('DSX_Dust')
    if o:
        bpy.data.objects.remove(o, do_unlink=True)
    me = bpy.data.meshes.new('DSX_Dust')
    bm = bmesh.new()
    for i in range(count):
        x = rng.uniform(0.2, 4.0)
        y = rng.uniform(1.6, 3.5)
        z = rng.uniform(0.75, 2.5)
        r = rng.uniform(0.00025, 0.0007)
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
        bmesh.ops.translate(bm, vec=(x, y, z), verts=res['verts'])
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new('DSX_Dust', me)
    bpy.data.collections['DS_Room'].objects.link(o)
    m = bpy.data.materials.get('DS_Dust') or bpy.data.materials.new('DS_Dust')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.9, 0.85, 0.75, 1)
    b.inputs['Roughness'].default_value = 0.6
    b.inputs['Subsurface Weight'].default_value = 0.0
    b.inputs['Transmission Weight'].default_value = 0.6
    b.inputs['Emission Color'].default_value = (1.0, 0.8, 0.6, 1)
    b.inputs['Emission Strength'].default_value = 0.15
    me.materials.append(m)
    o.visible_shadow = False
    # drift: slow fall and sideways float over the shot
    o.location = (0, 0, 0)
    o.keyframe_insert('location', frame=1)
    o.location = (0.025, -0.01, -0.03)
    o.keyframe_insert('location', frame=END)
    for fc in _fcurves(o):
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
        n = fc.modifiers.new('NOISE')
        n.scale = 90
        n.strength = 0.008
        n.phase = 5 + fc.array_index * 17
    return o


def build_haze(density=0.009):
    """Light room haze so the pendants, neon and screens throw soft beams."""
    o = bpy.data.objects.get('DSX_Haze')
    if o:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.mesh.primitive_cube_add(location=(2.1, 1.8, 1.35))
    o = bpy.context.active_object
    o.name = 'DSX_Haze'
    o.scale = (2.09, 1.79, 1.34)
    for c in list(o.users_collection):
        c.objects.unlink(o)
    bpy.data.collections['DS_Room'].objects.link(o)
    m = bpy.data.materials.get('DS_Haze')
    if m:
        bpy.data.materials.remove(m)
    m = bpy.data.materials.new('DS_Haze')
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    vol = nt.nodes.new('ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value = (1, 0.95, 0.9, 1)
    vol.inputs['Anisotropy'].default_value = 0.55
    # uneven haze: noise-modulated density
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 1.2
    nz.inputs['Detail'].default_value = 2
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = density * 0.5
    mr.inputs['To Max'].default_value = density * 1.6
    nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], vol.inputs['Density'])
    nt.links.new(vol.outputs[0], out.inputs['Volume'])
    o.data.materials.append(m)
    o.visible_shadow = False
    return o


def grade_compositor():
    """Bloom + subtle lens dispersion + vignette + gentle warm/teal grade."""
    s = bpy.context.scene
    ng = bpy.data.node_groups.get('DS_Comp_Cine') or bpy.data.node_groups.new('DS_Comp_Cine', 'CompositorNodeTree')
    for n in list(ng.nodes):
        ng.nodes.remove(n)
    for it in list(ng.interface.items_tree):
        ng.interface.remove(it)
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    N, L = ng.nodes, ng.links
    rl = N.new('CompositorNodeRLayers')
    gl = N.new('CompositorNodeGlare')
    gl.inputs['Type'].default_value = 'Bloom'
    gl.inputs['Quality'].default_value = 'High'
    gl.inputs['Threshold'].default_value = 1.2
    gl.inputs['Strength'].default_value = 0.45
    gl.inputs['Size'].default_value = 0.7
    L.new(rl.outputs['Image'], gl.inputs['Image'])
    cur = gl.outputs['Image']
    try:
        ld = N.new('CompositorNodeLensdist')
        for k, v in (('Distortion', -0.008), ('Dispersion', 0.012)):
            ld.inputs[k].default_value = v
        L.new(cur, ld.inputs['Image'])
        cur = ld.outputs['Image']
    except Exception:
        pass
    try:
        cb = N.new('CompositorNodeColorBalance')
        try:
            cb.inputs['Factor'].default_value = 1.0
        except Exception:
            pass
        names = [i.name for i in cb.inputs]
        # lift shadows slightly teal, gain slightly warm
        for i in cb.inputs:
            if i.name.lower().startswith('lift') and i.type == 'RGBA':
                i.default_value = (0.97, 1.0, 1.03, 1)
            if i.name.lower().startswith('gain') and i.type == 'RGBA':
                i.default_value = (1.04, 1.0, 0.96, 1)
        L.new(cur, cb.inputs['Image'])
        cur = cb.outputs['Image']
    except Exception:
        names = []
    try:
        em = N.new('CompositorNodeEllipseMask')
        for k, v in (('Size', (0.95, 0.95)), ('Width', 0.95), ('Height', 0.95)):
            try:
                em.inputs[k].default_value = v
            except Exception:
                pass
        bl = N.new('CompositorNodeBlur')
        for k, v in (('Size', (300, 300)),):
            try:
                bl.inputs[k].default_value = v
            except Exception:
                pass
        L.new(em.outputs[0], bl.inputs['Image'])
        mr = N.new('ShaderNodeMapRange')
        mr.inputs['To Min'].default_value = 0.62
        mr.inputs['To Max'].default_value = 1.0
        L.new(bl.outputs['Image'], mr.inputs['Value'])
        mix = None
        if mix is None:
            mix = N.new('ShaderNodeMix')
            mix.data_type = 'RGBA'
            mix.blend_type = 'MULTIPLY'
            mix.inputs['Factor'].default_value = 1.0
            L.new(cur, mix.inputs['A'])
            L.new(mr.outputs['Result'], mix.inputs['B'])
            cur = mix.outputs['Result']
        else:
            mix.blend_type = 'MULTIPLY'
            L.new(cur, mix.inputs[1])
            L.new(mr.outputs['Result'], mix.inputs[2])
            cur = mix.outputs[0]
    except Exception as e:
        names.append('vignette failed: %s' % e)
    out = N.new('NodeGroupOutput')
    L.new(cur, out.inputs[0])
    s.compositing_node_group = ng
    s.render.use_compositing = True
    return names


def render_settings(final=True):
    s = bpy.context.scene
    s.camera = bpy.data.objects['POV_Cam']
    s.frame_start, s.frame_end = 1, END
    s.render.fps = FPS
    s.render.resolution_x, s.render.resolution_y = 1920, 1080
    s.render.resolution_percentage = 100
    s.render.use_motion_blur = True
    s.render.motion_blur_shutter = 0.35
    s.cycles.samples = 256 if final else 64
    s.cycles.adaptive_threshold = 0.015 if final else 0.03
    s.render.use_persistent_data = True
    s.cycles.use_denoising = True
    s.cycles.denoiser = 'OPTIX'
    s.cycles.volume_bounces = 1
    s.cycles.volume_step_rate = 2.0
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.view_settings.exposure = 0.45


def hide_from_pov():
    """The mic and pop filter sit right beside the seated eye: keep them out of the camera, keep their shadows."""
    for o in bpy.data.objects:
        if o.name.startswith(('Pop_Filter', 'Pop_Gooseneck', 'Mic_')):
            o.visible_camera = False


def build_pov():
    hide_from_pov()
    cam = build_camera()
    build_dust()
    build_haze()
    names = grade_compositor()
    render_settings(final=False)
    return {'camera': cam.name, 'colorbalance_inputs': names}
