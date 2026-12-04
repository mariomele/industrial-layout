# Builds the layout in FreeCAD from layout.json: building, pillars, beams, zones, machines (real STEP/IGES/BREP/FCStd or a box), conveyors and pipes.
# Checks 3D interferences between real solids, saves <out>/layout_<var>.FCStd and .step. With SYNC=1 it writes the machine placements of the open
# 'Layout' document back into layout.json (the user moved machines by hand in FreeCAD).
# Headless:  LAYOUT=layout.json [VARIANTE=B] [OUT=cad] freecadcmd fc_layout.py
# Live (freecad-mcp execute_code):  import os; os.environ['LAYOUT']='<abs>/layout.json'; p='<K>/fc_layout.py'; exec(open(p, encoding='utf-8').read(), {'__file__': p, '__name__': '__main__'})
import os, sys, json
import FreeCAD as App, Part
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    sys.stdout.reconfigure(encoding='utf-8')  # freecadcmd prints in ASCII otherwise
except Exception:
    pass
from layout_lib import load, poses, rect, box, endpoint, wall_angle

src = os.path.abspath(os.environ['LAYOUT'])
here = os.path.dirname(src)
d = load(src)
var = os.environ.get('VARIANTE') or d.get('variante')
out = os.path.join(here, os.environ.get('OUT', 'cad'))
M = {m['id']: m for m in d['macchine']}
V = App.Vector
Z = V(0, 0, 1)
hexrgb = lambda h: tuple(int(h.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4))
BRAND = hexrgb(d.get('colore', '#00498a'))
name = lambda i: 'M_' + ''.join(c if c.isalnum() else '_' for c in i)  # FreeCAD object names: letters, digits, _

if os.environ.get('SYNC'):
    doc = App.getDocument('Layout')
    for i, m in M.items():
        o = doc.getObject(name(i))
        if not o:
            continue
        pl = o.Placement
        pose = [round(pl.Base.x), round(pl.Base.y), round(pl.Rotation.Angle * 57.29577951308232 * (1 if pl.Rotation.Axis.z >= 0 else -1)) % 360]
        if m.get('stato') == 'esistente' or not var:
            m['pos'] = pose
        else:
            d.setdefault('varianti', {}).setdefault(var, {})[i] = pose
        print('SYNC', i, pose)
    json.dump(d, open(src, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    raise SystemExit

ps = poses(d, var)
if 'Layout' in App.listDocuments():
    App.closeDocument('Layout')
doc = App.newDocument('Layout')
groups = {g: doc.addObject('App::DocumentObjectGroup', g) for g in ('Edificio', 'Zone', 'Macchine', 'Rispetti', 'Collegamenti')}


def feat(oname, label, shape, group, color=(0.8, 0.8, 0.8), transp=0, placement=None):
    o = doc.addObject('Part::Feature', oname)
    o.Label, o.Shape = label, shape
    if placement:
        o.Placement = placement
    groups[group].addObject(o)
    if App.GuiUp:
        o.ViewObject.ShapeColor, o.ViewObject.Transparency = color, transp
    return o


face = lambda pts, z=0: Part.Face(Part.makePolygon([V(x, y, z) for x, y in pts] + [V(pts[0][0], pts[0][1], z)]))
solids = []  # (label, shape) obstacles for the interference check

sp = d.get('spazio') or {}
if sp.get('pianta'):
    H = sp.get('altezza', 5000)
    inner = face(sp['pianta'])
    feat('Pavimento', 'Pavimento', inner.extrude(V(0, 0, -100)), 'Edificio', (0.75, 0.75, 0.72))
    walls = inner.makeOffset2D(250, 2).extrude(V(0, 0, H)).cut(inner.extrude(V(0, 0, H)))
    for p in sp.get('porte', []):
        walls = walls.cut(face(box(p['xy'], [p['larghezza'], 1200], wall_angle(sp['pianta'], p['xy']))).extrude(V(0, 0, p['altezza'])))
    feat('Muri', 'Muri', walls, 'Edificio', (0.6, 0.6, 0.6), 60)
    solids.append(('muri', walls))
for p in sp.get('pilastri', []):
    s = face(box(p['xy'], p['dim'], p.get('rot', 0))).extrude(V(0, 0, sp.get('altezza', 5000)))
    feat('Pil_' + p['id'], p['id'], s, 'Edificio', (0.4, 0.4, 0.4))
    solids.append((p['id'], s))
for t in sp.get('travi', []):
    s = face(t['poligono'], t['quota']).extrude(V(0, 0, max(300, sp.get('altezza', t['quota'] + 300) - t['quota'])))
    feat('Trave', t['id'], s, 'Edificio', (0.55, 0.45, 0.2))
    solids.append((t['id'], s))
for z in sp.get('zone', []):
    pts = z.get('poligono')
    if not pts:  # corsia as centre line + width: one rectangle per segment
        w = z['larghezza'] / 2
        segs = [Part.LineSegment(V(*a, 0), V(*b, 0)).toShape() for a, b in zip(z['linea'], z['linea'][1:])]
        shp = Part.makeCompound([face([(a.x + n.x * k, a.y + n.y * k) for a, k in ((e.Vertexes[0].Point, -w), (e.Vertexes[1].Point, -w), (e.Vertexes[1].Point, w), (e.Vertexes[0].Point, w))])
                                 for e in segs for n in [Z.cross(e.Vertexes[1].Point - e.Vertexes[0].Point).normalize()]])
    else:
        shp = face(pts)
    shp.translate(V(0, 0, 2))
    feat('Zona', z['id'], shp, 'Zone', (1, 0.8, 0) if z['tipo'] == 'corsia' else (0.9, 0.1, 0.1), 50)


def model(m):
    """Machine solid centred on the origin, on the floor, front towards -Y."""
    f = m.get('modello')
    path = os.path.join(here, f) if f else ''
    ext = os.path.splitext(f or '')[1].lower()
    if ext in ('.step', '.stp', '.iges', '.igs', '.brep', '.brp'):
        s = Part.read(path)
    elif ext == '.fcstd':
        sd = App.openDocument(path, True)
        s = Part.makeCompound([o.Shape.copy() for o in sd.Objects if hasattr(o, 'Shape') and o.Shape.Solids and not o.InList])
        App.closeDocument(sd.Name)
    else:  # no model, or a mesh (GLB/OBJ/STL): the envelope box here, the real look in Blender
        if f:
            print(f"NOTA {m['id']}: {f} è una mesh, in FreeCAD resta il suo ingombro")
        L, P, H = m['dim']
        return Part.makeBox(L, P, H, V(-L / 2, -P / 2, 0))
    s.rotate(V(0, 0, 0), Z, m.get('rot_modello', 0))
    bb = s.BoundBox
    s.translate(V(-bb.Center.x, -bb.Center.y, -bb.ZMin))
    got = (bb.XLength, bb.YLength, bb.ZLength)
    if any(abs(g - w) > 0.05 * w for g, w in zip(got, m['dim'])):
        print(f"AVVISO {m['id']}: il modello misura {got[0]:.0f}x{got[1]:.0f}x{got[2]:.0f} mm, il layout dice {m['dim']}: unità o rot_modello sbagliati?")
    return s


placed = {}
for i in [i for i in M if i in ps]:
    m, (x, y, r) = M[i], ps[i]
    s = model(m)
    pl = App.Placement(V(x, y, 0), App.Rotation(Z, r))
    feat(name(i), f"{i} {m.get('nome', '')}", s, 'Macchine', (0.6, 0.6, 0.6) if m.get('stato') == 'esistente' else BRAND, placement=pl)
    placed[i] = s.transformGeometry(pl.toMatrix())
    if any(m.get('rispetto', [])):
        feat('Rispetto', f"rispetto {i}", face(rect(m, ps[i], m['rispetto']), 1).extrude(V(0, 0, 20)), 'Rispetti', BRAND, 70)

for c in d.get('collegamenti', []):
    try:
        a, b = (V(*endpoint(d, ps, r)) for r in (c['da'], c['a']))
    except (StopIteration, KeyError):
        print(f"AVVISO collegamento {c['da']} → {c['a']}: estremi non trovati")
        continue
    if (b - a).Length < 1:
        continue
    tipo = c.get('tipo', 'nastro')
    if tipo in ('nastro', 'diretto'):
        w = c.get('larghezza', 400)
        s = Part.makeBox((b - a).Length, w, 100, V(0, -w / 2, -100))
    else:
        s = Part.makeCylinder(30, (b - a).Length, V(0, 0, 0), V(1, 0, 0))
    s.Placement = App.Placement(a, App.Rotation(V(1, 0, 0), b - a))
    feat('Coll', f"{tipo} {c['da']} → {c['a']}", s, 'Collegamenti', (0.5, 0.5, 0.5) if tipo in ('nastro', 'diretto') else (0, 0.55, 0.35))

# 3D interferences between the real solids
ids = list(placed)
pairs = [(ids[n], placed[ids[n]], j, placed[j]) for n in range(len(ids)) for j in ids[n + 1:]] + [(i, placed[i], k, s) for i in ids for k, s in solids]
hits = 0
for a, sa, b, sb in pairs:
    if sa.BoundBox.intersect(sb.BoundBox):
        v = sa.common(sb).Volume
        if v > 1000:
            hits += 1
            print(f"INTERFERENZA {a} – {b}: {v / 1e6:.2f} dm³")
print(f"INTERFERENZE {hits}")

os.makedirs(out, exist_ok=True)
doc.recompute()
stem = os.path.join(out, f"layout_{var or 'base'}")
doc.saveAs(stem + '.FCStd')
import Import
Import.export([o for g in ('Edificio', 'Macchine', 'Collegamenti') for o in groups[g].Group], stem + '.step')
if App.GuiUp:
    import FreeCADGui as Gui
    Gui.activeDocument().activeView().viewIsometric()
    Gui.SendMsgToActiveView('ViewFit')
print(f"FC_LAYOUT {stem}.FCStd .step")
