# CLAUDE.md: exercises

- `freecad/test-part_v01.FCStd` (built by `test-part_v01.py`, 2026-11-15): box, flange, spur gear (PartDesign InvoluteGear) driven by a Params sheet. Done. Render in `images/`.
- `freecad/kost-room-test_v01.FCStd`: one kost room module (step 2 of the kost plan in `kost/CLAUDE.md`). Known open issues:
  - Most Params cells are hardcoded values rather than wired to the geometry by expressions.
  - The floor tile grid isn't centered in the room.
  - Tiles overlap the grout bed.
  - The script that built it wasn't saved, so it can't be rebuilt from code yet.
