# Versions

## 1.8.4, 2 January 2027
- Helicopter: in the air the player was placed 100 km away for the traffic, so every car was out of range, was taken away and put somewhere else many times a second (measured as over 110 km/h). Traffic now counts from the real place and only stops giving way to the helicopter. Cyclists are there in the air too, and nothing appears or disappears in view (`work/fart.py`, `work/fart2.py`)
- The map starts on Byens Bro. Shared links still open at their own place
- Cyclists ride round somebody who stands still; before they queued behind the player for up to 70 s (`work/bro2.py`)
- No grass through single holes in a bridge deck. Moss on cobbles only in the joints

## 1.8.3, 2 January 2027
- The new grass of 1.8.1 was worked out again in every picture while moving (25 ms or more by lawns). Each patch is now worked out once, a few per picture. Hedges the same
- Fewer stutters on the way into the underground car park: its light picture has the same size as the city's, so no graphics programs have to be rebuilt
- The speed limit check now also measures while moving

## 1.8.2, 2 January 2027
- Anyone who had the previous version open up to ten minutes before could get the new page with old files, and nothing started. Every file now carries a stamp made from its content, and an old page fetches itself again (`tools/stamp.py`, test: `work/oldcache.py`)

## 1.8.1, 2 January 2027
- New interface, for phone and computer: start page, menus, map, tours, time and weather, photo, report a fault, help. Phone back gesture closes what is on top. Old links still work
- A notice on the start page: unofficial hobby model, not everything matches reality
- Address search (stays in the browser), start in front of the door, and a route by bicycle, on foot or by car with arrows
- City map with search, photo function, new flight tour past four landmarks, take over the steering during a tour
- Better grass, more light from lamps and under trees
- Starting another tour or jumping from inside the underground car park no longer leaves the city black

## 1.8, 2 January 2027
- Light version for phones (first out in 1.7.1): smaller textures and fewer people, cars and plants. In an emulated iPhone the graphics memory went from 1,328 to 222 MB. The owner has tried it on an iPhone 14: it works
- Doors, shop windows and ground-floor windows follow the ground outside. Openings more than 15 cm below it fell from 6,850 to 1,083; the rest are on the list for 1.9
- Awnings no longer flicker (they were drawn twice on the same spot), and the light slits along cycle paths are gone
- 123 loose building parts that hung in the air are taken away, and about 1,300 objects that hovered more than 30 cm are set down, mostly bushes and trees on slopes
- Full screen from the first press on a start button (button and key U to leave and return). Safari on iPhone only allows it for the map opened from the home screen
- New fixed checks: footing of openings, loose things, bridges, moving pictures (flicker and holes), 50 fixed places day and night. Known faults are listed in FAULTS.md
- The pedestrian streets shop by shop: 294 shops and empty premises from a list researched online, with signs, windows, doors, awnings and what stands outside; colours of 81 house numbers
- Filosofgangen modelled by hand within 50 m of two reported faults: bridge, island, weir with two water levels, seat steps, pedal boats, the theatre building, the car park building and three more houses
- Over 11,000 spectators at the stadium, with sound (not on phones)
- People, bicycles and cars get stuck far less: in a test at 11 places stuck cars fell from 472 to 118, bicycles from 397 to 60, people from 2,415 to 78
- Tours run without stops
- Underground car park: the city above is no longer drawn while you are below, and what it needs is prepared beforehand
- The data map is a flat map seen from above, in every way of travelling
- Round map on the loading screen; the searchlight of the helicopter is softer; controls no longer cover each other on a phone

## 1.7.1, 2 January 2027
- The light phone version, published ahead of 1.8 so it can be tried on a real iPhone. If a phone closes the page, the next start is one step lighter (three steps; the step is shown beside the version number)

## 1.7, 2 January 2027
- The curved ramp to the roof car park on Klostervej, measured on the aerial photo; the ground under it is levelled
- Signal poles: 675 instead of 174; 13 small signal crossings are still without
- The speed shown is what is really covered: 0 against a wall

## 1.6, 2 January 2027
- Ground outside the mapped surfaces is read from the infrared and red bands of the 2026 photo: 80 hectares changed from guessed grass to asphalt or paving
- Roof car park on Klostervej with bays, cars and a stair house (its curved ramp is still missing)
- Tall houses get floors by their measured height; two towers by the railway had windows on the lower half only
- Tested by four AI testers on bicycle, on foot, by car and by helicopter, and all six tours ridden to the end
- The bicycle no longer locks after a collision and can reverse; a trapped car frees itself
- The camera stays out of walls and out of the car; the helicopter stays in view after landing between houses
- Walls drawn outside a house's outline now block the way
- No awnings on shops too low to walk under
- Double outlines of the same house are removed, nearly black houses are lighter
- Fields to the horizon beyond the distant city; links to places outside the detailed map start at its edge and say so

## 1.5, 2 January 2027
- About 200 low houses, most of them in Bolbro and the south-west, have doors and windows on the long side
- Trees, lamps, bins and cabinets are off the whole road surface, also where a street is wider than the map data say; a measured tree in a wide street stands in its own bed
- About 380 traffic islands, planted strips and raised cycle tracks, from measured road edges
- False trees on paving and against walls (parasols, signs, roof edges in the height model) are left out
- The new building on Vestre Stationsvej is pale with a flat roof
- Coloured wall bands no longer cross windows
- On a phone held sideways the street name is no longer behind the buttons
- Sheds that were measured as tall towers are corrected
- Bathers and people doing sport appear before the distant city has loaded
- New bicycle tour: Ansgars Kirke, Vestre Stationsvej and Bolbro

## 1.4, 2 January 2027
- Odense Havnebad modelled by hand: platform, sunken pool, 13 zigzag huts, sauna and red and white tower; the pool, the edge and the yellow sheds shine at night
- Swimmers, guests and a lifeguard at the bath on dry days from 9 to 21
- Around the bath: the white stepped blocks, the square with masts and painted courts, the lawn with grass steps, Havnetoldkammeret and the painted silo (own design)
- Odense Banegård Center, both sides: measured front with clock and letters, light rail stop with shelters and raised platforms, brick paving, and the round car park building with its ramp
- Underground car park: sign gantries, railings and lamps at the ramps; inside dark lanes, yellow outer bays, hanging signs, dark stair houses, fans and pipes
- Traffic rules: 84 signal junctions, giving way, zebra crossings, bus stops; people, cyclists and cars keep apart, and your own car bumps into other cars
- Ansgars Kirke and the sculpture Havhesten modelled by hand
- Turn arrows are clean and point the way the lane goes
- 79 places where two houses stood inside each other are solved
- Starting on foot no longer puts you on top of your own bicycle

## 1.3, 2 January 2027
- Modelled by hand: City Hall, Odense Slot, Odense Teater, Brandts Klædefabrik, Gråbrødre Kloster, First Hotel Grand, Landsarkivet, Odense Adelige Jomfrukloster, the old main post office, Sankt Albani Kirke, Vor Frue Kirke and Sct. Hans Kirke
- New ships: 80 moored boats with real hulls, and a coaster, a tug, a motor boat and a sailing boat that sail, moor and leave
- People doing sport on about 150 grounds, each with the sport that belongs there
- Large halls no longer have slanting edges (352)
- Houses: about 1,250 nearly black houses had the colour of a shadow in the photo and now have their real one; about 1,050 roofs that ran down to the ground and 150 impossibly steep ones are corrected; 14 sheds no longer stand as towers of up to 110 m
- Trees, lamps and other things no longer stand in roads and on paths: moved to the edge or left out (about 1,100)
- Real trees all the way round the detailed map, instead of green balls
- Fountains are raised stone basins with water

## 1.2, 2 January 2027
- "Del": copies a link that opens the map exactly where you are, with vehicle, hour and weather, also in the car park, under a bridge and in the air
- "Meld fejl": saves the place with one press and an optional note. The list stays in the visitor's own browser and can be copied; nothing is sent
- Branches and leaves between the camera and the rider give way; the evening is a little lighter

## 1.1, 2 January 2027
- New opening: tours that show what is new, one for each way of travelling, and a loading screen with pictures, MB fetched and time left
- Real walls in the whole area: windows, floors, doors and colours of 42,757 walls on 10,257 houses, measured from the 2025 slanted photos
- Illuminated signs on 73 buildings, lit at night and mirrored in the wet street
- 35 bridges and tunnels with real heights, passable both over and under
- The underground car park "Odense P", two levels, to drive, cycle or walk into
- New trees in 11 kinds, leafy hedges, worn asphalt, real road lines, covers and drains, traffic signs and street furniture
- Corrected heights on about 390 buildings

## 1.0, 1 January 2027
- Real walls in the test street Ramsherred: heights, floors, windows, doors and colours measured from the 2025 slanted photos
- New people and cyclists, new cars, buses and light rail
- Measured roofs, real roof colours, about 37,500 real trees, lamp posts, hedges, fences and road edges
