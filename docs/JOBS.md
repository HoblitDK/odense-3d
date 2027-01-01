# Working on one part of the map

Coordinates: local metres, x east, n north (EPSG:25832 minus 587000 / 6139800). three.js uses x, y up, z = -n.
The whole area is in `tools/area.py`. Everything is made by `tools/build.py` from map data; nothing is drawn by hand in the browser.

**Quick loop** (run inside your own copy, never in E:/OdenseMapV2 itself):
- Build only your part: `ODM_AREA="x0,n0,x1,n1" ODM_JOBS=3 /e/OdenseMapV2/.venv/Scripts/python tools/build.py` (about 10 s for 300 x 300 m; the whole city is 4 minutes, do not do that in a job).
- Serve: `/e/OdenseMapV2/.venv/Scripts/python tools/serve.py PORT web` in the background, one port per job.
- Look: `ODM_PORT=PORT bash tools/look.sh out_prefix "x n h tx tn th" ...` (camera x,n and height above ground, then target). `tools/sheet.py prefix count cols` makes one contact sheet; look at the sheet, not at every picture.
- Night / rain: `tools/shot.py prefix "G.act.n();..." at=a`. Robot: `ODM_PORT=PORT bash tools/robot.sh outdir`.

**Landmark modules** `tools/lm_NAME.py` are found by themselves. See the notes at the end of `tools/landmarks.py` (CUSTOM, OPEN, SKIP, surf, terrain, extra).
Helpers: `bx`, `trim`, `beam`, `ring`, `lancet` in landmarks.py; `Mesh.add/quad/box/flat` in meshio.py; `Builder.wall/hero_wall/addwin/roof/canopy` in buildings.py (addwin gives real windows with glass that lights up at night); `P.put(kind,...)` in props.py for benches, lamps, trees, cars; `P.solid.append(polygon)` makes something solid.
Materials: names in `web/js/materials.js` (brick, plaster, concrete, cladding, wood, metal, glass, tile, slate, felt, copper, paint, granite, slab, setts ...). Names ending in `_w` have windows drawn by the shader and are for far copies.
A building function is called twice: hero=True (near, real openings) and hero=False (far copy: few triangles).

**Rules**
- Facts from OpenStreetMap tags and photos with a free licence on Wikimedia Commons (view for reference, do not put photos in the repo). No data or pictures from Google Maps. No accounts, logins or purchases. Anything guessed is marked ESTIMATED in the code.
- Do not copy logos or brand artwork; plain text names are fine.
- Triangles: a large landmark at most about 40,000 near and 1,500 far. Keep the picture at 1.5 - 2.5 million triangles.
- The robot must still pass: nothing solid on a path.
- Change only the files you own. Code style: dense, few comments, like the files around it. English comments.
- Commit in your own copy on branch `master`; do not push.
