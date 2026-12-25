"""Fichiers Blender retouchables : quadrilatères, UV dépliés, noms, collections, pivots, visserie instanciée.

    python exporter_blend.py dossier        (demande bpy et xatlas en plus des dépendances du générateur)

Un objet par pièce, au millimètre près celui de la page web. Une pièce symétrique partage le maillage de sa jumelle.
Les tôles et accessoires extérieurs gardent leur cage légère, avec un modificateur « Subdivision de surface » au niveau de la page ;
ce qui n'est pas en cage dans une telle pièce (doublure, stries d'optique) est un objet enfant.
Le dépliage est propre à chaque pièce : tout tient dans le carré 0-1, sans recouvrement."""
import hashlib, json, os, pickle, sys, time
import numpy as np
A = np.asarray; ICI = os.path.dirname(os.path.abspath(__file__))
FICHIERS = {'carrosserie': ('CAR', 'OUV', 'VIT', 'ECL', 'STR'), 'habitacle': ('HAB', 'CLI'), 'mecanique': ('MOT', 'REF', 'CAB', 'ECH', 'ELE'), 'trains': ('TRA', 'SUS', 'DIR', 'FRE', 'ROU')}

SYSTEMES = dict(CAR='Carrosserie', OUV='Portes, capot, hayon', VIT='Vitrages', ECL='Éclairage', STR='Caisse et structure', HAB='Habitacle', MOT='Moteur', REF='Refroidissement', TRA='Transmission et ponts', SUS='Suspension', DIR='Direction', FRE='Freins', ROU='Roues', ECH='Échappement', CAB='Carburant et admission', ELE='Électricité', CLI='Chauffage et climatisation')

# ---------- une pièce : soudure, dépliage, quadrilatères
def souder(p):
    import kit; V, F, M, o = [], [], [], 0; mats = []
    for mat, v, n, f in p['fini']:
        if mat not in mats: mats.append(mat)
        V.append(A(v, float)); F.append(f + o); M += [mats.index(mat)] * len(f); o += len(v)
    V, F, M = np.vstack(V), np.vstack(F), A(M); W = []; fin = []; o = 0
    for k in range(len(mats)):      # deux matières ne partagent pas de points : elles se séparent proprement
        g = F[M == k]; u, r = np.unique(g, return_inverse=True); v, f = kit.weld((V[u], r.reshape(-1, 3)))[:2]; W.append(v); fin.append((f + o, k)); o += len(v)
    return np.vstack(W), np.vstack([f for f, _ in fin]), np.concatenate([np.full(len(f), k) for f, k in fin]), mats
def deplier(V, F):
    import xatlas; a = xatlas.Atlas(); a.add_mesh(V.astype(np.float32), F.astype(np.uint32)); c = xatlas.ChartOptions(); c.max_cost = 4.; c.max_iterations = 2; q = xatlas.PackOptions(); q.padding = 2; q.resolution = 1024 if len(F) < 20000 else 2048; q.create_image = False
    a.generate(c, q); vm, ix, uv = a[0]; return uv[ix].astype(np.float64), a.chart_count      # UV par coin de triangle
def quadriller(V, F, M, UV, ang):
    import bpy, bmesh; me = bpy.data.meshes.new('t'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(len(F)) * 3); me.polygons.foreach_set('material_index', M); me.update(calc_edges=True)
    l = me.uv_layers.new(name='UV'); l.data.foreach_set('uv', UV.reshape(-1)); bm = bmesh.new(); bm.from_mesh(me); u = bm.loops.layers.uv.active
    for e in bm.edges:      # coutures : là où le dépliage est coupé
        if len(e.link_loops) == 2:
            a, b = e.link_loops; e.seam = (a[u].uv - b.link_loop_next[u].uv).length > 1e-6 or (a.link_loop_next[u].uv - b[u].uv).length > 1e-6
        else: e.seam = True
    bmesh.ops.join_triangles(bm, faces=bm.faces[:], cmp_seam=True, cmp_uvs=False, cmp_materials=True, angle_face_threshold=.30, angle_shape_threshold=.85, topology_influence=.8); bm.normal_update(); lim = np.radians(ang)
    for f in bm.faces: f.smooth = True
    for e in bm.edges: e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0.) > lim)
    bm.to_mesh(me); bm.free(); r = lire(me); bpy.data.meshes.remove(me); return r
    r = dict(v=g(me.vertices, 'co', len(me.vertices) * 3, np.float32).reshape(-1, 3), lv=g(me.loops, 'vertex_index', len(me.loops), np.int32), tot=g(me.polygons, 'loop_total', n, np.int32), mat=g(me.polygons, 'material_index', n, np.int32), uv=g(me.uv_layers[0].data, 'uv', len(me.loops) * 2, np.float32).reshape(-1, 2), e=g(me.edges, 'vertices', len(me.edges) * 2, np.int32).reshape(-1, 2), cout=g(me.edges, 'use_seam', len(me.edges), bool), vif=g(me.edges, 'use_edge_sharp', len(me.edges), bool)); bpy.data.meshes.remove(me); return r
def etirement(V, F, UV):
    """Part de la surface dont l'échelle UV s'écarte de plus de 1,5 fois de la moyenne de la pièce."""
    a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); p, q = UV[:, 1] - UV[:, 0], UV[:, 2] - UV[:, 0]; b = abs(p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]); k = a > 1e-9; s = np.sqrt(b[k] / a[k]); m = np.sqrt(b.sum() / a.sum()); return float(a[k][(s > 1.5 * m) | (s < m / 1.5)].sum() / a.sum()), float(1 / m)
def lire(me):
    """Tableaux d'un maillage Blender."""
    n = len(me.polygons); g = lambda c, k, s, t: (lambda a: (c.foreach_get(k, a), a)[1])(np.empty(s, t))
    return dict(v=g(me.vertices, 'co', len(me.vertices) * 3, np.float32).reshape(-1, 3), lv=g(me.loops, 'vertex_index', len(me.loops), np.int32), tot=g(me.polygons, 'loop_total', n, np.int32), mat=g(me.polygons, 'material_index', n, np.int32), uv=g(me.uv_layers[0].data, 'uv', len(me.loops) * 2, np.float32).reshape(-1, 2), e=g(me.edges, 'vertices', len(me.edges) * 2, np.int32).reshape(-1, 2), cout=g(me.edges, 'use_seam', len(me.edges), bool), vif=g(me.edges, 'use_edge_sharp', len(me.edges), bool))
def cage(C):
    """Cage d'une pièce : quadrilatères tels quels, dépliés par projections planes."""
    import bpy; mats = list(dict.fromkeys(m for m, *_ in C)); o = np.cumsum([0] + [len(V) for _, V, _, _ in C]); V = np.vstack([c[1] for c in C]); Q = np.vstack([c[2] + k for c, k in zip(C, o)]); M = np.concatenate([np.full(len(c[2]), mats.index(c[0])) for c in C])
    me = bpy.data.meshes.new('c'); me.from_pydata(V.tolist(), [], Q.tolist()); me.polygons.foreach_set('material_index', M); ob = bpy.data.objects.new('c', me); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True); me.uv_layers.new(name='UV')
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=np.radians(66), island_margin=.004, scale_to_bounds=False, correct_aspect=False); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.seams_from_islands(); bpy.ops.object.mode_set(mode='OBJECT')
    r = lire(ob.data); bpy.data.objects.remove(ob); bpy.data.meshes.remove(me); T = np.r_[0:len(Q)] * 4; L = np.stack([T, T + 1, T + 2, T, T + 2, T + 3], 1).reshape(-1, 3); e, mm = etirement(r['v'].astype(float), r['lv'][L], r['uv'][L].astype(float)); r.update(mats=mats, tri=2 * len(Q), ilots=0, etire=e, mm=mm, niv=max(c[3] for c in C)); return r
def traiter(p):
    c = os.environ.get('JEEP_CACHE'); C = p.get('cages') or []; h = hashlib.sha1(b'3' + b''.join(m.encode() + V.tobytes() + Q.tobytes() + bytes([n]) for m, V, Q, n in C) + b''.join(m.encode() + v.tobytes() + f.tobytes() for m, v, n, f in p['fini'])).hexdigest()[:20]; fic = f'{c}/blend-{h}.pkl' if c else None
    if fic and os.path.exists(fic): return p['id'], pickle.load(open(fic, 'rb'))
    L = [cage(C)] if C else []; reste = dict(p, fini=p['fini'][len(C):])
    if reste['fini']: L.append(piece(reste))
    if fic: pickle.dump(L, open(fic, 'wb'))
    return p['id'], L
def piece(p):
    V, F, M, mats = souder(p); o = V.mean(0); UV, n = deplier(V - o, F); e, mm = etirement(V, F, UV); r = quadriller(V, F, M, UV, p.get('ang', 38)); r.update(mats=mats, tri=len(F), ilots=n, etire=e, mm=mm, niv=0); return r

# ---------- visserie : têtes et tiges en quadrilatères, à l'échelle du diamètre
def visserie(k, d, L):
    n = 24; V, P = [], []; t = np.arange(n) / n * 2 * np.pi; hexa = lambda af: af / 2 / np.cos((np.degrees(t) % 60 - 30) * np.pi / 180); rond = lambda r: np.full(n, r)
    def corps(anneaux, bas=True, haut=True):
        b = len(V)
        for r, z in anneaux: V.extend(np.c_[r * np.cos(t), r * np.sin(t), np.full(n, z)].tolist())
        for i in range(len(anneaux) - 1): a = b + i * n; P.extend([a + j, a + (j + 1) % n, a + n + (j + 1) % n, a + n + j] for j in range(n))
        for ok, i, s in ((bas, 0, -1), (haut, len(anneaux) - 1, 1)):      # fonds : bandes de quadrilatères en travers
            if ok:
                a = b + i * n; q = [[a + j, a + j + 1, a + n - 2 - j, a + n - 1 - j] for j in range(n // 2 - 1)]; P.extend(x if s > 0 else x[::-1] for x in q)
    H = dict(hf=[(rond(1.12), 0), (rond(1.16), .1), (rond(.9), .17), (hexa(1.6), .17), (hexa(1.6), .62), (rond(.76), .71), (rond(.55), .71), (rond(.44), .62)], hx=[(rond(1.02), 0), (rond(1.02), .16), (hexa(1.6), .16), (hexa(1.6), .74), (rond(.76), .82)], nut=[(rond(1.14), 0), (rond(1.16), .1), (rond(.92), .16), (hexa(1.6), .16), (hexa(1.6), .82), (rond(.76), .9), (rond(.5), .9), (rond(.5), 1.36)],
             stud=[(rond(.5), 0), (rond(.5), 1.4)], ph=[(rond(1), 0), (rond(.95), .2), (rond(.75), .42)], tx=[(rond(1.05), 0), (rond(1), .25), (rond(.7), .5), (rond(.42), .5), (rond(.42), .25)], ln=[(rond(.8), 0), (rond(.95), .3), (hexa(1.5), .3), (hexa(1.5), 1.5), (rond(.7), 1.62)], clip=[(rond(1.2), 0), (rond(1.1), .2), (rond(.7), .32)], ring=[(rond(1.5), 0), (rond(1.5), .2)])
    corps([(r * d, z * d) for r, z in H.get(k, H['hf'])])
    if k not in ('ring', 'clip') and L: corps([(rond(.46 * d), -L), (rond(.5 * d), -L + .12 * d), (rond(.5 * d), 0)] if L > .2 * d else [(rond(.5 * d), -L), (rond(.5 * d), 0)])
    return A(V), P

# ---------- fichier
def principal(out):
    import multiprocessing as mp, genere, asseoir
    t0 = time.time(); P = {}; B = []
    for m in genere.MODULES:
        ps, bs = genere.un(m)[:2]; P.update({p['id']: p for p in ps}); B += bs
    genere.assembler(genere.MODULES, P); genere.suivre(P, B); asseoir.asseoir(P, B); os.makedirs(out, exist_ok=True)
    with mp.get_context('spawn').Pool(3) as ex: R = dict(ex.imap_unordered(traiter, sorted((dict(id=i, fini=p['fini'], cages=p.get('cages'), ang=p.get('ang', 38)) for i, p in P.items() if not p.get('ref')), key=lambda p: -sum(len(x[3]) for x in p['fini']))))
    import bpy; from mathutils import Matrix, Vector      # après les processus : bpy modifie les chemins d'import
    print('pièces dépliées', round(time.time() - t0, 1), 's', flush=True); mat = json.load(open(f'{ICI}/matieres.json')); fiches = json.load(open(f'{ICI}/../data/base.json'))['fiches']; rows = json.load(open(f'{ICI}/../data/catalogue.json'))['rows']; noms = SYSTEMES; bilan = {}
    for fichier, asms in FICHIERS.items():
        bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; sc.unit_settings.length_unit = 'MILLIMETERS'; Mt, Me, Co, Vi = {}, {}, {}, {}
        def matiere(k):
            if k not in Mt:
                q = mat.get(k, mat['acier']); m = Mt[k] = bpy.data.materials.new(k); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF'].inputs; b['Base Color'].default_value = (*q['c'], 1); b['Roughness'].default_value = q['r']; b['Metallic'].default_value = q['m']; b['Coat Weight'].default_value = q.get('v', 0); m.diffuse_color = (*q['c'], q.get('o', 1)); m.metallic = q['m']; m.roughness = q['r']
                if q.get('o', 1) < 1: b['Alpha'].default_value = q['o']; m.surface_render_method = 'BLENDED'
            return Mt[k]
        def pivot(p):
            c = p.get('cin') or {}; m = p.get('mv') or {}; o = c.get('o') if c.get('o') is not None and c.get('a') is not None else m.get('o') if m.get('t') == 'rot' else None
            if o is not None: return A(o, float), 'axe de rotation'
            v = np.vstack([r['v'] for r in R[p['id']]]) if not p.get('ref') else None; return ((v.min(0) + v.max(0)) / 2).astype(float), 'centre'
        def maillage(s, j=0):
            if (s, j) not in Me:
                r, p = R[s][j], P[s]; c, _ = pivot(p); me = Me[s, j] = (bpy.data.meshes.new(s + ('_interieur' if j else '')), c); me = me[0]; n = len(r['tot']); me.vertices.add(len(r['v'])); me.vertices.foreach_set('co', ((r['v'] - c) / 1000).round(6).astype(np.float32).ravel()); me.loops.add(len(r['lv'])); me.loops.foreach_set('vertex_index', r['lv']); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(r['tot'])[:-1]].astype(np.int32)); me.polygons.foreach_set('material_index', r['mat']); me.polygons.foreach_set('use_smooth', np.ones(n, bool)); me.update(calc_edges=True)
                for k in r['mats']: me.materials.append(matiere(k))
                me.uv_layers.new(name='UV').data.foreach_set('uv', (np.round(r['uv'] * 65536) / 65536).astype(np.float32).ravel()); e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', e); N = len(r['v']); key = lambda x: np.sort(x, 1)[:, 0].astype(np.int64) * N + np.sort(x, 1)[:, 1]; k0 = key(r['e']); o = np.argsort(k0); i = o[np.searchsorted(k0[o], key(e.reshape(-1, 2)))]; me.edges.foreach_set('use_seam', r['cout'][i]); me.edges.foreach_set('use_edge_sharp', r['vif'][i])
                if me.validate(verbose=False): print('   maillage corrigé par Blender :', s)
            return Me[s, j]
        def collection(a, parent=None):
            if a not in Co: Co[a] = bpy.data.collections.new(a); (parent or sc.collection).children.link(Co[a])
            return Co[a]
        ref = lambda f: ' '.join(dict.fromkeys(str(rows[r][2]) for r in f.get('r', [])))
        O = {}
        for i, p in P.items():
            if p['asm'] not in asms: continue
            s = p['ref'][0] if p.get('ref') else i; me, c = maillage(s); o = O[i] = bpy.data.objects.new(p['nom'], me); S = A([1, p['ref'][1], 1.]) if p.get('ref') else np.ones(3); t = A(p['ref'][2], float) if p.get('ref') else np.zeros(3); o.location = ((c * S + t) / 1000).tolist(); o.scale = S.tolist(); collection(noms.get(p['asm'], p['asm'])).objects.link(o); L = [o]
            for j in range(1, len(R[s])): x = bpy.data.objects.new(p['nom'] + ' (intérieur)', maillage(s, j)[0]); x.parent = o; x['id'] = i + ':interieur'; collection(noms.get(p['asm'], p['asm'])).objects.link(x); L.append(x)
            for x, r in zip(L, R[s]):
                if r['niv']: w = x.modifiers.new('Subdivision', 'SUBSURF'); w.levels = w.render_levels = r['niv']; x['faces_cage'] = len(r['tot'])
            f = fiches.get(i, {}); [o.__setitem__(k, v) for k, v in dict(id=i, anglais=p.get('en'), figure_catalogue=p.get('fig'), repere=str(p['it']) if p.get('it') else None, references=ref(f), pivot=pivot(P[s])[1], uv_mm_par_unite=round(R[s][0]['mm'], 1)).items() if v]
        bpy.context.view_layer.update(); nb = 0
        for b in B:
            if b['p'] not in O: continue
            k = (b['k'], b['d'], b.get('L') or 0)
            if k not in Vi: v, f = visserie(*k); me = Vi[k] = bpy.data.meshes.new(f"{k[0]} {k[1]:g}x{k[2]:g}"); me.from_pydata((v / 1000).tolist(), [], f); me.materials.append(matiere('plastique_noir' if k[0] == 'clip' else 'boulon')); me.shade_smooth(); me.set_sharp_from_angle(angle=.6)
            o = bpy.data.objects.new(b['n'], Vi[k]); pere = O[b['p']]; q = Vector((0, 0, 1)).rotation_difference(Vector([float(x) for x in b['a']]).normalized()); o.matrix_world = Matrix.LocRotScale(Vector([float(x) / 1000 for x in b['o']]), q, None); w = o.matrix_world.copy(); o.parent = pere; o.matrix_parent_inverse = pere.matrix_world.inverted(); o.matrix_basis = w; collection('Boulonnerie').objects.link(o); nb += 1
            for x, y in (('diametre_mm', b['d']), ('longueur_mm', b.get('L')), ('couple_Nm', b.get('t')), ('cle', b.get('s'))):
                if y: o[x] = y if isinstance(y, (int, float, str)) else str(y)
        L = bpy.data.lights.new('Soleil', 'SUN'); L.energy = 3; o = bpy.data.objects.new('Soleil', L); o.rotation_euler = (.7, -.5, .4); sc.collection.objects.link(o); w = bpy.data.worlds.new('Studio'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .6, .66, 1); c = bpy.data.cameras.new('Vue'); o = bpy.data.objects.new('Vue', c); o.location = (-4.4, 4.2, 2.3); o.rotation_euler = (Vector((1.2, 0, .75)) - o.location).to_track_quat('-Z', 'Y').to_euler(); c.lens = 40; sc.collection.objects.link(o); sc.camera = o
        f = f'{out}/jeep-xj-{fichier}.blend'; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(f), compress=True); bilan[fichier] = dict(objets=len(O), vis=nb, maillages=len(Me), Mo=round(os.path.getsize(f) / 1e6, 1)); print(fichier, bilan[fichier], round(time.time() - t0, 1), 's', flush=True)
    U = [r for L in R.values() for r in L]; q = sum(int((r['tot'] == 4).sum()) for r in U); n = sum(len(r['tot']) for r in U); aire = lambda r: 1; print(f"{len(U)} maillages, {n} faces dont {q / n:.0%} de quadrilatères ({2 * q / (2 * q + n - q):.0%} de la surface en triangles d'origine), {sum(r['ilots'] for r in U)} îlots UV, étirement médian {np.median([r['etire'] for r in U]):.1%}, pire {max((r['etire'], k) for k, L in R.items() for r in L)}"); json.dump(bilan, open(f'{out}/bilan.json', 'w'), ensure_ascii=False)
if __name__ == '__main__': sys.path.insert(0, ICI); principal(sys.argv[1] if len(sys.argv) > 1 else 'blender')
