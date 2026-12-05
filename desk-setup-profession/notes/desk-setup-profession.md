# Desk setup by profession: Content Creator (v01)

A top-down flat-lay "photo" of a desk where the objects tell you the owner makes videos for a living.
Built entirely in Blender 5.3 (Cycles, OptiX on the RTX 3050), no FreeCAD step.

- Script: `blender/desk-setup-profession_v01_blender.py` (builds everything: meshes, materials, painted screen images, lights, camera, render, post)
- Blender file: `blender/desk-setup-profession_v01.blend` (written by the script)
- Render: `images/desk-setup-profession_v01_content-creator-topdown_2026-12-05.png` (3000x2000)

## Run
From a terminal, so the MCP-connected Blender stays free:

```
"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b -P desk-setup-profession_v01_blender.py -- build preview
"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b -P desk-setup-profession_v01_blender.py -- build final
```

`preview` = 960x640 at 96 samples, `mid` = 1800x1200 at 256, `final` = 3000x2000 at 1024 plus post (vignette + film grain).
Set `CC_SCRATCH` to put preview/raw files somewhere other than `blender/`.

## What's on the desk (the story)
- Laptop with an editing timeline (media bin, program monitor with a vlog frame and lower-third, video/B-roll/voice/SFX/music tracks, playhead), post-it "export 4K @ 60fps".
- Mirrorless camera with 35mm lens and strap, spare lens standing on its rear cap, lens cap.
- Wireless lav mic kit (two transmitters + receiver with level meter), USB podcast mic with cable.
- Storyboard sticky notes: 1 HOOK, 2 B-ROLL, 3 TALK, 4 CTA (sketched frames), plus an upload to-do note and a marker.
- Clapperboard ("VLOG #24, scene 04 take 2"), ring light (cropped at the corner).
- Phone showing a creator profile grid, mini tripod with phone clamp.
- SD cards (64/128/256GB) + card reader, two spare batteries, external SSD cabled to the laptop.
- Over-ear headphones, coffee in a stoneware mug on a saucer with spoon.
- Oak desk with a dark felt desk mat.

## Realism tricks
- 50mm lens at 1.47 m, f/4.5, 7-blade aperture, camera tilted under 1 degree (handheld feel).
- One window area light from the upper left + white bounce card on the right + dim sky world.
- Imperfections: dust specks and an old coffee-ring stain on the wood, lint on the felt, smudges on screens, curled sticky-note edges, jittered hand-drawn lines.
- AgX Medium High Contrast, exposure -0.6; compositor lens distortion with slight dispersion and soft bloom; numpy post for vignette and luminance grain.
- No brands: the camera says "FX-7 MkII", nothing else carries a logo.

## Ideas for v02
- Image-based wood / felt textures for even more detail.
- A plant shadow (gobo) falling across the desk, or a hand reaching into frame.
- Other professions with the same script structure (`build_all` swaps the props).

---

# Pharmacist (pharmacist v01)

- Script: `blender/desk-setup-profession_pharmacist_v01_blender.py`. It loads the content-creator script as a helper library (meshes, materials, notes, lights, camera, render, post), so keep both files together.
- Blender file: `blender/desk-setup-profession_pharmacist_v01.blend`
- Render: `images/desk-setup-profession_pharmacist_v01_topdown_2026-12-05.png` (3000x2000, 1024 samples, about 2 minutes)
- Run: `blender -b -P desk-setup-profession_pharmacist_v01_blender.py -- build final`

## What's on the desk
- A pill counting tray with a spatula, tablets counted off in fives, and the trough lid open
- Amber prescription vials: two standing (caps say "PUSH DOWN & TURN"), one open on its side with amoxicillin capsules spilling out, one closed (metformin)
- Blister packs (tablets and capsules, some already pushed out), a 7-day pill organizer with Tue/Wed open
- Prescriptions with handwritten Rx lines, red tick marks and a red "DISPENSED" stamp, plus a ballpoint pen
- A Pharmacotherapy drug handbook with index flags, a ribbon and a highlighter
- Generic medicine cartons (paracetamol, cetirizine, ibuprofen), a mortar with powder and a pestle
- A dosage calculator showing 0.375 mg/kg, an oral syringe with syrup, a dosing cup
- Reading glasses, a sticky note about a warfarin + aspirin interaction call, an ID badge ("APOTEKER / PHARMACIST") on a lanyard, coffee, and a small succulent

## Look
White quartz counter, cool window light (exposure -1.55), the same 50mm f/4.5 camera, vignette and grain as v01.
Thin clear plastics (blister domes, badge holder, glasses lenses) use a transparent+glossy "film" shader rather than refraction, which rendered them as dark chrome.

---

# Farmer Animal / livestock farmer (farmer-animal v01)

- Script: `blender/desk-setup-profession_farmer-animal_v01_blender.py`. It loads the pharmacist script, which loads the content-creator script, so keep all three together.
- Blender file: `blender/desk-setup-profession_farmer-animal_v01.blend`
- Render: `images/desk-setup-profession_farmer-animal_v01_topdown_2026-12-05.png` (3000x2000, 1024 samples, about 1.5 minutes)
- Run: `blender -b -P desk-setup-profession_farmer-animal_v01_blender.py -- build final`

## What's on the table
- Weathered barn-plank table with gaps, knots and dirt, with straw scattered over everything
- A pulp egg flat with 24 brown and white eggs (6 empty cells) and two loose eggs, plus hen feathers
- An open farm ledger: "EGG LOG - DEC 2026" (pen A/B counts, feed kg, notes) and "VACCINES & HERD" (ND-IB, Gumboro, fowl pox, cattle A-117 calving, shopping list), with a carpenter pencil
- Yellow cattle ear tags A-121 / A-122 / A-118 (one dirty) with their male buttons and a tag applicator
- ND-IB live vaccine vials and a 10 ml syringe with a capped needle
- A rubber feed pan full of layer pellets, spilled pellets and corn, and a "LAYER FEED 50 kg" burlap sack
- Orange baler twine, a straw hat, an enamel camp mug of coffee, a pocket knife and keys with a "TRACTOR" fob

## Look
Late-afternoon warm sun (sun lamp, 2.5 degree angle) plus soft sky and a dim window fill, exposure -0.7. Same camera, lens distortion, vignette and grain as the others.
I swapped work gloves for the feed sack: the modelled gloves looked like mannequin hands.

## farmer-animal v02 (photoreal pass)
After feedback that v01 was "not realistic enough".
- Script: `blender/desk-setup-profession_farmer-animal_v02_blender.py`. It loads the v01 farmer script and replaces the parts that read as CG. v01 is untouched.
- Render: `images/desk-setup-profession_farmer-animal_v02_topdown_2026-12-05.png` (3000x2000, 2048 samples)
- Changes:
  - Light: Blender's bundled `courtyard.exr` HDRI as the world, plus a low warm sun (1.2 degree angle) shining through a hidden leaf canopy, so dappled shade falls over the table.
  - Table: every plank is a real displaced mesh (grain grooves, cracks, chipped rounded edges), with a silver-grey weathered tone, lichen, knots, and rusty nails with rust bleed.
  - Feathers: built barb by barb from thousands of thin curves, with a fluffy afterfeather, gaps in the vane and a quill.
  - Straw: about 700 flattened, bent, tapered strands in clumps, in five shades.
  - Twine: a flat twisted ribbon in two strands, with a frayed tail.
  - Feed: a heaped pan of about 2200 pellets, plus feed dust.
  - Eggs: size variation, speckles, mottling and muck smudges.
  - Egg flat: grey recycled-pulp material.
  - Ledger: curved pages with a page block. The writing and rules are shrink-wrapped onto the paper, and there is a coffee ring.
  - The sack lettering is wrapped onto the sack, so it no longer casts a ghost shadow.
- A dog-eared page corner was tried and dropped, because the fold rendered as slivers.
