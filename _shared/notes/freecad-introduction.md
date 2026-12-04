# FreeCAD × Claude — Introduction Notes

> My notes from getting started with FreeCAD + Claude for designing my kost (boarding house).
> Background: backend engineer, no architecture / civil engineering background.
> Compiled: November 2026

---

## 0. The goal

- Build a **kost-kostan** on my own land as passive income for retirement.
- Design it myself first (sketch → 3D model → render), then hand it to a licensed architect / structural engineer for final drawings and the **PBG** permit.
- Tool chosen: **FreeCAD** (free, open source, runs on Windows and Ubuntu, scriptable in Python), connected to **Claude** via MCP.

---

## 1. Tool landscape: what can connect to Claude?

Claude connects to desktop apps through **MCP (Model Context Protocol)** servers.

| App | Claude integration | Notes |
|---|---|---|
| **FreeCAD** ✅ (chosen) | Several community MCP servers (e.g. `neka-nat/freecad-mcp`) | Free, Windows + Linux, has a BIM workbench |
| SketchUp | Community MCP servers | Easy for massing, Windows/Mac only, paid |
| Revit / AutoCAD / ArchiCAD | MCP servers exist | Professional, expensive licenses |
| Floorplanner, Planner 5D, Floor Plan Creator | None | Quick 2D/3D concept plans only |

**Recommended overall workflow**
1. Concept / layout with Claude (chat).
2. 3D model in FreeCAD (Claude helps via MCP).
3. Final drawings + structural design by a licensed architect/engineer → PBG permit.

---

## 2. Basic concepts

### What is CAD?
**Computer-Aided Design**: software for *precise* technical drawings and models. A wall isn't "about 4 m"; it's exactly 4000 mm × 150 mm.

FreeCAD is **parametric**: objects are defined by parameters (like variables). Change a room width and everything depending on it updates, like a dependency graph.

### What is BIM? Is FreeCAD BIM a plugin?
- **BIM = Building Information Modeling.** Objects are *building elements* with properties (material, thickness, height, which storey, openings), not just lines. It's a 3D model plus a database.
- In FreeCAD, BIM is a **workbench** (built-in module). Since FreeCAD 1.0 it's included by default (merged with the old Arch workbench), so there's nothing to install.
- Current stable version: **FreeCAD 1.1** (released March 2026).

### Can FreeCAD render nice photos and animations?
Only partly. The viewport is for working, not beauty. The **Render workbench** (Addon Manager) can make decent stills, but for textures, lighting, and animation → **Blender**.

### Why FreeCAD and not just Blender?

| | FreeCAD (BIM) | Blender |
|---|---|---|
| Purpose | Engineering: what gets **built** | Visuals: what it **looks like** |
| Precision | Exact, parametric | Not its focus |
| Knows "wall", "door" | Yes | No, just geometry |
| Floor plans / technical drawings | Yes (TechDraw) | Not really |
| Rendering / animation | Basic | Industry-class |

➡️ They're two stages, not competitors: **design in FreeCAD → export → render in Blender** (like backend → frontend).

---

## 3. Do I need civil engineering knowledge?

**No, but learn the basics.**

**Learn myself:**
- Minimum room sizes, natural light, ventilation
- Corridor and stair dimensions
- Structural vocabulary: *pondasi, sloof, kolom, balok, ring balk, plat lantai*
- Rough column spacing

**Leave to professionals:**
- Structural calculations (foundation, rebar, column sizes for 2–3 floors)
- Official drawings for the **PBG** permit

Mindset: I'm the **product owner + solution architect**; the structural engineer is the **security auditor** who signs off before go-live.

---

## 4. Is Feng Shui "real"?

- **As science** (chi/energy affecting luck): no scientific evidence.
- **As design habits**: many rules are good architecture: natural light, airflow, clear entrance, no direct front-to-back door line, avoid dark narrow corridors.
- **As a business factor**: relevant. If tenants or buyers care (or about Javanese *arah hadap rumah*), it can affect occupancy. Treat it as a **market requirement**.

➡️ Design for light, ventilation, and circulation first; adjust cheap details (e.g. entrance orientation) for local beliefs.

---

## 5. Setup: FreeCAD + Claude via MCP

Using **`neka-nat/freecad-mcp`** ✅ (done, working, addon v0.1.31).

1. Install **FreeCAD 1.1** from freecad.org/downloads.
2. Install **uv** (astral.sh/uv).
3. Clone the repo and copy `addon/FreeCADMCP` into FreeCAD's `Mod` folder.
   - Find the right folder: in FreeCAD's Python console run `App.getUserAppDataDir()`.
4. Restart FreeCAD → switch to the **MCP Addon** workbench → click **Start RPC Server**.
5. Claude Desktop config (`%APPDATA%\Claude\claude_desktop_config.json`):
   ```json
   {
     "mcpServers": {
       "freecad": {
         "command": "uvx",
         "args": ["freecad-mcp"]
       }
     }
   }
   ```
   - Add `"--only-text-feedback"` to `args` to save tokens (no screenshots).
   - For Claude Code: `claude mcp add freecad -- uvx freecad-mcp`

⚠️ The MCP lets Claude **run Python inside FreeCAD**. Save often and keep versioned copies (Git works).

### Available MCP tools (≈17)
create/edit/delete objects, `execute_code` (run Python), `get_view` (screenshot), list documents, insert parts from the FreeCAD library, run FEM (structural) analysis, etc.

---

## 6. How Claude works with FreeCAD

1. **Claude writes Python code** (objects, sizes, colors, camera angle).
2. **FreeCAD executes and draws it** in its 3D viewport on my PC.
3. **The MCP addon captures a screenshot** of the view and sends it back.
4. **Claude checks the result** in two ways:
   - **Visual check** (screenshot): wrong placement, hidden views, colors. Low-res, can't measure.
   - **Data check** (query the model): exact dimensions, object counts, areas, overlaps. Precise.

Analogy: screenshot = quick UI look; data query = unit test.

---

## 7. Python inside FreeCAD (for a programmer)

### Architecture
- Core in **C++** (geometry kernel OpenCASCADE, documents, recompute engine) + embedded **CPython**.
- Much of FreeCAD (including BIM and Draft) is written in Python.
- `FreeCAD` (`App`) = **data layer**, works headless (`FreeCADCmd`).
- `FreeCADGui` (`Gui`) = **presentation layer**. Each object has `obj` (data) and `obj.ViewObject` (color, visibility).

### Is the model a Python script? Not exactly.
- GUI clicks **send Python commands** that change the model's **state**.
- The file stores the **state**, not the command history (like a database, not event sourcing).
- See commands live: **View → Panels → Python console** + enable **"Show script commands in Python console"** in Preferences.
- **Macro → Macro recording** saves commands as `.FCMacro` (optional).

### Objects and properties
```python
import FreeCAD as App
doc = App.newDocument("KostTest")

slab = doc.addObject("Part::Box", "Slab")
slab.Length = 4000      # mm
slab.Width  = 3000
slab.Height = 120
slab.Placement.Base = App.Vector(0, 0, -120)
doc.recompute()

slab.TypeId                          # 'Part::Box'
slab.PropertiesList                  # list of properties
slab.getTypeIdOfProperty("Length")   # 'App::PropertyLength'
slab.Shape.Volume                    # computed geometry
```
- Properties are **typed fields with units**, not plain attributes.
- `Placement` = position + rotation.
- `Shape` = **computed output** geometry (like a materialized view).

### Links = foreign keys → dependency graph (DAG)
```python
import Draft, Arch
line = Draft.make_line(App.Vector(0,0,0), App.Vector(4000,0,0))
wall = Arch.makeWall(line, width=150, height=3000)
doc.recompute()

wall.Base     # -> Line  (the "foreign key")
line.InList   # who depends on line -> [wall]
wall.OutList  # what wall depends on -> [line]

line.End = App.Vector(5000,0,0); doc.recompute()   # wall grows automatically
```
- **Dependency links** (`PropertyLink`): geometry computed from another object.
- **Containment** (`Group`): Wall belongs to Level → Building → Site (like `parent_id`).
- ⚠️ In BIM, a "Floor"/**Level** is a **storey container**, not the floor slab. The physical slab is a Structure/Slab object.
- `recompute()` rebuilds dirty nodes in topological order (like `make`). Cycles are not allowed.

### Expressions + Spreadsheet = central config
```python
wall.setExpression("Height", "Params.wall_h")
```
Keep main dimensions in a **Spreadsheet** (`room_w`, `tile`, `wall_t`…). Change one cell and the whole design updates.

### Custom object types (scripted objects)
`Part::FeaturePython` + a Python class with an `execute(obj)` hook. This is how the BIM Wall itself is implemented.

### The `.FCStd` file
A **ZIP**: `Document.xml` (objects + properties), `*.brp` (geometry cache), `GuiDocument.xml` (colors, camera).
⚠️ Opening untrusted `.FCStd` files or macros can run Python code.

### Cheat sheet

| FreeCAD | Backend analogy |
|---|---|
| Document | Database / ORM session |
| DocumentObject | Entity / model instance |
| `TypeId` | Table / class name |
| Property | Typed column with units |
| `PropertyLink`, `InList`/`OutList` | Foreign key / reverse relation |
| `Group` | `parent_id` containment |
| `Shape` | Computed column / materialized view |
| `recompute()` | DAG rebuild (like `make`) |
| Spreadsheet + Expressions | Formulas / central config |
| `FeaturePython` + `execute()` | Custom model class with lifecycle hook |
| ViewProvider | Presentation / frontend |
| `.FCStd` | Zipped XML dump + geometry cache |
| `FreeCADCmd` | Headless CLI for automation / CI |

---

## 8. Chat vs Claude Code (Claude Desktop on Windows)

Same model, different environment.

- **Chat**: thinking, learning, planning, explanations, research, documents. Remembers context across chats.
- **Claude Code**: working in a folder: edit many files, run commands (`git`, `npm`, `docker`, `FreeCADCmd`), fix-and-retry loops.

Rule: **want an answer → Chat; want something done in files → Claude Code.**
For the kost: learn in Chat first → move to Claude Code once I have a project folder with scripts.

---

## 9. Learning curve estimate

| Milestone | Time |
|---|---|
| Install + MCP setup, Claude builds something | 1 evening ✅ done |
| Understand and edit what Claude made by hand | 1–2 weeks casual practice |
| Model a full kost with Claude as assistant | ~1–2 months of weekends |
| Good renders in Blender | + a few weeks |

Claude is best at **repetitive bulk work** (laying hundreds of tiles, copying identical rooms, column grids). Small precise tweaks are often faster by hand.

### Suggested 4-week path
1. **Week 1**: Sketcher + BIM basics (walls, door, window).
2. **Week 2**: one kost room module (e.g. 3×4 m + bathroom), duplicate into a row.
3. **Week 3**: corridor, stairs, slabs, roof.
4. **Week 4**: materials, render, 2D plan sheets (TechDraw) for the architect.

---

## 10. First exercise ✅: `kost-room-test`

Claude built a cutaway room via MCP (52 objects):
- **Structure**: 12 cm concrete slab; 15 cm plaster walls cut at 1 m; 90 cm doorway.
- **Floor finish**: 35 tiles, 60×60 cm, cream/stone checkerboard, 3 mm grout lines on a grout bed; walnut skirting (8 cm); dark stone threshold.
- **Params** spreadsheet: `wall_h` and `skirting_h` drive the walls and skirting via expressions.

**Try next:**
1. In **Params**, change `wall_h` 1000 → 3000, press **Ctrl+R**, and watch the walls grow.
2. Click a tile and inspect Length / Width / Height / Placement in the Property panel.
3. Fix the layout: the right column of tiles is cut to 38 cm (grid starts at the left wall). Real tilers center the grid or start from the doorway. Good first edit to make myself.
4. ~~**File → Save As** into this folder.~~ ✅ Saved as `exercises/freecad/kost-room-test_v01.FCStd` (originally `Kost_Room_Test.FCStd`)

---

## Useful links
- FreeCAD download: https://www.freecad.org/downloads.php
- FreeCAD 1.1 release notes: https://wiki.freecad.org/Release_notes_1.1
- BIM Workbench docs: https://wiki.freecad.org/BIM_Workbench
- FreeCAD Python scripting basics: https://wiki.freecad.org/Python_scripting_tutorial
- freecad-mcp (neka-nat): https://github.com/neka-nat/freecad-mcp
- uv: https://docs.astral.sh/uv/
