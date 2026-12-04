# Self-check of layout_check.check(): uv run --with shapely python test_layout.py
import os, sys, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layout_lib import load, to_world
from layout_check import check

base = load(os.path.join(os.path.dirname(__file__), '..', 'examples', 'esempio', 'layout.json'))
txt = lambda d, v=None, lv=None: [t for l, t, _ in check(d, v)[0] if lv in (None, l)]

assert txt(base, 'B') == [], txt(base, 'B')                                     # clean variant
assert any('attraversa pilastro P1' in t for t in txt(base, 'A', 'AVVISO'))    # conveyor through a pillar
assert abs(to_world((10, 20, 90), 5, 0)[0] - 10) < 1e-9 and abs(to_world((10, 20, 90), 5, 0)[1] - 25) < 1e-9  # rotation is CCW

d = copy.deepcopy(base); d['varianti']['B']['M2'] = [6000, 9000, 0]           # into M1, and no longer touching it
e = txt(d, 'B', 'ERRORE')
assert any('M1 e M2 si sovrappongono' in t for t in e) and any('devono toccarsi' in t for t in e), e

d = copy.deepcopy(base); d['varianti']['B']['M3'] = [23500, 9000, 0]          # through the wall
assert any('M3 esce dalla pianta' in t for t in txt(d, 'B', 'ERRORE'))
d['varianti']['B']['M3'] = [20500, 9000, 0]                                    # on the forklift aisle
assert any('M3 occupa corsia' in t for t in txt(d, 'B', 'ERRORE'))

d = copy.deepcopy(base); d['varianti']['B']['M1'] = [4000, 2300, 0]           # under the 4200 mm crane beam: 2400 tall is fine
assert not any('Carroponte' in t for t in txt(d, 'B'))
d['macchine'][0]['dim'] = [3200, 1800, 4100]                                   # 4100 + 200 margin is not
assert any('sotto la trave Carroponte' in t for t in txt(d, 'B', 'ERRORE'))

d = copy.deepcopy(base); d['spazio']['porte'][0]['larghezza'] = 1500           # M1 (1800 deep) no longer fits the door
assert any('M1: il modulo' in t for t in txt(d, 'B', 'AVVISO'))
assert not any('M3: il modulo' in t for t in txt(d, 'B', 'AVVISO'))            # M3 travels in 1400-deep modules

d = copy.deepcopy(base); del d['spazio']; d['macchine'] = [m for m in d['macchine'] if m['stato'] == 'nuova']
d['collegamenti'] = d['collegamenti'][:2]                                     # base level: no space at all
assert txt(d, 'B') == [], txt(d, 'B')
# flows: routes go round obstacles, crossings counted, a walled-in target falls back to a straight line with a warning
import math
from flussi import flussi, confronto
f = {x['id']: x for x in flussi(base, 'A')['flussi']}
op = f['Operatore di linea']
assert op['m_viaggio'] > sum(math.dist(a, b) for a, b in zip(op['linea'][::len(op['linea']) - 1], op['linea'][-1:])) / 1000  # not a straight line
assert f['Linea']['tipo'] == 'prodotto' and len(f['Linea']['linea']) == 7                       # product rides the line: one point per stop
assert len(flussi(base, 'A')['incroci']) == 2 and confronto(base, 'A', 'B')['incroci'] == (2, 3)
d = copy.deepcopy(base); d['spazio']['zone'].append({'id': 'gabbia', 'tipo': 'vietata', 'poligono': [[21600, 0], [21800, 0], [21800, 12000], [21600, 12000]]})  # cuts the hall in two
assert any('nessun passaggio libero' in a for a in flussi(d, 'A')['avvisi'])
print("OK test_layout")
