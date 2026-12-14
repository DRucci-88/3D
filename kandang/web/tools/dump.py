import bpy, re, collections
c=collections.OrderedDict()
tris=0
for o in bpy.data.objects:
    if o.type!='MESH': continue
    k=re.sub(r'[._]?\d+$','',o.name); k=re.sub(r'[._]\d+$','',k)
    c.setdefault(k,[0,0]); c[k][0]+=1; c[k][1]+=len(o.data.polygons)
    tris+=len(o.data.polygons)
for k,v in c.items(): print("OBJ",k,v)
print("TOTAL",tris, len(bpy.data.objects))
print("ANIM",[o.name for o in bpy.data.objects if o.animation_data])
print("EX", [o.name for o in list(bpy.data.objects)[:12]])
