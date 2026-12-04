# FreeCAD workspace: kost design

| Folder | What goes here |
|---|---|
| `notes/` | My learning notes, numbered `NN-topic.md`, plus all reports and documents (.docx, .pdf) |
| `guides/` | Setup guides and reference PDFs |
| `models/exercises/` | Practice models (e.g. `kost-room-test_v01.FCStd`) |
| `models/kost/` | The real kost design |
| `models/<project>/` | Other projects (`kandang/`, `desk-setup/`, `flame-pot/`) |
| `scripts/` | Python macros written by me or Claude |
| `images/<project>/` | All images (PNG/JPG renders and drawings), one subfolder per project mirroring `models/` (`kost/`, `kandang/`, `exercises/`, `desk-setup/`, `flame-pot/`) |

## Naming rules

- Lowercase, hyphens between words, no spaces.
- Models: `<subject>_v<NN>.FCStd`, e.g. `kost_ground-floor_v01.FCStd`. Bump the version only at real milestones; FreeCAD keeps `.FCBak` backups on its own.
- Notes: `NN-topic.md`.
- Exports: model name + date, e.g. `kost_ground-floor_v03_2026-12-01.ifc`.
- Where outputs go, by type, using the project folder name from `models/`:
  - Images: `images/<project>/`, e.g. `images/kost/kost_konsep_v01_<view>_<date>.png`.
  - Documents and PDFs: `notes/`, e.g. `notes/kost_konsep_v01_laporan_2026-11-15.pdf`.
  - CAD/print files (3MF / STEP / IFC) are not kept: export them from the `.FCStd` in `models/` when needed.
- New project = new folder in `models/` and `images/`.
