<p align="center">
  <img src="docs/assets/logo.svg" width="96" alt="Industrial Layout logo">
</p>

<h1 align="center">Industrial Layout</h1>

<p align="center"><b>Show your client where the machine goes.</b><br>
  Give <a href="https://claude.com/claude-code">Claude Code</a> site photos and measurements, the building drawing or a phone scan, and the machine models,<br>
  and get a checked layout in 2D and 3D, made with real CAD (FreeCAD and Blender), ready for the quote.<br>
  All vibe coding: no CAD skills needed.
</p>

<p align="center"><i>
  <b>Mostra al cliente dove va la macchina.</b><br>
  Dai a Claude Code foto e misure prese in sito, la pianta del capannone o una scansione col telefono, e i modelli delle macchine,<br>
  e ottieni un layout controllato in 2D e 3D, fatto con CAD veri (FreeCAD e Blender), pronto per il preventivo.<br>
  Tutto in vibe coding: senza conoscere il CAD.
</i></p>

<p align="center">Created by / Ideata da <b>Mario Mele</b></p>

<p align="center">
  <a href="https://mariomele.github.io/industrial-layout/"><b>Project page</b></a> ·
  <a href="industrial-layout/README.md">Full docs (IT)</a> ·
  Companion skill: <a href="https://mariomele.github.io/blender-product-video/">Blender Product Video</a>
</p>

<p align="center">
  <img src="docs/assets/examples/tavola.jpg" alt="A3 layout sheet: plan to scale, legend, machine table, checks and title block" width="820">
</p>

---

## Three levels · Tre livelli

| Level · Livello | What you get · Cosa ottieni |
|---|---|
| **Base** | Your machines in a row, order and orientation to try, total line footprint. *Le tue macchine in fila, ordine e orientamento da provare, ingombro totale.* |
| **Intermediate · Intermedio** | 2D plan to scale in the client's hall: existing machines, pillars, doors, forklift aisles, utilities, service areas, layered DXF. *Pianta 2D in scala nel capannone del cliente, DXF a layer.* |
| **Advanced · Avanzato** | All of it in 3D: real models, phone or laser scan of the hall, beams and crane heights, 3D clashes, renders and GLB. *Tutto in 3D, con scansione, interferenze, render e GLB.* |

| 3D view · Vista 3D | Eye level · Ad altezza d'uomo | Blueprint |
|---|---|---|
| ![3D view](docs/assets/examples/3d_vista_34_a.jpg) | ![Eye level](docs/assets/examples/3d_occhio.jpg) | ![Blueprint 3D](docs/assets/examples/3d_blueprint.jpg) |

## Checks · Controlli
Overlaps, service clearances, aisles, heights under beams and cranes, doors the machine must pass through (also in modules), conveyor and pipe connections, real 3D clashes in FreeCAD. Variants side by side, with the best value highlighted.
*Sovrapposizioni, spazi di servizio, corsie, altezze sotto travi e carroponte, passaggio dalle porte, collegamenti, interferenze 3D. Varianti a confronto.*

## Workflow optimisation · Ottimizzazione dei flussi
Optional: product, material and people flows, routed around machines and pillars, in metres and minutes per shift, forklift/people crossings, before/after sheet.
*Facoltativo: flussi di prodotto, materiale e personale, metri e minuti per turno, incroci carrelli/persone, foglio prima/dopo.*

![Before/after flow sheet](docs/assets/examples/flussi.jpg)

## Sheets and styles · Fogli e stili
A3 technical sheet, A4 one-pager for email, multi-page presentation, flow sheet. Logo, automatic legend, title block with revisions and client approval. Four styles: white, black, cream, blueprint.
*Tavola A3, scheda A4, presentazione, foglio flussi. Quattro stili: bianco, nero, panna, blueprint.*

| White · Bianco | Black · Nero | Cream · Panna | Blueprint |
|---|---|---|---|
| ![](docs/assets/examples/stile_bianco.jpg) | ![](docs/assets/examples/stile_nero.jpg) | ![](docs/assets/examples/stile_panna.jpg) | ![](docs/assets/examples/stile_blueprint.jpg) |

## Install · Installazione
```bash
git clone https://github.com/mariomele/industrial-layout.git
cp -R industrial-layout/industrial-layout ~/.claude/skills/
bash ~/.claude/skills/industrial-layout/scripts/check_deps.sh
```
Needs / Serve: [uv](https://docs.astral.sh/uv/), Google Chrome (PDF). FreeCAD for the intermediate and advanced levels, Blender and [Blender Product Video](https://github.com/mariomele/blender-product-video) for 3D. Optional: [freecad-mcp](https://github.com/neka-nat/freecad-mcp) and the Blender MCP to work live in the CAD, LibreDWG for DWG files.

Then in Claude Code / Poi in Claude Code: *"Il cliente vuole vedere come entra la riempitrice nel suo capannone: ecco foto, misure e lo STEP."*

## License · Licenza
MIT
