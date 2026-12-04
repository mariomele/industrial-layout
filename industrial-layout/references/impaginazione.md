# Page layout: sheets, styles, title block

Read this before the first sheet of a project and when the user asks for a different page layout.

## The `impaginazione` block
`impaginazione` (page layout):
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
- `logo`: SVG or transparent PNG of the **supplier** (whoever makes the offer). Without a logo, the company name appears in the brand colour.
- `logo_chiaro` (light logo): for the `nero` (black) and `blueprint` styles. If missing, a filter turns the logo white: fine for one-colour logos, not for multi-colour ones.
- `nord` (north): degrees of the north arrow; without the field there is no arrow.
- `revisioni` (revisions): the drawing shows the last three. Add a revision (B, C…) for every change sent to the client.
- `note` (notes): added to the three fixed notes (dimensions in mm, footprints from the manufacturer, indicative layout to be checked on site).

## Templates
| modello | format | for whom | contents |
|---|---|---|---|
| `tavola` | A3 landscape | engineering office, attached to the offer | true-scale plan, legend, machines, data, checks, notes, title block with signature |
| `scheda` | A4 portrait | email to the client | 3D view, small plan, data, legend, checks |
| `presentazione` | A3 landscape, several pages | meeting with the client | cover, one page per variant, 3D views, comparison, notes and approval |
| `flussi` | A3 landscape | improvement proposal | two before/after plans with paths, key numbers, table per flow (see `flussi.md`) |

(`tavola` = drawing sheet, `scheda` = data sheet, `presentazione` = presentation, `flussi` = flows.)

The plan on the sheets is `pianta.py --nudo`, a vector SVG placed at its true size: the written scale holds on paper printed at 100%. Scales used: 1:20, 25, 50, 100, 150, 200, 250, 500, 1000, 2000; the largest that fits is chosen.
The 3D views come from `--render <cartella>` with the files `<variante>_vista_34_a.png` etc. from `bl_layout.py`. Without renders, the data sheet and the presentation have no 3D images.

## Styles
| stile | background | when |
|---|---|---|
| `bianco` | white | print, offer attachments, engineering office |
| `nero` | near black | on-screen presentation, video |
| `panna` | warm paper | sales presentations, hand-drawn look |
| `blueprint` | technical blue, white lines | showpiece drawing, covers |

New machines take `colore` (white in `blueprint`), existing ones are grey. The colours are in `layout_lib.STILI` and in the CSS variables of `assets/impaginazione/fogli.css`: a new style is added there, one line.

## Check before delivery
Open the PNG (first page) and look for: text spilling out of a box, a missing or squashed logo, overlapping labels in the plan (with many small machines, use a larger scale or one plan per area), notes covering the drawing, title block fields left as `—` that the client expects filled in (offer no., drawn by). The dates on the sheet are today's.

## Language
`--lingua en` (or `"lingua": "en"` in layout.json) prints every sheet, plan and check message in English, with decimal points; default `it`. Files get an `_en` suffix. Names you write in layout.json (project, client, machines, notes, flows) are printed as written: write them in English for a foreign client. Translations live in `scripts/lingua.py`.
Your own words (project, client, machines, flows, notes, zones) go into English through `"traduzioni": {"Riempitrice": "Filler", ...}` in layout.json; they are also replaced inside longer texts. See the example.
