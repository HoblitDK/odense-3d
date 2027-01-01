# Reading real facades from pictures

Goal: one entry per house number that a picture really shows, in `data/facades/<group>.json` (a JSON list). Only facts are written down. No picture is copied into the map or the repository.

Allowed: free pictures from Wikimedia Commons (`data/raw/commons/index.json`, copies in `data/raw/commons/img/<n>.jpg`), and web pages that show the building (only to look at). Never Google Maps or Street View. No logins. Do not hammer a site; stop at a 429 or a block.

Houses in the model: `data/raw/targets.json`, per street: `id`, `no` (house numbers), `at` [east, north] in local metres, style, floors, wall, colour, roof. Local metres = EPSG:25832 minus (587000, 6139800).

Entry:
```
{"adr": "Vestergade 12" or ["Vestergade 12","Vestergade 14"], "osm": building id (only if it has no house number),
 "wall": "plaster|brick|timber|concrete|cladding|wood", "wc": [r,g,b],        wall colour as it would look in neutral daylight
 "floors": full floors without the attic, "roof": "gabled|hipped|half-hipped|mansard|flat", "rm": "tile|slate|felt|copper|metalroof", "rc": [r,g,b],
 "win": [r,g,b] window frame colour, "light": [r,g,b] colour of the trim round the windows,
 "year": only if a source states it,
 "rust": grooved ground floor, "quoin": corner stones, "dent": heavy cornice, "ped": small gables over windows, "kvist": dormers or a street gable on the roof,
 "beam": [r,g,b] colour of the timber frame, "front": short note on ground floor, shop front, doors,
 "source": page address, "by": photographer, "lic": licence, "conf": "high|medium"}
```
Leave a field out when the picture does not show it. Leave the house out when you cannot tell which house it is; house numbers on the picture, file names, descriptions, shop signs, coordinates and neighbours decide. Old pictures (before about 2005) only count for houses that still stand unchanged.

Also write `data/facades/searched_<group>.txt`: one street name per line, only for streets where you went through all pictures and also searched the web.

# Everything else in the picture

The user wants all of the picture used, not just the houses. Go through paving, kerbs, cycle lanes, road markings, signs, lamps, benches, bike racks, bollards, bins, trees and planting, flower pots, fences and walls, bus stops, art, outdoor seating, flags and awnings. Write `data/facades/street_<group>.json`, a JSON list:
```
{"street": "Vestergade", "what": "paving|kerb|cyclelane|lamp|bench|rack|bollard|bin|tree|plant|pot|fence|sign|art|seating|awning|flag|other",
 "at": [east, north] of the item, or "from"/"to": [east, north] for something that runs along the street,
 "value": short machine-like description: paving "setts|cobble|slab|asphalt|brick" with "col": [r,g,b]; lamp "wall|hanging|post_old|post_modern"; tree "round|narrow|weeping" with "h": metres; and so on,
 "n": how many, "note": free text, "date": year of the picture, "source": page, "lic": licence, "conf": "high|medium"}
```
Work out the position from the houses next to it (`at` in targets.json), good to about 3 m. Pictures from 2018 and later count for furniture and planting; older ones only for things that last (paving, statues, walls). Never describe people or number plates.

Search by district as well as by street ("Odense" + Bolbro, Gartnerbyen, Skibhuskvarteret, the harbour, the station area, Ejbygade, the stadium, Højstrup, Munke Mose, Kongens Have, Assistens Kirkegård and so on). A picture that shows an area without an address only counts for a building when the place itself is recognised.

Parks and green areas are searched by name too (list: `data/raw/green.json`). Write `street_<group>.json` entries for paths, lawns, flower beds, kinds of trees, water edges, bridges, playgrounds, statues and benches; use the park's name as "street".

Sights are searched by name (`data/raw/sights.json`): the cathedral, H.C. Andersens Hus and the childhood home, City Hall, museums, churches, statues and sculptures. Modern buildings and artworks can be protected themselves: describe shape, size, material and colour, and never copy a picture of them.

Also searched: bridges, tunnels, car parks, underground car parks (entrances, ramps) and aerial pictures from drones and planes. Aerial pictures are best for roof shape, roof colour, dormers, courtyards and the layout of car parks. Nothing from Google Earth.

Squares and market places are searched by name too (Flakhaven, Gråbrødre Plads, Albani Torv, Sortebrødre Torv, Fisketorvet, Klingenberg, Amfipladsen, Brandts Torv, Banegårdspladsen, Dronning Christines Plads, Elisabeth Klixbülls Plads, Gartnertorvet and so on): paving pattern, steps, fountains, sculptures, trees, lamps, seating, cafés, market stalls.
