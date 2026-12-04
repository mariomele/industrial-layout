# Industrial Layout

Una skill per Claude Code che fa i layout di macchine industriali per un preventivo: mostra al cliente dove va la macchina nel suo capannone, come si collega a quelle che ha già e quale disposizione conviene. Lavora con CAD veri, FreeCAD e Blender, dal vivo tramite i loro MCP o da riga di comando.

## Cosa fa
- **Parte dal materiale che c'è:** foto e misure prese in sito, DWG/DXF/PDF del capannone, scansioni 3D del locale (Polycam, LiDAR, laser scanner), schede e modelli delle macchine (STEP, IGES, FreeCAD, GLB, OBJ…).
- **Tre livelli:** *base*, solo le macchine in fila con l'ordine da provare; *intermedio*, pianta 2D quotata nel locale del cliente con macchine esistenti, pilastri, porte, corsie e utenze; *avanzato*, tutto in 3D con modelli veri, scansione, render e GLB.
- **Controlla il layout:** sovrapposizioni, spazi di servizio, corsie dei carrelli, altezze sotto travi e carroponte, passaggio dai portoni, collegamenti fra macchine e interferenze 3D fra i solidi.
- **Confronta varianti** e dice quale conviene.
- **Impagina** tavole A3, schede A4 e presentazioni con logo, legenda, cartiglio, revisioni e firma del cliente, in quattro stili: bianco, nero, panna, blueprint.
- **Flussi (facoltativo):** percorsi di prodotto, materiale e personale, metri e minuti per turno, incroci carrelli/persone, foglio prima/dopo.
- **Consegna** PDF, DXF a layer, STEP, GLB e render.

Un solo file, `layout.json`, tiene tutto: pianta, CAD, render e fogli si rigenerano da lì. Uno spostamento fatto a mano in FreeCAD si riporta nel file con un comando.

## Requisiti
uv, Chrome; FreeCAD per i livelli intermedio e avanzato; Blender e la skill `blender-product-video` per il 3D. `bash scripts/check_deps.sh` dice cosa manca.

## Esempio
`examples/esempio/layout.json`: linea di confezionamento in un capannone di 24 × 12 m, con due varianti e i flussi.
