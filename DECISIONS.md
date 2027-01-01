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
- Footprints are therefore mapped, not taken from plans. Floors come from the plans and are ESTIMATED: garden quarter 2-3, park quarter 2-5, city quarter 5-6, Trekløveren 7.
