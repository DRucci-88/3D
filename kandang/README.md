# Kandang (livestock barns)

Two barn designs on small plots, modeled in FreeCAD, rendered in Blender, and (for the pig barn) shown in an interactive three.js viewer.

| Model | What it is | Notes |
|---|---|---|
| `kandang-ayam_v01` | Chicken coop: layers and broilers | `notes/kandang-ayam-v01.md`, report `notes/kandang-ayam_v01_laporan_2026-12-04.pdf` |
| `kandang-babi_v01` | Modern farrow-to-finish pig barn on a 30 x 30 m plot (12 sows + 2 boars, about 260 pigs sold per year), with biogas waste treatment | `notes/kandang-babi-v01.md`, report `notes/kandang-babi_v01_laporan_2026-12-07.docx` |

## Folders

```
kandang/
  freecad/  .FCStd models and the scripts that build them (<model>.py, _layout.py, _plans.py, _report.py)
  blender/  kandang-babi_v01.blend + scripts (FreeCAD export, scene build, walkthrough render)
  web/      interactive 3D viewer of kandang-babi v01 (three.js), see web/README.md
  images/   renders and drawings (git-ignored)
  videos/   walkthrough MP4s (git-ignored)
  notes/    design notes and reports
```

## Pig barn web viewer

```powershell
npx http-server C:\le\3d\kandang\web -p 8091 -c-1
```

Open http://localhost:8091. It needs internet, because three.js and the Draco decoder load from CDNs.

What it has:
- Camera tours, keys 1 to 5: overview, feed-aisle walk-through, farrowing pens, biogas area, roof-off cutaway.
- Toggles for the roof, walls and curtains, site facilities and X-ray.
- Click any of the 28 pens or 13 site facilities for its size, area, capacity and purpose.
- Moving pigs, spinning fans, airflow particles, and the waste flow from the gutters to the digester and ponds, with the gas line to the genset.
- A day/night time slider with sky, stars, shadows and night lights.
- Dimension labels, pen codes and a two-click measure tool.

Details, the object-name mapping and how to re-export the GLB are in `web/README.md` (in Indonesian).

## Rebuild the models

FreeCAD (from the FreeCAD Python console):

```python
g = {"AUTORUN": False}; exec(open(r"C:\le\3d\kandang\freecad\kandang-babi_v01.py", encoding="utf-8-sig").read(), g); g["build_all"](); g["save"](); g["render"]()
```

The layout data (pens, zones, sizes) lives in `freecad/kandang-babi_v01_layout.py`. After changing it, rebuild the model, rerun the plans script, and regenerate the viewer's click zones with `python web\tools\gen_zones.py`.
