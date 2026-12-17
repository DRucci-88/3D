# 3D workspace

One folder per project. Each project keeps its models, scripts, images and notes together.

```
<project>/
  freecad/   .FCStd models (+ .FCBak backups) and the Python scripts that build them
  blender/   .blend files, only when the project uses Blender
  images/    PNG/JPG renders and drawings
  videos/    MP4 animations, only when the project has them
  notes/     the project's notes (topic.md) and reports (.docx, .pdf)
  web/       three.js site, only when the project has one (static files, run with npx http-server)
  .gitignore ignores images/ and videos/ (renders are regenerated, not versioned)
_shared/
  guides/    setup guides and reference PDFs
  notes/     general learning notes (e.g. freecad-introduction.md)
  scripts/   helper scripts used by more than one project (when there are any)
```

| Project | What it is |
|---|---|
| `kost/` | The real kost (boarding house) design |
| `kandang/` | Livestock barns: chicken coop (layers + broiler) and modern pig barn (farrow-to-finish, 30 x 30 m plot) |
| `desk-setup/` | Coffee-oriented programmer desk setup (v01, v02) |
| `desk-setup-profession/` | Top-down flat-lay desks that reveal a profession: content creator, pharmacist, livestock farmer (Blender only) |
| `flame-pot/` | Wavy plant pot for 3D printing |
| `portfolio-room/` | Interactive 3D portfolio: stylized coffee room (Blender, baked day/night lighting) + three.js site in `web/` |
| `sweet-tingling/` | Personal gift: interactive 3D pink bedroom of photos and poems (Blender bake + three.js `web/`), live at https://drucci-88.github.io/sweet-tingling/ |
| `exercises/` | Practice models (`test-part_v01`, `kost-room-test_v01`) |

## Naming rules

- Lowercase, hyphens between words, no spaces.
- Models: `<subject>_v<NN>.FCStd`, e.g. `kost_ground-floor_v01.FCStd`. Bump the version only at real milestones; FreeCAD keeps `.FCBak` backups on its own.
- Scripts: named after the model they build, e.g. `kost_konsep_v01.py`, `kost_konsep_v01_plans.py`.
- Notes: `topic.md`, no number prefix, e.g. `kandang/notes/kandang-ayam-v01.md`.
- Videos: same naming as images, in `videos/`, e.g. `desk-setup/videos/desk-setup_v02_blender-flythrough_2026-12-05.mp4`.
- Images and reports: model name + view + date, e.g. `kost/images/kost_konsep_v01_denah-lantai1_2026-11-15.png`, `kost/notes/kost_konsep_v01_laporan_2026-11-15.pdf`.
- CAD/print files (3MF / STEP / IFC) are not kept: export them from the `.FCStd` when needed.
- New project = new folder with `freecad/`, `images/`, `notes/` and a `.gitignore` containing `images/`.

## Scripts and paths

Scripts find their project folder on their own (`PROJ` checks `C:\le\3d\<project>` first and falls back to the old `C:\le\freecad\<project>` path). Run a FreeCAD script with, for example:

```python
g = {"AUTORUN": False}; exec(open(r"C:\le\3d\kandang\freecad\kandang-ayam_v01.py", encoding="utf-8-sig").read(), g)
```
