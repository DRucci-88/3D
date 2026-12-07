# Export the visible FreeCAD kandang-babi v01 model to OBJ + MTL for Blender.
# Run inside FreeCAD (GUI, doc open):
#   g={}; exec(open(r"C:\le\3d\kandang\blender\kandang-babi_v01_export.py", encoding="utf-8").read(), g); g["export"](r"C:\path\out.obj")
# Keeps one OBJ object per FreeCAD object (named by Label) and per-face colours as materials
# named c_RRGGBB_TT (TT = transparency 0-99). Units: mm, Z up (import with scale 0.001, forward Y, up Z).
import FreeCAD as App

SKIP_TYPES = ('App::Part', 'App::DocumentObjectGroup', 'App::Origin', 'App::Plane', 'App::Line', 'App::Point')


def _visible(o):
    if not o.Visibility:
        return False
    for p in o.InList:
        if p.TypeId in ('App::Part', 'App::DocumentObjectGroup') and not p.Visibility:
            return False
    return True


def _face_colours(o, n):
    vo = o.ViewObject
    out = []
    try:
        app = list(vo.ShapeAppearance)
        for a in app:
            c = a.DiffuseColor
            out.append((c[0], c[1], c[2], int(round(a.Transparency * 100))))
    except Exception:
        dc = list(getattr(vo, 'DiffuseColor', []) or [])
        t = getattr(vo, 'Transparency', 0)
        out = [(c[0], c[1], c[2], t) for c in dc]
    if not out:
        c = vo.ShapeColor
        out = [(c[0], c[1], c[2], vo.Transparency)]
    if len(out) != n:
        out = [out[0]] * n
    return out


def export(path, doc_name="Kandang_Babi_v01", tol=2.0, rel=1/400.0, tol_max=25.0):
    d = App.getDocument(doc_name)
    mats = {}
    vbase = 1
    names = set()
    with open(path, 'w') as f:
        f.write('mtllib %s\n' % (path.replace('\\', '/').split('/')[-1][:-4] + '.mtl'))
        for o in d.Objects:
            if o.TypeId in SKIP_TYPES or not hasattr(o, 'Shape') or not o.ViewObject:
                continue
            if not _visible(o) or o.Shape.isNull() or not o.Shape.Faces:
                continue
            s = o.Shape.copy()
            try:
                s.Placement = o.getGlobalPlacement()
            except Exception:
                pass
            faces = s.Faces
            otol = min(max(tol, s.BoundBox.DiagonalLength * rel), tol_max)
            cols = _face_colours(o, len(faces))
            name = o.Label.replace(' ', '_')
            while name in names:
                name += '_'
            names.add(name)
            f.write('o %s\n' % name)
            cur = None
            for face, col in zip(faces, cols):
                try:
                    verts, tris = face.tessellate(otol)
                except Exception:
                    continue
                if not tris:
                    continue
                key = 'c_%02x%02x%02x_%02d' % (int(col[0] * 255), int(col[1] * 255), int(col[2] * 255), min(int(col[3]), 99))
                mats[key] = col
                for v in verts:
                    f.write('v %.3f %.3f %.3f\n' % (v.x, v.y, v.z))
                if key != cur:
                    f.write('usemtl %s\n' % key)
                    cur = key
                for t in tris:
                    f.write('f %d %d %d\n' % (t[0] + vbase, t[1] + vbase, t[2] + vbase))
                vbase += len(verts)
    with open(path[:-4] + '.mtl', 'w') as m:
        for k, c in mats.items():
            m.write('newmtl %s\nKd %.4f %.4f %.4f\nd %.3f\n\n' % (k, c[0], c[1], c[2], 1 - c[3] / 100.0))
    return len(names), vbase - 1, len(mats)
