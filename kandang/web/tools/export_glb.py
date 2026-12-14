# Headless: blender.exe -b kandang-babi_v01.blend --python export_glb.py
# Splits the merged pig / fan meshes into per-instance objects, decimates pigs, exports Draco GLB. Never saves the .blend.
import bpy, bmesh, sys, os
from mathutils import Vector
OUT = r"C:\le\3d\kandang\web\models\kandang-babi_v01.glb"
PIG_RATIO = 0.12
os.makedirs(os.path.dirname(OUT), exist_ok=True)

def parts_of(o):
    """Loose parts as (face-vertex coordinate lists in world metres)."""
    mw = o.matrix_world
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    seen = set(); res = []
    for f in bm.faces:
        if f.index in seen: continue
        st = [f]; seen.add(f.index); faces = []
        while st:
            x = st.pop(); faces.append(x)
            for v in x.verts:
                for ff in v.link_faces:
                    if ff.index not in seen: seen.add(ff.index); st.append(ff)
        tris = [[mw @ v.co for v in fc.verts] for fc in faces]
        flat = [p for t in tris for p in t]
        mn = Vector((min(p.x for p in flat), min(p.y for p in flat), min(p.z for p in flat)))
        mx = Vector((max(p.x for p in flat), max(p.y for p in flat), max(p.z for p in flat)))
        res.append(dict(polys=tris, mn=mn, mx=mx, src=o.name))
    bm.free()
    return res

def cluster(ps, margin):
    n = len(ps); par = list(range(n))
    def f(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    order = sorted(range(n), key=lambda i: ps[i]['mn'].x)
    for ii, i in enumerate(order):
        for j in order[ii + 1:]:
            if ps[j]['mn'].x > ps[i]['mx'].x + margin: break
            a, b = ps[i], ps[j]
            if (a['mn'].y <= b['mx'].y + margin and b['mn'].y <= a['mx'].y + margin and
                    a['mn'].z <= b['mx'].z + margin and b['mn'].z <= a['mx'].z + margin):
                par[f(i)] = f(j)
    g = {}
    for i in range(n): g.setdefault(f(i), []).append(ps[i])
    return list(g.values())

col = bpy.data.collections.get('KB_Model') or bpy.context.scene.collection
def mk(name, polys, pivot, parent=None, decim=None, smooth=True):
    verts = []; faces = []
    for poly in polys:
        idx = []
        for p in poly:
            verts.append(tuple(p - pivot)); idx.append(len(verts) - 1)
        faces.append(idx)
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    # weld duplicate verts so decimation works
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    if parent is None: o.location = pivot
    else: o.parent = parent
    if decim:
        m = o.modifiers.new('dec', 'DECIMATE'); m.ratio = decim
    return o

def bbox(group):
    mn = Vector((min(p['mn'].x for p in group), min(p['mn'].y for p in group), min(p['mn'].z for p in group)))
    mx = Vector((max(p['mx'].x for p in group), max(p['mx'].y for p in group), max(p['mx'].z for p in group)))
    return mn, mx

# ---- pigs
names = ('Babi_Pink', 'Babi_Pejantan_Duroc', 'Moncong')
allp = []
for n in names:
    allp += parts_of(bpy.data.objects[n])
cl = cluster(allp, 0.004)
cl.sort(key=lambda g: (bbox(g)[0].x, bbox(g)[0].y))
npig = nboar = 0
for g in cl:
    mn, mx = bbox(g)
    pivot = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    boar = any(p['src'] == 'Babi_Pejantan_Duroc' for p in g)
    body = [pl for p in g if p['src'] != 'Moncong' for pl in p['polys']]
    snout = [pl for p in g if p['src'] == 'Moncong' for pl in p['polys']]
    if not body: continue
    if boar: nboar += 1; nm = f"Boar_{nboar:02d}"
    else: npig += 1; nm = f"Pig_{npig:03d}"
    b = mk(nm, body, pivot, decim=PIG_RATIO)
    if snout: mk(nm + "_snout", snout, pivot, parent=b)
print("PIGS", npig, "BOARS", nboar, "clusters", len(cl))
for n in names: bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)

# ---- fans: blades per fan
housing = parts_of(bpy.data.objects['Kipas_Sirkulasi'])
centers = []
for g in cluster(housing, 0.3):
    mn, mx = bbox(g); centers.append(Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, 0)))
blades = parts_of(bpy.data.objects['Baling_Kipas'])
groups = [[] for _ in centers]
for p in blades:
    c = (p['mn'] + p['mx']) / 2
    k = min(range(len(centers)), key=lambda i: (centers[i].x - c.x) ** 2 + (centers[i].y - c.y) ** 2)
    groups[k].append(p)
for i, g in enumerate(groups):
    if not g: continue
    mn, mx = bbox(g)
    pivot = (mn + mx) / 2
    print("FAN", i + 1, [round(v, 2) for v in pivot], [round(v, 2) for v in (mx - mn)])
    mk(f"Fan_{i + 1:02d}_blades", [pl for p in g for pl in p['polys']], pivot, smooth=False)
bpy.data.objects.remove(bpy.data.objects['Baling_Kipas'], do_unlink=True)

# ---- cleanup: drop non-geometry + huge far field
for o in list(bpy.data.objects):
    if o.type != 'MESH' or o.name == 'KB_Field':
        bpy.data.objects.remove(o, do_unlink=True)
for o in bpy.data.objects:
    for s in list(o.material_slots): pass
    o.hide_set(False); o.hide_viewport = False
    for i in range(len(o.data.materials)): o.data.materials[i] = None
bpy.ops.object.select_all(action='DESELECT')
try:
    bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_apply=True, export_materials='NONE',
        export_cameras=False, export_lights=False, export_animations=False, export_yup=True,
        export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
        export_draco_position_quantization=14, export_draco_normal_quantization=8)
except TypeError as e:
    print("EXPORT ARGS", e); raise
print("DONE", os.path.getsize(OUT) / 1e6, "MB")
