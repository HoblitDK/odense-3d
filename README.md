# Odense 3D

Cycle through Odense, Denmark in a web browser: from Gartnerbyen in Bolbro to the cathedral and H.C. Andersens Hus.

**This is work in progress.** It is made from open data with Python and [Three.js](https://threejs.org/). No Google Maps data is used.

## Ride it
- Online: open the GitHub Pages link of this project.
- On Windows: download the project and double-click `start.bat`.
- Elsewhere: `python -m http.server 8377 --directory web`, then open `http://localhost:8377/`.

| Key | |
|---|---|
| 1 2 3 4 | bicycle, on foot, car, helicopter |
| W A S D or arrows | move and steer |
| E / Q | helicopter up / down |
| Shift / Space | faster / brake (jump on foot, up in the helicopter) |
| C, N, R | camera, time of day, rain |
| G, J | ride the route by itself, jump to another place |
| B, M, H | bell, sound, help |

## Estimated parts
Many roof heights, facade colours, windows and plants are estimated from age and use. [DECISIONS.md](DECISIONS.md) lists the sources and the estimates.

## Sources and licences
- Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. The data files in `web/data` are derived from it and are available under ODbL.
- Terrain: Danmarks Højdemodel, Klimadatastyrelsen, CC BY 4.0, through [Mapterhorn](https://mapterhorn.com/).
- Building age and materials: BBR data shown in FBB, Slots- og Kulturstyrelsen. Local plans: Plandata.dk.
- Textures and skies: [ambientCG](https://ambientcg.com/) and [Poly Haven](https://polyhaven.com/), CC0.
- Three.js: MIT.

## Build it again
`tools/build.py` makes `web/data` from the source files, which are not stored here. The `tools/fetch_*.py` scripts download most of them.
