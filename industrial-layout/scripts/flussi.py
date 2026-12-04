#!/usr/bin/env python3
# Work flows on the layout: product (along the line), material (forklifts, trolleys) and people (operators, quality, maintenance).
# Each trip is routed around machines, pillars, conveyors and no-go zones (shortest path on a visibility graph), then measured:
# metres per trip and per shift, minutes per shift, crossings between forklifts and people. Two variants = before / after.
# usage: uv run --with shapely python flussi.py layout.json [prima] [dopo]
# layout.json: "flussi": [{"id", "tipo": prodotto|materiale|personale, "percorso": ["Portone", "M1", "M1.in", "Magazzino", [x, y], ...] or
#   {"A": [...], "B": [...]} per variant, "viaggi": trips per shift, "velocita": m/s (optional), "colore": "#hex" (optional)}],
#   spazio.punti: [{"id": "Magazzino", "xy": [x, y]}]. A bare machine id = where its operator stands, in front of it.
import sys, os, math, heapq
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union, nearest_points
from layout_lib import load, poses, rect, box, endpoint, to_world, it
from layout_check import zones

TIPI = {'prodotto': {'nome': 'Prodotto', 'colore': (20, 160, 80), 'velocita': None},
        'materiale': {'nome': 'Materiale', 'colore': (235, 140, 0), 'velocita': 1.5},  # forklift inside the plant, m/s
        'personale': {'nome': 'Personale', 'colore': (130, 70, 205), 'velocita': 1.0}}  # walking with tasks, m/s
GAP = 400  # mm kept from machines and pillars when walking or driving


def punto(d, ps, ref):
    if isinstance(ref, (list, tuple)):
        return tuple(ref[:2])
    sp = d.get('spazio') or {}
    for k in ('punti', 'porte', 'utenze'):
        for p in sp.get(k, []):
            if p['id'] == ref:
                return tuple(p['xy'])
    if '.' in ref:
        return endpoint(d, ps, ref)[:2]
    m = next(m for m in d['macchine'] if m['id'] == ref)
    return to_world(ps[ref], 0, -m['dim'][1] / 2 - max(GAP, m.get('rispetto', [0])[0] / 2))  # operator side = -Y


def ostacoli(d, ps):
    sp = d.get('spazio') or {}
    M = {m['id']: m for m in d['macchine']}
    obs = [Polygon(rect(M[i], ps[i])).buffer(GAP, join_style=2) for i in ps if i in M]
    obs += [Polygon(box(p['xy'], p['dim'], p.get('rot', 0))).buffer(GAP, join_style=2) for p in sp.get('pilastri', [])]
    obs += [g for _, t, g, _ in zones(sp, d.get('regole', {})) if t == 'vietata']
    for c in d.get('collegamenti', []):
        if c.get('tipo', 'nastro') in ('nastro', 'diretto'):
            try:
                a, b = endpoint(d, ps, c['da'])[:2], endpoint(d, ps, c['a'])[:2]
            except (StopIteration, KeyError):
                continue
            if math.dist(a, b) > 1:
                obs.append(LineString([a, b]).buffer(c.get('larghezza', 400) / 2 + GAP / 2, cap_style=2, join_style=2))
    return unary_union(obs) if obs else None


class Grafo:
    """Visibility graph over the obstacle corners; route(a, b) = shortest free polyline."""

    def __init__(self, blk, room):
        self.blk, self.room = blk, room.buffer(1) if room is not None else None
        corners = [c for g in getattr(blk, 'geoms', [blk]) if blk is not None for c in g.buffer(25, join_style=2).exterior.coords[:-1]]
        self.n = [c for c in corners if self.ok_pt(c)]
        self.adj = {k: [(j, math.dist(self.n[k], self.n[j])) for j in range(len(self.n)) if j != k and self.free(self.n[k], self.n[j])] for k in range(len(self.n))}

    def ok_pt(self, p):
        return (self.blk is None or not self.blk.contains(Point(p))) and (self.room is None or self.room.contains(Point(p)))

    def free(self, p, q):
        s = LineString([p, q])
        return (self.blk is None or s.intersection(self.blk).length < 1) and (self.room is None or s.within(self.room))

    def fuori(self, p):
        """p, or the nearest free point when p sits in an obstacle's clearance (a connection on a machine side)."""
        if self.ok_pt(p) or self.blk is None:
            return p
        q = nearest_points(self.blk.boundary, Point(p))[0]
        v = (q.x - p[0], q.y - p[1])
        k = 30 / (math.hypot(*v) or 1)
        return (q.x + v[0] * k, q.y + v[1] * k)

    def route(self, a, b):
        a2, b2 = self.fuori(a), self.fuori(b)
        if self.free(a2, b2):
            mid = [a2, b2]
        else:
            na, nb = len(self.n), len(self.n) + 1
            pts = self.n + [a2, b2]
            adj = lambda k: (self.adj[k] + ([(nb, math.dist(pts[k], b2))] if self.free(pts[k], b2) else [])) if k < na else \
                [(j, math.dist(a2, self.n[j])) for j in range(na) if self.free(a2, self.n[j])]
            dist, prev, q = {na: 0}, {}, [(0, na)]
            while q:
                dk, k = heapq.heappop(q)
                if k == nb:
                    break
                if dk > dist.get(k, 1e18):  # stale queue entry
                    continue
                for j, w in adj(k):
                    if dk + w < dist.get(j, 1e18):
                        dist[j], prev[j] = dk + w, k
                        heapq.heappush(q, (dk + w, j))
            if nb not in prev:  # blocked: straight line, flagged by the caller
                return [a, b], False
            mid, k = [b2], nb
            while k != na:
                k = prev[k]
                mid.append(pts[k])
            mid.reverse()
        line = ([a] if a != a2 else []) + mid + ([b] if b != b2 else [])
        return line, True


def flussi(d, var=None):
    ps = poses(d, var)
    sp = d.get('spazio') or {}
    room = Polygon(sp['pianta']) if sp.get('pianta') else None
    g = Grafo(ostacoli(d, ps), room)
    res, avvisi = [], []
    for f in d.get('flussi', []):
        T = TIPI[f.get('tipo', 'materiale')]
        perc = f['percorso'].get(var) if isinstance(f['percorso'], dict) else f['percorso']
        if not perc:
            continue
        try:
            wp = [punto(d, ps, r) for r in perc]
        except (StopIteration, KeyError) as e:
            avvisi.append(f"flusso {f['id']}: punto non trovato ({e})")
            continue
        line = [wp[0]]
        for a, b in zip(wp, wp[1:]):
            seg, ok = ([a, b], True) if f.get('tipo') == 'prodotto' else g.route(a, b)  # product rides the line: straight
            if not ok:
                avvisi.append(f"flusso {f['id']}: nessun passaggio libero tra {a} e {b}, linea diretta")
            line += seg[1:]
        m = sum(math.dist(a, b) for a, b in zip(line, line[1:])) / 1000
        n = f.get('viaggi', 1)
        v = f.get('velocita', T['velocita'])
        col = tuple(int(f['colore'].lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)) if f.get('colore') else T['colore']
        res.append({'id': f['id'], 'tipo': f.get('tipo', 'materiale'), 'linea': line, 'colore': col, 'm_viaggio': m, 'viaggi': n,
                    'm_turno': m * n, 'min_turno': m * n / v / 60 if v else 0})
    # forklifts crossing people: each crossing point is a place to watch (or to separate with a marked path)
    inc = []
    for a in [f for f in res if f['tipo'] == 'materiale']:
        for b in [f for f in res if f['tipo'] == 'personale']:
            x = LineString(a['linea']).intersection(LineString(b['linea']))
            vv = [Point(v) for v in a['linea'] + b['linea']]
            inc += [p for p in getattr(x, 'geoms', [x]) if p.geom_type == 'Point' and min(p.distance(v) for v in vv) > 300]  # not a shared stop
    tot = {t: {'m_turno': sum(f['m_turno'] for f in res if f['tipo'] == t), 'min_turno': sum(f['min_turno'] for f in res if f['tipo'] == t)} for t in TIPI}
    return {'flussi': res, 'incroci': inc, 'totali': tot, 'avvisi': avvisi}


def delta(a, b):
    return (b - a) / a * 100 if a else 0


def confronto(d, A, B):
    fa, fb = flussi(d, A), flussi(d, B)
    rows = []
    for f in fa['flussi']:
        g = next((x for x in fb['flussi'] if x['id'] == f['id']), None)
        if g:
            rows.append((f, g))
    mov = lambda r: r['totali']['materiale']['m_turno'] + r['totali']['personale']['m_turno']
    ore = lambda r: (r['totali']['materiale']['min_turno'] + r['totali']['personale']['min_turno']) / 60
    return {'prima': fa, 'dopo': fb, 'righe': rows, 'metri': (mov(fa), mov(fb), delta(mov(fa), mov(fb))), 'ore': (ore(fa), ore(fb), delta(ore(fa), ore(fb))),
            'incroci': (len(fa['incroci']), len(fb['incroci']))}


if __name__ == '__main__':
    d = load(sys.argv[1])
    vs = sys.argv[2:] or list(d.get('varianti', {}))[:2] or [None]
    if len(vs) == 1:
        r = flussi(d, vs[0])
        for f in r['flussi']:
            print(f"{f['id']:<28} {f['tipo']:<10} {it(f['m_viaggio'], 1):>7} m/viaggio × {f['viaggi']:>3} = {it(f['m_turno'], 0):>6} m/turno  {it(f['min_turno'], 0):>4} min")
        print(f"INCROCI carrelli/persone {len(r['incroci'])}")
    else:
        c = confronto(d, *vs)
        print(f"{'flusso':<28} {'tipo':<10} {'prima m/turno':>13} {'dopo m/turno':>13} {'Δ':>7}")
        for f, g in c['righe']:
            print(f"{f['id']:<28} {f['tipo']:<10} {it(f['m_turno'], 0):>13} {it(g['m_turno'], 0):>13} {it(delta(f['m_turno'], g['m_turno']), 0):>6}%")
        print(f"MOVIMENTI {it(c['metri'][0], 0)} → {it(c['metri'][1], 0)} m/turno ({it(c['metri'][2], 0)}%) · ORE {it(c['ore'][0], 1)} → {it(c['ore'][1], 1)} ({it(c['ore'][2], 0)}%) · INCROCI {c['incroci'][0]} → {c['incroci'][1]}")
    for r in ([flussi(d, v) for v in vs]):
        for a in r['avvisi']:
            print('AVVISO', a)
