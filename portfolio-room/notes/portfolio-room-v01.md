# Portfolio room v01: Rucci's Coffee Lab

Date: 2026-12-14

Interactive 3D portfolio: a stylized, coffee-themed diorama room built in Blender with baked lighting, shown in a three.js site. Content comes from the Astro portfolio (`C:\le\astro\portofolio`, deployed at https://drucci-88.github.io/portofolio/), read only.

## Files
- `blender/portfolio-room_v01_blender.py`: builds the whole room from code (bmesh primitives + flat colour materials), UV-unwraps everything into one atlas, bakes day and night lightmaps with Cycles (OptiX), exports the GLB. Run headless:
  - layout check: `blender -b -P portfolio-room_v01_blender.py -- build preview` (or `previewnight`) → `images/portfolio-room_v01_blender-preview-<mode>_<date>.png`
  - full: `blender -b -P portfolio-room_v01_blender.py -- build bake export save size=4096 samples=200` (~10 min on the RTX 3050)
  - options: `expday=1.0 expnight=1.4` exposure of the tone-mapped bakes (ACES fit in numpy).
- `blender/portfolio-room_v01.blend`: saved result (regenerate rather than hand-edit).
- `web/`: static site, no build step. `index.html`, `style.css`, `main.js`, `content.js` (all portfolio text), `assets/` (`room.glb`, `bake-day.jpg`, `bake-night.jpg`, `myphoto.jpeg`).

## Scene → site contract
- `Click_<Section>` empties group the clickable objects: Home = neon sign, About = photo frame on the desk, Projects = monitor + keyboard, Skills = bookshelf, Experience = corkboard, Contact = phone on the side table, Brew = coffee bar (easter egg: brews a shot, counts cups in localStorage).
- `Anim_*` empties are pivots animated in JS: chair swivel, cat breathing, plant sway, clock hands (real time), mug and espresso cup steam positions.
- `Screen`, `Photo`, `Sky` are not baked: the site draws a typing code editor, the photo, and a day/night sky with sun, clouds, stars, moon.
- Every baked mesh uses one ShaderMaterial that mixes the day and night lightmaps (`uMix`), plus a hover glow.

## Run locally
`npx http-server C:\le\3d\portfolio-room\web -p 8090 -c-1` then open http://localhost:8090 . Deep links: `#projects`, `#skills`, ...

## Ideas for v02
- Sound (cafe ambience, button clicks), toggle in the top bar.
- More readable details in the scene (job titles on the corkboard cards, book spines with skill names) via canvas textures.
- Compress the GLB (meshopt) and ship WebP/KTX2 lightmaps; a 2048 lightmap for phones.
- Deploy: GitHub Pages next to the current portfolio (ask first).
