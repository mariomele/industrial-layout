# Prepares a building scan (Polycam, LiDAR, photogrammetry) for the layout: joins the meshes, levels the floor, squares the walls to X/Y,
# puts the floor at z=0 and the origin at the inner corner, optionally cuts the ceiling, and writes the plan section at the cut height.
# usage: "$B" -b --factory-startup --python scan_prep.py -- scan.glb out.glb [--taglio 1200] [--soffitto 5500] [--scala 1.0]
# Out: out.glb (metres, Z up, ready for spazio.scan) and out_sezione.json {"segmenti": [[x1,y1,x2,y2], ...]} in mm (for spazio.sezione_scan).
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
src, out = os.path.abspath(argv[0]), os.path.abspath(argv[1])
opt = {argv[k][2:]: float(argv[k + 1]) for k in range(2, len(argv) - 1, 2)}
taglio, soffitto, scala = opt.get('taglio', 1200) / 1000, opt.get('soffitto', 0) / 1000, opt.get('scala', 1.0)

bpy.ops.wm.read_factory_settings(use_empty=True)
ext = os.path.splitext(src)[1].lower()
{'.glb': bpy.ops.import_scene.gltf, '.gltf': bpy.ops.import_scene.gltf, '.fbx': bpy.ops.import_scene.fbx, '.obj': bpy.ops.wm.obj_import,
 '.ply': bpy.ops.wm.ply_import, '.stl': bpy.ops.wm.stl_import, '.usdz': bpy.ops.wm.usd_import, '.usd': bpy.ops.wm.usd_import,
 '.usdc': bpy.ops.wm.usd_import}[ext](filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
assert meshes, 'nessuna mesh nella scansione'
bpy.ops.object.select_all(action='DESELECT')
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in [o for o in bpy.context.scene.objects if o is not ob]:
    bpy.data.objects.remove(o)
me = ob.data
if scala != 1:
    me.transform(Matrix.Scale(scala, 4))


def faces():
    n = len(me.polygons)
    nor, area, cen = np.empty(n * 3), np.empty(n), np.empty(n * 3)
    me.polygons.foreach_get('normal', nor); me.polygons.foreach_get('area', area); me.polygons.foreach_get('center', cen)
    return nor.reshape(-1, 3), area, cen.reshape(-1, 3)


# 1. level: area-weighted mean normal of the up-facing faces -> +Z
nor, area, cen = faces()
up = nor[:, 2] > 0.8
nz = Vector((nor[up] * area[up, None]).sum(0)).normalized()
me.transform(nz.rotation_difference(Vector((0, 0, 1))).to_matrix().to_4x4())
# 2. square: walls are 90° apart, so the circular mean of 4θ of the vertical faces gives their direction
nor, area, cen = faces()
v = np.abs(nor[:, 2]) < 0.2
th = np.arctan2(nor[v, 1], nor[v, 0])
phi = math.atan2((area[v] * np.sin(4 * th)).sum(), (area[v] * np.cos(4 * th)).sum()) / 4
me.transform(Matrix.Rotation(-phi, 4, 'Z'))
# 3. floor at z=0: the 2 cm band holding most up-facing area
# shortcut: assumes the floor is the largest horizontal surface; a scan of a mezzanine or of full racking may pick the wrong one, check the print
nor, area, cen = faces()
up = nor[:, 2] > 0.9
hist, edges = np.histogram(cen[up, 2], bins=max(1, int(np.ptp(cen[up, 2]) / 0.02)), weights=area[up])
floor = edges[hist.argmax()] + 0.01
co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
x0, y0 = np.percentile(co[:, 0], 1), np.percentile(co[:, 1], 1)  # 1st percentile: stray points outside the walls don't move the origin
me.transform(Matrix.Translation((-x0, -y0, -floor)))
# 4. ceiling off, so the 3D views see inside
bm = bmesh.new(); bm.from_mesh(me)
if soffitto:
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.z > soffitto for v in f.verts)], context='FACES')
    bm.to_mesh(me)
# 5. plan section at the cut height
cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, taglio), plane_no=(0, 0, 1))['geom_cut']
seg = [[round(c * 1000) for v in e.verts for c in v.co.xy] for e in cut if isinstance(e, bmesh.types.BMEdge)]
seg = [s for s in seg if math.dist(s[:2], s[2:]) > 5]  # drop slivers under 5 mm
bm.free()
js = os.path.splitext(out)[0] + '_sezione.json'
json.dump({'taglio': round(taglio * 1000), 'segmenti': seg}, open(js, 'w'))
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB')
d = ob.dimensions
print(f"SCAN_PREP {out}: {d.x * 1000:.0f} x {d.y * 1000:.0f} x {d.z * 1000:.0f} mm, ruotata {math.degrees(phi):.1f}°, pavimento a {floor * 1000:.0f} mm, sezione {len(seg)} segmenti -> {js}")
