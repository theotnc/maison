"""Jeep entière en un seul fichier, à partir des quatre fichiers de jeep/generateur/exporter_blend.py : reunir_jeep.py dossier_des_blend sortie_sans_extension niveau_de_subdivision [--blend]"""
import bpy, sys, time, collections, re
T = time.time(); L = sys.argv[1] + '/jeep-xj-%s.blend'; sortie, niv = sys.argv[2], int(sys.argv[3])
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.name = 'Jeep Cherokee XJ 2000'
for f in ('carrosserie', 'habitacle', 'mecanique', 'trains'):
    with bpy.data.libraries.load(L % f) as (a, b): b.collections = a.collections
    for c in b.collections:
        n = re.sub(r'\.\d{3}$', '', c.name); d = bpy.data.collections[n] if n in bpy.data.collections and bpy.data.collections[n].name in sc.collection.children else None
        if d is None or d is c: c.name = n; sc.collection.children.link(c); continue
        for o in list(c.objects): d.objects.link(o)
        bpy.data.collections.remove(c)
for m in list(bpy.data.materials):      # une seule matière par nom
    n = re.sub(r'\.\d{3}$', '', m.name)
    if n != m.name and n in bpy.data.materials: m.user_remap(bpy.data.materials[n]); bpy.data.materials.remove(m)
O = [o for o in sc.objects]; M = [o for o in O if o.type == 'MESH']; print('JP', len(O), 'objets', len(M), 'maillages', len({o.data for o in M}), 'uniques', len(bpy.data.materials), 'matières', collections.Counter(o.type for o in O), f'{time.time()-T:.0f} s', flush=True)
if '--blend' in sys.argv: bpy.ops.wm.save_as_mainfile(filepath=sortie + '.blend', compress=True); print('JP blend', f'{time.time()-T:.0f} s', flush=True)
# subdivision figée une fois par maillage partagé
G = collections.defaultdict(list); [G[o.data].append(o) for o in M]; dg = None
for o in M:
    for m in o.modifiers:
        if m.type == 'SUBSURF': m.levels = min(m.levels, niv)
dg = bpy.context.evaluated_depsgraph_get(); neuf = {}
for me, u in G.items():
    o = u[0]
    if o.modifiers: neuf[me] = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
for me, n in neuf.items():
    n.name = me.name
    for o in G[me]: o.modifiers.clear(); o.data = n
U = {o.data for o in M}; tri = {m: sum(len(p.vertices) - 2 for p in m.polygons) for m in U}; print('JP triangles uniques', sum(tri.values()), 'affichés', sum(tri[o.data] for o in M), 'les plus lourds', [(m.name, t) for m, t in sorted(tri.items(), key=lambda a: -a[1])[:12]], f'{time.time()-T:.0f} s', flush=True)
bpy.ops.export_scene.gltf(filepath=sortie + '.glb', export_format='GLB', export_apply=False, export_yup=True, export_animations=False, export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=7, export_draco_position_quantization=14, export_draco_normal_quantization=9, export_draco_texcoord_quantization=12, export_extras=False)
import os; print('JP glb', round(os.path.getsize(sortie + '.glb') / 1048576, 1), 'Mo', f'{time.time()-T:.0f} s')
