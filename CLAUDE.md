# CLAUDE.md: 3D workspace (C:\le\3d)

Context for Claude Code sessions in this folder. Folder layout and naming rules live in `README.md`; follow them. Each project's details live in its own `README.md` and `notes/*.md`, so read those before working on a project.

## Who the user is

- Backend engineer with no architecture or civil engineering background. Learns 3D/BIM by doing.
- Likes explanations that use backend and programming analogies (e.g. Params sheet = config, BIM object = row with typed fields, recompute = dependency graph).
- Writes in Indonesian or English: reply in the language they used. Reports for kost and kandang are in Bahasa Indonesia.
- Prefers quality over speed for visual work ("aesthetic, detailed, mesmerizing for developers").

## Tools and machine

- PC: Windows 11, GPU RTX 3050 6 GB. Shell is PowerShell (Git Bash also available).
- FreeCAD 1.1, connected through the `neka-nat/freecad-mcp` MCP server (`mcp__freecad__*`). `freecadcmd` is not installed, so headless execution fails: use `execute_code` with FreeCAD open.
- Blender 5.3 at `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`, Cycles on OptiX. The Blender MCP (`mcp__Blender__*`) only works while Blender is open with the MCP add-on running. For long renders run Blender headless (`blender.exe -b ... -P script.py`) so the open Blender stays free.
- No ffmpeg on PATH: encode video with Blender. Word is installed (PDF via Word COM, SaveAs format 17); no LibreOffice. User Python has matplotlib, python-docx, pymupdf, Pillow 13 + pillow-heif (reads iPhone HEIC; installed 2026-12-19).
- three.js sites have no build step: `npx http-server <project>\web -p 8090 -c-1` (they need internet for the CDNs).
- Other 3D apps may be added later; give each its own subfolder in the project (like `freecad/`, `blender/`).

## Workspace rules (summary of README.md)

- Root renamed from `C:\le\freecad` to `C:\le\3d` on 2026-12-04. Old scripts, notes or the `freecad-mcp-kost` skill may still mention `C:\le\freecad`: use `C:\le\3d`. Scripts resolve their project folder by checking `C:\le\3d\<project>` first.
- One folder per project: `<project>\{freecad\, blender\ (only when used), images\, videos\ (mp4), notes\ (md, docx, pdf), web\ (only when there is a site)}`. Shared material in `_shared\{guides, notes, scripts}`.
- Each project has a `.gitignore` that ignores `images/` (and `videos/`).
- Lowercase, hyphens, no spaces. Models `<subject>_v<NN>.FCStd`; bump the version only at real milestones. Scripts named after the model they build. Markdown notes are `topic.md` with no number prefix. Images and reports: `<model>_<view>_<YYYY-MM-DD>.png`.
- No exports folder: regenerate 3MF / STEP / IFC from the `.FCStd` when needed.
- Scripts saved from PowerShell get a BOM: exec them with `encoding="utf-8-sig"`.
- Don't move or delete existing files without asking. `SweetTingling\` is a personal photo archive (reorganized on request 2026-12-17 into `YYYY/YYYY-MM/`, with `manifest.csv`), git-ignored, not a 3D project. It's the photo source for `sweet-tingling/`; never publish it.
- Git: repo is github.com/DRucci-88/3D (public). The user pushes it themselves. Ask before deploying anything.

## Token budget

Claude tokens are shared with the user's team and the weekly limit resets at 12:00 PM WIB (UTC+7). If work is unfinished before the reset, leave a `TODO.md` in the project folder that says what is done, what is left, and how to resume.

## Projects and status (as of 2026-12-17)

| Project | What it is | Status |
|---|---|---|
| `kost/` | The real kost (boarding house) the user plans to build on their own land. See `kost/CLAUDE.md`. | Concept v01 done 2026-11-15 (14 x 30 m, 24 rooms + caretaker, 2 floors, report). Roof only in 2D sections. Next: the 4-week BIM plan. |
| `kandang/` | Livestock barns. | Chicken coop `kandang-ayam_v01` (8 x 15 m plot) + report done 2026-12-04. Pig barn `kandang-babi_v01` (30 x 30 m, farrow-to-finish, biogas) designed 2026-12-07 with report and Blender walkthrough. `kandang/web` three.js pig-barn viewer done 2026-12-14, not deployed. |
| `desk-setup/` | Coffee-themed programmer desk. | v01 and v02 in FreeCAD (2026-11-15); v02 photoreal Blender renders + flythrough MP4 done 2026-12-05. |
| `desk-setup-profession/` | Top-down flat-lay desks that reveal a profession (Blender only). | Content creator v01, pharmacist v01, livestock farmer v01 + v02 photoreal done (Dec 2026). |
| `flame-pot/` | Wavy plant pot for 3D printing. | v01 done 2026-11-15. Open: slicer check on thin flame tips, no saucer yet. |
| `portfolio-room/` | "Rucci's Coffee Lab": interactive 3D portfolio room (Blender bake + three.js `web/`). | v01 done 2026-12-14. Deployed from the separate repo DRucci-88/portofolio-coffee-lab to https://drucci-88.github.io/portofolio-coffee-lab/ (update = copy `web/` there and push). Main portfolio: https://drucci-88.github.io/portofolio/, source `C:\le\astro\portofolio` (read only). |
| `sweet-tingling/` | Personal gift site: interactive 3D blush-pink bedroom with her photos, poems, letter, photobooth (Blender bake + three.js `web/`). | v01 done 2026-12-17 (incl. Tea for Two: first-person seat in a shell armchair, teapot pour). Trips added 2026-12-19: suitcases by the bed + trip journals for Banyuwangi (Nov 2025, 233 photos) and the Vilo pre-wedding shoot (Jul 2026, 69 photos, red-string theme); data-driven, one luggage tag per trip. Published **unencrypted by the user's choice** from the public repo DRucci-88/sweet-tingling (Pages via Actions) to https://drucci-88.github.io/sweet-tingling/. `sweet-tingling/web` is itself the clone of that repo (nested `.git`): update = commit and push from `web/` (see `web/README.md`). Photos, `content.js`, `photos.js` git-ignored in the 3D repo. |
| `exercises/` | Practice models. See `exercises/CLAUDE.md`. | `test-part_v01` done; `kost-room-test_v01` has open issues. |

## Known gotchas

- FreeCAD: big BIM builds time out the MCP call but keep running; poll `get_rpc_status`. Heavy OCCT calls (e.g. `distToShape` on big B-spline faces) freeze the GUI. Save before heavy work.
- FreeCAD: changing a BuildingPart placement by expression moves the level but not its children; rebuild from the layout script instead.
- FreeCAD: PNG export from a custom camera needs `v.redraw(); Gui.updateGui()` before `v.saveImage(...)`, or the image is blank.
- FreeCAD: the Gear workbench is not installed; use PartDesign InvoluteGear.
- Blender baking: bake a joined duplicate into one atlas (minutes) rather than hundreds of separate objects (hours).
- More detail is in each project's notes and in `_shared/notes/freecad-introduction.md`.
