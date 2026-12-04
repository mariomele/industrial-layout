# Rilievo: cosa chiedere e come leggerlo

Leggila al brief e alla fase 1, quando arriva il materiale del locale.

## Cosa chiedere al commerciale o al cliente
| Serve | Meglio | Va bene | Note |
|---|---|---|---|
| Perimetro e quote | DWG/DXF del capannone | PDF quotato, schizzo quotato, foto del cartello di sicurezza con la pianta | lo schizzo va bene se le quote sono scritte; mai scalare da una foto |
| Altezze | quota sotto catena, sotto trave, sotto carroponte | foto con un metro o un'asta | una per campata se cambiano |
| Pilastri | interasse e sezione | foto con un riferimento | di solito su una maglia regolare: chiedi la maglia |
| Porte e portoni | larghezza × altezza netta, posizione | foto | serve per il controllo di passaggio |
| Macchine esistenti | ingombro, posizione rispetto a muri o pilastri, attacchi (quota di ingresso/uscita prodotto) | foto frontale e laterale con una misura | quelle da collegare sono le più importanti |
| Corsie e zone libere | corsie carrelli, uscite di sicurezza, quadri, estintori | foto della segnaletica a terra | |
| Utenze | dove arrivano aria, elettrico, acqua, scarichi, con la quota | foto | |
| Scansione | GLB da Polycam LiDAR (modo Space) o nuvola da laser scanner | video lento del locale | vedi sotto |

Foto utili: dagli angoli verso il centro, ogni parete, il punto dove andrà la macchina, il percorso d'ingresso (portone, corridoi, rampe). Una misura nota in ogni foto.

## Leggere i disegni
- **DWG**: `dwg2dxf` (LibreDWG) lo converte; `pianta.py` lo fa da solo se `spazio.sfondo` è un `.dwg`. Controlla l'unità: un capannone di 24 m che misura 24 unità è in metri (`sfondo_scala: 1000`), 2400 unità in cm (`10`).
- **DXF**: apri i layer con ezdxf per trovare muri e pilastri e ricavare `pianta` e `pilastri`; lo sfondo resta disegnato sotto come controllo.
- **PDF**: se è vettoriale, `pdftocairo -svg` e leggi le linee; se è una scansione, prendi le quote scritte e ridisegna.
- **Schizzo o foto quotata**: trascrivi le quote nel JSON e scrivile nella risposta all'utente, così le controlla.

## Scansioni del locale
Come fare la scansione (app, luce, oggetto di misura nota) è già in `~/.claude/skills/blender-product-video/references/scansioni-ambienti.md`, sezione "Cosa chiedere". Qui cambia l'uso: la scansione serve a vedere il locale com'è e a controllare il rilievo, non a quotare.

1. Salva in `source/scan/`. Gaussian splat (`.spz`, `.ply` di splat) non vanno: chiedi la mesh.
2. `scan_prep.py` (comando in SKILL.md, fase 1). Cosa fa: unisce le mesh; mette in bolla con la normale media delle facce rivolte in su; squadra le pareti agli assi con la media circolare di 4θ delle normali verticali (le pareti sono a 90°, quindi il risultato può uscire ruotato di 90°: se X e Y sono scambiate, ruota la posa del layout, non la scansione); mette il pavimento a z = 0 sulla fascia di 2 cm con più superficie orizzontale; porta l'origine all'angolo (1° percentile, così i punti volanti fuori dai muri non contano); toglie il soffitto sopra `--soffitto`; taglia a `--taglio` mm e scrive i segmenti della sezione.
3. Controlla la riga `SCAN_PREP`: dimensioni contro le misure del rilievo. Se in modalità Photo di Polycam la scala è sbagliata, rifallo con `--scala` (misura vera / misura della scansione).
4. Nel JSON: `spazio.scan` e `spazio.sezione_scan`. La pianta disegna la sezione in grigio sotto il layout: muri e pilastri del rilievo devono cadere sopra. Se non ci cadono, il rilievo o la scansione hanno un errore: dillo all'utente.
5. Con laser scanner (E57, nuvola di punti) serve prima una mesh: CloudCompare o il software dello scanner, esportazione PLY o OBJ.
