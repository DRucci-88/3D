# Sweet Tingling's Room v01 (2026-12-17)

A gift site: an interactive 3D bedroom for "Sweet Tingling" (the user's girlfriend), in the spirit of the Coffee Lab portfolio. Brief from the user: pink is required; ethereal and natural; she's girly, loves (good) selfies and stylish clothes; the room is full of her photos plus poems and words that fit the theme.

## Concept

- **Mood**: blush pink, cream and sage, with lavender at night. The room is soft and glowing, never neon-garish; the only true neon is the name sign.
- **Story**: each object in the room is a door into one memory type, mapped to what she loves. The Mirror and Photobooth are for selfies, the Lookbook for clothes, the Moments for the two of them together, and the Poems, Reasons and Letter carry the words.
- **Night mode** is the "wow" moment, as in the Coffee Lab: fairy lights, the warm vanity bulbs, a glowing neon heart, stars and fireflies in the painted window.

## How it's built (backend analogies)

- **Blender script = schema + seed data.** `sweet-tingling_v01_blender.py` builds all ~990 meshes from code (bmesh helpers: box, cylinder, tube with parallel transport, hearts, stars, scallops). There's no hand modeling, so a change means editing the script and re-running it.
- **Baking = precomputed cache.** Cycles bakes COMBINED lighting for day and night into one 4K atlas each (joined duplicate = minutes, not hours). Tone mapping is ACES-ish in numpy and saved as JPEG; half-size copies go to phones.
- **Naming contract = API contract.** The JS finds behavior by object name prefix (`Click_` sections, `Anim_` pivots, `Pic_` photo planes, `Mirror_`, `Sheer_`, `Glass_`, `Sky`, `Bulb_`/`VBulb_`). Those special objects are excluded from the bake and get live shaders.
- **Draw-call batching = query batching.** After computing hotspot anchors, baked meshes are merged per (animated pivot, section) with `mergeGeometries`: the whole scene renders in 53 draw calls (226k triangles), about 15 of them for the ~990 baked meshes.
- **Vault = encrypted blob storage.** Photos and both text modules are AES-GCM sealed for public hosting and decrypted client-side after the secret word.

## Photo archive (C:\le\3d\SweetTingling)

- 433 files reorganized into `YYYY/YYYY-MM/YYYY-MM-DD_HHMMSS[_source].ext`. Nothing was deleted: 3 exact duplicates went to `_duplicates/`. `manifest.csv` maps every new path to its original name plus sha1, and the archive's README has an undo one-liner.
- Dates come from EXIF, else the filename, else the file time. The Canon `_3600` camera clock was wrong, so filename dates are used.
- 92 photos carry GPS in EXIF. Web copies are re-encoded without EXIF.
- Picks (49 unique) are listed in `web/tools/photo_picks.json`: 19 selfies (mirror), 10 outfits (lookbook), 20 together moments, and 3D slots. Skipped: sideways WhatsApp shots, unflattering or third-party shots, and anything showing her real name or tickets.

## Site details worth remembering

- Camera views are per-section `{dir, dist, ty}` in `main.js` (`VIEWS`). On desktop the object sits left of the side panel; on phones it sits in the band between the top bar and the 56vh bottom sheet (shift 0.12 x dist). The home distance is computed from the aspect ratio so the room always fits the width.
- Photo planes compute their aspect from UV-vs-position spans and use cover-fit UVs (crop bias 0.3 on the long axis, so portraits keep faces in frame).
- Mirrors crossfade every 5 to 6 s; opening a photo in the lightbox puts it on the matching mirror.
- The music box is an original waltz (48 beats, bell partials at 1, 2, 3.01 and 4.17x, feedback delay). There are no audio files.
- Photobooth: getUserMedia stays local. Frames are mirrored (selfie view), then the strip or polaroid is composed on canvas and saved or shared through Web Share when available.

## Tea for Two (added 2026-12-17, same day)

- The user asked for "one interactivity that will sit in the chair looking at the round tea table" and said the neon was too bright.
- **Armchair**: a scallop-shell chair (9 velvet ribs fanned around the seat, gold splayed legs, bow, lilac pillow) at 0.88 m from the table, front-right of it. It sits off the home camera's line to the table so the tea set stays visible from the home view. Facing the table, the seated view looks across the tea set toward the vanity mirror, garden window and standing mirror, so her photos are in the shot.
- **Seat_Eye / Seat_Look** empties in the GLB define the seated camera, so Blender stays the source of truth. `previewseat` renders that view for checking.
- **Seated camera**: FOV tweens from 30 to 62 (70 in portrait). OrbitControls orbits a target 12 cm in front of the eyes, which feels like turning your head: rotateSpeed -0.45 gives a grab feel, there's no zoom, and turning allows 1.3 rad toward the bed and 0.5 rad toward the open front. `stand()` puts the target back 1.8 m ahead and restores the defaults before any other tween.
- **Pour**: `Anim_Teapot` is a pivot at the foot of the spout, and the spout is aimed at her cup (`Tea_1`, nearest the chair). JS tilts it about the horizontal axis across the spout (found from the spout's highest vertex) and draws a droplet arc into the cup. "Today's blend" is picked by date, and her cup's steam grows after the pour. The teapot can also be clicked in 3D.
- **Steam**: point sprites were invisible on the white table. Two curly wisps per cup on a camera-facing quad (white core plus a faint pink-grey halo) read well.
- **Neon**: emission was 8 (tone-mapped to white). It's now 2.4 for the text, 2.6 for the heart and 2.6 for the subline, with day x0.85 and night x1.35. The NeonGlow light went from 60/8 to 34/4, and the JS halo sprite from 0.42/0.12 to 0.2/0.035. The Welcome view also moved back (dist 5.4, panel offset 0.17) so the whole sign fits.

## Trips (added 2026-12-19)

- Source: `SweetTingling/banyuwangi/` (266 photos, mostly iPhone HEIC, 24 to 30 Nov 2025, one folder per place). The EXIF times gave the day-by-day story. All 233 distinct photos are in (the user asked for as many as possible): 33 burst near-duplicates were dropped by a 256-bit dHash (distance <= 32 within 20 s, sharpest frame kept), and none of the rest were failed shots. 39 carry captions; those are each stop's featured prints (at least 6 show), the rest sit behind a "+ N more photos" button and only load when expanded.
- **Data model** (like a table with two foreign keys): each trip photo in `photo_picks.json` `trips` carries `trip` + `stop`; `content.js` `TRIPS.list` holds the narrative (days, stops with the same keys, postcard). A new trip is data only, no Blender work.
- **Room**: `Click_Trips` on the right side of the room by the bed: a dusty-rose case with leather straps, a cream case on top, a lilac instant camera, two instant prints (`Pic_T01`/`Pic_T02` slots), a straw sun hat, a starfish. Built with no `random()` calls and after everything else, so the rest of the room is unchanged.
- **Luggage tags**: `Tag_0..2` (not baked) hang from the big case handle. `main.js` draws one canvas label per trip (newest on `Tag_0`, "TRIP N° 01", the place name in script) and hides unused tags and their strings.
- **Vilo pre-wedding (added 2026-12-19)**: `SweetTingling/vilo-prewed/` (75 photos: rings on 5 Jul 2026, the shoot on 20 Jul 2026). 69 kept (6 burst duplicates dropped), 30 captioned. Stops follow the shoot: rings, lakeside, the little house (down on one knee), looking at the white "future home", dancing under the tree, the red string, under one umbrella, face to face on the grass, veil/shoes/lilies, golden hour. The photographer's film edit had no EXIF date, so `photo_picks.json` accepts a `"date"` per photo.
- **Per-trip options** in `TRIPS.list`: `via` (icon on the pass), `passNote` (stub text), `theme: "wedding"` (ivory and red pass, red stamps, the route drawn as a solid red string), `tag.heart`. Trips of 1 to 2 days get a stop-by-stop zigzag route instead of a day route.
- **Panel**: boarding pass per trip (newest selected) and a journal: dotted route with day dots, a passport-style stamp per day, instant-print strips per stop (lightbox opens just that trip's photos via `trip:<key>`), and a flip postcard.

## Gotchas found while testing

- **Hidden browser pane throttles `requestAnimationFrame` and timers.** The loader eased per frame, so it crawled (8 s) even though all assets had loaded in 0.5 s. Fix: time-based easing (`1 - exp(-dt*k)`) and no `setTimeout` in the intro.
- Navigating to the same URL with a different hash doesn't reload the page; add a query string to force it.
- The section anchor is the bounding-box center, which can sit low (the window section includes the window seat). Use `ty` to lift the look-at point.
- Mobile needs its own camera rule: a side-panel offset would push objects under the bottom sheet.
- OrbitControls.update() clamps the camera to min/max distance and angles even when `enabled` is false. Tweens therefore call `camera.lookAt` themselves and skip `controls.update()`, or the seated limits would yank the camera mid-flight.
- Two top-level `let stream` declarations (photobooth camera vs tea stream) broke the whole module. `node --check` on a `.mjs` copy catches that fast.

## Open / next

- Bake exposures look right in the browser (expday 0.95, expnight 1.35). Night floor is a touch bright but cozy.
- Possible v02: animated curtain tie-backs, an anniversary counter, more poems, a "wardrobe" that changes the rack garments by season.
- Deployed 2026-12-17 from the public repo DRucci-88/sweet-tingling (`web/` is its clone with its own `.git`; Pages via its Actions workflow) to https://drucci-88.github.io/sweet-tingling/. **Unencrypted by the user's choice**: the vault and lock screen stay available (`tools/vault.mjs --out`) but aren't used.
