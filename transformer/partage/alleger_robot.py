"""Robot seul, allégé, avec squelette et transformation : robot.py source.blend sortie erreur_mm [--sans-glb]"""
import bpy, sys, ctypes, time, collections, os, numpy as np, meshoptimizer as mo
from meshoptimizer._loader import lib
_f = lib.meshopt_simplifyWithAttributes; _u, _z, _v = ctypes.POINTER(ctypes.c_uint), ctypes.c_size_t, ctypes.POINTER(ctypes.c_float); _f.restype = _z
_f.argtypes = [_u, _u, _z, _v, _z, _z, _v, _z, _v, _z, ctypes.POINTER(ctypes.c_ubyte), _z, ctypes.c_float, ctypes.c_uint, _v]      # la bibliothèque ne les déclare pas
T = time.time(); src, sortie, err = sys.argv[1], sys.argv[2], float(sys.argv[3]) / 1000; dire = lambda *a: print('RB', *a, f'{time.time()-T:.0f} s', flush=True)
bpy.ops.wm.open_mainfile(filepath=src); sc = bpy.context.scene; D = bpy.data
st = D.collections.get('Studio')
if st:
    for o in list(st.objects): D.objects.remove(o)
    D.collections.remove(st)
O = list(sc.objects); M = [o for o in O if o.type == 'MESH']; arm = next(o for o in O if o.type == 'ARMATURE'); G = collections.defaultdict(list); [G[o.data].append(o) for o in M]; dire(len(M), 'maillages', len(G), 'uniques, faces', sum(len(m.polygons) for m in G))
def g(col, attr, n, t): a = np.empty(n, t); col.foreach_get(attr, a); return a
def alleger(me, groupes):
    """Allégement borné par une erreur en mètres, matière par matière, bords de matière tenus."""
    n = len(me.vertices); V = g(me.vertices, 'co', n * 3, np.float32).reshape(-1, 3); me.calc_loop_triangles(); k = len(me.loop_triangles)
    if k < 60: return k, k
    F = g(me.loop_triangles, 'vertices', k * 3, np.int32).reshape(-1, 3).astype(np.uint32); P = g(me.loop_triangles, 'polygon_index', k, np.int32); Q = len(me.polygons); mp = np.zeros(Q, np.int32)
    if 'material_index' in me.attributes: me.polygons.foreach_get('material_index', mp)
    mt = mp[P]; pat = None; a = me.attributes.get('patine')
    if a:
        c = np.empty(len(a.data) * 4, np.float32); a.data.foreach_get('color', c); c = c.reshape(-1, 4); dom, typ = a.domain, a.data_type
        if dom == 'CORNER': L = g(me.loops, 'vertex_index', len(me.loops), np.int32); s = np.zeros((n, 4), np.float32); w = np.zeros(n); np.add.at(s, L, c); np.add.at(w, L, 1); c = s / np.maximum(w, 1)[:, None]
        pat = c.astype(np.float32)
    # soudure des points confondus : la réduction ne doit pas s'arrêter à chaque facette
    _, pr, inv = np.unique(np.round(V / 2e-5).astype(np.int64), axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); V2 = V[pr]; F2 = inv[F].astype(np.uint32); ok = (F2[:, 0] != F2[:, 1]) & (F2[:, 1] != F2[:, 2]) & (F2[:, 0] != F2[:, 2]); F2, mt = F2[ok], mt[ok]
    tenu = np.zeros(len(V2), np.uint8)
    if len(np.unique(mt)) > 1:
        vus = np.full(len(V2), -1); 
        for m in np.unique(mt): u = np.unique(F2[mt == m]); tenu[u[vus[u] >= 0]] = 1; vus[u] = m
    att = np.ascontiguousarray((pat[pr] if pat is not None else np.ones((len(V2), 4), np.float32))[:, :3]); R, RM = [], []
    for m in np.unique(mt):
        f = np.ascontiguousarray(F2[mt == m].reshape(-1)); d = np.empty_like(f); r = np.zeros(1, np.float32)
        c = mo.simplify_with_attributes(d, f, np.ascontiguousarray(V2), att, np.full(3, .004, np.float32), vertex_lock=tenu, target_index_count=36, target_error=err, options=mo.SIMPLIFY_ERROR_ABSOLUTE, result_error=r); R.append(d[:c].reshape(-1, 3).copy()); RM.append(np.full(c // 3, m))
    F3 = np.vstack(R).astype(np.int64); m3 = np.concatenate(RM); u, F3 = np.unique(F3, return_inverse=True); F3 = F3.reshape(-1, 3).astype(np.int32); V3 = V2[u]; pi = pr[u]; ng = {}
    me2 = D.meshes.new(me.name); me2.vertices.add(len(V3)); me2.vertices.foreach_set('co', V3.ravel()); me2.loops.add(F3.size); me2.loops.foreach_set('vertex_index', F3.ravel()); me2.polygons.add(len(F3)); me2.polygons.foreach_set('loop_start', np.arange(len(F3), dtype=np.int32) * 3); me2.polygons.foreach_set('material_index', m3.astype(np.int32))
    for m in me.materials: me2.materials.append(m)
    me2.update(calc_edges=True); me2.polygons.foreach_set('use_smooth', np.ones(len(F3), bool)); me2.set_sharp_from_angle(angle=np.radians(38))
    if pat is not None: q = me2.color_attributes.new('patine', 'FLOAT_COLOR', 'POINT'); q.data.foreach_set('color', pat[pi].ravel())
    me2.validate(); return k, len(F3), me2
souples = {o.data for o in M if any(m.type == 'ARMATURE' for m in o.modifiers)}; av = ap = 0; tr = {}
for me in list(G):
    if me in souples: continue
    nom = me.name; r = alleger(me, False); av += r[0]; ap += r[1]
    if len(r) > 2:
        for o in G[me]: o.data = r[2]
        D.meshes.remove(me); r[2].name = nom; tr[nom] = r[1]
    else: tr[nom] = r[1]
dire('triangles', av, '->', ap, '; souples', sum(len(m.polygons) for m in souples), 'les plus lourds', sorted(tr.items(), key=lambda a: -a[1])[:8]); D.orphans_purge(do_recursive=True)
for i in D.images:
    if i.source == 'FILE' and not i.packed_file: i.pack()
sc.frame_set(551); bpy.ops.wm.save_as_mainfile(filepath=sortie + '.blend', compress=True); dire('blend', round(os.path.getsize(sortie + '.blend') / 1048576, 1), 'Mo')
