# 04 Desk setup v02 (aesthetic pass)

Model: desk-setup/freecad/desk-setup_v02.FCStd (doc "Desk_Setup_v02"), built by desk-setup/freecad/desk-setup_v02.py.
v01 (desk-setup/freecad/desk-setup_v01.FCStd, desk-setup/freecad/desk-setup_v01.py) is unchanged.
Renders (1920x1080, 2x supersampled): desk-setup/images/desk-setup_v02_{hero,desk,screens,coffee-station,window,lounge,neon-pc,chair,isometric,top}_2026-11-15.png.

## What changed from v01
- Screens: generated content as emissive faces. Ultrawide = split VS Code style editor (activity bar, file tree, tabs, line numbers, indent guides, cursor line, minimap, terminal panel, status bar). Left = terminal with neofetch (pixel-art coffee cup) and git log graph. Right = GitHub contribution grid plus a PR diff with red/green rows. Laptop = htop.
- Desk: 75% keyboard (graphite alphas, bone mods, copper Esc/Enter, copper knob, RGB underglow, coiled aviator cable), sculpted mouse, rubber duck, stream deck, red audio interface with green halo knobs, phone on copper stand, notebook and pen, beans by the coaster, light bar, webcam, sticky notes, monitor cables, grommet, power strip, stitched mat, copper leg feet, steam over hot cups.
- Mic: broadcast mic in shock mount rings, pop filter on a gooseneck, twin boom with springs.
- Chair: rounded seat/pads (Part::Fillet), ribbed curved back (bone ribs on a graphite shell), tube legs and twin-wheel casters.
- Plants: real leaves as flattened ellipsoids. Fiddle-leaf fig, two-tone snake plant, echeveria rosettes, trailing pothos, hanging planter, windowsill cactus.
- Room: steel-framed window with a night city (lit windows, moon, stars), layered rug, framed topographic "coffee ring" print, blue neon `</>` with "brew. code. repeat.", reading nook (cognac armchair, side table with books and mug, arc floor lamp, round rug).
- PC tower: walnut slat front, glass side, RGB fans, AIO ring, RAM, GPU, PSU shroud, copper cables.
- Coffee bar: V60 on a scale with a lit display, French press, chalkboard menu, jar labels, gauge needles.
- Light: caged Edison pendants with glow halos, blue monitor backlight with a soft ellipse glow on the slats, amber strips.

## How to work with it
- Rebuild one section: `g={"AUTORUN":False}; exec(open(r"C:\le\3d\desk-setup\freecad\desk-setup_v02.py", encoding="utf-8-sig").read(), g); g["init"](); g["build_plants"](); g["save"]()`.
- Rebuilding `build_workstation` deletes the monitors, so run `build_screens` right after it.
- Renders: `g["render"]()` (or `g["render"](["hero"])`). It temporarily dims the default lights and adds warm and blue point lights, then restores them. View-only, not stored in the file.
- Params drive positions and main sizes as live expressions. Generated decor (screen content, leaves, keycaps, city, arm and mic geometry) is computed from Params at build time, so rerun its section after changing those Params.

## Notes
- 1490 objects. Full build is about 30 s in the GUI. Saving and rendering are fine.
- The default 3D view shows the scene with the default lights (brighter, flatter). The moody look comes from `render()`.
- Window view: the city is outside the left wall. A wall-coloured mask behind the wall line hides it past the open room front. Exterior views hide `Night_City`.
- Open ideas: a sound panel or bookshelf on the empty right side, cable sleeves under the desk, keycap legends.
