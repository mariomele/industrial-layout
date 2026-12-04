# Flows: product, material, personnel

Read this when the user wants to show how the arrangement improves the work: less travel for forklifts and operators, fewer crossings, a shorter line. It is the measured version of the before/after "spaghetti diagram".

## What to ask
1. **Product**: the order of the machines (usually already in the connections), and where it enters and leaves.
2. **Material**: what reaches the machines and from where (reels, caps, labels, empty pallets, scrap), how many trips per shift, and with what (forklift, pallet truck, by hand). Where the warehouse, receiving bay and shipping are: these become `spazio.punti`.
3. **Personnel**: how many operators, what they watch, the typical round (e.g. M1 → M2 → M3 → E1 → M1 every 20 minutes), who else walks around (quality, maintenance) and where they start.
4. **Before and after**: the "before" can be the client's current layout (a variant with the machines where they are today) or the first proposal; the "after" is the optimised variant.
If the client does not know the trips per shift, estimate them with the user and write them in `Da verificare` (to be checked) and in the sheet notes.

## In the JSON
```json
"spazio": {"punti": [{"id": "Magazzino imballi", "xy": [23000, 10500]}, {"id": "Ufficio qualità", "xy": [2500, 1200]}]},
"flussi": [
  {"id": "Linea", "tipo": "prodotto", "percorso": ["M1.in", "M1.out", "M2.in", "M2.out", "M3.in", "M3.out", "E1.in"]},
  {"id": "Preforme a M1", "tipo": "materiale", "percorso": ["Portone", "M1", "Portone"], "viaggi": 10},
  {"id": "Operatore di linea", "tipo": "personale", "percorso": ["M1", "M2", "M3", "E1", "M1"], "viaggi": 24},
  {"id": "Ricambi", "tipo": "materiale", "percorso": {"A": ["Magazzino", "M2"], "B": ["Officina", "M2"]}, "viaggi": 1, "velocita": 0.8, "colore": "#e05a00"}
]
```
Path points: an id from `spazio.punti` (named points), a door or a utility; `macchina.attacco` (machine.connection); a machine id on its own = where the operator stands, in front of the operator side (half the front clearance, at least 40 cm); or `[x, y]`. Give `percorso` (path) per variant when the round changes from one arrangement to another. `viaggi` (trips) = round trips counted in the path, per shift. Default speed (`velocita`): forklifts 1.5 m/s, people 1.0 m/s.

## What `flussi.py` calculates
- **Path**: the `prodotto` (product) goes straight from one point to the next (it runs on the line). `materiale` (material) and `personale` (personnel) take the shortest path around machines and pillars (with 40 cm clearance), conveyors and `vietata` (forbidden) zones, inside the perimeter. If a point falls inside an obstacle's space (a connection on the side of a machine), the path starts from the nearest free point. If there is no way through, it draws a straight line and prints `AVVISO` (warning): usually a wrong point, or a forbidden zone that closes off the building.
- **Numbers**: metres per trip, metres and minutes per shift for each flow and each type, crossings between forklift and people paths (points where both stop, e.g. in front of the same machine, do not count).
- The path is the shortest possible, not the mandatory one: if forklifts must stay in the aisles, put intermediate points in the aisle (`[20000, 3000]`, …) in the `percorso`.

## Outputs
- Terminal: `flussi.py layout.json A B` → table per flow, total travel, hours, crossings.
- Plan: `pianta.py … --flussi` → coloured paths (product green, material orange, personnel purple) with arrows, named points, crossings circled in red; DXF layers `FLUSSO_PRODOTTO`, `FLUSSO_MATERIALE`, `FLUSSO_PERSONALE`.
- Sheet: `impagina.py --modello flussi --prima A --dopo B` → A3 with the two plans (labels Prima (before) in red and Dopo (after) in green), four key numbers (travel %, minutes per shift, crossings, product path) in green if they improve and red if they get worse, a table per flow, legend and notes. With only one variant you get a single plan with absolute numbers.

## How to tell the story
One number sells it: "−35% travel for forklifts and operators, 2 fewer crossings". If a flow gets worse (it happens: a warehouse further away), say so and explain why it is still worth it. Do not inflate: the trips per shift come from the client, and the sheet says how they are calculated.
