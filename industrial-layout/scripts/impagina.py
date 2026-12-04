#!/usr/bin/env python3
# Paginated layout documents from layout.json: logo, title block, legend, machine table, key figures, checks, notes, revisions, approval.
# usage: uv run --with ezdxf --with pymupdf --with pillow --with shapely python impagina.py layout.json <out_dir>
#          [--modello tavola|scheda|presentazione|flussi] [--variante A] [--stile bianco|nero|panna|blueprint] [--render <dir con <var>_vista_34_a.png…>]
#          [--prima A --dopo B]  (flussi: before/after of product, material and people flows; default the first two variants)
# tavola = one A3 landscape technical sheet · scheda = A4 portrait one-pager for email · presentazione = A3 landscape document
# (cover, one plan per variant, 3D views, variant comparison, notes and approval). Writes <out>/<modello>_<var>.html, .pdf, .png (first page).
# The plan is pianta.py --nudo: vector SVG placed at its true size, so the stated scale holds on paper. Chrome prints the PDF.
import sys, os, subprocess, datetime, html, re, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layout_lib import load, poses, stile, it
from layout_check import check
from lingua import tr_html

K = os.path.dirname(os.path.abspath(__file__))
CSS = os.path.join(K, '..', 'assets', 'impaginazione', 'fogli.css')
CHROME = next((p for p in ('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Chromium.app/Contents/MacOS/Chromium',
                           shutil.which('google-chrome') or '', shutil.which('chromium') or '') if p and os.path.exists(p)), None)

a = sys.argv[1:]
opt = {}
for k in ('--modello', '--variante', '--stile', '--render', '--prima', '--dopo', '--lingua'):
    if k in a:
        opt[k[2:]] = a.pop(a.index(k) + 1)
        a.remove(k)
src, out = os.path.abspath(a[0]), os.path.abspath(a[1])
d = load(src)
here = os.path.dirname(src)
modello = opt.get('modello', 'tavola')
var = opt.get('variante') or d.get('variante')
vars_ = list(d.get('varianti', {})) or [None]
ST = stile(d, opt.get('stile'))
LANG = opt.get('lingua') or d.get('lingua') or 'it'
import lingua; lingua.EXTRA.update(d.get('traduzioni', {}))
P = d.get('impaginazione', {})
esc = lambda s: html.escape(str(s))
rgb = lambda c: '#%02x%02x%02x' % tuple(c)
mixc = lambda a_, b_, k: rgb(round(x * (1 - k) + y * k) for x, y in zip(a_, b_))
lum = lambda c: 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
today = datetime.date.today().strftime('%d/%m/%Y')
renders = opt.get('render') and os.path.abspath(opt['render'])
os.makedirs(out, exist_ok=True)
M = {m['id']: m for m in d['macchine']}
sp = d.get('spazio') or {}


def pianta(v, w, h, fl=False):
    """Drawing-only plan for a w x h mm frame: (svg path, scale denominator)."""
    cmd = [sys.executable, os.path.join(K, 'pianta.py'), src, out] + ([v] if v else []) + ['--nudo', f'{w}x{h}'] + (['--stile', opt['stile']] if opt.get('stile') else []) + (['--flussi'] if fl else []) + ['--lingua', LANG]
    r = subprocess.run(cmd, capture_output=True, text=True)
    m = re.search(r'scala 1:(\d+)', r.stdout)
    if not m:
        sys.exit('ERR pianta.py: ' + (r.stdout + r.stderr)[-500:])
    svg = os.path.join(out, f"pianta_{v or 'base'}" + (f"_{opt['stile']}" if opt.get('stile') else '') + ('_flussi' if fl else '') + '_nudo' + ('_en' if LANG == 'en' else '') + '.svg')
    return svg, int(m.group(1))


def render(v, cam):
    f = renders and os.path.join(renders, f"{v or 'base'}_{cam}.png")
    return f if f and os.path.exists(f) else None


def logo_html(small=False):
    f = P.get('logo_chiaro') if lum(ST['bg']) < 128 and P.get('logo_chiaro') else P.get('logo')  # light version on dark styles
    if f:
        return f'<img src="file://{esc(os.path.join(here, f))}" alt="logo">'
    return f'<span class="wordmark">{esc(P.get("azienda", {}).get("nome", d.get("cliente", "")))}</span>'


def legenda(v):
    """Only what is on the drawing."""
    ps = poses(d, v)
    on = lambda i: i in ps
    acc, ink, ex = rgb(ST['nuova']), rgb(ST['ink']), rgb(ST['esistente'])
    sw = lambda body: f'<svg viewBox="0 0 90 52">{body}</svg>'
    items = []
    if any(on(i) and M[i].get('stato') != 'esistente' for i in M):
        items.append(('Macchina nuova', sw(f'<rect x="4" y="8" width="82" height="36" fill="{acc}" fill-opacity=".3" stroke="{acc}" stroke-width="4"/>')))
    if any(on(i) and M[i].get('stato') == 'esistente' for i in M):
        items.append(('Macchina esistente', sw(f'<rect x="4" y="8" width="82" height="36" fill="{ex}" fill-opacity=".3" stroke="{ex}" stroke-width="4"/>')))
    if any(any(M[i].get('rispetto', [])) for i in M if on(i)):
        items.append(('Spazio di servizio', sw(f'<rect x="4" y="8" width="82" height="36" fill="none" stroke="{mixc(ST["nuova"], ST["bg"], .5)}" stroke-width="3" stroke-dasharray="10 6"/>')))
    items.append(('Lato operatore', sw(f'<line x1="4" y1="16" x2="86" y2="16" stroke="{acc}" stroke-width="4"/><path d="M37 16h16l-8 14z" fill="{acc}"/>')))
    tipi = {c.get('tipo', 'nastro') for c in d.get('collegamenti', [])}
    if tipi & {'nastro', 'diretto'}:
        items.append(('Nastro / flusso', sw(f'<rect x="4" y="16" width="82" height="20" fill="{mixc(ST["ink"], ST["bg"], .5)}" fill-opacity=".55" stroke="{acc}" stroke-width="2"/><path d="M38 18l14 8-14 8z" fill="{acc}"/>')))
    if tipi - {'nastro', 'diretto'} or sp.get('utenze'):
        items.append(('Utenze (aria, energia…)', sw('<line x1="4" y1="26" x2="70" y2="26" stroke="#00a06e" stroke-width="3" stroke-dasharray="10 6"/><circle cx="78" cy="26" r="7" fill="none" stroke="#00a06e" stroke-width="3"/>')))
    if any(m.get('attacchi') for m in M.values()):
        items.append(('Attacco', sw(f'<circle cx="45" cy="26" r="7" fill="none" stroke="{acc}" stroke-width="3"/>')))
    tz = {z['tipo'] for z in sp.get('zone', [])}
    hatch = lambda c: f'<pattern id="h{c[1:]}" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="9" stroke="{c}" stroke-width="2.4"/></pattern>'
    if 'corsia' in tz:
        items.append(('Corsia', sw(f'<defs>{hatch("#c89600")}</defs><rect x="4" y="8" width="82" height="36" fill="url(#hc89600)" stroke="#c89600" stroke-width="2"/>')))
    if 'vietata' in tz:
        items.append(('Zona da lasciare libera', sw(f'<defs>{hatch("#c83228")}</defs><rect x="4" y="8" width="82" height="36" fill="url(#hc83228)" stroke="#c83228" stroke-width="2"/>')))
    if sp.get('pilastri'):
        items.append(('Pilastro', sw(f'<rect x="33" y="14" width="24" height="24" fill="{rgb(ST["muro"])}"/>')))
    if sp.get('travi'):
        items.append(('Trave (quota sotto)', sw(f'<rect x="4" y="14" width="82" height="24" fill="none" stroke="{ink}" stroke-width="2.5" stroke-dasharray="12 6"/>')))
    if sp.get('pianta'):
        items.append(('Muro / porta', sw(f'<rect x="4" y="20" width="30" height="12" fill="{rgb(ST["muro"])}"/><rect x="56" y="20" width="30" height="12" fill="{rgb(ST["muro"])}"/>')))
    if check(d, v)[0]:
        items.append(('Problema (vedi controlli)', sw('<rect x="8" y="10" width="74" height="32" rx="14" fill="none" stroke="#dc0000" stroke-width="4"/>')))
    return '<div class="legenda">' + ''.join(f'<div>{s}<span>{esc(t)}</span></div>' for t, s in items) + '</div>'


def tabella(v):
    ps = poses(d, v)
    rows = ''.join(f'<tr><td><span class="sw" style="background:{rgb(ST["esistente"] if M[i].get("stato") == "esistente" else ST["nuova"])}"></span><b>{esc(i)}</b></td>'
                   f'<td>{esc(M[i].get("nome", ""))}</td><td class="r num">{"×".join(str(x) for x in M[i]["dim"])}</td>'
                   f'<td class="r num">{ps[i][0]:.0f}</td><td class="r num">{ps[i][1]:.0f}</td><td class="r num">{ps[i][2]:.0f}°</td></tr>' for i in M if i in ps)
    return f'<table><tr><th>id</th><th>macchina</th><th class="r">L×P×H mm</th><th class="r">x</th><th class="r">y</th><th class="r">rot</th></tr>{rows}</table>'


def dati(num):
    cells = []
    if 'ingombro' in num:
        cells += [('Ingombro linea', f'{it(num["ingombro"][0], 1)} × {it(num["ingombro"][1], 1)}', 'm'), ('Area macchine', it(num['area'], 1), 'm²'),
                  ('Con spazi di servizio', it(num['area_servizio'], 1), 'm²')]
    if 'pianta' in num:
        cells += [('Superficie locale', it(num['pianta'], 0), 'm²'), ('Occupazione', it(num['occupazione'], 0), '%')]
    cells += [(f'{t.capitalize()} totale', it(l, 1), 'm') for t, l in num['collegamenti'].items() if l > 0.01]
    return '<div class="dati">' + ''.join(f'<div><div class="k">{esc(k)}</div><div class="v num">{v}<small>{u}</small></div></div>' for k, v, u in cells) + '</div>'


def controlli(pr):
    if not pr:
        return '<ul class="controlli"><li><span class="ok">✓</span><span>Nessun conflitto: sovrapposizioni, muri, pilastri, corsie, altezze, porte e collegamenti verificati.</span></li></ul>'
    return '<ul class="controlli">' + ''.join(f'<li><span class="tag">!{n}</span><span>{"<b>Errore</b> · " if l == "ERRORE" else ""}{esc(t)}</span></li>' for n, (l, t, _) in enumerate(pr, 1)) + '</ul>'


NOTE = ["Quote in millimetri. Posizioni riferite al centro dell'ingombro di ogni macchina, origine nell'angolo indicato in pianta.",
        "Ingombri da documentazione del costruttore; edificio da rilievo in sito o da disegni del cliente.",
        "Layout indicativo per l'offerta: verificare quote, utenze e accessi in sito prima dell'ordine."]


def note():
    return '<ul class="note">' + ''.join(f'<li>{esc(n)}</li>' for n in P.get('note', []) + NOTE) + '</ul>'


def cartiglio(v, den, fmt, foglio='1/1'):
    rv = P.get('revisioni') or [{'rev': 'A', 'data': today, 'descrizione': 'Prima emissione'}]
    last = rv[-1]
    cell = lambda k, val, cls='': f'<div class="{cls}"><div class="k">{esc(k)}</div><div class="v">{val}</div></div>'
    return ('<div class="cartiglio">'
            + cell('Cliente', esc(d.get('cliente', '—')), 's3') + cell('Commessa / offerta', esc(P.get('offerta', '—')), 's3')
            + cell('Oggetto', esc(f"Layout di installazione · variante {v}" if v else 'Layout di installazione'), 's6')
            + cell('Disegno n.', f'<span class="grande">{esc(P.get("disegno", "LAY-001"))}</span>', 's2') + cell('Rev.', f'<span class="grande">{esc(last["rev"])}</span>')
            + cell('Scala', f'<span class="grande">1:{den}</span>') + cell('Formato', fmt) + cell('Foglio', foglio)
            + cell('Data', esc(last['data'])) + cell('Redatto', esc(P.get('redatto', '—'))) + cell('Verificato', esc(P.get('verificato', '—')))
            + cell('Approvazione cliente (data e firma)', '<div class="firma"></div>', 's3')
            + '<div class="s6"><table class="rev"><tr><th>rev</th><th>data</th><th>descrizione</th></tr>'
            + ''.join(f'<tr><td>{esc(r["rev"])}</td><td class="num">{esc(r["data"])}</td><td>{esc(r["descrizione"])}</td></tr>' for r in rv[-3:]) + '</table></div></div>')


def scala_grafica(den):
    step = next(s for s in (500, 1000, 2000, 5000, 10000, 20000) if s / den >= 6)  # mm on site per segment, >= 6 mm on paper
    w = step / den
    return (f'<div class="scala-grafica"><div><div class="barra">{"".join(f"<i style=width:{w}mm></i>" for _ in range(4))}</div>'
            f'<div class="tacche num" style="width:{4 * w}mm">' + ''.join(f'<span>{it(k * step / 1000, 0 if step >= 1000 else 1)}</span>' for k in range(5))
            + f'</div></div><div class="k">metri · scala 1:{den}</div></div>')


def nord():
    if 'nord' not in P:
        return ''
    return f'<div class="nord"><svg viewBox="0 0 40 40" width="11mm" style="transform:rotate({P["nord"]}deg)"><circle cx="20" cy="20" r="18" fill="none" stroke="currentColor" stroke-width="1"/><path d="M20 4l7 26-7-5-7 5z" fill="currentColor"/></svg>N</div>'


def marchio():
    az = P.get('azienda', {})
    righe = '<br>'.join(esc(x) for x in (az.get('indirizzo'), az.get('contatti')) if x)
    return f'<div class="marchio">{logo_html()}<div class="azienda">{righe}</div></div>'


def disegno(v, w, h, titolo, fl=False):
    svg, den = pianta(v, w, h, fl)
    return den, (f'<div class="disegno"><div class="testata"><span class="titolo">{esc(titolo)}</span><span class="k">quote in mm</span></div>'
                 f'<img class="pianta" src="file://{esc(svg)}" style="width:{w}mm;height:{h}mm">{scala_grafica(den)}{nord()}</div>')


def tavola(v):
    pr, _, num = check(d, v)
    den, dis = disegno(v, 286, 226, f"Pianta di layout · variante {v}" if v else "Pianta di layout")
    dis = dis[:-len('</div>')] + f'<div class="note-disegno"><h2>Note</h2>{note()}</div></div>'
    return f'''<section class="page a3l"><div class="frame"><div class="tavola">{dis}<div class="colonna">
  <div class="blocco">{marchio()}</div>
  <div class="blocco progetto"><div class="k">Progetto</div><h1>{esc(d.get("progetto", "Layout"))}</h1>
    <div class="cliente">{esc(d.get("cliente", ""))}{" · " + esc(P["luogo"]) if P.get("luogo") else ""}</div>
    <div class="chips"><span class="chip pieno">{"Variante " + esc(v) if v else "Layout"}</span><span class="chip">{esc(d.get("livello", ""))}</span><span class="chip">{num["errori"]} errori · {num["avvisi"]} avvisi</span></div></div>
  <div class="blocco"><h2>Legenda</h2>{legenda(v)}</div>
  <div class="blocco"><h2>Macchine <span>posizioni in mm</span></h2>{tabella(v)}</div>
  <div class="blocco"><h2>Dati del layout</h2>{dati(num)}</div>
  <div class="blocco cresce"><h2>Controlli</h2>{controlli(pr)}</div>
  {cartiglio(v, den, "A3")}
</div></div></div></section>'''


def scheda(v):
    pr, _, num = check(d, v)
    den, dis = disegno(v, 128, 98, "Pianta")
    hero = render(v, 'vista_34_a') or render(v, 'pianta')
    return f'''<section class="page a4p"><div class="frame"><div class="scheda">
  <div class="testa"><div><div class="k">Layout di installazione{" · variante " + esc(v) if v else ""}</div><h1>{esc(d.get("progetto", "Layout"))}</h1>
    <div class="k" style="margin-top:1mm">{esc(d.get("cliente", ""))} · {today}</div></div>{marchio()}</div>
  <div class="hero" style="background-image:url('file://{esc(hero or "")}')">{'<span class="didascalia k">Vista 3D</span>' if hero else ''}</div>
  <div class="corpo">{dis}<div class="lato">
    <div class="blocco"><h2>Dati</h2>{dati(num)}</div><div class="blocco"><h2>Legenda</h2>{legenda(v)}</div>
    <div class="blocco"><h2>Controlli</h2>{controlli(pr)}</div></div></div>
  <div style="padding:3mm 5mm;border-top:0.35mm solid var(--ink);display:flex;justify-content:space-between;gap:6mm">{note()}<div class="k num" style="white-space:nowrap">{esc(P.get("disegno", "LAY-001"))} · scala 1:{den} su A4</div></div>
</div></div></section>'''


def pagina(titolo, sotto, corpo, n, tot, piena=False):
    return f'''<section class="page a3l"><div class="frame"><div class="pagina">
  <div class="su"><span class="titolo">{esc(titolo)}</span><span class="k">{esc(sotto)}</span></div>
  <div class="contenuto{' piena' if piena else ''}">{corpo}</div>
  <div class="giu"><span>{logo_html()}</span><span>{esc(d.get("progetto", ""))} · {esc(d.get("cliente", ""))}</span><span class="num">{n} / {tot}</span></div>
</div></div></section>'''


def presentazione():
    vs = vars_
    viste = [(c, t) for c, t in (('vista_34_a', 'Vista d’insieme'), ('vista_34_b', 'Vista opposta'), ('occhio', 'Ad altezza d’uomo'), ('pianta', 'Dall’alto')) if render(var, c)]
    tot = 1 + len(vs) + bool(viste) + (len(vs) > 1) + 1
    hero = render(var, 'vista_34_a')
    pages = [f'''<section class="page a3l"><div class="frame"><div class="cover" style="background-image:url('file://{esc(hero or "")}')"><div class="velo"></div>
  <div class="testo"><div>{logo_html()}</div><div><div class="riga"></div><div class="k">Proposta di layout</div><h1>{esc(d.get("progetto", "Layout"))}</h1>
  <div class="sotto">{esc(d.get("cliente", ""))}{" · " + esc(P["luogo"]) if P.get("luogo") else ""}</div></div>
  <div class="meta"><div><div class="k">Data</div><div class="v">{today}</div></div><div><div class="k">Varianti</div><div class="v">{len([v for v in vs if v]) or 1}</div></div>
  <div><div class="k">Documento</div><div class="v">{esc(P.get("disegno", "LAY-001"))} rev. {esc((P.get("revisioni") or [{"rev": "A"}])[-1]["rev"])}</div></div></div></div></div></div></section>''']
    n = 2
    for v in vs:
        pr, _, num = check(d, v)
        den, dis = disegno(v, 300, 236, f"Pianta · variante {v}" if v else "Pianta")
        side = f'<div class="colonna" style="border-left:0.35mm solid var(--ink)"><div class="blocco"><h2>Dati</h2>{dati(num)}</div><div class="blocco"><h2>Legenda</h2>{legenda(v)}</div><div class="blocco"><h2>Macchine</h2>{tabella(v)}</div><div class="blocco cresce"><h2>Controlli</h2>{controlli(pr)}</div></div>'
        pages.append(pagina(f"Variante {v}" if v else "Layout", f"scala 1:{den} su A3", dis.replace('class="disegno"', 'class="disegno" style="border-right:0"') + side, n, tot))
        n += 1
    if viste:
        figs = ''.join(f'<figure style="background-image:url(\'file://{esc(render(var, c))}\')"><figcaption>{esc(t)}</figcaption></figure>' for c, t in viste)
        pages.append(pagina('Viste 3D', f'variante {var}' if var else '', f'<div class="viste">{figs}</div>', n, tot, True))
        n += 1
    if len(vs) > 1:
        nums = {v: check(d, v)[2] for v in vs}
        righe = [('Ingombro linea (m)', lambda x: x['ingombro'][0] * x['ingombro'][1], lambda x: f"{it(x['ingombro'][0], 1)} × {it(x['ingombro'][1], 1)}"),
                 ('Area con spazi di servizio (m²)', lambda x: x['area_servizio'], lambda x: it(x['area_servizio'], 1))]
        righe += [(f'{t.capitalize()} (m)', (lambda t: lambda x: x['collegamenti'].get(t, 0))(t), (lambda t: lambda x: it(x['collegamenti'].get(t, 0), 1))(t)) for t in sorted({t for x in nums.values() for t, l in x['collegamenti'].items() if l > 0.01})]
        righe += [('Errori', lambda x: x['errori'], lambda x: str(x['errori'])), ('Avvisi', lambda x: x['avvisi'], lambda x: str(x['avvisi']))]
        body = ''.join('<tr><td>' + esc(k) + '</td>' + ''.join(f'<td class="r num{" migliore" if key(nums[v]) == min(key(nums[w]) for w in vs) else ""}">{fmt(nums[v])}</td>' for v in vs) + '</tr>' for k, key, fmt in righe)
        pages.append(pagina('Confronto varianti', 'in evidenza il valore migliore', f'<div class="confronto"><table><tr><th></th>{"".join(f"<th class=r>Variante {esc(v)}</th>" for v in vs)}</tr>{body}</table></div>', n, tot, True))
        n += 1
    den = pianta(var, 300, 236)[1]
    pages.append(pagina('Note e approvazione', '', f'<div class="confronto"><h2>Note</h2>{note()}<div style="margin-top:10mm;max-width:250mm">{cartiglio(var, den, "A3", f"{tot}/{tot}")}</div></div>', n, tot, True))
    return ''.join(pages)


def foglio_flussi():
    from flussi import flussi, confronto, delta, TIPI
    A = opt.get('prima') or vars_[0]
    B = opt.get('dopo') or (vars_[1] if len(vars_) > 1 else None)
    two = B is not None and B != A
    w = 190 if two else 384

    def pan(v, tag, cls):
        dis = disegno(v, w, 150, f"variante {v}" if v else "", True)[1]
        return dis.replace('<div class="testata"><span class="titolo">', f'<div class="testata"><span class="titolo"><span class="fase {cls}">{tag}</span>', 1)

    piante = pan(A, 'Prima' if two else 'Flussi', 'prima' if two else '') + (pan(B, 'Dopo', 'dopo') if two else '')
    seg = lambda c, t: (f'<svg viewBox="0 0 90 20"><path d="M4 10H76" stroke="{c}" stroke-width="{7 if t == "prodotto" else 5}" stroke-linecap="round"/>'
                        f'<path d="M74 3l14 7-14 7z" fill="{c}"/></svg>')
    leg = ''.join(f'<div>{seg(rgb(T["colore"]), t)}<span>{esc(T["nome"])}</span></div>' for t, T in TIPI.items())
    leg += '<div><svg viewBox="0 0 90 20"><circle cx="45" cy="10" r="7" fill="none" stroke="#dc0000" stroke-width="3"/></svg><span>Incrocio carrelli / persone</span></div>'
    good = lambda x: 'meglio' if x < -0.5 else ('peggio' if x > 0.5 else '')
    dash = lambda f, x: '—' if f['tipo'] == 'prodotto' else x
    sw = lambda f: f'<td><span class="sw" style="background:{rgb(f["colore"])}"></span>{esc(f["id"])}</td><td>{esc(TIPI[f["tipo"]]["nome"])}</td>'
    if two:
        c = confronto(d, A, B)
        kpi = [('Movimenti carrelli e persone', f"{it(c['metri'][2], 0)}<small>%</small>", f"{it(c['metri'][0], 0)} → {it(c['metri'][1], 0)} m per turno", good(c['metri'][2])),
               ('Tempo in movimento', f"{it((c['ore'][1] - c['ore'][0]) * 60, 0)}<small>min/turno</small>", f"{it(c['ore'][0] * 60, 0)} → {it(c['ore'][1] * 60, 0)} min per turno", good(c['ore'][2])),
               ('Incroci carrelli / persone', f"{c['incroci'][0]} → {c['incroci'][1]}", 'punti da segnalare o separare', good(c['incroci'][1] - c['incroci'][0]))]
        lin = [(f, g) for f, g in c['righe'] if f['tipo'] == 'prodotto']
        if lin:
            f, g = lin[0]
            dl = delta(f['m_viaggio'], g['m_viaggio'])
            kpi.append(('Percorso del prodotto', f"{it(dl, 0)}<small>%</small>", f"{it(f['m_viaggio'], 1)} → {it(g['m_viaggio'], 1)} m", good(dl)))
        rows = ''.join(f'<tr>{sw(f)}<td class="r num">{dash(f, f["viaggi"])}</td><td class="r num">{it(f["m_viaggio"], 1)}</td><td class="r num">{it(g["m_viaggio"], 1)}</td>'
                       f'<td class="r num">{dash(f, it(f["m_turno"], 0))}</td><td class="r num">{dash(f, it(g["m_turno"], 0))}</td>'
                       f'<td class="r num {good(delta(f["m_viaggio"], g["m_viaggio"]))}">{it(delta(f["m_viaggio"], g["m_viaggio"]), 0)}%</td></tr>' for f, g in c['righe'])
        tab = ('<table><tr><th>flusso</th><th>tipo</th><th class="r">viaggi/turno</th><th class="r">prima m/viaggio</th><th class="r">dopo m/viaggio</th>'
               f'<th class="r">prima m/turno</th><th class="r">dopo m/turno</th><th class="r">Δ</th></tr>{rows}</table>')
    else:
        r = flussi(d, A)
        tt = r['totali']
        kpi = [('Movimenti carrelli e persone', f"{it(tt['materiale']['m_turno'] + tt['personale']['m_turno'], 0)}<small>m/turno</small>", '', ''),
               ('Tempo in movimento', f"{it(tt['materiale']['min_turno'] + tt['personale']['min_turno'], 0)}<small>min/turno</small>", '', ''),
               ('Incroci carrelli / persone', str(len(r['incroci'])), 'punti da segnalare o separare', '')]
        rows = ''.join(f'<tr>{sw(f)}<td class="r num">{dash(f, f["viaggi"])}</td><td class="r num">{it(f["m_viaggio"], 1)}</td>'
                       f'<td class="r num">{dash(f, it(f["m_turno"], 0))}</td></tr>' for f in r['flussi'])
        tab = f'<table><tr><th>flusso</th><th>tipo</th><th class="r">viaggi/turno</th><th class="r">m/viaggio</th><th class="r">m/turno</th></tr>{rows}</table>'
    kpis = ''.join(f'<div class="kpi {cl}"><div class="k">{esc(k)}</div><div class="n num">{v}</div><div class="s">{esc(s_)}</div></div>' for k, v, s_, cl in kpi)
    nota = ("Percorsi più brevi tra i punti di ogni viaggio, attorno a macchine, pilastri, nastri e zone vietate, a 0,4 m di distanza. "
            "Velocità: carrelli 1,5 m/s, persone 1,0 m/s. Viaggi per turno da indicazioni del cliente.")
    return (f'<section class="page a3l"><div class="frame"><div class="flussi">'
            f'<div class="fl-testa"><div><div class="k">Ottimizzazione dei flussi · prodotto, materiale, personale</div><h1>{esc(d.get("progetto", "Layout"))}</h1>'
            f'<div class="k" style="margin-top:1mm">{esc(d.get("cliente", ""))} · {today}</div></div>{marchio()}</div>'
            f'<div class="fl-piante{"" if two else " una"}">{piante}</div>'
            f'<div class="fl-sotto"><div class="kpis">{kpis}</div><div class="blocco"><h2>Flussi <span>metri per viaggio e per turno</span></h2>{tab}</div>'
            f'<div class="blocco"><h2>Legenda</h2><div class="legenda fl-leg">{leg}</div><ul class="note" style="margin-top:2.5mm"><li>{esc(nota)}</li></ul></div></div>'
            '</div></div></section>')


body = {'flussi': foglio_flussi, 'tavola': lambda: tavola(var), 'scheda': lambda: scheda(var), 'presentazione': presentazione}[modello]()
dark = lum(ST['bg']) < 128
css_vars = (f"--bg:{rgb(ST['bg'])};--ink:{rgb(ST['ink'])};--accent:{rgb(ST['nuova'])};--on-accent:{'#0b1a2e' if lum(ST['nuova']) > 160 else '#ffffff'};"
            f"--muted:{mixc(ST['ink'], ST['bg'], .42)};--line:{mixc(ST['ink'], ST['bg'], .78)};--panel:{mixc(ST['ink'], ST['bg'], .93)}")
size = '210mm 297mm' if modello == 'scheda' else '420mm 297mm'
doc = f'<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><title>{esc(d.get("progetto", "Layout"))}</title><link rel="stylesheet" href="file://{os.path.abspath(CSS)}"><style>:root{{{css_vars}}} @page{{size:{size}}}{" .marchio img{filter:brightness(0) invert(1)}" if dark and P.get("logo_chiaro") is None else ""}</style></head><body>{body}</body></html>'
doc = tr_html(doc, LANG)
stem = os.path.join(out, (f"flussi_{opt.get('prima') or vars_[0]}" if modello == 'flussi' else f"{modello}_{var or 'base'}")+ (f"_{opt['stile']}" if opt.get('stile') else '') + ('_en' if LANG == 'en' else ''))
open(stem + '.html', 'w', encoding='utf-8').write(doc)
if not CHROME:
    sys.exit(f"ERR serve Chrome o Chromium per il PDF; l'HTML è in {stem}.html")
subprocess.run([CHROME, '--headless', '--disable-gpu', '--no-pdf-header-footer', '--allow-file-access-from-files', f'--print-to-pdf={stem}.pdf', 'file://' + stem + '.html'], capture_output=True)
import pymupdf
pdf = pymupdf.open(stem + '.pdf')
pdf[0].get_pixmap(dpi=110).save(stem + '.png')
print(f"IMPAGINA {stem}.pdf pagine {len(pdf)} · anteprima {stem}.png")
