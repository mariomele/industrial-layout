# Site survey: what to ask and how to read it

Read this at the brief and in phase 1, when the material about the building arrives.

## What to ask the salesperson or client
| Need | Best | Acceptable | Notes |
|---|---|---|---|
| Perimeter and dimensions | DWG/DXF of the building | dimensioned PDF, dimensioned sketch, photo of the safety sign with the plan | a sketch is fine if the dimensions are written; never scale from a photo |
| Heights | height under truss, under beam, under overhead crane | photo with a tape measure or a rod | one per bay if they change |
| Pillars | spacing and section | photo with a reference | usually on a regular grid: ask for the grid |
| Doors and gates | clear width × height, position | photo | needed for the passage check |
| Existing machines | footprint, position relative to walls or pillars, connection points (product inlet/outlet height) | front and side photo with a measurement | the ones to be connected matter most |
| Aisles and free zones | forklift aisles, emergency exits, electrical panels, extinguishers | photo of the floor markings | |
| Utilities | where air, power, water and drains arrive, with height | photo | |
| Scan | GLB from Polycam LiDAR (Space mode) or a laser-scanner point cloud | slow video of the building | see below |

Useful photos: from the corners towards the centre, every wall, the spot where the machine will go, the way in (gate, corridors, ramps). One known measurement in every photo.

## Reading the drawings
- **DWG**: `dwg2dxf` (LibreDWG) converts it; `pianta.py` does it by itself if `spazio.sfondo` is a `.dwg`. Check the unit: a 24 m building that measures 24 units is in metres (`sfondo_scala: 1000`), 2400 units means cm (`10`).
- **DXF**: open the layers with ezdxf to find walls and pillars and derive `pianta` (plan) and `pilastri` (pillars); the background stays drawn underneath as a check.
- **PDF**: if it is vector, run `pdftocairo -svg` and read the lines; if it is a scan, take the written dimensions and redraw.
- **Sketch or dimensioned photo**: copy the dimensions into the JSON and write them in your reply to the user, so they can check them.

## Building scans
How to make the scan (app, light, object of known size) is already in `~/.claude/skills/blender-product-video/references/scansioni-ambienti.md`, section "Cosa chiedere". What changes here is the use: the scan shows the building as it is and checks the survey; it is not for taking dimensions.

1. Save it in `source/scan/`. Gaussian splats (`.spz`, splat `.ply`) do not work: ask for the mesh.
2. `scan_prep.py` (command in SKILL.md, phase 1). What it does: merges the meshes; levels them using the average normal of the upward-facing faces; squares the walls to the axes with the circular mean of 4θ of the vertical normals (walls are at 90°, so the result can come out rotated by 90°: if X and Y are swapped, rotate the layout pose, not the scan); puts the floor at z = 0 on the 2 cm band with the most horizontal surface; moves the origin to the corner (1st percentile, so stray points outside the walls do not count); removes the ceiling above `--soffitto`; cuts at `--taglio` mm and writes the section segments.
3. Check the `SCAN_PREP` line: dimensions against the survey measurements. If the scale is wrong in Polycam's Photo mode, redo it with `--scala` (true measurement / scan measurement).
4. In the JSON: `spazio.scan` and `spazio.sezione_scan`. The plan draws the section in grey under the layout: the walls and pillars of the survey must fall on top of it. If they do not, the survey or the scan has an error: tell the user.
5. With a laser scanner (E57, point cloud) you need a mesh first: CloudCompare or the scanner's software, exported as PLY or OBJ.
