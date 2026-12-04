---
name: industrial-layout
description: 2D and 3D layouts of industrial machines for a quote, built with real CAD (FreeCAD and Blender, live through their MCPs or from the command line) from site photos and measurements, building drawings (DXF, DWG, PDF), 3D scans of the room (Polycam, LiDAR, laser scanner) and machine models (STEP, IGES, FCStd, GLB, OBJ…). Three levels - base (only the supplier's machines in a row, order can be changed, no room), intermediate (dimensioned 2D floor plan in the customer's room with existing machine footprints, columns, doors, aisles, utilities) and advanced (all of this in 3D, with views, renders and GLB). Keeps a single layout.json as the source of truth, checks overlaps, service clearances, aisles, heights under beams and overhead cranes, passage through doors, links between machines (conveyors, pipes, cables) and 3D interferences, compares variants, and lays out A3 sheets, A4 data sheets and presentations with logo, legend, title block and approval signature in four styles (white, black, cream, blueprint). Optional analysis of product, material and people flows with routes, meters and minutes per shift, forklift/people crossings and a before/after sheet. Use it when the user must show a customer how one or more machines fit into their space, how they connect to the existing ones, which arrangement is best, or is working on a layout already started (move a machine, new variant, new sheet, flows). Do not use it for product videos (blender-product-video) or to design the machine itself. Also triggers on Italian requests (layout, pianta, preventivo, capannone, flussi).
---

# Industrial layout

Machine layouts for a quote: where the machine goes, how it connects to the others, which arrangement is best. Reply in the user's language (the sheets and the script messages are in Italian). Long details live in `references/`: each pointer says when to read them.
Italian version of this guide and of the references: `it/`.

## How to work
- **One source of truth: `layout.json`** (mm and degrees). Floor plan, FreeCAD, Blender, checks, sheets and flows are all regenerated from it. A move done by hand in FreeCAD goes back into the JSON with `SYNC=1` (below), never left only in the CAD. Full schema in `references/layout-json.md`: read it before writing a project's first `layout.json`.
- **Two modes**, asked as the first question and written in `progetto.md`:
  - **guidata** (guided): each phase's questions with `AskUserQuestion` (concrete options, recommended one first) and a checkpoint with the image before moving on;
  - **automatica** (automatic): ask only for the material and the level, then decide yourself (written in `Decisioni`, one line with the reason) and stop twice: at the **floor plan with checks** and at **delivery**. Also stop for any data that can't be invented (below).
- **Never invent a measurement.** Footprints, room dimensions, heights, positions of columns and doors come from a document, a photo with a measurement, or the user. Anything missing goes in `progetto.md` under `Da verificare` (to verify) and in the sheet notes ("da verificare in sito"). A machine without `dim` does not enter the layout.
- **State in `progetto.md`**: read it at the start of every session, update it at every checkpoint.
- **Always look at the checks**: after every change run `layout_check.py` and report errors and warnings in one line. A layout with errors does not go to the customer without the user knowing.
- **Variants**: alternative arrangements live in `varianti` (A, B, …), not in separate files. The comparison and the before/after flows read them from there.
- **Costs and files**: installs and downloads only with approval; ask before deleting, better move to `old_*`. The customer's material in `source/` is never modified.
- **Minimal code with Ponytail** (if installed): short patches to the scripts in `$K`, no new scripts if an existing one is enough.
- **Sending files to the user**: `SendUserFile` (PNG to look at, PDF and DXF as attachments).

Project folder: `progetto.md`, `layout.json`, `source/` (photos, measurements, building DWG/DXF/PDF, scans in `source/scan/`, models in `source/modelli/`), `cache/` (models converted for Blender), `pianta/`, `cad/` (FCStd, STEP), `render/`, `fogli/`, `consegna/`.
Scripts in `K=~/.claude/skills/industrial-layout/scripts`. Blender: `B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}`; FreeCAD: `FC=/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd`. For dependencies: `bash $K/check_deps.sh`.
Python libraries run with uv: `UV="uv run -q --with ezdxf --with pymupdf --with pillow --with shapely python"`.

### progetto.md
```markdown
# <Cliente> · <linea / macchina>
Fase attuale: <0–6> · <cosa manca>
Livello: base | intermedio | avanzato · Modalità: guidata | automatica
Stile: bianco | nero | panna | blueprint · Colore brand: #00498a · Logo: source/logo.svg (chiaro: source/logo_bianco.svg)
Consegna: tavola A3 · scheda A4 · presentazione · flussi · DXF · STEP · GLB · render
Sorgenti: source/… (cosa c'è e da dove viene)
Da verificare: <misure mancanti o incerte, con chi deve darle>
## Varianti
| var | idea | errori | avvisi | note |
## Decisioni e note
- <data> …
```

## Where to start
| The user says… | Go to |
|---|---|
| "the customer wants to see how the machine fits", new material · *"il cliente vuole vedere come entra la macchina"* | 0. Brief |
| "put the machines in a row", "try the order M2-M1-M3" with no room · *"metti le macchine in fila", "prova l'ordine M2-M1-M3"* | 2 at base level |
| "move M3 by one meter", "rotate it", "new variant" · *"sposta M3 di un metro", "ruotala", "nuova variante"* | 3 (edit the JSON, then checks and floor plan) |
| "I moved it in FreeCAD" · *"l'ho spostata in FreeCAD"* | 4, `SYNC=1` then 3 |
| "make the 3D", "render", "GLB to send" · *"fammi il 3D", "render", "GLB da mandare"* | 5 |
| "sheet", "data sheet", "presentation", "blueprint style" · *"tavola", "scheda", "presentazione", "stile blueprint"* | 6 |
| "flows", "routes", "spaghetti", "before and after", "operators and forklifts" · *"flussi", "percorsi", "spaghetti", "prima e dopo", "operatori e carrelli"* | 6b Flows |
| a Polycam/LiDAR scan of the building | 1, scan preparation |

## 0. Brief
Ask (in guided mode one question at a time, in automatic mode all together):
1. **Mode**.
2. **Level**: `base`, `intermedio` (intermediate) or `avanzato` (advanced) (table below). If the user doesn't know, infer it from the material: no room measurements means base; a floor plan or measurements means intermediate; a scan, or a customer who needs to "see it", means advanced.
3. **Machines to place**: for each, name, footprint L×D×H, operator side, service clearances (front, back, sides: door opening, maintenance, format change), connections (product in/out with height, air, power, water) and the model if available. From the manufacturer's data sheets and drawings, not from the website.
4. **The room** (intermediate and advanced): floor plan, measurements, heights, columns, doors and gates, forklift aisles, areas to keep clear (electrical panels, emergency exits), beams and overhead crane with clearance under the beam, utilities. `references/rilievo.md` says what to ask and how to read it.
5. **Existing machines** to connect to: footprint, position, connections.
6. **Links**: what goes with what, direct coupling or via conveyor, where pipes and cables come from.
7. **Delivery and style**: what the customer needs (A3 sheet, data sheet by email, presentation, DXF for their engineering office, GLB), style, logo and brand color (memory may hold the customer's colors: use them).

| Level | What it contains | Tools | Typical delivery |
|---|---|---|---|
| **base** | only the new machines in a row, order and orientation editable, no room | `layout_check`, `pianta`, `impagina` | total line footprint, A4 data sheet |
| **intermedio** | dimensioned 2D floor plan of the room with existing machines, columns, doors, aisles, utilities, service clearances | + customer DXF/DWG as background, FreeCAD | A3 sheet + DXF, variant comparison |
| **avanzato** | everything in 3D: real models, room scan, beams and heights, 3D interferences, views and GLB | + scan, FreeCAD 3D, Blender | presentation, render, GLB, STEP |

**Checkpoint**: summary of `progetto.md` with level, machines, room, delivery and the `Da verificare` list.

## 1. Survey and sources
Put everything in `source/`. Read `references/rilievo.md` for photos, measurements, DWG/DXF and PDF.
- **Building DXF/DWG**: goes in `spazio.sfondo` (with `sfondo_scala` if it is not in mm) and is drawn under the floor plan; the usable perimeter must still be written in `spazio.pianta`.
- **Scan** (Polycam, LiDAR, laser scanner): first the preparation, which levels it, squares it, brings the floor to z = 0 and cuts the plan section:
  ```
  "$B" -b --factory-startup --python $K/scan_prep.py -- source/scan/capannone.glb source/scan/capannone_ok.glb --taglio 1200 --soffitto 5500
  ```
  Output is the aligned GLB (meters, for `spazio.scan`) and `capannone_ok_sezione.json` (segments in mm, for `spazio.sezione_scan`). Check `SCAN_PREP` against a known measurement: the gate, the column spacing. The scan tells where things are; the layout **dimensions** stay the measured ones.
- **Machine models**: STEP/IGES/BREP/FCStd go into both FreeCAD and Blender; GLB/OBJ/FBX/STL only into Blender (FreeCAD keeps the footprint box). Mesh units in `unita_modello`, rotation in `rot_modello` if the model's front is not on −Y.

## 2. layout.json
Write `layout.json` (schema in `references/layout-json.md`). Rules that often go wrong:
- The pose is the **center of the footprint** + counterclockwise rotation; L along X, D along Y, **front = operator side = −Y** local.
- `rispetto` (clearances) = [front, back, left, right] in mm.
- `attacchi` (connections) are in the machine's local coordinates, with the z height: two `diretto` (direct) machines must have matching connections (tolerance `regole.tolleranza`).
- New machines have their pose in `varianti`, existing ones in `pos`.
- **Base**: no `spazio`; put the machines in a row along X with outputs touching inputs, one variant for each order to try.

## 3. Checks and floor plan
```
uv run -q --with shapely python $K/layout_check.py layout.json --tutte     # tutte le varianti, con tabella di confronto
$UV $K/pianta.py layout.json pianta A [--stile blueprint]                   # DXF a layer + PDF A3 in scala + PNG
```
`layout_check` reports as **errors**: overlapping machines, machines outside the floor plan, on columns, in forbidden zones or aisles, too tall for the room or a beam, `diretto` connections that don't touch. As **warnings**: service clearance taken by another machine or by walls, columns and aisles, aisle narrower than `corsia_min`, a module that fits through no door, a link crossing a machine, a column or a forbidden zone, a conveyor over an aisle lower than `altezza_libera_corsia`. The floor plan numbers the problems `!n` in red.
The DXF has one layer per topic (EDIFICIO, PILASTRI, ZONE, NUOVE, ESISTENTI, RISPETTI, COLLEGAMENTI, QUOTE, PROBLEMI…): the customer's engineering office opens it in AutoCAD or FreeCAD.
**Checkpoint** (automatic stop 1): the PNG floor plan of each variant with the checks line and the comparison table. Propose the best variant with a reason.

## 4. FreeCAD (intermediate and advanced)
FreeCAD is the reference CAD: real models, 3D interferences between solids, STEP for the customer, manual moves.
- **From the command line**: `LAYOUT=layout.json VARIANTE=A OUT=cad "$FC" $K/fc_layout.py` → `cad/layout_A.FCStd` and `.step`, and in the log `INTERFERENZA a – b: x dm³` for each real interpenetration and `AVVISO` if a model doesn't match the layout dimensions (wrong units or `rot_modello`).
- **Live with the MCP** (FreeCAD open, RPC server started; `get_rpc_status` to check): with `execute_code`
  ```python
  import os; os.environ['LAYOUT']='<abs>/layout.json'; os.environ['VARIANTE']='A'; p='<K>/fc_layout.py'; exec(open(p, encoding='utf-8').read(), {'__file__': p, '__name__': '__main__'})
  ```
  then `get_view` (Isometric, Top) to look. The user moves the machines (objects `M_<id>`, group `Macchine`) and you bring the positions back: same command with `os.environ['SYNC']='1'`, which writes the poses into `varianti[VARIANTE]` (or `pos` for existing ones). Then back to 3.
MCP install and use: `references/cad-live.md`.

## 5. Blender (advanced)
```
"$B" -b --factory-startup --python $K/bl_layout.py -- layout.json layout_A.blend --variante A --render render --motore eevee --res 1920x1080 [--glb consegna/layout_A.glb] [--stile nero]
```
Builds the room (aligned scan or walls from the floor plan, with doors), columns, beams, zones, utilities, machines (real model converted once into `cache/<id>.blend` with `import_model.py` from blender-product-video, or a beveled block), service clearances, conveyors and pipes, labels facing the cameras. Cameras: `pianta` (orthographic), `vista_34_a`, `vista_34_b`, `occhio`; walls facing each camera hide themselves. Existing machines are grey, new ones keep their materials (brand color if they have none).
- Engines: `eevee` for views, `workbench` for quick drafts, `cycles` for the presentation (GPU with `gpu_setup.py` from the other skill).
- **Before a command-line render, close any open Blender** (with a Blender GUI open the Metal GPU hangs); if you can't, use `--motore workbench`.
- **Live with the Blender MCP**: the same script with `sys.argv` set by hand; inside the GUI it creates a new `Layout` scene without touching the user's scenes. See `references/cad-live.md`.
**Checkpoint**: the four views in a contact sheet, next to a real photo of the room if there is one.

## 6. Sheets and delivery
```
$UV $K/impagina.py layout.json fogli --modello tavola --variante A [--stile panna] [--lingua en] [--render render]
$UV $K/impagina.py layout.json fogli --modello scheda --variante A --render render
$UV $K/impagina.py layout.json fogli --modello presentazione --render render
```
- `tavola` (A3 sheet): A3 landscape, floor plan at true scale with scale bar and north, a column with logo, project, automatic legend (only the elements present), machine table, data (footprint, areas, occupancy, meters of conveyor and pipe), checks, title block with revisions and the customer's approval signature.
- `scheda` (A4 data sheet): A4 portrait to send by email, 3D view at the top, floor plan, data, legend, checks.
- `presentazione` (presentation): A3 landscape, cover with the render, one page per variant, 3D views, variant comparison with the best value highlighted, notes and approval.
- Styles: `bianco` (white, print), `nero` (black, screen), `panna` (cream, warm paper, presentations), `blueprint` (eye-catching technical sheet). Dark styles need `impaginazione.logo_chiaro`, otherwise the logo is turned white with a filter.
Title block fields, notes, revisions and layout tips: `references/impaginazione.md`. Always look at the PNG before delivering: text spilling out of boxes, overlapping labels, missing logo.
**Delivery** (automatic stop 2): in `consegna/` the PDFs, the DXF of the chosen variant, the STEP if FreeCAD was used, the GLB if there is 3D. List what is still `Da verificare`.

## 6b. Flows (optional)
Shows how the arrangement improves the work: **product** (along the line), **material** (forklifts carrying reels, caps, pallets) and **people** (operators, quality, maintenance). Enable it by adding `flussi` (and `spazio.punti` for warehouses, offices, bays) to `layout.json`; details and questions to ask in `references/flussi.md`.
```
uv run -q --with shapely python $K/flussi.py layout.json A B                 # tabella prima/dopo nel terminale
$UV $K/pianta.py layout.json pianta B --flussi                               # pianta con i percorsi
$UV $K/impagina.py layout.json fogli --modello flussi --prima A --dopo B     # foglio A3 prima/dopo
```
Each trip routes around machines, columns, conveyors and forbidden zones (shortest path). Output: meters per trip and per shift, minutes per shift, forklift/people crossings (red circles), and the sheet with the two floor plans, key numbers in green if they improve and red if they worsen, and the per-flow table. Trips per shift come from the customer: if they don't have them, write the estimate in `Da verificare` and on the sheet.

## Pitfalls
- Pose at the center of the footprint, not the corner: the most common mistake when copying dimensions from a drawing.
- Manufacturer model in meters or with Y up: fc_layout's `AVVISO` and import_model's `SIZE_M` say so; fix `unita_modello` and `rot_modello`.
- A machine that fits in the room but not through the gate: give the `moduli` it splits into; the door check uses them.
- The scan drifts (sloped floor, drift): never take title block dimensions from the scan.
- Two `diretto` machines flagged for service clearance: shouldn't happen, they are exempt; if it does, the connections don't match.
- Floor plan with too many labels: at small scale show the ids and leave the names to the table.
- `freecadcmd` prints in ASCII: the scripts already use `encoding='utf-8'`, new ones must do the same.
