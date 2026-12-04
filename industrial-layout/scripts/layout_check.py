#!/usr/bin/env python3
# Checks a layout.json variant: overlaps, walls, pillars, aisles, beams and height, door passage, connections; prints the numbers for the quote.
# usage: uv run --with shapely python layout_check.py layout.json [variante | --tutte]
# Exit 1 if there are ERRORI. check() is also used by pianta.py to mark problems on the drawing.
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
from layout_lib import load, poses, rect, box, endpoint, it

EPS = 1.0  # mm²: below this an overlap is numerical noise


def zones(sp, rules):
    """[(id, tipo, polygon, larghezza)] for corsie and vietate; a corsia can be a centre line + larghezza."""
    out = []
    for z in sp.get('zone', []):
        if 'linea' in z:
            out.append((z['id'], z['tipo'], LineString(z['linea']).buffer(z['larghezza'] / 2, cap_style=2, join_style=2), z['larghezza']))
        else:
            out.append((z['id'], z['tipo'], Polygon(z['poligono']), z.get('larghezza')))
    return out


def check(d, var=None):
    """-> (problems [(livello 'ERRORE'|'AVVISO', testo, geometry|None)], misure [str], numeri {})"""
    R = {'corsia_min': 1000, 'margine_altezza': 200, 'margine_porta': 100, 'tolleranza': 20, 'altezza_libera_corsia': 2200, **d.get('regole', {})}
    M = {m['id']: m for m in d['macchine']}
    ps = poses(d, var)
    pr = []
    E = lambda t, g=None: pr.append(('ERRORE', t, g))
    W = lambda t, g=None: pr.append(('AVVISO', t, g))
    for i in M:
        if i not in ps:
            E(f"{i} non ha una posizione (pos o variante)")
    ids = [i for i in M if i in ps]
    fp = {i: Polygon(rect(M[i], ps[i])) for i in ids}
    cl = {i: Polygon(rect(M[i], ps[i], M[i].get('rispetto', [0, 0, 0, 0]))) for i in ids}

    coupled = {frozenset(r.split('.')[0] for r in (c['da'], c['a'])) for c in d.get('collegamenti', []) if c.get('tipo') == 'diretto'}
    for n, a in enumerate(ids):
        for b in ids[n + 1:]:
            g = fp[a].intersection(fp[b])
            if g.area > EPS:
                E(f"{a} e {b} si sovrappongono ({it(g.area / 1e6)} m²)", g)
                continue
        for b in ids:
            if b != a and frozenset((a, b)) not in coupled and (g := cl[a].intersection(fp[b])).area > EPS and fp[a].intersection(fp[b]).area <= EPS:
                W(f"lo spazio di servizio di {a} invade {b} ({it(g.area / 1e6)} m²)", g)

    sp = d.get('spazio') or {}
    room = Polygon(sp['pianta']) if sp.get('pianta') else None
    if room:
        for i in ids:
            if (g := fp[i].difference(room)).area > EPS:
                E(f"{i} esce dalla pianta ({it(g.area / 1e6)} m² fuori)", g)
            elif (g := cl[i].difference(room)).area > EPS:
                W(f"lo spazio di servizio di {i} va contro il muro", g)
    obst = [(p['id'], 'pilastro', Polygon(box(p['xy'], p['dim'], p.get('rot', 0))), None) for p in sp.get('pilastri', [])] + zones(sp, R)
    for zid, tipo, zp, w in obst:
        if tipo == 'corsia' and w and w < R['corsia_min']:
            W(f"la corsia {zid} è larga {w} mm, meno del minimo {R['corsia_min']} mm")
        for i in ids:
            if (g := fp[i].intersection(zp)).area > EPS:
                E(f"{i} occupa {tipo} {zid}", g)
            elif tipo != 'servizio' and (g := cl[i].intersection(zp)).area > EPS:
                W(f"lo spazio di servizio di {i} è su {tipo} {zid}", g)

    h_room = sp.get('altezza')
    for i in ids:
        H = M[i]['dim'][2] + R['margine_altezza']
        if h_room and H > h_room:
            E(f"{i} è alta {M[i]['dim'][2]} mm: con il margine supera l'altezza utile {h_room} mm")
        for t in sp.get('travi', []):
            if fp[i].intersects(Polygon(t['poligono'])) and H > t['quota']:
                E(f"{i} è alta {M[i]['dim'][2]} mm, sotto la trave {t['id']} a quota {t['quota']} mm", fp[i].intersection(Polygon(t['poligono'])))
    doors = sp.get('porte', [])
    for i in ids:
        if not doors or M[i].get('stato') == 'esistente':
            continue
        for mod in M[i].get('moduli', [M[i]['dim']]):
            if not any(min(mod[0], mod[1]) + R['margine_porta'] <= p['larghezza'] and mod[2] + R['margine_porta'] <= p['altezza'] for p in doors):
                W(f"{i}: il modulo {mod[0]}x{mod[1]}x{mod[2]} non passa da nessuna porta (margine {R['margine_porta']} mm): servono moduli più piccoli o un'apertura")

    links, tot = [], {}
    for c in d.get('collegamenti', []):
        try:
            a, b = endpoint(d, ps, c['da']), endpoint(d, ps, c['a'])
        except (StopIteration, KeyError):
            E(f"collegamento {c['da']} → {c['a']}: attacco o utenza inesistente, o macchina senza posizione")
            continue
        d2, dz = math.hypot(b[0] - a[0], b[1] - a[1]), b[2] - a[2]
        l3, tipo = math.hypot(d2, dz), c.get('tipo', 'nastro')
        tot[tipo] = tot.get(tipo, 0) + l3
        if tipo == 'diretto' and d2 > R['tolleranza']:
            E(f"{c['da']} e {c['a']} devono toccarsi ma distano {d2:.0f} mm (Δz {dz:+.0f})", LineString([a[:2], b[:2]]).buffer(150))
        if tipo == 'diretto' and abs(dz) > R['tolleranza']:
            E(f"{c['da']} e {c['a']} sono a quote diverse: Δz {dz:+.0f} mm")
        line = LineString([a[:2], b[:2]]) if d2 > 1 else None
        if line:
            ends = {r.split('.')[0] for r in (c['da'], c['a'])}
            for i in ids:
                if i not in ends and line.intersects(fp[i]):
                    W(f"il collegamento {c['da']} → {c['a']} passa sopra o attraverso {i}", line.intersection(fp[i]).buffer(100))
            for zid, tipo_z, zp, _ in obst:
                if tipo_z in ('pilastro', 'vietata') and line.intersects(zp):
                    W(f"il collegamento {c['da']} → {c['a']} attraversa {tipo_z} {zid}", line.intersection(zp).buffer(100))
                if tipo_z == 'corsia' and line.intersects(zp) and min(a[2], b[2]) < R['altezza_libera_corsia']:
                    W(f"il collegamento {c['da']} → {c['a']} attraversa la corsia {zid} a {min(a[2], b[2]):.0f} mm da terra (libero minimo {R['altezza_libera_corsia']})", line.intersection(zp).buffer(100))
        links.append(f"{c['da']} → {c['a']} {tipo} {it(l3 / 1000)} m" + (f" (Δz {dz:+.0f} mm, pendenza {it(abs(dz) / d2 * 100, 1)}%)" if abs(dz) > 1 and d2 > 1 else ""))

    new = [i for i in ids if M[i].get('stato') != 'esistente']
    mis, num = [], {'collegamenti': {t: v / 1000 for t, v in tot.items()}, 'errori': sum(p[0] == 'ERRORE' for p in pr), 'avvisi': sum(p[0] == 'AVVISO' for p in pr)}
    if new:
        x0, y0, x1, y1 = unary_union([fp[i] for i in new]).bounds
        num.update(ingombro=((x1 - x0) / 1000, (y1 - y0) / 1000), area=unary_union([fp[i] for i in new]).area / 1e6, area_servizio=unary_union([cl[i] for i in new]).area / 1e6)
        mis.append(f"Ingombro macchine nuove: {it((x1 - x0) / 1000)} x {it((y1 - y0) / 1000)} m · area {it(unary_union([fp[i] for i in new]).area / 1e6, 1)} m² (con spazi di servizio {it(unary_union([cl[i] for i in new]).area / 1e6, 1)} m²)")
    if room:
        occ = unary_union([fp[i] for i in ids]).area
        num.update(pianta=room.area / 1e6, occupazione=occ / room.area * 100)
        mis.append(f"Pianta: {it(room.area / 1e6, 1)} m² · occupata dalle macchine {it(occ / room.area * 100, 0)}%")
    mis += [f"Collegamento {l}" for l in links]
    if tot:
        mis.append("Totali: " + " · ".join(f"{t} {it(v / 1000)} m" for t, v in tot.items()))
    return pr, mis, num


def report(d, var):
    pr, mis, _ = check(d, var)
    err = [t for l, t, _ in pr if l == 'ERRORE']
    av = [t for l, t, _ in pr if l == 'AVVISO']
    print(f"\n## Variante {var or '-'}")
    for name, lst in (('ERRORI', err), ('AVVISI', av)):
        print(f"{name} ({len(lst)})" + ''.join(f"\n  - {t}" for t in lst))
    print("Misure" + ''.join(f"\n  {m}" for m in mis))
    return len(err), len(av), mis


if __name__ == '__main__':
    d = load(sys.argv[1])
    arg = sys.argv[2] if len(sys.argv) > 2 else None
    vs = list(d.get('varianti', {})) or [None] if arg == '--tutte' else [arg or d.get('variante')]
    res = {v: report(d, v) for v in vs}
    if len(vs) > 1:
        print("\n| variante | errori | avvisi | ingombro |\n|---|---|---|---|")
        for v, (e, a, mis) in res.items():
            print(f"| {v} | {e} | {a} | {mis[0].split(': ', 1)[1] if mis else '-'} |")
    sys.exit(1 if any(e for e, _, _ in res.values()) else 0)
