# Decisions

## Reference
- The video is "I Let 153 AI Agents Rebuild Copenhagen in 3D" (Three.js). Target: procedural, textured streets with kerbs, shopfronts, props and a cycling view. It is not photogrammetry.

## Coordinates, formats, style (fixed contract)
- EPSG:25832, metres. Local origin E 587000, N 6139800. Three.js: x = E-587000, y = height DVR90, z = -(N-6139800).
- Geometry is generated in Python (`tools/`) into GLB tiles of 128 m (`web/data/tiles`). Windows, trees and street furniture are instanced in the browser.
- Art style: realistic, neutral daylight, CC0 textures multiplied by a per-building tint.

## Data sources
| Need | Asked for | Used | Why |
|---|---|---|---|
| Terrain | Danmarks Højdemodel | DHM terrain 0.4 m through the open Mapterhorn tiles (CC BY 4.0, Klimadatastyrelsen, fetched by them 2025) | Dataforsyningen answers 401 without an account |
| Roof heights | DHM surface model | OpenStreetMap heights/levels/roof tags, then BBR floors, then rules by age and use. ESTIMATED | DHM surface needs an account |
| Buildings | GeoDanmark | OpenStreetMap footprints, extracted 2027-01-01 | GeoDanmark needs an account |
| Age, walls, roof, floors | BBR | The public BBR fields on kulturarv.dk (FBB) | No login needed. The page says it is no longer maintained, so new buildings are missing |
| Colours | Aerial/oblique photos | OSM colour tags, BBR material, free Commons photos for landmarks. Otherwise ESTIMATED | The aerial photo service needs an account |
| Streets, trees, shops | OpenStreetMap | OpenStreetMap (ODbL) | |
| Plans | 8-890, 8-903 | 8-811 (stage 1, 2017), 8-890 (stage 2, 2019), 8-903 (stage 3, 2019) from plandata.dk | |

Tokens that other public websites carry in their page source were seen and deliberately not used.

## Gartnerbyen
- Stage 1 is local plan 8-811 (adopted 2017-11-01, with supplement 1 from 2018-09-19).
- OSM already has every building, last edited between 2022 and 2026, and EDC describes the district as just fully developed. So no plots are shown as construction sites.
- Footprints are therefore mapped, not taken from plans. Floors come from the plans and are ESTIMATED: garden quarter 2-3, park quarter 2-5, city quarter 5-6, Trekløveren 6 (89 flats in three towers).

## Notes from the user during the work
- The video is the visual target. Its sections showing things that do not work (for example 3:36 to 3:48) are ignored.

## Estimates and rules
- The height survey shows the H.C. Andersen museum plot as a building site, so the terrain there is smoothed from its edges. ESTIMATED.
- Buildings without a known year take the year of their neighbours. Roof pitch, storey height, dormers, chimneys and window rhythm follow age and use. ESTIMATED.
- Planting beds, grasses and courtyard trees in Gartnerbyen that are not in OSM are ESTIMATED.
- Most free photo searches on Wikimedia Commons were refused for too many requests, so facade colours rely on tags and rules.
- All sounds are generated in the browser, so there are no sound files.
- The browser draws close tiles in full detail and distant ones as simple blocks. Quality drops by itself if the frame rate is low.

## Added 2027-01-01, after the first demo
- The map is public on the user's request: source on `main`, the playable site on `gh-pages`. Each tested version is republished to the same link.
- Brick: the colour tags in OpenStreetMap look too dark and red on a lit wall, so brick colours are mixed about one third towards light clay. ESTIMATED.
- Long frontages in the old core are split into single houses where the address points show several houses.
- Houses in the old quarter without a year are treated as about 1795, one or two storeys. ESTIMATED.
- The main shopping streets and a strip along the route get real window openings and shopfronts. Shop names come from OpenStreetMap; the fronts are ESTIMATED.
- The cathedral follows its measured parts in OpenStreetMap. The portal, belfry openings, niches and string courses are ESTIMATED.
- Paths that OpenStreetMap draws through a building become a gateway 3.3 m high. Height ESTIMATED.
- Night: light from every street lamp is baked into one map that lights walls, trees and ground.
- Building files: `tools/export_glb.py` writes three ordinary GLB files with textures and windows. Distant buildings outside the detailed areas have plain walls there, because their windows are drawn by the browser.
- To go faster, four jobs work at the same time, each in its own copy of the project, and the results are merged and tested before publishing. Allowed by the user.
- Besides cycling you can walk, drive a car and fly a helicopter (asked for by the user). The car starts on the nearest street and brakes by itself for people and traffic. The helicopter can land on roofs; roof heights come from the model itself. The helicopter has to land before you switch.
- Gartnerbyen: every plot in the map has a building, so there is no construction site. Storey counts come mostly from local plans 8-811, 8-890 and 8-903. Brick colours, windows, balconies and yard furniture are ESTIMATED.
- Trekloeveren: footprints and house numbers are mapped. Six storeys are supported by addresses in no. 2 and 4 and ESTIMATED in no. 6. Facades are ESTIMATED.
- Old town: individual facades, colours, dormers and shop displays are ESTIMATED; shop names and addresses are mapped.
- Beyond the detailed map lies a simple version of Odense, 7.2 x 5.1 km, for the view from the helicopter: mapped house outlines, roads, woods and water (OpenStreetMap) on measured terrain. House heights, colours, roof slopes and garden trees there are ESTIMATED. You can fly over it, but not land and get out.

## Larger area, asked for by the user on 2027-01-01
- The user outlined three joined rectangles on a picture. In local metres (east, north), good to about 30-50 m: west x -1910..30, n -780..890; centre and harbour x 30..1300, n -780..1860; south-west x -2460..440, n -2100..-780. About 10 km². All of it gets full detail. The picture is used only for the outline.
- Built in sections outwards from the cathedral and Gartnerbyen. Each section is published when it works.

### Larger area: how it is built (2027-01-01)
- The three rectangles on the owner's picture are one joined area (`tools/area.py`): every 128 m square they touch is built, 712 squares, 11.7 km2, no gaps between the parts. Checked: one shape, no holes.
- The city is loaded in squares: full detail within about 760 m of the player, dropped again about 1 km away, distant copies for the rest. Class map, windows and minimap are kept per square.
- Map data: OpenStreetMap for the larger box (the first version's file wins where both have an object), terrain 1 m from Danmarks Højdemodel, building register outlines for the whole area (details only exist for about 2,300 registered buildings; the rest take year and materials from tags and neighbours: ESTIMATED).
- Landmarks live in `tools/lm_*.py` and are found by themselves, see `docs/JOBS.md`.
- Ground that the map only calls industrial, commercial or retail gets green edges, parking fields and planting (`tools/yards.py`). Parking bays follow the mapped aisles. ESTIMATED.
- Forests get a leaf floor with undergrowth; larger buildings in grass get shrubs along the walls. ESTIMATED.
- Landmarks beyond the first version (station, Byens Bro, stadium, harbour, hospital, cemetery chapels): outlines and heights from the map and the terrain model, facades ESTIMATED because no free photos were used for most of them.
- Byens Bro: the stairs to the platforms cannot be cycled, and trains stop on both sides of it. Three pier footways in the harbour and the ways inside the hospital's parking house are closed to the player.
- Building files are now written per section (old town, Gartnerbyen, route, centre south, station, harbour, west, middle, south-west).

## Facts from pictures and the data map, asked for by the user on 2027-01-01
- Pictures are searched by street, district, park, sight, bridge, tunnel, car park, square and aerial view. Only facts are written down (colour, material, floors, roof, windows, paving, furniture, planting): `data/facades/*.json`, rules in `docs/FACADES.md`. No picture is copied into the map. Pictures with a free licence come from Wikimedia Commons; other web pages are only looked at. Nothing comes from Google Maps, Street View or Google Earth. People and number plates are never noted.
- Each entry carries its source. A house without an entry keeps its ESTIMATED look. Entries marked "medium" were read from far away or from one aerial view.
- Colours read from a picture are brightened before use (`facts.LIFT`), because the textures and the light of the map darken and saturate them. Judged by eye.
- An address point up to 14 m outside its house is given to the nearest house.
- Wikimedia limits how fast pictures may be fetched. The fetcher waits as long as the service asks.
- Gartnerbyen now follows the builder's own pictures for brick, floors, roof and balconies (`gartner.seen`). One house with several bricks changes tone about every 15 m. The set-back top floors of Duftrankevej 136-268 and Hibiscusvej 70-116 are drawn as full floors.
- Data map (O or "Datakort" in the helicopter, `tools/coverage.py`): "real data" counts outline 20, floors 15, roof 15, wall 15, front 15, year 10, colour 10 per house. "Detail" is the builder's own assessment of how finely the house is modelled. The two are kept apart.

## Light, after the methods of the Copenhagen map (2027-01-01)
Only the methods are used. No code, model or picture comes from that site.
- Sun shadows in four steps of 12, 45, 180 and 1,000 m, each with its own pace (`web/js/shadow.js`). Seen from the helicopter the first steps grow.
- Bounce light (`tools/bounce.py`, `data/light.glz`): for every 4 m and at four heights, how much sky is open and which colour the surroundings have. Houses, trees and ground come from the map's own data. The strength of the bounce is judged by eye.
- Reflections in water and puddles are searched in the last picture. They are off at the lower quality levels.
- Rooms behind the windows, curtains and goods, and detail by distance existed already.
- Textures that stay compressed on the graphics card wait until there are photo textures. Today's 30 small textures would gain little.
- Measured on the development PC: 4.6-5.9 ms per picture against 4.0-5.0 ms before.

## Measured houses, trees and streets (2027-01-01)
The user made a free Datafordeler login, so the sources first asked for are now used. The table under "Data sources" shows the first version.
- **Files:** GeoDanmark for the municipality (data of 2026-12-27) and the height model, surface and terrain at 0.4 m (delivery dated 2026-06-20). `tools/fetch_open.py` fetches them. The login lies outside the project.
- **Outlines** (`outlines.py`): every house has the GeoDanmark outline. The OpenStreetMap record is kept for name, use and address. Landmarks that are modelled by hand, and Gartnerbyen, keep their own outlines.
- **Roofs** (`roofs.py`): planes are fitted to the surface model inside each outline. Typical error is 3 cm. Where the fit is poor (about 1,200 buildings) the old rules are used: ESTIMATED.
- **Trees** (`realthings.py`): mapped trees plus crowns found in the surface model. The species is ESTIMATED except where OpenStreetMap has it. No trees are invented outside Gartnerbyen any more.
- **Lamp posts:** GeoDanmark masts. The lamp type is ESTIMATED.
- **Hedges and fences:** position from GeoDanmark, height from the surface model. Hedge or fence is decided by the thickness: ESTIMATED.
- **Road edges** (`kerbs.py`): the real edge on both sides every 2 m, where it is mapped (about 180 km). Other ways keep a standard width: ESTIMATED.
- **Gartnerbyen** keeps the model from plans and pictures, because it is newer than parts of the height survey.
- **Slanted photos** (Dataforsyningen): in use since the evening of 2027-01-01, see "Walls from slanted photos" below.

## Walls from slanted photos, new vehicles (2027-01-01, evening)
- The slanted photo service works now (the key needed access to "Skråfoto STAC API"); earlier notes that it refuses the key are out of date. 359 photos from March 2025 are lined up with the 2026 orthophoto to about 0.12 m (`data/oblique_cal.json`).
- `tools/walls.py` straightens every outer wall and stores numbers only: colour, rows of windows, doors. A wall is used only when it looks like a house front; otherwise the building rules decide (ESTIMATED). Walls in shade are read less often than walls in the sun. First used in the old streets around H.C. Andersens Hus.
- Walls follow the real height of the roof on their own side of the house. Houses of unknown or impossible building year with a steep roof among old houses are drawn as old.
- Cars, buses, trams and traffic are made in code (`web/js/vehicles.js`, `traffic.js`). Shapes and the colour mix are ESTIMATED; cars do not obey signals yet.
- People are 15 skinned models with motion capture from the Microsoft Rocketbox library (MIT licence, text in `web/folk/LICENSE.txt`), recoloured per person; bikes, prams, dogs and bags are made in code.
- Order of areas for the measured walls, decided by the owner: test street, station and harbour, Gartnerbyen, south-west, Bolbro and stadium, old town and centre.
- Versions are numbered from 1.0 (online 1 January 2027, 22:52). Each published version goes up by 0.1, is shown on the start screen and is listed in CHANGELOG.md.

## Version 1.1 (2 January 2027)
- Measured walls are used everywhere except on buildings with their own model. Those at the harbour take only the colour from the photos.
- Gartnerbyen keeps its own doors, balconies and terraces; only the windows come from the photos.
- Night got more light from the sky than is strictly real, so that streets without lamps can still be seen.
- The car park has its own short tour by car instead of a stop on the evening tour, which was already 4 minutes long.
- After each build: `tools/signs.py`, then `tools/sizes.py web web/data` (the loading screen's MB total), then the robot, then publish.
- Estimated: tree kinds without a source, tree squares, cabinets, wear in the asphalt, inner ramps and floor heights in the car park, tunnel interiors, deck thickness and river bed depth, and whether some signs are lit at night.

## Version 1.2
- Share links hold only place, direction, vehicle, hour and rain. The fault list is kept in localStorage and never leaves the browser by itself.

## Version 1.3

- A wall that faces the sun but is dark and bluish in the slanted photo lies in a shadow: it is treated as a wall in shade (`walls.data`). The sunny walls that remain decide the colour.
- Roof planes that dive under 2.15 m at the wall are turned about their top edge (`roofs.lifted`). A fit steeper than 61 degrees followed a wall or a tree and is dropped; the rules make the roof. ESTIMATED there.
- Measured trees are the tops of crowns, not trunks, so they can lie over the street. `Props.aside` moves things in a carriageway or on a path to the nearest edge (at most 4.6 m) or leaves them out. Traffic islands keep their trees: the ground there is not road.
- Small water in paving (3-220 m2) is a fountain with a raised rim. Rim and height are ESTIMATED.
- Cars, people and lamps in the street sources are right; the roads were not moved.
- A large roof that is level on more than 60 percent of its area ends at a wall: the steep planes along its edge come from measurements that mix roof and ground (`roofs.boxed`).
- Hand-made buildings in the centre: `lm_centre_a.py` (City Hall and three churches) and `lm_centre_b.py` (eight more). Shapes come from the height model, the slanted photos and free pictures that were only looked at. ESTIMATED: depth of niches and mouldings, court sides nobody has photographed, the theatre's gable relief, clock hands.
- Ships: all names, types, berths, routes and waiting times are ESTIMATED. Only one vessel at a time uses each stretch of water. The coaster appears and disappears far up the canal.
- Sport: which grounds are in use, how many play and the team colours are ESTIMATED; no club names. Archery stays empty.
- Pictures the user sends are only looked at, never copied or published.
- The AI testers wait until South-west, Bolbro and the old town are done (the user's choice).

## Version 1.4
- Pictures sent by the user (harbour bath, station building, car park) are only looked at. Shapes and places come from GeoDanmark, the height model, the slanted photos of 2025 and the photo of 2026.
- The painting on the silo is an own abstract design in the same spirit; the real artwork is not copied. ESTIMATED.
- Signal times, which junctions give way, and bus stop times are ESTIMATED from Danish rules, not from the real signal plans.
- Two houses in one place: the same house from both maps is kept once, and a house inside a larger one is cut out of it (`tools/outlines.py`).
- Painted arrows that could only be seen as blobs in the photo are drawn as standard arrows; where the direction is unknown, none is drawn.
- Every full build checks eight fixed rules (`tools/rules.py`). A broken rule is printed and written to `work/rules.json`.


## Version 1.5
- The height model shows the edge of the roof overhang, not the wall. Houses measured with eaves below 2.45 m get up to 0.55 m more wall, so doors and windows fit. ESTIMATED.
- A shed measured higher than 6 m is either a tree above it (left as a low shed) or a stair tower of the house beside it (gets that house's style).
- The road rule now looks at the whole asphalt surface. Things within 3.2 m of the kerb move out; measured trees further in keep their place in a bed, ESTIMATED; the rest is left out.
- Traffic islands and strips (`tools/islands.py`) are the faces between measured road edges (GeoDanmark Vejkant and Helle) that no lane follows. Grass, shrubs, asphalt or paving is read from the 2026 photo; the plants are ESTIMATED.
- A tree known only from the height model is left out on paving when its crown is narrower than 4.7 m, and within 1.7 m of a wall when narrower than 3.3 m. Trees on the official tree map always stay.
- The model is compared with the aerial photo from above with `work/cmp.py`. The photo is only looked at.


## Version 1.6
- Ground without a mapped surface (`tools/cover.py`): plants have a high ratio of infrared to red in the 2026 photo, asphalt and slabs a low one; bright hard ground is drawn as slabs. ESTIMATED under trees and in deep shade, where the old rule still decides.
- Old town yards are asphalt unless the photo shows a clear bed or paving of at least 60 m2. ESTIMATED.
- A building outline drawn twice is kept once; a roof with the tag parking gets bays and cars, ESTIMATED in number and place.
- Where the map gives too few floors for the measured height, floors are added with the same spacing. ESTIMATED.
- Hand-made houses can stand up to 3.5 m outside the map's outline. Their drawn walls at chest height also block the way.
- Beyond the distant city the land is invented fields. ESTIMATED.
- Cars that meet the visitor nose to nose wait, as in real traffic; the visitor has to back off.
- Compressed textures (KTX2) are left out. All textures are 9 MB of download; compressed they would save about 250 MB of graphics memory but about double the download, and the map already runs near 100 fps on the test machine.
- The ramp on Klostervej follows the line in the aerial photo; columns, sides and slope are ESTIMATED. Where the map puts a signal in the middle of a junction, each street gets its pole at the first free spot by the real kerb. ESTIMATED place.


## Version 1.8
- Who has which shop comes from a list researched in January 2027 (`data/facts/shops.json`, every entry with its source). Where several shops share a house, the split of the front is ESTIMATED. A shop whose sign was not seen in a picture carries its real name in letters that are ESTIMATED. Signs are drawn, never copied from photos or logo files. Nothing comes from Google Maps or Street View.
- Shop colours given in words ("grey-green render") are turned into a fixed colour. ESTIMATED shade.
- Filosofgangen: outlines and heights are measured; wire and post sizes, boulders, sluice gates, the shapes of the mural, doors and the ice cream sign are ESTIMATED from pictures.
- Spectators sit exactly on the seats of the stand models. How many come, and that there is a match every day and evening, is ESTIMATED. No spectators on phones, because there are no players either.
- A phone is recognised by its system; `?q=pc` and `?q=phone` choose by hand.
- From 1.9 every version is compared with the one before: 50 fixed pictures by day and night, a check for every fault reported, and a limit on loading time, speed and memory.
- Openings near the ground are lifted to the ground outside (`tools/fronts.py`, `tools/buildings.py`, `tools/homes.py`). Each shop has its own floor level on a slope. The height of a lifted door or sill is ESTIMATED from the terrain model, not measured on the house.
- Cloth is drawn from both sides, so a second sheet on the same spot is left out (`tools/meshio.py`).
- `tools/settle.py` runs after every build: what does not hang together with ground or house is removed, objects are set down on the surface below. Large roof letters are left alone.
- Bridges are measured with `tools/spans.py`. Result for 1.8: 23 of 176 ways have a step of more than 12 cm (25 cm on tracks), most of them where deck and ground meet. Repair is planned for 1.9 (`FAULTS.md`).

## Version 1.8.1 (2 January 2027)
- The new interface is published alone, ahead of 1.9. It uses the city data of 1.8 plus an address file.
- Only what exists is shown: kayak, tram driving, the festival and planned buildings come into the menus when they are built.
- "The clock as in Odense now" follows the time only. Live weather is planned for 3.0.
- The city map picture (`web/start/map.webp`) is drawn from the data of 1.8 and has to be drawn again when the city changes.
- A car that is sent to a place where cars may not go starts on the nearest street where it fits, up to about 80 m away for addresses on pedestrian streets.
- Icons: Lucide (ISC). Font: Overpass (OFL). Both licences are in `web/licenses`.
- NOT TESTED on a real iPhone, only in a browser set up as one.

## Version 1.9 (2 January 2027)
- Every bridge has a 3 m landing at both ends: the deck height runs into the ground there, so no corner of the road is pulled down to the street below.
- Foot bridges are as wide as their path (they were 6 m wider). Surface from the map, otherwise timber for paths. Timber railings are ESTIMATED. Boardwalks on dry land lie on the ground.
- The aerial photo of 2026 was searched again for blue cycle fields at signal junctions: only shadows, cars and roofs are blue. None are drawn. A press release of 2008 tells of blue cycle pockets, without places.
- Lamps: streets with more than about 45 m between known posts get extra ones. ESTIMATED.
- Light under trees: leaves let some sun through, so parks are no longer almost black.
- Addresses: Danmarks Adresseregister by way of OpenStreetMap. What is typed stays in the page.
- The ramp at Klostervej and the roof can be used by all vehicles; an extra level in the class map.
