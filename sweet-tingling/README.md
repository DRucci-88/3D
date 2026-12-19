# sweet-tingling

**Sweet Tingling Bedroom**: an interactive 3D bedroom made as a gift. "Sweet Tingling" is a nickname, short for *"Sweet Tingling Around My Heart, No Wonder What Would Become"*.

It's a dreamy blush-pink diorama (ethereal and natural: sheer curtains, a painted garden window, blossoms, fairy lights) full of her photos, poems and little notes. It's built the same way as `portfolio-room/` (Rucci's Coffee Lab): the room is modeled and light-baked in Blender, then shown with three.js and no build step.

Live: https://drucci-88.github.io/sweet-tingling/ (public, see Deploy below).

| Spot in the room | Section | What happens |
|---|---|---|
| Neon sign "Sweet Tingling" | Welcome | Intro + map of the room |
| Polaroids on fairy-light strings above the bed | Moments | Timeline of photobooth strips and selfies together (2023 to 2026) |
| Vintage suitcases + instant camera by the bed | Trips | Boarding pass per getaway, then a day-by-day journal: route, day stamps, instant-print photo strips, a postcard. One luggage tag per trip on the suitcase |
| Vanity mirror with bulbs | Mirror | Her best selfies cycle in the mirror; grid + "the mirror says" compliments |
| Ring light + phone on tripod | Photobooth | Live camera: 4-shot strip or polaroid, 4 frames, save/share (never uploaded) |
| Clothes rack + standing mirror | Lookbook | Outfit photos as a little fashion zine; the standing mirror cycles them |
| Arched window + curtain lights | Poems | 6 original poems; petals swirl on each new poem |
| Pink shell armchair at the tea table | Tea | She sits down (first-person, look around from the seat). Pour the tea: the teapot tips, today's blend is revealed; tea-talk question cards |
| Star jar on the nightstand | Reasons | 40 folded "paper stars" (reasons), remembered per device |
| Envelope on the pillow | Letter | The letter, signed "Rucci" |
| Music box (left nightstand) | (click) | Plays an original music-box waltz synthesized live with WebAudio |

Day/night follows her clock (night 18:00 to 06:00) and can be toggled.

## Layout

```
sweet-tingling/
  blender/   sweet-tingling_v01_blender.py (builds the whole room), sweet-tingling_v01.blend
  images/    Blender previews + site screenshots (git-ignored)
  notes/     sweet-tingling-v01.md (design notes, decisions, gotchas)
  web/       the site, and also its own git clone of DRucci-88/sweet-tingling (see web/README.md)
```

The photo archive it draws from is `C:\le\3d\SweetTingling\` (reorganized into `YYYY/YYYY-MM/`, with `manifest.csv` and `README.md`). It's git-ignored and never published.

## Run locally

```powershell
npx -y http-server C:\le\3d\sweet-tingling\web -p 8092 -c-1
```

Open http://localhost:8092 (needs internet for the three.js, Draco and font CDNs). The workspace's `.claude/launch.json` also has a `sweet-tingling` entry for the app's browser pane.

## Rebuild the room (Blender 5.3, headless)

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b -P C:\le\3d\sweet-tingling\blender\sweet-tingling_v01_blender.py -- build bake export save size=4096 samples=128 expday=0.95 expnight=1.35
```

That run takes about 5 minutes on the RTX 3050 (OptiX): roughly 2.5 minutes per 4K bake. `build preview` / `build previewnight` / `build previewseat` (view from the armchair) render quick check stills to `images/`. Objects follow a naming contract that `web/main.js` relies on (`Click_*`, `Anim_*`, `Pic_*`, `Mirror_*`, `Sheer_*`, `Glass_*`, `Sky`, `Bulb_*`, `Seat_Eye` / `Seat_Look`, `Tag_*`); see the script header. `build previewtrips` renders close-ups of the suitcases.

## Deploy

Published from the public repo https://github.com/DRucci-88/sweet-tingling to https://drucci-88.github.io/sweet-tingling/ by its Pages workflow. `web/` itself is the clone of that repo (its own `.git`): update = commit and push from `web/`. It's unencrypted by choice. In this 3D repo the photos, `content.js` and `photos.js` stay git-ignored so they aren't duplicated. Because of the nested `.git`, new files added in `web/` don't show in the 3D repo's `git status`. Making it private later needs a fresh GitHub repo, since the plain files stay in this one's history; `web/README.md` covers the vault tool.
