# layout.json: lo schema

Leggila prima di scrivere il primo `layout.json` di un progetto, o quando aggiungi un campo che non hai mai usato. Esempio completo e funzionante: `examples/esempio/layout.json`.

Unità: **millimetri** e **gradi**. Origine: un angolo del locale (di solito quello in basso a sinistra della pianta), X verso destra, Y verso l'alto, Z in su dal pavimento finito.

## Radice
| campo | tipo | note |
|---|---|---|
| `progetto`, `cliente` | testo | titolo dei fogli |
| `livello` | `base` \| `intermedio` \| `avanzato` | |
| `colore` | `#rrggbb` | colore del brand, per le macchine nuove e gli accenti dei fogli (default `#00498a`) |
| `stile` | `bianco` \| `nero` \| `panna` \| `blueprint` | default dei disegni; `--stile` lo cambia per un'uscita |
| `spazio` | oggetto | il locale; assente al livello base |
| `macchine` | lista | nuove ed esistenti |
| `collegamenti` | lista | nastri, accoppiamenti, tubi, cavi |
| `varianti` | `{nome: {id: [x, y, rot]}}` | pose delle macchine nuove per variante |
| `variante` | nome | quella attiva di default |
| `regole` | oggetto | soglie dei controlli |
| `impaginazione` | oggetto | logo, cartiglio, note (vedi `impaginazione.md`) |
| `flussi` | lista | facoltativo, vedi `flussi.md` |

## spazio
| campo | esempio | note |
|---|---|---|
| `pianta` | `[[0,0],[24000,0],[24000,12000],[0,12000]]` | perimetro interno, filo muro; anche a L o irregolare |
| `altezza` | `6000` | altezza utile (sotto catena, sotto sprinkler) |
| `pilastri` | `{"id":"P1","xy":[8000,6000],"dim":[400,400],"rot":0}` | centro e sezione |
| `porte` | `{"id":"Portone","xy":[20000,0],"larghezza":4000,"altezza":4500}` | centro sulla parete più vicina |
| `zone` | corsia: `{"id","tipo":"corsia","linea":[[x,y],…],"larghezza":3000}` oppure `"poligono"`; `vietata` e `servizio` con `poligono` | le corsie non si occupano, le vietate nemmeno coi collegamenti |
| `travi` | `{"id":"Carroponte","poligono":[…],"quota":4200}` | ingombro in pianta e quota sotto trave |
| `utenze` | `{"id":"Aria 6 bar","tipo":"aria","xy":[0,4000],"z":2500}` | tipi: aria, elettrico, acqua, vapore, vuoto, gas, scarico |
| `punti` | `{"id":"Magazzino","xy":[23000,10500]}` | luoghi nominati per i flussi |
| `sfondo`, `sfondo_scala` | `"source/capannone.dwg"`, `1` | DXF o DWG del cliente sotto la pianta; scala per portarlo in mm (`10` se è in cm, `1000` se in m) |
| `scan` | `"source/scan/capannone_ok.glb"` | scansione allineata da `scan_prep.py` (metri) |
| `sezione_scan` | `"source/scan/capannone_ok_sezione.json"` | sezione in pianta della scansione |

## macchine
```json
{"id": "M1", "nome": "Riempitrice", "stato": "nuova",
 "dim": [3200, 1800, 2400], "rispetto": [1000, 800, 600, 600],
 "attacchi": [{"id": "in", "xyz": [-1600, 0, 900]}, {"id": "out", "xyz": [1600, 0, 900]}],
 "modello": "source/modelli/m1.step", "unita_modello": "mm", "rot_modello": 0,
 "moduli": [[1500, 1400, 1900], [1000, 1400, 1600]]}
```
- `id`: corto (M1, E1), usato in pianta, collegamenti e flussi. `stato`: `nuova` (default) o `esistente`.
- `dim` = [L lungo X, P lungo Y, H]; la posa è il **centro** di L×P. Fronte, cioè il lato operatore, verso −Y locale (in pianta un triangolino).
- `rispetto` = [fronte, retro, sinistra (−X), destra (+X)]: spazio per operatore, apertura sportelli, manutenzione, cambio formato.
- `attacchi`: coordinate **locali** dal centro, z dal pavimento. Gli id `in` e `out` per il prodotto, altri per le utenze.
- `pos` = [x, y, rot]: solo per le esistenti (le nuove stanno in `varianti`).
- `modello`: STEP/STP, IGES/IGS, BREP, FCStd (FreeCAD e Blender); GLB, glTF, OBJ, FBX, STL, PLY, USD (solo Blender). `unita_modello` per i mesh (default `m`), `rot_modello` in gradi se il fronte del modello non è su −Y.
- `moduli`: i pezzi in cui arriva smontata, per il controllo del passaggio dalle porte.

## collegamenti
```json
{"da": "M1.out", "a": "M2.in", "tipo": "diretto"}
{"da": "M2.out", "a": "M3.in", "tipo": "nastro", "larghezza": 400}
{"da": "Aria 6 bar", "a": "M1.aria", "tipo": "tubo"}
```
Estremi: `macchina.attacco` oppure l'id di un'utenza. Tipi: `diretto` (accoppiate, gli attacchi devono coincidere), `nastro` (banda larga `larghezza`, default 400, con la freccia di flusso e la lunghezza), `tubo`, `cavo` (tratteggiati). La pianta li disegna dritti: per un percorso con curve spezzalo in più collegamenti con un'utenza o un punto di appoggio in mezzo.

## regole (default)
`corsia_min` 1000 · `margine_altezza` 200 (sotto altezza utile e travi) · `margine_porta` 100 · `tolleranza` 20 (attacchi diretti) · `altezza_libera_corsia` 2200 (nastri sopra le corsie).
