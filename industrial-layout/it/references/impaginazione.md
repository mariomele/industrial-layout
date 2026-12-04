# Impaginazione: fogli, stili, cartiglio

Leggila prima del primo foglio di un progetto e quando l'utente chiede un'impaginazione diversa.

## Il blocco `impaginazione`
```json
"impaginazione": {
  "logo": "source/logo.svg", "logo_chiaro": "source/logo_bianco.svg",
  "azienda": {"nome": "Officine Esempio", "indirizzo": "Via dell'Industria 1, Bologna", "contatti": "info@esempio.it · +39 051 000000"},
  "offerta": "OFF-2026-118", "disegno": "LAY-118-01", "luogo": "Stabilimento di Imola",
  "redatto": "M. Mele", "verificato": "—", "nord": 0,
  "revisioni": [{"rev": "A", "data": "04/12/2026", "descrizione": "Prima emissione per offerta"}],
  "note": ["Altezza utile sotto catena 6,0 m; carroponte a 4,2 m sotto trave."]
}
```
- `logo`: SVG o PNG trasparente, del **fornitore** (chi fa l'offerta). Senza logo esce il nome dell'azienda nel colore del brand.
- `logo_chiaro`: per gli stili `nero` e `blueprint`. Se manca, il logo diventa bianco con un filtro: va bene per loghi a un colore, non per loghi con più colori.
- `nord`: gradi della freccia del nord; senza il campo la freccia non c'è.
- `revisioni`: la tavola mostra le ultime tre; a ogni modifica mandata al cliente aggiungi una revisione (B, C…).
- `note`: si aggiungono alle tre note fisse (quote in mm, ingombri del costruttore, layout indicativo da verificare in sito).

## Modelli
| modello | formato | per chi | cosa c'è |
|---|---|---|---|
| `tavola` | A3 orizzontale | ufficio tecnico, allegato all'offerta | pianta in scala vera, legenda, macchine, dati, controlli, note, cartiglio con firma |
| `scheda` | A4 verticale | mail al cliente | vista 3D, pianta piccola, dati, legenda, controlli |
| `presentazione` | A3 orizzontale, più pagine | riunione col cliente | copertina, una pagina per variante, viste 3D, confronto, note e approvazione |
| `flussi` | A3 orizzontale | proposta di miglioramento | due piante prima/dopo con i percorsi, numeri chiave, tabella per flusso (vedi `flussi.md`) |

La pianta dei fogli è `pianta.py --nudo`, un SVG vettoriale messo alla sua misura: la scala scritta vale sulla carta stampata al 100%. Scale usate: 1:20, 25, 50, 100, 150, 200, 250, 500, 1000, 2000; si prende la più grande che ci sta.
Le viste 3D vengono da `--render <cartella>` con i file `<variante>_vista_34_a.png` ecc. di `bl_layout.py`; senza render la scheda e la presentazione escono senza immagini 3D.

## Stili
| stile | sfondo | quando |
|---|---|---|
| `bianco` | bianco | stampa, allegati d'offerta, ufficio tecnico |
| `nero` | quasi nero | presentazione a schermo, video |
| `panna` | carta calda | presentazioni commerciali, effetto disegno a mano |
| `blueprint` | blu tecnico, linee bianche | tavola d'effetto, copertine |

Le macchine nuove prendono `colore` (in `blueprint` sono bianche), le esistenti grigio. I colori sono in `layout_lib.STILI` e nelle variabili CSS di `assets/impaginazione/fogli.css`: un nuovo stile si aggiunge lì, una riga.

## Controllo prima di consegnare
Apri il PNG (prima pagina) e cerca: testo che esce da un riquadro, logo mancante o schiacciato, etichette sovrapposte in pianta (con molte macchine piccole, scala più grande o una pianta per zona), note che coprono il disegno, cartiglio con campi `—` che il cliente si aspetta compilati (n. offerta, redatto). Le date del foglio sono quelle di oggi.

## Lingua
`--lingua en` (o `"lingua": "en"` nel layout.json) stampa fogli, pianta e messaggi dei controlli in inglese, con il punto decimale; predefinita `it`. I file prendono il suffisso `_en`. I nomi scritti nel layout.json (progetto, cliente, macchine, note, flussi) restano come scritti: per un cliente estero scrivili in inglese. Le traduzioni sono in `scripts/lingua.py`.
Le tue parole (progetto, cliente, macchine, flussi, note, zone) vanno in inglese con `"traduzioni": {"Riempitrice": "Filler", ...}` nel layout.json; vengono sostituite anche dentro testi più lunghi. Vedi l'esempio.
