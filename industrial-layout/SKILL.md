---
name: industrial-layout
description: Layout 2D e 3D di macchine industriali per un preventivo, fatti con CAD veri (FreeCAD e Blender, dal vivo tramite i loro MCP o da riga di comando) partendo da foto e misure prese in sito, disegni del capannone (DXF, DWG, PDF), scansioni 3D del locale (Polycam, LiDAR, laser scanner) e modelli delle macchine (STEP, IGES, FCStd, GLB, OBJ…). Tre livelli - base (solo le macchine del fornitore in fila, con l'ordine che si può cambiare, senza locale), intermedio (pianta 2D quotata nel locale del cliente con gli ingombri delle macchine esistenti, pilastri, porte, corsie, utenze) e avanzato (tutto questo in 3D, con viste, render e GLB). Tiene un unico layout.json come fonte di verità, controlla sovrapposizioni, spazi di servizio, corsie, altezze sotto travi e carroponte, passaggio dalle porte, collegamenti fra macchine (nastri, tubi, cavi) e interferenze 3D, confronta varianti, e impagina tavole A3, schede A4 e presentazioni con logo, legenda, cartiglio e firma di approvazione in quattro stili (bianco, nero, panna, blueprint). Facoltativa l'analisi dei flussi di prodotto, materiale e personale con percorsi, metri e minuti per turno, incroci carrelli/persone e foglio prima/dopo. Usala quando l'utente deve mostrare a un cliente come una o più macchine entrano nel suo spazio, come si collegano a quelle che ha già, quale disposizione conviene, o lavora a un layout già avviato (spostare una macchina, nuova variante, nuova tavola, flussi). Non usarla per video di prodotto (blender-product-video) né per progettare la macchina stessa.
---

# Industrial layout

Layout di macchine per un preventivo: dove va la macchina, come si collega alle altre, quale disposizione conviene. Rispondi in italiano. I dettagli lunghi stanno in `references/`: ogni rimando dice quando leggerli.

## Come lavorare
- **Una sola fonte di verità: `layout.json`** (mm e gradi). Pianta, FreeCAD, Blender, controlli, fogli e flussi si rigenerano da lì. Uno spostamento fatto a mano in FreeCAD si riporta nel JSON con `SYNC=1` (sotto), mai lasciato solo nel CAD. Schema completo in `references/layout-json.md`: leggilo prima di scrivere il primo `layout.json` di un progetto.
- **Due modalità**, chieste come prima domanda e scritte in `progetto.md`:
  - **guidata**: le domande di ogni fase con `AskUserQuestion` (opzioni concrete, la consigliata prima) e un checkpoint con l'immagine prima di andare avanti;
  - **automatica**: chiedi solo il materiale e il livello, poi decidi tu (scritto in `Decisioni`, una riga col perché) e ti fermi due volte: alla **pianta con i controlli** e alla **consegna**. Ti fermi anche per un dato che non si inventa (sotto).
- **Mai inventare una misura.** Ingombri, quote del locale, altezze, posizioni di pilastri e porte vengono da un documento, una foto con misura o dall'utente. Quello che manca va in `progetto.md` alla voce `Da verificare` e sui fogli nelle note ("da verificare in sito"). Una macchina senza `dim` non entra nel layout.
- **Stato in `progetto.md`**: leggilo all'inizio di ogni sessione, aggiornalo a ogni checkpoint.
- **I controlli si guardano sempre**: dopo ogni modifica gira `layout_check.py` e dì in una riga errori e avvisi. Un layout con errori non va al cliente senza che l'utente lo sappia.
- **Varianti**: le disposizioni alternative stanno in `varianti` (A, B, …), non in file diversi. Il confronto e i flussi prima/dopo le leggono da lì.
- **Spese e file**: installazioni e download solo con l'ok; prima di cancellare chiedi, meglio spostare in `old_*`. Il materiale del cliente in `source/` non si modifica mai.
- **Codice minimo con Ponytail** (se installato): patch corte sugli script di `$K`, niente script nuovi se uno esistente basta.
- **Mandare file all'utente**: `SendUserFile` (PNG per guardare, PDF e DXF in allegato).

Cartella di progetto: `progetto.md`, `layout.json`, `source/` (foto, misure, DWG/DXF/PDF del capannone, scansioni in `source/scan/`, modelli in `source/modelli/`), `cache/` (modelli convertiti per Blender), `pianta/`, `cad/` (FCStd, STEP), `render/`, `fogli/`, `consegna/`.
Script in `K=~/.claude/skills/industrial-layout/scripts`. Blender: `B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}`; FreeCAD: `FC=/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd`. Per le dipendenze: `bash $K/check_deps.sh`.
Le librerie Python girano con uv: `UV="uv run -q --with ezdxf --with pymupdf --with pillow --with shapely python"`.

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

## Da dove partire
| L'utente dice… | Vai a |
|---|---|
| "il cliente vuole vedere come entra la macchina", materiale nuovo | 0. Brief |
| "metti le macchine in fila", "prova l'ordine M2-M1-M3" senza locale | 2 al livello base |
| "sposta M3 di un metro", "ruotala", "nuova variante" | 3 (modifica il JSON, poi controlli e pianta) |
| "l'ho spostata in FreeCAD" | 4, `SYNC=1` poi 3 |
| "fammi il 3D", "render", "GLB da mandare" | 5 |
| "tavola", "scheda", "presentazione", "stile blueprint" | 6 |
| "flussi", "percorsi", "spaghetti", "prima e dopo", "operatori e carrelli" | 6b Flussi |
| una scansione Polycam/LiDAR del capannone | 1, preparazione scansione |

## 0. Brief
Chiedi (in guidata una domanda alla volta, in automatica tutto insieme):
1. **Modalità**.
2. **Livello**: base, intermedio o avanzato (tabella sotto). Se non lo sa, deducilo dal materiale: senza misure del locale è base; con pianta o misure è intermedio; con scansione o se il cliente deve "vederlo" è avanzato.
3. **Macchine da inserire**: per ognuna nome, ingombro L×P×H, lato operatore, spazi di servizio (fronte, retro, lati: apertura porte, manutenzione, cambio formato), attacchi (ingresso/uscita prodotto con quota, aria, elettrico, acqua) e il modello se c'è. Dalle schede tecniche e dai disegni del costruttore, non dal sito.
4. **Il locale** (intermedio e avanzato): pianta, misure, altezze, pilastri, porte e portoni, corsie dei carrelli, zone da lasciare libere (quadri elettrici, uscite di sicurezza), travi e carroponte con quota sotto trave, utenze. `references/rilievo.md` dice cosa chiedere e come leggerlo.
5. **Macchine esistenti** con cui collegarsi: ingombro, posizione, attacchi.
6. **Collegamenti**: chi va con chi, se accoppiate dirette o con nastro, tubi e cavi da dove.
7. **Consegna e stile**: cosa serve al cliente (tavola, scheda via mail, presentazione, DXF per il suo ufficio tecnico, GLB), stile, logo e colore del brand (nella memoria ci possono essere i colori del cliente: usali).

| Livello | Cosa contiene | Strumenti | Consegna tipica |
|---|---|---|---|
| **base** | solo le macchine nuove in fila, ordine e orientamento modificabili, nessun locale | `layout_check`, `pianta`, `impagina` | ingombro totale linea, scheda A4 |
| **intermedio** | pianta 2D quotata del locale con esistenti, pilastri, porte, corsie, utenze, spazi di servizio | + DXF/DWG del cliente come sfondo, FreeCAD | tavola A3 + DXF, confronto varianti |
| **avanzato** | tutto in 3D: modelli veri, scansione del locale, travi e altezze, interferenze 3D, viste e GLB | + scansione, FreeCAD 3D, Blender | presentazione, render, GLB, STEP |

**Checkpoint**: riepilogo di `progetto.md` con livello, macchine, locale, consegna e la lista `Da verificare`.

## 1. Rilievo e sorgenti
Metti tutto in `source/`. Leggi `references/rilievo.md` per foto, misure, DWG/DXF e PDF.
- **DXF/DWG del capannone**: va in `spazio.sfondo` (con `sfondo_scala` se non è in mm) ed è disegnato sotto la pianta; il perimetro utile va comunque scritto in `spazio.pianta`.
- **Scansione** (Polycam, LiDAR, laser scanner): prima la preparazione, che mette in bolla, squadra, porta il pavimento a z = 0 e taglia la sezione in pianta:
  ```
  "$B" -b --factory-startup --python $K/scan_prep.py -- source/scan/capannone.glb source/scan/capannone_ok.glb --taglio 1200 --soffitto 5500
  ```
  Esce il GLB allineato (metri, per `spazio.scan`) e `capannone_ok_sezione.json` (segmenti in mm, per `spazio.sezione_scan`). Controlla `SCAN_PREP` su una misura nota: il portone, l'interasse dei pilastri. La scansione dice dove sono le cose, le **quote** del layout restano quelle misurate.
- **Modelli delle macchine**: STEP/IGES/BREP/FCStd vanno sia in FreeCAD sia in Blender; GLB/OBJ/FBX/STL solo in Blender (in FreeCAD resta l'ingombro). Unità dei mesh in `unita_modello`, rotazione in `rot_modello` se il modello non ha il fronte su −Y.

## 2. layout.json
Scrivi `layout.json` (schema in `references/layout-json.md`). Regole che sbagliano spesso:
- La posa è il **centro dell'ingombro** + rotazione antioraria; L lungo X, P lungo Y, **fronte = lato operatore = −Y** locale.
- `rispetto` = [fronte, retro, sinistra, destra] in mm.
- Gli `attacchi` sono in coordinate locali della macchina, con la quota z: due macchine `diretto` devono avere gli attacchi che coincidono (tolleranza `regole.tolleranza`).
- Le macchine nuove hanno la posa in `varianti`, le esistenti in `pos`.
- **Base**: niente `spazio`; metti le macchine in fila lungo X con le uscite che toccano gli ingressi, una variante per ogni ordine da provare.

## 3. Controlli e pianta
```
uv run -q --with shapely python $K/layout_check.py layout.json --tutte     # tutte le varianti, con tabella di confronto
$UV $K/pianta.py layout.json pianta A [--stile blueprint]                   # DXF a layer + PDF A3 in scala + PNG
```
`layout_check` segnala come **errori**: macchine sovrapposte, fuori pianta, su pilastri, zone vietate o corsie, troppo alte per il locale o per una trave, attacchi `diretto` che non si toccano. Come **avvisi**: spazio di servizio occupato da un'altra macchina o da muri, pilastri e corsie, corsia più stretta di `corsia_min`, modulo che non passa da nessuna porta, collegamento che attraversa una macchina, un pilastro o una zona vietata, nastro sopra una corsia più basso di `altezza_libera_corsia`. La pianta numera i problemi `!n` in rosso.
Il DXF ha un layer per tema (EDIFICIO, PILASTRI, ZONE, NUOVE, ESISTENTI, RISPETTI, COLLEGAMENTI, QUOTE, PROBLEMI…): l'ufficio tecnico del cliente lo apre in AutoCAD o FreeCAD.
**Checkpoint** (in automatica sosta 1): la pianta PNG di ogni variante con la riga dei controlli e la tabella di confronto. Proponi la variante migliore con un perché.

## 4. FreeCAD (intermedio e avanzato)
FreeCAD è il CAD di riferimento: modelli veri, interferenze 3D fra solidi, STEP per il cliente, spostamenti a mano.
- **Da riga di comando**: `LAYOUT=layout.json VARIANTE=A OUT=cad "$FC" $K/fc_layout.py` → `cad/layout_A.FCStd` e `.step`, e nel log `INTERFERENZA a – b: x dm³` per ogni compenetrazione vera e `AVVISO` se un modello non ha le misure del layout (unità o `rot_modello` sbagliati).
- **Dal vivo con l'MCP** (FreeCAD aperto, server RPC avviato; `get_rpc_status` per controllare): con `execute_code`
  ```python
  import os; os.environ['LAYOUT']='<abs>/layout.json'; os.environ['VARIANTE']='A'; p='<K>/fc_layout.py'; exec(open(p, encoding='utf-8').read(), {'__file__': p, '__name__': '__main__'})
  ```
  poi `get_view` (Isometric, Top) per guardare. L'utente sposta le macchine (oggetti `M_<id>`, gruppo `Macchine`) e tu riporti le posizioni: stesso comando con `os.environ['SYNC']='1'`, che scrive le pose in `varianti[VARIANTE]` (o `pos` per le esistenti). Poi torna a 3.
Installazione e uso dell'MCP: `references/cad-live.md`.

## 5. Blender (avanzato)
```
"$B" -b --factory-startup --python $K/bl_layout.py -- layout.json layout_A.blend --variante A --render render --motore eevee --res 1920x1080 [--glb consegna/layout_A.glb] [--stile nero]
```
Costruisce locale (scansione allineata o muri dalla pianta, con le porte), pilastri, travi, zone, utenze, macchine (modello vero convertito una volta in `cache/<id>.blend` con `import_model.py` di blender-product-video, o un blocco smussato), spazi di servizio, nastri e tubi, etichette rivolte alle camere. Camere: `pianta` (ortografica), `vista_34_a`, `vista_34_b`, `occhio`; i muri verso ogni camera si nascondono da soli. Le esistenti sono grigie, le nuove tengono i loro materiali (colore del brand se non ne hanno).
- Motori: `eevee` per le viste, `workbench` per bozze veloci, `cycles` per la presentazione (GPU con `gpu_setup.py` dell'altra skill).
- **Prima di un render da riga di comando chiudi Blender aperto** (con un Blender GUI aperto la GPU Metal si blocca); se non si può, `--motore workbench`.
- **Dal vivo con l'MCP di Blender**: lo stesso script con `sys.argv` impostato a mano, dentro la GUI crea una scena nuova `Layout` senza toccare quelle dell'utente. Vedi `references/cad-live.md`.
**Checkpoint**: le quattro viste in un contact sheet, accanto a una foto vera del locale se c'è.

## 6. Fogli e consegna
```
$UV $K/impagina.py layout.json fogli --modello tavola --variante A [--stile panna] [--render render]
$UV $K/impagina.py layout.json fogli --modello scheda --variante A --render render
$UV $K/impagina.py layout.json fogli --modello presentazione --render render
```
- **tavola**: A3 orizzontale, pianta in scala vera con scala grafica e nord, colonna con logo, progetto, legenda automatica (solo gli elementi presenti), tabella macchine, dati (ingombro, aree, occupazione, metri di nastro e tubo), controlli, cartiglio con revisioni e firma di approvazione del cliente.
- **scheda**: A4 verticale da mandare via mail, vista 3D in alto, pianta, dati, legenda, controlli.
- **presentazione**: A3 orizzontale, copertina con il render, una pagina per variante, viste 3D, confronto varianti col valore migliore in evidenza, note e approvazione.
- Stili: `bianco` (stampa), `nero` (schermo), `panna` (carta calda, presentazioni), `blueprint` (tavola tecnica d'effetto). Sugli stili scuri serve `impaginazione.logo_chiaro`, altrimenti il logo è reso bianco con un filtro.
Campi del cartiglio, note, revisioni e consigli di impaginazione: `references/impaginazione.md`. Guarda sempre il PNG prima di consegnare: testi che escono dai riquadri, etichette sovrapposte, logo mancante.
**Consegna** (in automatica sosta 2): in `consegna/` i PDF, il DXF della variante scelta, lo STEP se c'è FreeCAD, il GLB se c'è il 3D. Elenca cosa resta `Da verificare`.

## 6b. Flussi (facoltativo)
Mostra come la disposizione migliora il lavoro: **prodotto** (lungo la linea), **materiale** (carrelli che portano bobine, tappi, bancali) e **personale** (operatori, qualità, manutenzione). Si attiva aggiungendo `flussi` (e `spazio.punti` per magazzini, uffici, baie) a `layout.json`; dettagli e domande da fare in `references/flussi.md`.
```
uv run -q --with shapely python $K/flussi.py layout.json A B                 # tabella prima/dopo nel terminale
$UV $K/pianta.py layout.json pianta B --flussi                               # pianta con i percorsi
$UV $K/impagina.py layout.json fogli --modello flussi --prima A --dopo B     # foglio A3 prima/dopo
```
Ogni viaggio gira attorno a macchine, pilastri, nastri e zone vietate (percorso più breve); escono metri per viaggio e per turno, minuti per turno, incroci fra carrelli e persone (cerchi rossi) e il foglio con le due piante, i numeri chiave in verde se migliorano e in rosso se peggiorano, e la tabella per flusso. I viaggi per turno li dà il cliente: se non li ha, scrivi la stima in `Da verificare` e sul foglio.

## Trappole
- Posa al centro dell'ingombro, non all'angolo: è l'errore più comune quando si copiano quote da un disegno.
- Modello del costruttore in metri o con l'asse Y in alto: `AVVISO` di fc_layout e `SIZE_M` di import_model lo dicono, correggi `unita_modello` e `rot_modello`.
- Una macchina che entra nel locale ma non passa dal portone: dai i `moduli` in cui si smonta, il controllo porte li usa.
- La scansione si muove (pavimento inclinato, deriva): mai prendere quote dalla scansione per il cartiglio.
- Due macchine `diretto` segnalate per spazio di servizio: non succede, sono esenti; se succede gli attacchi non coincidono.
- Pianta con troppe etichette: in scala piccola leggi gli id e lascia i nomi alla tabella.
- `freecadcmd` stampa in ASCII: gli script hanno già `encoding='utf-8'`, quelli nuovi devono fare lo stesso.
