#!/usr/bin/env python3
# 2D layout drawing from layout.json: layered DXF (opens in AutoCAD, FreeCAD, DraftSight) + A3 PDF at a standard scale + PNG preview.
# usage: uv run --with ezdxf --with pymupdf --with pillow --with shapely python pianta.py layout.json <out_dir> [variante] [--stile bianco|nero|panna|blueprint] [--flussi]
# Draws the client's building DXF/DWG (spazio.sfondo) and the scan section (spazio.sezione_scan) underneath, the problems found by layout_check in red.
import sys, os, math, datetime, subprocess, tempfile, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ezdxf
from ezdxf import colors
from ezdxf.enums import TextEntityAlignment
from ezdxf.addons import Importer
from ezdxf.addons.drawing import RenderContext, Frontend, layout, pymupdf, config
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from lingua import tr as tr_lang
from layout_lib import load, poses, rect, box, endpoint, wall_angle, to_world, it, stile
from layout_check import check, zones
from flussi import flussi, TIPI

args = sys.argv[1:]
st_name = args.pop(args.index('--stile') + 1) if '--stile' in args else None
LANG = args.pop(args.index('--lingua') + 1) if '--lingua' in args else None
nudo = args.pop(args.index('--nudo') + 1) if '--nudo' in args else None  # WxH mm: drawing only, for a frame of the paginated sheet
fl = '--flussi' in args  # draw the work flows (flussi.py) over the plan
args = [a for a in args if a not in ('--stile', '--nudo', '--flussi', '--lingua')]
FW, FH = map(float, nudo.split('x')) if nudo else (400, 277)
src, out = args[0], args[1]
d = load(src)
var = args[2] if len(args) > 2 else d.get('variante')
ST = stile(d, st_name)
LANG = LANG or d.get('lingua') or 'it'
import lingua; lingua.EXTRA.update(d.get('traduzioni', {}))
T = lambda x: tr_lang(x, LANG)
here = os.path.dirname(os.path.abspath(src))
M = {m['id']: m for m in d['macchine']}
ps = poses(d, var)
ids = [i for i in M if i in ps]
new = [i for i in ids if M[i].get('stato') != 'esistente']
sp = d.get('spazio') or {}
room = Polygon(sp['pianta']) if sp.get('pianta') else None
BRAND, INK, BG = ST['nuova'], ST['ink'], ST['bg']
mix = lambda a, b, k=0.5: tuple(round(x * (1 - k) + y * k) for x, y in zip(a, b))
problems, misure, _ = check(d, var)

doc = ezdxf.new('R2018', setup=True)
doc.units = ezdxf.units.MM
msp = doc.modelspace()
for n, c in {'SFONDO': mix(INK, BG, 0.6), 'SCAN': mix(INK, BG, 0.45), 'EDIFICIO': ST['muro'], 'PILASTRI': ST['muro'], 'ZONE': (200, 150, 0), 'VIETATE': (200, 50, 40),
             'TRAVI': mix(INK, BG, 0.3), 'UTENZE': (0, 160, 110), 'ESISTENTI': ST['esistente'], 'NUOVE': BRAND, 'RISPETTI': mix(BRAND, BG),
             'COLLEGAMENTI': BRAND, 'QUOTE': INK, 'TESTI': INK, 'PROBLEMI': (220, 0, 0),
             **({'FLUSSO_' + t.upper(): T['colore'] for t, T in TIPI.items()} if fl else {})}.items():
    doc.layers.add(n, true_color=colors.rgb2int(c))

# scale: the smallest standard one that fits drawing + dimensions + table + title on A3 landscape
geo = [Polygon(rect(M[i], ps[i], M[i].get('rispetto', [0, 0, 0, 0]))) for i in ids] + ([room.buffer(250)] if room else [])
x0, y0, x1, y1 = unary_union(geo).bounds
for den in (20, 25, 50, 100, 150, 200, 250, 500, 1000, 2000):
    t = 2.5 * den  # text height in model mm = 2.5 mm on paper
    if (x1 - x0 + 10 * t) / den <= FW and (y1 - y0 + 10 * t + (0 if nudo else (len(ids) + 9) * 1.8 * t)) / den <= FH:
        break
s = 0.72 * t  # small text


def text(s_, xy, h=None, layer='TESTI', align=TextEntityAlignment.MIDDLE_CENTER):
    msp.add_text(T(s_), height=h or s, dxfattribs={'layer': layer}).set_placement(xy, align=align)


def fill(g, layer, alpha=0.0, rgb=None, pattern=None):
    for p in getattr(g, 'geoms', [g]):
        if p.geom_type != 'Polygon' or p.is_empty:
            continue
        h = msp.add_hatch(dxfattribs={'layer': layer})
        if pattern:
            h.set_pattern_fill(pattern, scale=den * 0.6)
        else:
            h.set_solid_fill(rgb=rgb) if rgb else None
        h.paths.add_polyline_path(list(p.exterior.coords)[:-1], is_closed=True, flags=1)
        for r in p.interiors:
            h.paths.add_polyline_path(list(r.coords)[:-1], is_closed=True, flags=0)
        h.transparency = alpha


def outline(pts, layer, lw=25, dashed=False):
    e = msp.add_lwpolyline(pts, close=True, dxfattribs={'layer': layer, 'lineweight': lw})
    if dashed:
        e.dxf.linetype, e.dxf.ltscale = 'DASHED', den * 6


def dim(p1, p2, base, angle):
    if math.dist(p1, p2) < 1:
        return
    msp.add_linear_dim(base=base, p1=p1, p2=p2, angle=angle, dimstyle='EZDXF', dxfattribs={'layer': 'QUOTE'},
                       override={'dimtxt': s, 'dimasz': s * 0.7, 'dimexo': s * 0.4, 'dimexe': s * 0.4, 'dimgap': s * 0.25, 'dimdec': 0, 'dimtad': 1, 'dimlfac': 1}).render()


# underlays: client's building drawing, scan section
if sp.get('sfondo'):
    f = os.path.join(here, sp['sfondo'])
    if f.lower().endswith('.dwg'):
        tmp = os.path.join(tempfile.mkdtemp(), 'sfondo.dxf')
        subprocess.run(['dwg2dxf', '-y', '-o', tmp, f], capture_output=True)
        f = tmp
    n0 = len(msp)
    imp = Importer(ezdxf.readfile(f), doc)
    imp.import_modelspace()
    imp.finalize()
    for e in list(msp)[n0:]:
        e.dxf.layer, e.dxf.color = 'SFONDO', 256
        e.dxf.discard('true_color')
        if sp.get('sfondo_scala', 1) != 1:
            e.scale_uniform(sp['sfondo_scala'])
if sp.get('sezione_scan'):
    for a, b, c, e in json.load(open(os.path.join(here, sp['sezione_scan'])))['segmenti']:
        msp.add_line((a, b), (c, e), dxfattribs={'layer': 'SCAN'})

# building
if room:
    walls = room.buffer(250, join_style=2).difference(room)
    for p in sp.get('porte', []):
        walls = walls.difference(Polygon(box(p['xy'], [p['larghezza'], 1200], wall_angle(sp['pianta'], p['xy']))))
        c = room.centroid
        k = 2.2 * s / max(1, math.dist(p['xy'], (c.x, c.y)))
        text(f"{p['id']} {it(p['larghezza'] / 1000)} x {it(p['altezza'] / 1000)} m", (p['xy'][0] + (p['xy'][0] - c.x) * k, p['xy'][1] + (p['xy'][1] - c.y) * k))
    fill(walls, 'EDIFICIO', rgb=ST['muro'])
    outline(sp['pianta'], 'EDIFICIO')
for p in sp.get('pilastri', []):
    pts = box(p['xy'], p['dim'], p.get('rot', 0))
    fill(Polygon(pts), 'PILASTRI', rgb=ST['muro'])
    text(p['id'], (p['xy'][0] + p['dim'][0] / 2 + s, p['xy'][1] + p['dim'][1] / 2 + s), align=TextEntityAlignment.BOTTOM_LEFT)
for zid, tipo, zp, w in zones(sp, {}):
    zl = 'ZONE' if tipo == 'corsia' else 'VIETATE'
    fill(zp, zl, pattern='ANSI31', alpha=0.3)
    outline(list(zp.exterior.coords)[:-1], zl, dashed=True)
    c = zp.representative_point()
    text(zid + (f" {it(w / 1000)} m" if w else ''), (c.x, c.y))
for tr in sp.get('travi', []):
    outline(tr['poligono'], 'TRAVI', dashed=True)
    c = Polygon(tr['poligono']).representative_point()
    text(f"{tr['id']} sotto trave {it(tr['quota'] / 1000)} m", (c.x, c.y), layer='TRAVI')
for u in sp.get('utenze', []):
    msp.add_circle(u['xy'], s * 0.5, dxfattribs={'layer': 'UTENZE'})
    text(u['id'], (u['xy'][0] + s, u['xy'][1] + s), layer='UTENZE', align=TextEntityAlignment.BOTTOM_LEFT)

# machines
for i in ids:
    m, pose = M[i], ps[i]
    L, P, H = m['dim']
    lay = 'NUOVE' if i in new else 'ESISTENTI'
    fill(Polygon(rect(m, pose)), lay, alpha=0.75, rgb=BRAND if i in new else ST['esistente'])
    outline(rect(m, pose), lay, lw=50)
    if any(m.get('rispetto', [])):
        outline(rect(m, pose, m['rispetto']), 'RISPETTI', dashed=True)
    tri = [to_world(pose, x, y) for x, y in ((-0.5 * s, -P / 2), (0.5 * s, -P / 2), (0, -P / 2 - 0.8 * s))]  # operator side
    fill(Polygon(tri), lay, rgb=BRAND if i in new else ST['esistente'])
    msp.add_mtext(f"{i}\\P{T(m.get('nome', ''))}\\P{L}x{P} h{H}", dxfattribs={'layer': 'TESTI', 'char_height': s, 'attachment_point': 5}).set_location(pose[:2])
    for a in m.get('attacchi', []):
        msp.add_circle(to_world(pose, *a['xyz'][:2]), s * 0.25, dxfattribs={'layer': 'COLLEGAMENTI'})

# connections: band for conveyors, dashed line for utilities, arrow = flow
for c in d.get('collegamenti', []):
    try:
        a, b = endpoint(d, ps, c['da']), endpoint(d, ps, c['a'])
    except (StopIteration, KeyError):
        continue
    ln = math.dist(a[:2], b[:2])
    if ln < 1:
        continue
    tipo = c.get('tipo', 'nastro')
    if tipo in ('nastro', 'diretto'):
        band = LineString([a[:2], b[:2]]).buffer(c.get('larghezza', 400) / 2, cap_style=2)
        fill(band, 'COLLEGAMENTI', alpha=0.55, rgb=mix(INK, BG))
        outline(list(band.exterior.coords)[:-1], 'COLLEGAMENTI')
    else:
        e = msp.add_line(a[:2], b[:2], dxfattribs={'layer': 'UTENZE' if tipo != 'nastro' else 'COLLEGAMENTI'})
        e.dxf.linetype, e.dxf.ltscale = 'DASHED', den * 6
    ux, uy = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    fill(Polygon([(mx + ux * s, my + uy * s), (mx - uy * s * 0.5, my + ux * s * 0.5), (mx + uy * s * 0.5, my - ux * s * 0.5)]), 'COLLEGAMENTI', rgb=BRAND)
    text(f"{tipo} {it(math.dist(a, b) / 1000)} m", (mx - uy * 1.6 * s, my + ux * 1.6 * s), h=s * 0.8, layer='COLLEGAMENTI')

# work flows: thick coloured routes, an arrow on every leg, forklift/people crossings ringed
if fl:
    FL = flussi(d, var)
    for p in (sp.get('punti') or []):
        fill(Polygon(box(p['xy'], [s, s])), 'TESTI', rgb=INK)
        text(p['id'], (p['xy'][0], p['xy'][1] + 1.4 * s), h=s * 0.8)
    for f in FL['flussi']:  # bold bands with big heads, like hand-drawn flow diagrams; going and coming back drawn side by side (keep right)
        lay, w = 'FLUSSO_' + f['tipo'].upper(), s * (1.0 if f['tipo'] == 'prodotto' else 0.7)
        hl, off = w * 1.8, 0 if f['tipo'] == 'prodotto' else w * 0.5  # w*0.5: the two directions touch, one bold band
        for a, b in zip(f['linea'], f['linea'][1:]):
            ln = math.dist(a, b)
            if ln < 1:
                continue
            ux, uy = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln
            a2, b2 = (a[0] + uy * off, a[1] - ux * off), (b[0] + uy * off, b[1] - ux * off)
            head = ln > 2.5 * hl
            end = (b2[0] - ux * hl, b2[1] - uy * hl) if head else b2
            g = LineString([a2, end]).buffer(w / 2, cap_style=1)
            if head:
                g = g.union(Polygon([b2, (end[0] - uy * w * 1.1, end[1] + ux * w * 1.1), (end[0] + uy * w * 1.1, end[1] - ux * w * 1.1)]))
            fill(g, lay, rgb=f['colore'])
    for p in FL['incroci']:
        msp.add_circle((p.x, p.y), s * 0.6, dxfattribs={'layer': 'PROBLEMI', 'lineweight': 35})

# problems from layout_check, numbered on the drawing
for n, (lv, txt_, g) in enumerate(problems, 1):
    if g is not None and not g.is_empty:
        for p in getattr(g.buffer(s * 0.4), 'geoms', [g.buffer(s * 0.4)]):
            outline(list(p.exterior.coords)[:-1], 'PROBLEMI', lw=50)
        c = g.representative_point()
        text(f"!{n}", (c.x + s, c.y + s), layer='PROBLEMI', align=TextEntityAlignment.BOTTOM_LEFT)

# dimensions: chain of the new machines along X and Y, then the overall size
def chain(k):
    iv = sorted((Polygon(rect(M[i], ps[i])).bounds[k], Polygon(rect(M[i], ps[i])).bounds[k + 2]) for i in new)
    merged = []
    for lo, hi in iv:
        if merged and lo <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], hi)
        else:
            merged.append([lo, hi])
    return [v for seg in merged for v in seg]
bx0, by0, bx1, by1 = room.bounds if room else unary_union([Polygon(rect(M[i], ps[i])) for i in ids]).bounds
if new:
    xs = ([bx0] if room else []) + chain(0) + ([bx1] if room else [])
    ys = ([by0] if room else []) + chain(1) + ([by1] if room else [])
    for u, v in zip(xs, xs[1:]):
        dim((u, by0), (v, by0), (u, by0 - 4 * t), 0)
    for u, v in zip(ys, ys[1:]):
        dim((bx0, u), (bx0, v), (bx0 - 4 * t, u), 90)
dim((bx0, by0), (bx1, by0), (bx0, by0 - 7 * t), 0)
dim((bx0, by0), (bx0, by1), (bx0 - 7 * t, by0), 90)

err = sum(1 for p in problems if p[0] == 'ERRORE')
if not nudo:  # the paginated sheets (impagina.py) draw their own table and title block
    # table of positions and title block, under the drawing
    ty = by0 - 9.5 * t
    cols = [('', 0), ('macchina', 3), ('stato', 20), ('L x P x H mm', 26), ('x mm', 38), ('y mm', 44), ('rot', 50)]
    for r, row in enumerate([[c for c, _ in cols[1:]]] + [[i, M[i].get('nome', ''), M[i].get('stato', 'nuova'), 'x'.join(map(str, M[i]['dim'])), f"{ps[i][0]:.0f}", f"{ps[i][1]:.0f}", f"{ps[i][2]:.0f}°"] for i in ids]):
        for (_, cx), v in zip([(None, 0)] + cols[1:], row if r else [''] + row):
            text(str(v), (bx0 + cx * s, ty - r * 1.6 * s), align=TextEntityAlignment.MIDDLE_LEFT)
    ty -= (len(ids) + 1.5) * 1.6 * s
    lines = [f"{d.get('progetto', 'Layout')}" + (f" - {d['cliente']}" if d.get('cliente') else ''),
             f"Variante {var or '-'} · scala 1:{den} su A3 · {datetime.date.today():%d/%m/%Y}",
             f"Controlli: {err} errori, {len(problems) - err} avvisi" + ''.join(f"\\P!{n} {p[1]}" for n, p in enumerate(problems[:8], 1)),
             "Layout indicativo per l'offerta: quote e ingombri da verificare in sito prima dell'ordine."]
    msp.add_mtext('\\P'.join(T(x) for x in lines), dxfattribs={'layer': 'TESTI', 'char_height': s, 'attachment_point': 1}).set_location((bx0, ty))

os.makedirs(out, exist_ok=True)
stem = os.path.join(out, f"pianta_{var or 'base'}" + (f'_{st_name}' if st_name else '') + ('_flussi' if fl else '') + ('_nudo' if nudo else '') + ('_en' if LANG == 'en' else ''))
doc.saveas(stem + '.dxf')
be = pymupdf.PyMuPdfBackend()
Frontend(RenderContext(doc), be, config=config.Configuration(background_policy=config.BackgroundPolicy.CUSTOM, custom_bg_color='#%02x%02x%02x' % BG, color_policy=config.ColorPolicy.COLOR)).draw_layout(msp)
page = layout.Page(FW, FH, layout.Units.mm) if nudo else layout.Page(420, 297, layout.Units.mm, margins=layout.Margins.all(10))
st = layout.Settings(fit_page=False, scale=1 / den)
pdf = be.get_pdf_bytes(page, settings=st)
open(stem + '.pdf', 'wb').write(pdf)
import pymupdf as fitz  # PNG from the PDF: the backend's own pixmap export ignores the scale
fitz.open(stream=pdf)[0].get_pixmap(dpi=150).save(stem + '.png')
if nudo:  # vector, exactly FW x FH mm: placed at that size the scale stays true
    open(stem + '.svg', 'w').write(fitz.open(stream=pdf)[0].get_svg_image(text_as_path=False))
print(f"PIANTA {stem}.dxf/.pdf/.png scala 1:{den} errori {err} avvisi {len(problems) - err}")
