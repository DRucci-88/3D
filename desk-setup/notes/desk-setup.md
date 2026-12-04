# 03 Desk setup (coffee edition)

Model: desk-setup/freecad/desk-setup_v01.FCStd (doc "Desk_Setup"), built by desk-setup/freecad/desk-setup_v01.py.
Exports: desk-setup/images/desk-setup_v01_{hero,coffee-station,desk,isometric,top}_2026-11-15.png.

## Layout (mm, floor top Z=0, back wall at Y=room_d, left wall at X=0)
- Room 4200 x 3600, walls 2700, charcoal walls, dark plank floor, rust rug, walnut slat wall behind the desk, two exposed beams that carry the pendants.
- Desk: L-shape, 2100 x 800 main + 1100 x 600 return, 60 mm solid oak slab at 760, black steel legs and rails, plank seams, cable tray, leather mat. Copper coaster sits in a 6 mm recess cut into the top (Part::Cut), with a mug on it.
- Workstation: 34" 1800R curved ultrawide (cylinder-shell cut, arc width from Params) plus two portrait 27" monitors toed in 28 deg, all on one desk-clamp pole arm. Backlit keyboard (Draft array of keys over an amber glow plate), mouse, walnut studio speakers on iso pads toed in 20 deg, mic boom arm aimed at the seated mouth height, laptop on a stand on the return facing the chair, headphone stand.
- Chair: ergonomic mesh chair, 5-star base, reclined back, copper lumbar, headrest, armrests.
- Coffee station along the left wall: walnut credenza with copper handles and oak top, E61-style espresso machine with walnut sides and copper gauges/knobs/rail, grinder with smoked hopper of beans, knock box, tamper on mat, copper milk pitcher, wall mug rack with 5 hanging mugs, two bean shelves (7 jars in three roasts + 3 kraft bags), extruded copper COFFEE sign (Impact font).
- Wall shelves: books, copper moka pot, Chemex, gooseneck kettle, bean jars, espresso cup collection.
- Lighting: 5 Edison pendants (3 over the desk, 2 over the coffee bar), amber LED strips behind the monitors, under the desk, under shelves, credenza toe kick. Bulbs and strips use emissive materials.
- Plants: floor fig, snake plant, desk succulent, two trailing shelf plants, hanging pot.

## Parametric
- Params sheet holds all main sizes and every furniture position (desk_x, desk_w, chair_y, cs_y, uw_w, side_ang, lamp_z ...). Each furniture piece is an App::Part whose Placement and main dimensions are expressions.
- Checked: desk_w 2100 -> 2300, cs_y 1700 -> 1500, uw_w 810 -> 1000 recomputed without errors (desk, slat count 33 -> 36, monitors recentred, coffee station moved), then restored.
- Not live: the side-monitor arm rods and the mic arm direction are computed from Params at build time; small decor sits at fixed local offsets. Rerun the section (e.g. `g["build_workstation"]()`) after big monitor/desk changes.

## Notes and open points
- 887 objects, all primitives plus a few cuts, so it stays light. Full rebuild about a minute in the GUI.
- PNG export trick: after moving the camera call `v.redraw(); Gui.updateGui()` before `saveImage`, or the image comes out blank.
- Floor seams are drawn Shaded (no edge lines) so they don't show through the rug.
- Ideas for v02: cushioned/rounded chair shapes, cage shades on the pendants, a window, cable management details.
