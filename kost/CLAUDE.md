# CLAUDE.md: kost

## Goal

Build a kost (boarding house) on the user's own land as retirement income. The user designs it themselves (sketch, then FreeCAD BIM model, then Blender render) and hands it to a licensed architect or structural engineer for the final drawings and the PBG building permit. So the model should be clear and well organized, not construction-ready.

## Current state

- Concept v01 (2026-11-15): `freecad/kost_konsep_v01.FCStd` (doc `Kost_Konsep_v01`), scripts `kost_konsep_v01{,_layout,_plans,_report}.py`, note `notes/kost-konsep-v01.md`, report `.docx` + `.pdf` in `notes/` (Bahasa Indonesia).
- 14 x 30 m plot, central 2 m corridor, 24 rental rooms 3.0 x 4.75 m with 1.5 x 1.5 m bathrooms + caretaker room, 2 floors, ready for a 3rd. KDB 57.5 %, KLB 1.15.
- Open: roof only drawn in 2D sections; changing `Params.floor_h` doesn't move Lantai_2 children (rebuild instead); full build can time out the MCP call.

## Four-week learning plan

1. BIM basics (walls, levels, openings, Params).
2. One 3 x 4 m room module with a bathroom, duplicated in a row.
3. Corridor, stairs, slabs and roof.
4. Materials, Blender render and TechDraw sheets.

Practice for step 2 lives in `exercises/freecad/kost-room-test_v01.FCStd` (see `exercises/CLAUDE.md`).
