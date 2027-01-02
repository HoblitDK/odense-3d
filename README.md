# Odense 3D

Cycle through Odense, Denmark in a web browser: 11.7 km² in one piece, from the harbour and the station to the cathedral, H.C. Andersens Hus, Gartnerbyen, the stadium and the hospital. You can also walk, drive or fly a helicopter.

**This is work in progress.** It is made from open data with Python and [Three.js](https://threejs.org/). No Google Maps data is used.

## Ride it
- Online: open the GitHub Pages link of this project.
- On a phone the map opens in a lighter version: fewer people and cars, no sport, smaller textures.
- On Windows: download the project and double-click `start.bat`.
- Elsewhere: `python -m http.server 8377 --directory web`, then open `http://localhost:8377/`.

| Key | |
|---|---|
| 1 2 3 4 | bicycle, on foot, car, helicopter |
| W A S D or arrows | move and steer |
| E / Q | helicopter up / down |
| Shift / Space | faster / brake (jump on foot, up in the helicopter; pause in a tour) |
| K, T, V, F | map and route, tours, time and weather, photo |
| C, R, M, U | camera, rain, sound, full screen |
| L, X, O, H, N | copy a link to the spot, report a fault, data map, help, news |
| B, Esc | bell or horn, close |

## Measured, estimated and missing
**Measured:** outlines, road edges, traffic islands, roofs and terrain (GeoDanmark and the Danish height model), trees on the official map, and windows, doors and wall colours on more than 10,000 houses (slanted aerial photos from 2025).

**Estimated:**
- The lettering of shops whose sign no picture shows, and how a shared front is divided (who has which shop is researched, January 2027)
- How many spectators come to the stadium, and when there is a match
- Windows and doors on walls no photo shows, and shop goods and interiors everywhere
- Kinds of trees and plants, and cars in the bays
- Ground under trees and in deep shade
- Parts of Gartnerbyen that are built from the local plans, because they are newer than the photos
- The painted silo by the harbour bath (own design), and the fields beyond the distant city

**Missing or unfinished:**
- Driving up the curved ramp to the roof car park on Klostervej (it can only be seen)
- Signal lights at 13 small crossings
- Blue cycle crossings, and cycling on the stairs of Byens Bro
- A few paths that are blocked by a house or a fence in the map
- The distant city outside the 11.7 km² is simple boxes and has no traffic
- Cars can meet nose to nose with you and wait until you back off

[DECISIONS.md](DECISIONS.md) lists the sources and every estimate.

## Sources and licences
- Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. The data files in `web/data` are derived from it and are available under ODbL.
- Terrain: Danmarks Højdemodel, Klimadatastyrelsen, CC BY 4.0, through [Mapterhorn](https://mapterhorn.com/).
- Building age and materials: BBR data shown in FBB, Slots- og Kulturstyrelsen. Local plans: Plandata.dk.
- Textures and skies: [ambientCG](https://ambientcg.com/) and [Poly Haven](https://polyhaven.com/), CC0.
- Facts about real facades and streets: pictures on Wikimedia Commons and other pages, listed with author and licence in [web/pictures.html](web/pictures.html). No picture is copied into the map.
- Three.js: MIT.

## Build it again
`tools/build.py` makes `web/data` from the source files, which are not stored here. The `tools/fetch_*.py` scripts download most of them.
