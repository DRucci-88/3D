# Desk setup v02 in Blender (photoreal pass)

Blender file: `desk-setup/blender/desk-setup_v02.blend` (Blender 5.3, Cycles, OptiX).
Built from the FreeCAD v02 model; nothing in the `.FCStd` was changed.
Renders: `desk-setup/images/desk-setup_v02_blender-{hero,desk,coffee-station,lounge}_2026-12-05.png` (1920x1080, 256 samples, OptiX denoise) and `desk-setup/videos/desk-setup_v02_blender-flythrough_2026-12-05.mp4` (10 s, 1280x720, 24 fps).

## Pipeline
1. In FreeCAD (doc `desk_setup_v02` open):
   `g={}; exec(open(r"C:\le\3d\desk-setup\blender\desk-setup_v02_export.py", encoding="utf-8").read(), g); g["export"](r"C:\path\desk.obj")`
   Writes one OBJ object per visible FreeCAD object (named by Label) with per-face colours as `c_RRGGBB_TT` materials. Tessellation adapts to object size (about 6.5M triangles).
2. In Blender:
   `g={}; exec(open(r"C:\le\3d\desk-setup\blender\desk-setup_v02_blender.py", encoding="utf-8").read(), g); g["import_obj"](r"C:\path\desk.obj"); g["build"]()`
   Imports at mm→m, Z up, then: removes the fake glow/halo discs, sorts objects into `DS_*` collections, assigns procedural materials by name and colour (`pick()`), adds a ceiling plus right/front walls (`DSX_*`), volumetric steam cylinders over the three cups, lights, cameras, render settings and a bloom compositor.

## Look
- Materials: plank floor, walnut desk/credenza tops, dark wood slats and shelves, plaster walls, copper metal (copper-coloured mugs are glazed ceramic instead), brushed steel, aluminium laptop, powder-coated black metal, cognac leather armchair, fabric chair/rugs/felt mat, glass jars/window/PC panel, leaf material with subsurface, coffee liquid and beans.
- Light: point lights in the five pendant bulbs (warm), spot in the arc lamp, area lights for monitor bias light, screen spill, neon sign spill and under-desk strip, plus moonlight sun and a cool window fill. Emissive screens, LED strips, RGB, neon and the night city.
- Exposure +0.4 with AgX. Bloom via a Glare node (threshold 1.5, strength 0.35).

## Cameras
`CAM_Hero` (wide, 20 mm), `CAM_Desk` (keyboard + steaming mug, 42 mm f/2.8), `CAM_Coffee` (espresso bar, 26 mm), `CAM_Lounge` (armchair + window, 24 mm), `CAM_Move` (frames 1–240, tracks `CAM_Move_Target`, which is also its focus object). The saved file has `CAM_Move` active; pick another camera in the Scene properties for stills.

## Notes
- Steam is a cylinder per cup with a volume-only material (`DS_Steam_Wisps`); it drifts with the frame number through drivers. The original FreeCAD steam meshes are hidden.
- Long renders: run Blender from the command line (`blender -b desk-setup_v02.blend -P gpu.py -a`) so the open Blender stays usable.
- Ideas: image-based wood/fabric textures, keycap legends, a slow push-in on the coffee bar as a second clip.
