# Blender scene of the layout from layout.json: building (scan or built from the plan), machines (real models or boxes), service areas,
# aisles, conveyors and pipes, labels, cameras (plan, two 3/4 views, eye level); optional stills and GLB.
# usage: "$B" -b --factory-startup --python bl_layout.py -- layout.json out.blend [--variante B] [--render dir] [--motore eevee|workbench|cycles] [--glb out.glb] [--res 1920x1080] [--stile bianco|nero|panna|blueprint]
# Models: STEP/IGES/BREP/FCStd/GLB/FBX/OBJ/STL… converted once with blender-product-video's import_model.py into cache/<id>.blend
# (unit of mesh files from `unita_modello`, default m). Existing machines are drawn grey, new ones keep their materials (brand colour if none).
import bpy, bmesh, sys, os, math, subprocess
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layout_lib import load, poses, rect, box, endpoint, wall_angle, stile

argv = sys.argv[sys.argv.index('--') + 1:]
src, out = os.path.abspath(argv[0]), os.path.abspath(argv[1])
opt = {argv[k][2:]: argv[k + 1] for k in range(2, len(argv) - 1, 2)}
d = load(src)
here = os.path.dirname(src)
var = opt.get('variante') or d.get('variante')
ps = poses(d, var)
M = {m['id']: m for m in d['macchine']}
ids = [i for i in M if i in ps]
sp = d.get('spazio') or {}
mm = 0.001
IMPORT = os.path.expanduser('~/.claude/skills/blender-product-video/scripts/import_model.py')

if bpy.app.background:
    bpy.ops.wm.read_factory_settings(use_empty=True)
else:  # live in the GUI (Blender MCP): a fresh scene, the user's ones stay
    bpy.context.window.scene = bpy.data.scenes.new('Layout')
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'


def coll(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


C = {n: coll(n) for n in ('Edificio', 'Zone', 'Macchine', 'Collegamenti', 'Etichette')}


def mat(name, rgb, alpha=1.0, rough=0.6, metal=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, alpha)  # Workbench colour
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value, b.inputs['Alpha'].default_value = rough, metal, alpha
    return m


ST = {k: tuple((c / 255) ** 2.2 for c in v) for k, v in stile(d, opt.get('stile')).items()}  # sRGB -> linear
BRAND = mat('nuova', ST['nuova'], rough=0.4)
GREY = mat('esistente', ST['esistente'])


def obj(name, verts, faces, c, material, z0=0.0, h=None):
    """Mesh from a 2D polygon (mm) extruded by h (mm), or flat if h is None, or from verts/faces in metres."""
    me = bpy.data.meshes.new(name)
    if faces is None:  # verts = polygon in mm
        bm = bmesh.new()
        f = bm.faces.new([bm.verts.new((x * mm, y * mm, z0 * mm)) for x, y in verts])
        if h:
            r = bmesh.ops.extrude_face_region(bm, geom=[f])
            bmesh.ops.translate(bm, vec=(0, 0, h * mm), verts=[v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
    else:
        me.from_pydata(verts, [], faces)
    o = bpy.data.objects.new(name, me)
    o.data.materials.append(material)
    c.objects.link(o)
    return o


# building: the aligned scan, or floor + one object per wall (so the walls facing a camera can be hidden)
walls = []
if sp.get('scan'):
    f = os.path.join(here, sp['scan'])
    ext = os.path.splitext(f)[1].lower()
    {'.glb': bpy.ops.import_scene.gltf, '.gltf': bpy.ops.import_scene.gltf, '.fbx': bpy.ops.import_scene.fbx, '.obj': bpy.ops.wm.obj_import,
     '.ply': bpy.ops.wm.ply_import, '.usdz': bpy.ops.wm.usd_import, '.usd': bpy.ops.wm.usd_import, '.usdc': bpy.ops.wm.usd_import}[ext](filepath=f)
    for o in bpy.context.selected_objects:
        for c in o.users_collection:
            c.objects.unlink(o)
        C['Edificio'].objects.link(o)
elif sp.get('pianta'):
    P = sp['pianta']
    H = sp.get('altezza', 5000)
    obj('Pavimento', P, None, C['Edificio'], mat('pavimento', ST['pavimento'], rough=0.8))
    ccw = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])) > 0
    wm = mat('muro', ST['muro'], rough=0.9)
    for n, (a, b) in enumerate(zip(P, P[1:] + P[:1])):
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        L = math.dist(a, b) + 500
        nx, ny = (math.sin(math.radians(ang)), -math.cos(math.radians(ang))) if ccw else (-math.sin(math.radians(ang)), math.cos(math.radians(ang)))
        c = ((a[0] + b[0]) / 2 + nx * 125, (a[1] + b[1]) / 2 + ny * 125)
        w = obj(f'Muro_{n}', box(c, [L, 250], ang), None, C['Edificio'], wm, h=H)
        w['normale'] = (nx, ny)
        walls.append(w)
    for p in sp.get('porte', []):
        cut = obj('Porta_' + p['id'], box(p['xy'], [p['larghezza'], 1200], wall_angle(P, p['xy'])), None, C['Edificio'], wm, -10, p['altezza'] + 10)
        cut.hide_render = cut.hide_viewport = True
        for w in walls:
            md = w.modifiers.new('porta', 'BOOLEAN')
            md.object, md.operation = cut, 'DIFFERENCE'
for p in sp.get('pilastri', []):
    obj('Pilastro_' + p['id'], box(p['xy'], p['dim'], p.get('rot', 0)), None, C['Edificio'], mat('pilastro', ST['muro']), h=sp.get('altezza', 5000))
for t in sp.get('travi', []):
    obj('Trave_' + t['id'], t['poligono'], None, C['Edificio'], mat('trave', (0.75, 0.55, 0.1), rough=0.5), t['quota'], max(300, sp.get('altezza', t['quota'] + 300) - t['quota']))
for z in sp.get('zone', []):
    zm = mat('corsia', (1.0, 0.75, 0.0), 0.55) if z['tipo'] == 'corsia' else mat('vietata', (0.9, 0.05, 0.05), 0.45)
    if z.get('poligono'):
        obj('Zona_' + z['id'], z['poligono'], None, C['Zone'], zm, 3)
    else:
        for a, b in zip(z['linea'], z['linea'][1:]):
            obj('Zona_' + z['id'], box(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), [math.dist(a, b), z['larghezza']], math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))), None, C['Zone'], zm, 3)
for u in sp.get('utenze', []):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.08, depth=u.get('z', 0) * mm or 0.05, location=(u['xy'][0] * mm, u['xy'][1] * mm, u.get('z', 0) * mm / 2))
    o = bpy.context.object
    o.name = 'Utenza_' + u['id']
    o.data.materials.append(mat('utenza', (0.0, 0.5, 0.3)))
    for c in o.users_collection:
        c.objects.unlink(o)
    C['Edificio'].objects.link(o)


def model(i, m):
    """Appends cache/<id>.blend (built by import_model.py) and returns its root, centred on the floor."""
    f = os.path.join(here, m['modello'])
    cache = os.path.join(here, 'cache', i + '.blend')
    if not os.path.exists(cache) or os.path.getmtime(cache) < os.path.getmtime(f):
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        r = subprocess.run([bpy.app.binary_path, '-b', '--factory-startup', '--python', IMPORT, '--', f, cache, m.get('unita_modello', 'm')], capture_output=True, text=True)
        if not os.path.exists(cache):
            sys.exit(f"ERR modello di {i}: " + (r.stdout + r.stderr)[-400:])
    with bpy.data.libraries.load(cache) as (a, b):
        b.objects = a.objects
    for o in b.objects:
        C['Macchine'].objects.link(o)
        if m.get('stato') == 'esistente' and o.type == 'MESH':
            o.data.materials.clear()
            o.data.materials.append(GREY)
        elif o.type == 'MESH' and not o.data.materials:
            o.data.materials.append(BRAND)
    return next(o for o in b.objects if o.parent is None and o.type == 'EMPTY')


label_objs = []
for i in ids:
    m, (x, y, r) = M[i], ps[i]
    L, P, H = m['dim']
    pose = bpy.data.objects.new(i, None)
    C['Macchine'].objects.link(pose)
    pose.location, pose.rotation_euler.z = (x * mm, y * mm, 0), math.radians(r)
    if m.get('modello'):
        root = model(i, m)
        root.parent = pose
        root.rotation_euler.z = math.radians(m.get('rot_modello', 0))
        bpy.context.view_layer.update()
        inv, kids = pose.matrix_world.inverted(), set(root.children_recursive)
        pts = [inv @ (o.matrix_world @ Vector(c)) for o in C['Macchine'].objects if o.type == 'MESH' and o in kids for c in o.bound_box]
        got = [(max(p[k] for p in pts) - min(p[k] for p in pts)) * 1000 for k in range(3)]
        if any(abs(g - w) > 0.05 * w for g, w in zip(got, m['dim'])):
            print(f"AVVISO {i}: il modello misura {got[0]:.0f}x{got[1]:.0f}x{got[2]:.0f} mm, il layout dice {m['dim']}: unita_modello o rot_modello?")
    else:
        b = obj(i + '_ingombro', [(-L / 2, -P / 2), (L / 2, -P / 2), (L / 2, P / 2), (-L / 2, P / 2)], None, C['Macchine'], GREY if m.get('stato') == 'esistente' else BRAND, h=H)
        b.parent = pose
        b.modifiers.new('bevel', 'BEVEL').width = 0.02
    if any(m.get('rispetto', [])):
        obj('Rispetto_' + i, rect(m, ps[i], m['rispetto']), None, C['Zone'], mat('rispetto', (0.3, 0.6, 1.0), 0.25), 4)
    cu = bpy.data.curves.new('Etichetta_' + i, 'FONT')
    cu.body, cu.align_x, cu.align_y = f"{i} {m.get('nome', '')}", 'CENTER', 'CENTER'
    t = bpy.data.objects.new('Etichetta_' + i, cu)
    t.location = (x * mm, y * mm, H * mm + 0.4)
    t.data.materials.append(mat('testo', ST['ink']))
    t['nome'] = cu.body
    C['Etichette'].objects.link(t)
    label_objs.append(t)

for c in d.get('collegamenti', []):
    try:
        a, b = (Vector(endpoint(d, ps, r)) * mm for r in (c['da'], c['a']))
    except (StopIteration, KeyError):
        continue
    v = b - a
    if v.length < 0.001:
        continue
    tipo = c.get('tipo', 'nastro')
    if tipo in ('nastro', 'diretto'):
        w = c.get('larghezza', 400) * mm
        bpy.ops.mesh.primitive_cube_add(size=1)
        o = bpy.context.object
        o.scale = (v.length, w, 0.1)
        o.data.materials.append(mat('nastro', (0.25, 0.25, 0.25), rough=0.7))
    else:
        bpy.ops.mesh.primitive_cylinder_add(radius=0.03, depth=1)
        o = bpy.context.object
        o.scale.z = v.length
        o.data.materials.append(mat('utenza', (0.0, 0.5, 0.3)))
    o.matrix_world = Matrix.Translation((a + b) / 2 - (Vector((0, 0, 0.05)) if tipo in ('nastro', 'diretto') else Vector())) @ ((v.to_track_quat('X', 'Z') if tipo in ('nastro', 'diretto') else v.to_track_quat('Z', 'Y')).to_matrix().to_4x4()) @ Matrix.Diagonal((*o.scale, 1))
    o.name = f"{tipo} {c['da']}-{c['a']}"
    for cc in o.users_collection:
        cc.objects.unlink(o)
    C['Collegamenti'].objects.link(o)

# cameras around the whole layout
bpy.context.view_layer.update()
pts = [o.matrix_world @ Vector(c) for col in ('Edificio', 'Macchine') for o in C[col].all_objects if o.type == 'MESH' and not o.hide_render for c in o.bound_box]
lo = Vector([min(p[k] for p in pts) for k in range(3)])
hi = Vector([max(p[k] for p in pts) for k in range(3)])
ctr, ext = (lo + hi) / 2, hi - lo
mach = [o.matrix_world.translation for o in C['Macchine'].objects if o.name in ids]
focus = sum(mach, Vector()) / len(mach) if mach else ctr
rw, rh = map(int, opt.get('res', '1920x1080').split('x'))
scene.render.resolution_x, scene.render.resolution_y = rw, rh


def cam(name, loc, target, lens=35, ortho=None):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    scene.collection.objects.link(c)
    c.location = loc
    c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    c.data.lens, c.data.clip_end = lens, 1000
    if ortho:
        c.data.type, c.data.ortho_scale = 'ORTHO', ortho
    return c


D = max(ext.x, ext.y)
for t in label_objs:
    t.data.size = max(0.3, D / 50)
cams = [cam('pianta', (ctr.x, ctr.y, hi.z + 30), (ctr.x, ctr.y, 0), ortho=max(ext.x, ext.y * rw / rh) * 1.08),
        cam('vista_34_a', (ctr.x - 0.8 * D, ctr.y - 0.9 * D, 0.7 * D), (focus.x, focus.y, 0.5), 30),
        cam('vista_34_b', (ctr.x + 0.8 * D, ctr.y + 0.9 * D, 0.7 * D), (focus.x, focus.y, 0.5), 30)]
door = (sp.get('porte') or [None])[0]
eye = Vector((door['xy'][0] * mm, door['xy'][1] * mm, 1.6)) if door else Vector((lo.x + 1.5, lo.y + 1.5, 1.6))
eye += (Vector((ctr.x, ctr.y, 1.6)) - eye).normalized() * 1.5
cams.append(cam('occhio', eye, (focus.x, focus.y, 1.0), 20))
scene.camera = cams[1]

world = bpy.data.worlds.new('mondo')
scene.world = world
world.color = ST['bg']
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6
world.node_tree.nodes['Background'].inputs['Color'].default_value = (*ST['bg'], 1)
sun = bpy.data.objects.new('sole', bpy.data.lights.new('sole', 'SUN'))
sun.data.energy, sun.data.angle = 2.0, math.radians(8)
sun.rotation_euler = (math.radians(40), 0, math.radians(30))
scene.collection.objects.link(sun)

motore = opt.get('motore', 'eevee')
if motore == 'workbench':
    scene.render.engine = 'BLENDER_WORKBENCH'
    sh = scene.display.shading
    sh.light, sh.color_type, sh.show_cavity, sh.show_object_outline, sh.show_shadows = 'STUDIO', 'MATERIAL', True, True, False
elif motore == 'cycles':
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 64
    g = os.path.expanduser('~/.claude/skills/blender-product-video/scripts/gpu_setup.py')
    if os.path.exists(g):
        exec(open(g).read())
else:
    scene.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items} else 'BLENDER_EEVEE_NEXT'
scene.view_settings.view_transform = 'Standard'  # flat technical colours, brand colour as it is

bpy.ops.wm.save_as_mainfile(filepath=out)
print(f"BL_LAYOUT {out} macchine {len(ids)} estensione {ext.x:.1f} x {ext.y:.1f} m")

if opt.get('glb'):
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(opt['glb']), export_format='GLB', export_apply=True)
    print('GLB', opt['glb'])
if opt.get('render'):
    os.makedirs(opt['render'], exist_ok=True)
    for c in cams:
        scene.camera = c
        for w in walls:  # hide the walls between the camera and the line
            wc = sum((w.matrix_world @ Vector(v) for v in w.bound_box), Vector()) / 8
            n = w['normale']
            w.hide_render = not (c.name in ('pianta', 'occhio') or n[0] * (c.location.x - wc.x) + n[1] * (c.location.y - wc.y) <= 0)  # hide_render: Workbench ignores visible_camera
        for t in label_objs:
            t.rotation_euler = c.rotation_euler
            t.data.body = t.name.split('_', 1)[1] if c.name == 'pianta' else t['nome']  # plan: only the id, the PDF has the names
        sun.rotation_euler = (math.radians(10 if c.name == 'pianta' else 40), 0, math.radians(30))  # short shadows on the plan
        scene.render.filepath = os.path.join(opt['render'], f"{var or 'base'}_{c.name}.png")
        bpy.ops.render.render(write_still=True)
        print('RENDER', scene.render.filepath)
