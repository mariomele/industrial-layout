# Shared geometry for layout.json (mm, degrees). Pure Python: FreeCAD and Blender import it too.
# Machine pose = centre of its footprint (x, y) and rotation about Z; local frame: L along X, P along Y, front (operator side) = -Y.
import json, math


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def poses(d, var=None):
    """id -> (x, y, rot): `pos` of each machine, overridden by the variant (default: d['variante'])."""
    var = var or d.get('variante')
    p = {m['id']: tuple(m['pos']) for m in d['macchine'] if 'pos' in m}
    p.update({k: tuple(v) for k, v in d.get('varianti', {}).get(var, {}).items()} if var else {})
    return p


def to_world(pose, x, y):
    px, py, r = pose
    c, s = math.cos(math.radians(r)), math.sin(math.radians(r))
    return (px + x * c - y * s, py + x * s + y * c)


def rect(m, pose, grow=(0, 0, 0, 0)):
    """Footprint corners in world mm; grow = [front -Y, back +Y, left -X, right +X] (the `rispetto` field)."""
    L, P = m['dim'][0], m['dim'][1]
    f, b, l, r = grow
    return [to_world(pose, x, y) for x, y in ((-L / 2 - l, -P / 2 - f), (L / 2 + r, -P / 2 - f), (L / 2 + r, P / 2 + b), (-L / 2 - l, P / 2 + b))]


def box(xy, dim, rot=0):
    """Axis rectangle of size dim=[a, b] centred on xy (pillars, doors)."""
    return rect({'dim': dim}, (xy[0], xy[1], rot))


def endpoint(d, ps, ref):
    """'M1.out' -> world (x, y, z) of that machine connection; a bare id -> utility in spazio.utenze."""
    if '.' in ref:
        mid, aid = ref.split('.', 1)
        m = next(m for m in d['macchine'] if m['id'] == mid)
        a = next(a for a in m.get('attacchi', []) if a['id'] == aid)
        return (*to_world(ps[mid], a['xyz'][0], a['xyz'][1]), a['xyz'][2])
    u = next(u for u in d.get('spazio', {}).get('utenze', []) if u['id'] == ref)
    return (u['xy'][0], u['xy'][1], u.get('z', 0))


def wall_angle(poly, xy):
    """Direction (degrees) of the room edge nearest to xy: doors sit on it."""
    best = None
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((xy[0] - ax) * dx + (xy[1] - ay) * dy) / (dx * dx + dy * dy or 1)))
        dist = math.hypot(ax + t * dx - xy[0], ay + t * dy - xy[1])
        if best is None or dist < best[0]:
            best = (dist, math.degrees(math.atan2(dy, dx)))
    return best[1]


def it(x, n=2):
    """Italian number: 1234.5 -> '1234,50'."""
    return f"{x:.{n}f}".replace('.', ',')


# Drawing/render styles (RGB 0-255). nuova None = the client's brand colour (`colore`).
STILI = {
    'bianco':    {'bg': (255, 255, 255), 'ink': (30, 30, 30),    'muro': (70, 70, 70),    'pavimento': (200, 200, 195), 'esistente': (150, 150, 150), 'nuova': None},
    'nero':      {'bg': (18, 18, 20),    'ink': (235, 235, 235), 'muro': (190, 190, 190), 'pavimento': (40, 40, 44),    'esistente': (95, 95, 100),   'nuova': None},
    'panna':     {'bg': (246, 240, 226), 'ink': (60, 50, 40),    'muro': (115, 100, 85),  'pavimento': (225, 215, 195), 'esistente': (170, 160, 145), 'nuova': None},
    'blueprint': {'bg': (18, 62, 122),   'ink': (232, 240, 255), 'muro': (232, 240, 255), 'pavimento': (24, 74, 140),   'esistente': (110, 150, 200), 'nuova': (255, 255, 255)},
}


def stile(d, name=None):
    """Style by name (CLI), else layout.json `stile`, else bianco; nuova filled with the brand colour."""
    s = dict(STILI[name or d.get('stile', 'bianco')])
    s['nuova'] = s['nuova'] or tuple(int(d.get('colore', '#00498a').lstrip('#')[i:i + 2], 16) for i in (0, 2, 4))
    return s
