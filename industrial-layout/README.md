# Industrial Layout

A Claude Code skill that makes industrial machine layouts for a quote: it shows the customer where the machine goes in their building, how it connects to the machines they already have, and which arrangement is best. It works with real CAD, FreeCAD and Blender, live through their MCPs or from the command line.

Italian docs: `it/`.

## What it does
- **Starts from the material at hand:** site photos and measurements, building DWG/DXF/PDF, 3D scans of the room (Polycam, LiDAR, laser scanner), machine data sheets and models (STEP, IGES, FreeCAD, GLB, OBJ…).
- **Three levels:** *base*, only the machines in a row with the order to try; *intermedio* (intermediate), a dimensioned 2D floor plan in the customer's room with existing machines, columns, doors, aisles and utilities; *avanzato* (advanced), everything in 3D with real models, scan, renders and GLB.
- **Checks the layout:** overlaps, service clearances, forklift aisles, heights under beams and overhead cranes, passage through gates, links between machines and 3D interferences between solids.
- **Compares variants** and says which one is best.
- **Lays out** A3 sheets, A4 data sheets and presentations with logo, legend, title block, revisions and customer signature, in four styles: `bianco` (white), `nero` (black), `panna` (cream), `blueprint`.
- **Flows (optional):** product, material and people routes, meters and minutes per shift, forklift/people crossings, before/after sheet.
- **Delivers** PDF, layered DXF, STEP, GLB and renders.

A single file, `layout.json`, holds everything: floor plan, CAD, renders and sheets are regenerated from it. A move done by hand in FreeCAD goes back into the file with one command.

## Requirements
uv, Chrome; FreeCAD for the intermediate and advanced levels; Blender and the `blender-product-video` skill for 3D. `bash scripts/check_deps.sh` tells you what is missing.

## Example
`examples/esempio/layout.json`: a packaging line in a 24 × 12 m building, with two variants and flows.
