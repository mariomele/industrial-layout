# Sheet language. The scripts write Italian; for --lingua en every visible text goes through tr(): exact phrases, then patterns
# with numbers and ids, then decimal comma -> point. Names written by the user in layout.json (project, machines, notes, flows) stay as written.
import re, html

EN = {
    # sheet labels
    'quote in mm': 'dimensions in mm', 'Note': 'Notes', 'Progetto': 'Project', 'Legenda': 'Legend', 'Macchine': 'Machines',
    'posizioni in mm': 'positions in mm', 'macchina': 'machine', 'Dati del layout': 'Layout data', 'Dati': 'Data', 'Controlli': 'Checks',
    'Cliente': 'Client', 'Commessa / offerta': 'Job / quote', 'Oggetto': 'Subject', 'Disegno n.': 'Drawing no.', 'Scala': 'Scale',
    'Formato': 'Size', 'Foglio': 'Sheet', 'Data': 'Date', 'Redatto': 'Drawn', 'Verificato': 'Checked',
    'Approvazione cliente (data e firma)': 'Client approval (date and signature)', 'rev': 'rev', 'data': 'date', 'descrizione': 'description',
    'Prima emissione': 'First issue', 'Prima emissione per offerta': 'First issue for quotation',
    'Vista 3D': '3D view', 'Pianta': 'Plan', 'Pianta di layout': 'Layout plan', 'Proposta di layout': 'Layout proposal', 'Varianti': 'Variants', 'Documento': 'Document',
    'Viste 3D': '3D views', 'Vista d’insieme': 'Overview', 'Vista opposta': 'Opposite view', 'Ad altezza d’uomo': 'At eye level', 'Dall’alto': 'From above',
    'Confronto varianti': 'Variant comparison', 'in evidenza il valore migliore': 'best value highlighted', 'Errori': 'Errors', 'Avvisi': 'Warnings',
    'Note e approvazione': 'Notes and approval', 'Layout di installazione': 'Installation layout', 'Layout': 'Layout',
    'base': 'base', 'intermedio': 'intermediate', 'avanzato': 'advanced',
    # legend
    'Macchina nuova': 'New machine', 'Macchina esistente': 'Existing machine', 'Spazio di servizio': 'Service area', 'Lato operatore': 'Operator side',
    'Nastro / flusso': 'Conveyor / flow', 'Utenze (aria, energia…)': 'Utilities (air, power…)', 'Attacco': 'Connection point', 'Corsia': 'Aisle',
    'Zona da lasciare libera': 'Keep-clear zone', 'Pilastro': 'Pillar', 'Trave (quota sotto)': 'Beam (clear height)', 'Muro / porta': 'Wall / door',
    'Problema (vedi controlli)': 'Problem (see checks)',
    # data
    'Ingombro linea': 'Line footprint', 'Area macchine': 'Machine area', 'Con spazi di servizio': 'With service areas', 'Superficie locale': 'Hall area',
    'Occupazione': 'Occupancy', 'Ingombro linea (m)': 'Line footprint (m)', 'Area con spazi di servizio (m²)': 'Area with service areas (m²)',
    # fixed notes
    "Quote in millimetri. Posizioni riferite al centro dell'ingombro di ogni macchina, origine nell'angolo indicato in pianta.":
        "Dimensions in millimetres. Positions refer to the centre of each machine footprint, origin at the corner shown on the plan.",
    'Ingombri da documentazione del costruttore; edificio da rilievo in sito o da disegni del cliente.':
        "Footprints from the manufacturer's documentation; building from the site survey or the client's drawings.",
    "Layout indicativo per l'offerta: verificare quote, utenze e accessi in sito prima dell'ordine.":
        'Indicative layout for the quotation: check dimensions, utilities and access on site before ordering.',
    'Nessun conflitto: sovrapposizioni, muri, pilastri, corsie, altezze, porte e collegamenti verificati.':
        'No conflicts: overlaps, walls, pillars, aisles, heights, doors and connections checked.',
    'Layout indicativo per l\'offerta: quote e ingombri da verificare in sito prima dell\'ordine.':
        'Indicative layout for the quotation: dimensions and footprints to be checked on site before ordering.',
    # flows
    'Ottimizzazione dei flussi · prodotto, materiale, personale': 'Workflow optimisation · product, material, people',
    'Prima': 'Before', 'Dopo': 'After', 'Flussi': 'Flows', 'Movimenti carrelli e persone': 'Forklift and people travel', 'Tempo in movimento': 'Time on the move',
    'Incroci carrelli / persone': 'Forklift / people crossings', 'Incrocio carrelli / persone': 'Forklift / people crossing',
    'punti da segnalare o separare': 'points to mark or separate', 'Percorso del prodotto': 'Product path', 'metri per viaggio e per turno': 'metres per trip and per shift',
    'flusso': 'flow', 'tipo': 'type', 'viaggi/turno': 'trips/shift', 'prima m/viaggio': 'before m/trip', 'dopo m/viaggio': 'after m/trip',
    'prima m/turno': 'before m/shift', 'dopo m/turno': 'after m/shift', 'm/viaggio': 'm/trip', 'm/turno': 'm/shift', 'min/turno': 'min/shift',
    'Prodotto': 'Product', 'Materiale': 'Material', 'Personale': 'People',
    'Percorsi più brevi tra i punti di ogni viaggio, attorno a macchine, pilastri, nastri e zone vietate, a 0,4 m di distanza. Velocità: carrelli 1,5 m/s, persone 1,0 m/s. Viaggi per turno da indicazioni del cliente.':
        "Shortest routes between the stops of each trip, around machines, pillars, conveyors and no-go zones, 0.4 m away. Speeds: forklifts 1.5 m/s, people 1.0 m/s. Trips per shift from the client's figures.",
    # plan table (pianta.py without --nudo)
    'stato': 'status', 'nuova': 'new', 'esistente': 'existing', 'L x P x H mm': 'L x W x H mm', 'x mm': 'x mm', 'y mm': 'y mm',
}
TIPI = {'nastro': 'conveyor', 'diretto': 'direct', 'tubo': 'pipe', 'cavo': 'cable', 'corsia': 'aisle', 'vietata': 'no-go zone', 'servizio': 'service zone',
        'pilastro': 'pillar', 'zona vietata': 'no-go zone'}
w = lambda m: TIPI.get(m, m)
PAT = [  # (regex on the Italian text, English replacement function)
    (r'(.+) · variante (\w+)$', lambda m: f'{tr(m[1])} · variant {m[2]}'), (r'[Vv]ariante (\w+)$', lambda m: f'Variant {m[1]}'),
    (r'metri · scala (1:\d+)', lambda m: f'metres · scale {m[1]}'), (r'scala (1:\d+) su (A\d)$', lambda m: f'scale {m[1]} on {m[2]}'),
    (r'(.+) · scala (1:\d+) su (A\d)$', lambda m: f'{m[1]} · scale {m[2]} on {m[3]}'),
    (r'(\d+) errori · (\d+) avvisi', lambda m: f'{m[1]} errors · {m[2]} warnings'),
    (r'(.+) rev\. (\w+)$', lambda m: f'{m[1]} rev. {m[2]}'),
    (r'(.+) per turno$', lambda m: f'{m[1]} per shift'),
    (r'(Nastro|Tubo|Diretto|Cavo) totale$', lambda m: f'Total {w(m[1].lower())}'), (r'(Nastro|Tubo|Diretto|Cavo) \(m\)$', lambda m: f'{w(m[1].lower()).capitalize()} (m)'),
    (r'(nastro|tubo|diretto|cavo) ([\d,]+) m$', lambda m: f'{w(m[1])} {m[2]} m'),
    (r'(.+) sotto trave ([\d,]+) m$', lambda m: f'{m[1]} clear height {m[2]} m'),
    (r'Variante (\S+) · scala (1:\d+) su A3 · (.+)$', lambda m: f'Variant {m[1]} · scale {m[2]} on A3 · {m[3]}'),
    (r'Controlli: (\d+) errori, (\d+) avvisi(.*)$', lambda m: f'Checks: {m[1]} errors, {m[2]} warnings' + '\\P'.join(tr(x) for x in m[3].split('\\P'))),
    # layout_check messages
    (r'(\S+) non ha una posizione \(pos o variante\)', lambda m: f'{m[1]} has no position (pos or variant)'),
    (r'(\S+) e (\S+) si sovrappongono \((.+)\)', lambda m: f'{m[1]} and {m[2]} overlap ({m[3]})'),
    (r'lo spazio di servizio di (\S+) invade (\S+) \((.+)\)', lambda m: f'the service area of {m[1]} runs into {m[2]} ({m[3]})'),
    (r'(\S+) esce dalla pianta \((.+) fuori\)', lambda m: f'{m[1]} sticks out of the plan ({m[2]} outside)'),
    (r'lo spazio di servizio di (\S+) va contro il muro', lambda m: f'the service area of {m[1]} runs into the wall'),
    (r'la corsia (.+) è larga (\d+) mm, meno del minimo (\d+) mm', lambda m: f'aisle {m[1]} is {m[2]} mm wide, under the {m[3]} mm minimum'),
    (r'lo spazio di servizio di (\S+) è su (corsia|vietata|servizio) (.+)', lambda m: f'the service area of {m[1]} is on {w(m[2])} {m[3]}'),
    (r'(\S+) occupa (corsia|vietata|servizio) (.+)', lambda m: f'{m[1]} is on {w(m[2])} {m[3]}'),
    (r"(\S+) è alta (\d+) mm: con il margine supera l'altezza utile (\d+) mm", lambda m: f'{m[1]} is {m[2]} mm high: with the margin it exceeds the clear height {m[3]} mm'),
    (r'(\S+) è alta (\d+) mm, sotto la trave (.+) a quota (\d+) mm', lambda m: f'{m[1]} is {m[2]} mm high, under beam {m[3]} at {m[4]} mm'),
    (r"(\S+): il modulo (\S+) non passa da nessuna porta \(margine (\d+) mm\).*", lambda m: f'{m[1]}: module {m[2]} fits through no door ({m[3]} mm margin): smaller modules or an opening needed'),
    (r'collegamento (.+) → (.+): attacco o utenza inesistente.*', lambda m: f'connection {m[1]} → {m[2]}: missing connection point or utility, or machine without position'),
    (r'(\S+) e (\S+) devono toccarsi ma distano (\d+) mm \(Δz (.+)\)', lambda m: f'{m[1]} and {m[2]} must touch but are {m[3]} mm apart (Δz {m[4]})'),
    (r'(\S+) e (\S+) sono a quote diverse: Δz (.+)', lambda m: f'{m[1]} and {m[2]} are at different heights: Δz {m[3]}'),
    (r'il collegamento (.+) → (.+) passa sopra o attraverso (\S+)', lambda m: f'connection {m[1]} → {m[2]} runs over or through {m[3]}'),
    (r'il collegamento (.+) → (\S+) attraversa la corsia (.+) a (\d+) mm da terra \(libero minimo (\d+)\)', lambda m: f'connection {m[1]} → {m[2]} crosses aisle {m[3]} at {m[4]} mm (minimum clearance {m[5]})'),
    (r'il collegamento (.+) → (\S+) attraversa (pilastro|vietata|zona vietata) (.+)', lambda m: f'connection {m[1]} → {m[2]} crosses {w(m[3])} {m[4]}'),
    (r'(.+) attraversa (pilastro) (.+)', lambda m: f'{m[1]} crosses {w(m[2])} {m[3]}'),
]
PAT = [(re.compile(p), f) for p, f in PAT]
EXTRA = {}  # project words from layout.json "traduzioni": {"testo italiano": "English text"}


def tr(s, lang='en'):
    if lang != 'en' or not s.strip():
        return s
    t = s.strip()
    for k in sorted(EXTRA, key=len, reverse=True):  # project words, also inside longer texts
        t2 = re.sub(r'(?<!\w)' + re.escape(k) + r'(?!\w)', EXTRA[k], t)
        if t2 != t:
            s, t = s.replace(t, t2), t2
    out = EN.get(t)
    if out is None:
        for p, f in PAT:
            m = p.fullmatch(t)
            if m:
                out = f(m)
                break
    out = re.sub(r'(?<=\d),(?=\d)', '.', out if out is not None else t)  # 1,5 -> 1.5
    return s.replace(t, out)


def tr_html(doc, lang='en'):
    """Every text node of the page through tr(); <style> and attributes untouched."""
    if lang != 'en':
        return doc
    head, body = doc.split('<body>', 1)
    fix = lambda m: '>' + html.escape(tr(html.unescape(m[1]), lang), quote=False) + '<'
    return head.replace('lang="it"', 'lang="en"') + '<body>' + re.sub(r'>([^<>]+)<', fix, body)


if __name__ == '__main__':  # self-check
    assert tr('Variante A') == 'Variant A' and tr('Pianta · variante B') == 'Plan · variant B'
    assert tr('0 errori · 1 avvisi') == '0 errors · 1 warnings' and tr('nastro 1,65 m') == 'conveyor 1.65 m'
    assert tr('il collegamento M2.out → M3.in attraversa pilastro P1') == 'connection M2.out → M3.in crosses pillar P1'
    assert tr('Carroponte sotto trave 4,20 m') == 'Carroponte clear height 4.20 m' and tr('Riempitrice', 'it') == 'Riempitrice'
    assert tr_html('<html lang="it"><body><b>Legenda</b> <i>9,3</i></body>') == '<html lang="en"><body><b>Legend</b> <i>9.3</i></body>'
    print('OK lingua')
