# layout.json: the schema

Read this before writing the first `layout.json` of a project, or when you add a field you have never used. Complete working example: `examples/esempio/layout.json`.

Units: **millimetres** and **degrees**. Origin: a corner of the building (usually the bottom-left one in the plan), X to the right, Y up, Z up from the finished floor.

## Root
| field | type | notes |
|---|---|---|
| `progetto`, `cliente` | text | title of the sheets (project, client) |
| `livello` | `base` \| `intermedio` \| `avanzato` | level: basic, intermediate, advanced |
| `colore` | `#rrggbb` | brand colour, for new machines and sheet accents (default `#00498a`) |
| `stile` | `bianco` \| `nero` \| `panna` \| `blueprint` | default for drawings (white, black, cream, blueprint); `--stile` changes it for one output |
| `spazio` | object | the building (space); absent at the basic level |
| `macchine` | list | machines, new and existing |
| `collegamenti` | list | connections: conveyors, couplings, pipes, cables |
| `varianti` | `{nome: {id: [x, y, rot]}}` | poses of the new machines per variant |
| `variante` | name | the one active by default |
| `regole` | object | thresholds for the checks (rules) |
| `impaginazione` | object | logo, title block, notes (see `impaginazione.md`) |
| `flussi` | list | optional flows, see `flussi.md` |

## spazio
| field | example | notes |
|---|---|---|
| `pianta` | `[[0,0],[24000,0],[24000,12000],[0,12000]]` | plan: inner perimeter, at wall face; can be L-shaped or irregular |
| `altezza` | `6000` | clear height (under truss, under sprinklers) |
| `pilastri` | `{"id":"P1","xy":[8000,6000],"dim":[400,400],"rot":0}` | pillars: centre and section |
| `porte` | `{"id":"Portone","xy":[20000,0],"larghezza":4000,"altezza":4500}` | doors: centre on the nearest wall |
| `zone` | aisle: `{"id","tipo":"corsia","linea":[[x,y],…],"larghezza":3000}` or `"poligono"`; `vietata` and `servizio` with `poligono` | `corsia` (aisle) cannot be occupied; `vietata` (forbidden) cannot be crossed even by connections; `servizio` = service |
| `travi` | `{"id":"Carroponte","poligono":[…],"quota":4200}` | beams: plan footprint and height under the beam |
| `utenze` | `{"id":"Aria 6 bar","tipo":"aria","xy":[0,4000],"z":2500}` | utilities; types: aria, elettrico, acqua, vapore, vuoto, gas, scarico (air, electric, water, steam, vacuum, gas, drain) |
| `punti` | `{"id":"Magazzino","xy":[23000,10500]}` | named points for the flows |
| `sfondo`, `sfondo_scala` | `"source/capannone.dwg"`, `1` | client's DXF or DWG under the plan (background); scale to bring it to mm (`10` if in cm, `1000` if in m) |
| `scan` | `"source/scan/capannone_ok.glb"` | scan aligned by `scan_prep.py` (metres) |
| `sezione_scan` | `"source/scan/capannone_ok_sezione.json"` | plan section of the scan |

## macchine
```json
{"id": "M1", "nome": "Riempitrice", "stato": "nuova",
 "dim": [3200, 1800, 2400], "rispetto": [1000, 800, 600, 600],
 "attacchi": [{"id": "in", "xyz": [-1600, 0, 900]}, {"id": "out", "xyz": [1600, 0, 900]}],
 "modello": "source/modelli/m1.step", "unita_modello": "mm", "rot_modello": 0,
 "moduli": [[1500, 1400, 1900], [1000, 1400, 1600]]}
```
- `id`: short (M1, E1), used in the plan, connections and flows. `stato` (status): `nuova` (new, default) or `esistente` (existing).
- `dim` = [L along X, P along Y, H]; the pose is the **centre** of L×P. The front, i.e. the operator side, faces local −Y (a small triangle in the plan).
- `rispetto` (clearance) = [front, back, left (−X), right (+X)]: space for the operator, door opening, maintenance, format change.
- `attacchi` (connection points): **local** coordinates from the centre, z from the floor. The ids `in` and `out` are for the product, others for utilities.
- `pos` = [x, y, rot]: only for existing machines (new ones live in `varianti`).
- `modello` (model): STEP/STP, IGES/IGS, BREP, FCStd (FreeCAD and Blender); GLB, glTF, OBJ, FBX, STL, PLY, USD (Blender only). `unita_modello` for meshes (default `m`), `rot_modello` in degrees if the model's front is not on −Y.
- `moduli` (modules): the pieces it ships in when disassembled, for the door passage check.

## collegamenti
```json
{"da": "M1.out", "a": "M2.in", "tipo": "diretto"}
{"da": "M2.out", "a": "M3.in", "tipo": "nastro", "larghezza": 400}
{"da": "Aria 6 bar", "a": "M1.aria", "tipo": "tubo"}
```
Ends: `macchina.attacco` (machine.connection) or the id of a utility. Types: `diretto` (direct: coupled machines, the connection points must match), `nastro` (conveyor: a band `larghezza` wide, default 400, with the flow arrow and the length), `tubo` (pipe), `cavo` (cable) (dashed). The plan draws them straight: for a path with bends, split it into several connections with a utility or a support point in between.

## regole (default)
`corsia_min` 1000 · `margine_altezza` 200 (under clear height and beams) · `margine_porta` 100 · `tolleranza` 20 (direct connections) · `altezza_libera_corsia` 2200 (conveyors over aisles).
