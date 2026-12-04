# Flussi: prodotto, materiale, personale

Leggila quando l'utente vuole mostrare come la disposizione migliora il lavoro: meno strada per carrelli e operatori, meno incroci, una linea più corta. È la versione misurata dello "spaghetti diagram" prima/dopo.

## Cosa chiedere
1. **Prodotto**: l'ordine delle macchine (di solito è già nei collegamenti) e da dove entra, dove esce.
2. **Materiale**: cosa arriva alle macchine e da dove (bobine, tappi, etichette, bancali vuoti, scarti), quanti viaggi per turno, con cosa (carrello elevatore, transpallet, a mano). Dove sono magazzino, baia di ricevimento, spedizione: diventano `spazio.punti`.
3. **Personale**: quanti operatori, cosa sorvegliano, il giro tipico (es. M1 → M2 → M3 → E1 → M1 ogni 20 minuti), chi altro gira (qualità, manutenzione) e da dove parte.
4. **Prima e dopo**: il "prima" può essere il layout attuale del cliente (una variante con le macchine dove sono oggi) o la prima proposta; il "dopo" è la variante ottimizzata.
Se il cliente non sa i viaggi per turno, stimali con l'utente, scrivili in `Da verificare` e nelle note del foglio.

## Nel JSON
```json
"spazio": {"punti": [{"id": "Magazzino imballi", "xy": [23000, 10500]}, {"id": "Ufficio qualità", "xy": [2500, 1200]}]},
"flussi": [
  {"id": "Linea", "tipo": "prodotto", "percorso": ["M1.in", "M1.out", "M2.in", "M2.out", "M3.in", "M3.out", "E1.in"]},
  {"id": "Preforme a M1", "tipo": "materiale", "percorso": ["Portone", "M1", "Portone"], "viaggi": 10},
  {"id": "Operatore di linea", "tipo": "personale", "percorso": ["M1", "M2", "M3", "E1", "M1"], "viaggi": 24},
  {"id": "Ricambi", "tipo": "materiale", "percorso": {"A": ["Magazzino", "M2"], "B": ["Officina", "M2"]}, "viaggi": 1, "velocita": 0.8, "colore": "#e05a00"}
]
```
Punti del percorso: un id di `spazio.punti`, di una porta o di un'utenza; `macchina.attacco`; l'id di una macchina da solo = dove sta l'operatore, davanti al lato operatore (metà del rispetto frontale, almeno 40 cm); oppure `[x, y]`. `percorso` per variante quando il giro cambia da una disposizione all'altra. `viaggi` = andata e ritorno contati nel percorso, per turno. Velocità di default: carrelli 1,5 m/s, persone 1,0 m/s.

## Cosa calcola `flussi.py`
- **Percorso**: il prodotto va dritto da un punto al successivo (corre sulla linea). Materiale e persone fanno il percorso più breve attorno a macchine e pilastri (con 40 cm di distanza), nastri e zone vietate, dentro il perimetro. Se un punto cade nello spazio di un ostacolo (un attacco sul fianco di una macchina) parte dal punto libero più vicino. Se non c'è passaggio, linea dritta e `AVVISO`: di solito un punto sbagliato o una zona vietata che chiude il locale.
- **Numeri**: metri per viaggio, metri e minuti per turno per flusso e per tipo, incroci fra percorsi di carrelli e di persone (non contano i punti dove entrambi si fermano, es. davanti alla stessa macchina).
- Il percorso è il più breve possibile, non quello obbligato: se i carrelli devono stare nelle corsie, metti i punti intermedi nella corsia (`[20000, 3000]`, …) nel `percorso`.

## Uscite
- Terminale: `flussi.py layout.json A B` → tabella per flusso, totale movimenti, ore, incroci.
- Pianta: `pianta.py … --flussi` → percorsi colorati (prodotto verde, materiale arancio, personale viola) con le frecce, punti nominati, incroci cerchiati in rosso; layer DXF `FLUSSO_PRODOTTO`, `FLUSSO_MATERIALE`, `FLUSSO_PERSONALE`.
- Foglio: `impagina.py --modello flussi --prima A --dopo B` → A3 con le due piante (etichette Prima rossa e Dopo verde), quattro numeri chiave (movimenti %, minuti per turno, incroci, percorso del prodotto) in verde se migliorano e in rosso se peggiorano, tabella per flusso, legenda e note. Con una sola variante esce una pianta sola con i numeri assoluti.

## Come raccontarlo
Il numero che vende è uno: "−35% di strada per carrelli e operatori, 2 incroci in meno". Se un flusso peggiora (succede: un magazzino più lontano), dillo e spiega perché conviene lo stesso. Non gonfiare: i viaggi per turno vengono dal cliente, e il foglio dice come sono calcolati.
