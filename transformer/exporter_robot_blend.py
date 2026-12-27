"""Fichier Blender du robot, riggé et animé : la transformation voiture -> robot, charnière par charnière.

    python exporter_robot_blend.py dossier_du_modele sortie.blend [--essai] [--film=travail/trames/apercu.json]      (demande bpy ; dossier : robot.bin et robot.json)

Squelette : un os par articulation, plus un os par charnière, rail ou bielle, posé sur son axe. Toutes les pièces sont rigides et
simplement enfants de leur os : aucune n'a d'animation propre. Vérins et colonnes télescopiques : contraintes seulement, ils suivent
donc toute pose faite à la main. Durites et câbles : maillage déformé entre deux os. Matières usées : voir matieres_blender.py."""
import json, os, sys, time, warnings
import numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); warnings.filterwarnings('ignore', category=DeprecationWarning); sys.path[:0] = [ICI, ICI + '/outils']
A = np.asarray; P3 = A([[1., 0, 0], [0, 0, 1], [0, -1, 0]]); IPS = 24; REPOS, TENUE = 20, 64      # mêmes images que le film (rendu/apercu.py)
def lin(h): v = A([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255; return tuple(np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4))
ROBOT = dict(marquage=('#b9b5a8', .78, 0, 0, 0), alu_robot=('#b9bcbf', .32, .95, 0, .88), acier_robot=('#969ba0', .34, .94, 0, .76), fonte_robot=('#7d7f80', .42, .9, 0, 0), titane=('#8d8880', .36, .95, 0, .70), blindage=('#828990', .34, .80, .45, .66), graphite=('#4a5056', .46, .8, 0, .42), carrosse=('#343a42', .40, .78, .55, .46), bronze=('#7a6146', .42, .92, 0, .62), doublure=('#1b1d20', .55, .55, 0, .55), vitre_noire=('#040506', .10, 0, 1, 0), dore=('#b08a4c', .34, .94, 0, .70), oeil=('#0b2c5e', .3, 0, 0, 0), pupille=('#9fd6ff', .3, 0, 0, 0), lueur=('#ffd9a0', .3, 0, 0, 0))
def quats(R):
    """Rotations (n, 3, 3) -> quaternions (w, x, y, z) sans saut de signe."""
    n = len(R); K = np.empty((n, 4, 4)); m = R
    K[:, 0] = np.stack([m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2], m[:, 2, 1] - m[:, 1, 2], m[:, 0, 2] - m[:, 2, 0], m[:, 1, 0] - m[:, 0, 1]], 1)
    K[:, 1] = np.stack([m[:, 2, 1] - m[:, 1, 2], m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2], m[:, 0, 1] + m[:, 1, 0], m[:, 0, 2] + m[:, 2, 0]], 1)
    K[:, 2] = np.stack([m[:, 0, 2] - m[:, 2, 0], m[:, 0, 1] + m[:, 1, 0], m[:, 1, 1] - m[:, 0, 0] - m[:, 2, 2], m[:, 1, 2] + m[:, 2, 1]], 1)
    K[:, 3] = np.stack([m[:, 1, 0] - m[:, 0, 1], m[:, 0, 2] + m[:, 2, 0], m[:, 1, 2] + m[:, 2, 1], m[:, 2, 2] - m[:, 0, 0] - m[:, 1, 1]], 1)
    q = np.linalg.eigh(K)[1][:, :, -1]; q[q[:, 0] < 0] *= -1
    for i in range(1, n):
        if q[i] @ q[i - 1] < 0: q[i] *= -1
    return q
def trs(M):
    """Matrices (n, 4, 4) à échelle uniforme -> position, quaternion, échelle."""
    e = np.cbrt(np.linalg.det(M[:, :3, :3])); return M[:, :3, 3], quats(M[:, :3, :3] / e[:, None, None]), np.repeat(e[:, None], 3, 1)
def inv(M): return np.linalg.inv(M)
def tr4(c): M = np.eye(4); M[:3, 3] = c; return M
def principal(dossier, sortie, essai=False, film=None):
    import animation as an, transfo as X, mecanisme as M_, squelette as Q
    t0 = time.time(); T = json.load(open(f'{dossier}/robot.json')); BIN = np.memmap(f'{dossier}/robot.bin', np.uint8, 'r'); R = an.ouvrir(f'{dossier}/robot.json'); an.R0 = R; G = T['groupes']; noms = [g['nom'] for g in G]
    # ---- os : articulations du squelette, puis modules (charnières et rails), chacun avec son pivot et son axe au repos du robot
    OS = {o: (p, A(c, float), None) for o, (p, c) in Q.OS.items()}
    def axe(n):
        """Pivot, direction et légende de la première liaison du module, au repos du robot."""
        o, pere, L, mir, _ = M_.MOD[n]; K = M_.pose_tole(n); s = A([1., -1., 1.]) if mir else 1.; r = next((l for l in L if isinstance(l, (M_.R, M_.RV))), None); leg = []
        for l in L:
            v = [k[1] for k in l.K]; leg.append(f"charnière {getattr(l, 'axe', 'oblique')} : {min(v):.0f}° à {max(v):.0f}°" if isinstance(l, (M_.R, M_.RV)) else f"rail : {np.linalg.norm(l.v) * (max(v) - min(v)):.0f} mm")
        if r is not None: p, d = r.p * s, r.a * s if isinstance(r, M_.RV) else dict(x=A([1., 0, 0]), y=A([0, 1., 0]), z=A([0, 0, 1.]))[r.axe]
        else: d = L[0].v * s; d = d / max(np.linalg.norm(d), 1e-9) if np.linalg.norm(d) > 1e-6 else A([0, 0, 1.]); p = None
        return p, K, K[:3, :3] @ d, ' ; '.join(leg)
    cen = {}
    for g in G:
        if g['os'] in M_.MOD and not g.get('neuf'): cen.setdefault(g['os'], (A(g['K']).reshape(4, 4) @ np.r_[R.c[g['nom']] @ P3, 1])[:3])
    for n in M_.MOD:
        o, pere, *_ = M_.MOD[n]; p, K, d, leg = axe(n); c = (K @ np.r_[p, 1])[:3] if p is not None else cen.get(n, OS[pere or o][1])
        OS[n] = (pere or o, c, (d, leg))
    libres = {}      # roues avant et fusées sont portées par les ailes, l'essieu arrière par sa roue : il leur faut un os à elles, pour rouler (ou ne pas tourner) et suivre la route
    for g in G:
        if g['nom'][:-2] in ('roue_av', 'fusee', 'essieu'): n = g['nom']; K = A(g['K'], float).reshape(4, 4) if 'K' in g else np.eye(4); libres[n] = g['os']; OS[n] = (g['os'], (K @ np.r_[R.c[n] @ P3, 1])[:3], (K[:3, :3] @ A([0, 1., 0]), 'roue : tourne et suit la route')); g['os'] = n
    for v in T['verins']:      # les bras qui tiennent les roues arrière prennent sur l'essieu, pas sur la roue qui tourne
        for k in 'ab': v[k] = v[k].replace('roue_ar_', 'essieu_')
    # ---- animation : la voiture posée, la transformation, puis le robot qui respire
    J = json.load(open(film))[1:] if film else None; scene = bool(J) and 'racine' in J[0]; repos = json.load(open(film))[0]['_']['n0'] if scene else REPOS
    nt = round(X.DUREE * IPS); TT = [e['t'] for e in J] if scene else [0.] * REPOS + [i / nt for i in range(nt + 1)] + [1. + i / nt for i in range(1, TENUE)]; NO, MG = [], []; axe_roue = {'roue_%s_%s' % (a, c): (x, 0., an.RP) for a, x in (('av', 0.), ('ar', 2576.)) for c in 'dg'}
    for k, t in enumerate(TT):
        W = X.corps(t); e = J[k] if scene else None
        if scene: W['tete'] = A(e['tete']).reshape(4, 4) @ W['tete']
        N = {**W, **M_.modules(W, min(t, 1.))}; N.update({n: N[p] for n, p in libres.items()}); x = np.stack([N[o] for o in OS]).astype(float); x[:, :3, 3] /= 1000
        r = R.evaluer(W, min(t, 1.))[:, :12].reshape(-1, 3, 4).astype(float); m = np.tile(np.eye(4), (len(G), 1, 1)); m[:, :3, :3] = P3.T @ r[:, :, :3] @ P3; m[:, :3, 3] = r[:, :, 3] @ P3
        if scene:      # la voiture roule : la caisse suit sa racine, les roues avancent et tournent sans plonger avec elle
            ra = A(e['racine']).reshape(4, 4).copy(); ra[:3, 3] /= 1000; av = tr4([e['avance'], 0, 0]); pre = lambda o: av @ (lambda Z: np.vstack([np.c_[Z[:3, :3], Z[:3, 3] / 1000], [0, 0, 0, 1]]))(Q.autour(Q.ry(e['roue']), axe_roue[o])) if o in axe_roue else av if o[:-2] in ('essieu', 'fusee') else ra
            x = np.stack([pre(o) @ x[i] for i, o in enumerate(OS)]); m = np.stack([pre(g['os']) @ m[i] for i, g in enumerate(G)])
        NO.append(x); MG.append(m)
    NO, MG = np.stack(NO), np.stack(MG); nf = len(NO); os_i = {o: i for i, o in enumerate(OS)}; print(nf, 'images', len(G), 'groupes', len(OS), 'os', round(time.time() - t0, 1), 's', flush=True)
    import bpy, bmesh, matieres_blender; from mathutils import Matrix, Vector
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; sc.render.fps = IPS; sc.frame_start, sc.frame_end = 1, nf; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    Co = {}
    def col(n):
        if n not in Co: Co[n] = bpy.data.collections.new(n); sc.collection.children.link(Co[n])
        return Co[n]
    act = bpy.data.actions.new('Transformation'); strip = act.layers.new('Transformation').strips.new(type='KEYFRAME'); T_ = np.arange(1, nf + 1, dtype=np.float32)
    def canaux(ob, L):
        """L : liste de (chemin, indice, valeurs par image, constant ?) ; les paliers ne gardent que leurs deux bouts."""
        s = act.slots.new(id_type=ob.id_type, name=ob.name); cb = strip.channelbag(s, ensure=True); d = ob.animation_data_create(); d.action = act; d.action_slot = s
        for ch, i, v, const in L:
            v = np.round(A(v, np.float32), 6); g = np.ones(nf, bool); g[1:-1] = (v[1:-1] != v[:-2]) | (v[1:-1] != v[2:])
            if (v == v[0]).all(): g[:] = False; g[0] = True
            f = cb.fcurves.new(ch, index=i); p = f.keyframe_points; n = int(g.sum()); p.add(n); p.foreach_set('co', np.stack([T_[g], v[g]], 1).ravel()); p.foreach_set('interpolation', np.full(n, 0 if const else 1, np.int32)); f.update()
    def mouvement(M, pre=''):
        t, q, e = trs(M); return [(pre + 'location', i, t[:, i], 0) for i in range(3)] + [(pre + 'rotation_quaternion', i, q[:, i], 0) for i in range(4)] + [(pre + 'scale', i, e[:, i], 0) for i in range(3)]
    # ---- matières : couleur, ombres de contact et arêtes usées
    mt = json.load(open(f'{ICI}/../jeep/generateur/matieres.json')); Mt = {}
    def matiere(k):
        if k in Mt: return Mt[k]
        us = 0.
        if k in ROBOT: c, r, me, v, us = ROBOT[k]; c, o = lin(c), 1
        else: q = mt.get(k) or mt['acier']; c, r, me, v, o = q['c'], q['r'], q['m'], q.get('v', 0), q.get('o', 1)
        m = Mt[k] = bpy.data.materials.new(k); m.use_nodes = True; nt_ = m.node_tree; b = nt_.nodes['Principled BSDF'].inputs; b['Base Color'].default_value = (*c, 1); b['Roughness'].default_value = r; b['Metallic'].default_value = me; b['Coat Weight'].default_value = v; m.diffuse_color = (*c, o); m.metallic = me; m.roughness = r
        if o < 1: b['Alpha'].default_value = o; m.surface_render_method = 'BLENDED'
        elif k in ('oeil', 'pupille', 'lueur'): b['Emission Color'].default_value = dict(oeil=(.0, .16, 1., 1), pupille=(.02, .43, 1., 1), lueur=(1., .45, .1, 1))[k]; b['Emission Strength'].default_value = 6.
        else: matieres_blender.brancher(bpy, nt_, k, c, r, me, us, v)
        return m
    # ---- squelette
    ar = bpy.data.armatures.new('Squelette'); sq = bpy.data.objects.new('Squelette', ar); col('Squelette').objects.link(sq); bpy.context.view_layer.objects.active = sq; bpy.ops.object.mode_set(mode='EDIT'); fils = {}
    for o, (p, c) in Q.OS.items(): fils.setdefault(p, []).append(o)
    suite = dict(bassin='lombaire', torse='cou', main_d='doigt1a_d', main_g='doigt1a_g')
    for o, (p, c) in Q.OS.items():
        b = ar.edit_bones.new(o); b.head = Vector(c / 1000); s = suite.get(o) or next(iter(fils.get(o, [])), None); v = (Q.pivot(s) - c) if s else None
        if v is None or np.linalg.norm(v) < 20: v = (c - Q.pivot(p)) * .7 if p and np.linalg.norm(c - Q.pivot(p)) > 20 else A([0, 0, 200.])
        if o == 'tete': v = A([0, 0, 380.])
        if o.startswith('epauliere'): v = A([0, 260. if o.endswith('d') else -260., 0])
        b.tail = Vector((c + v) / 1000); b.use_connect = False
        if p: b.parent = ar.edit_bones[p]
    for n in [*M_.MOD, *libres]:
        p, c, (d, leg) = OS[n]; b = ar.edit_bones.new(n); b.head = Vector(c / 1000); b.tail = Vector((c + d * 140.) / 1000); b.use_connect = False; b.parent = ar.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT'); ar.display_type = 'STICK'; sq.show_in_front = True; L0 = {o: A(ar.bones[o].matrix_local, float) for o in OS}; can = []; c1, c2 = ar.collections.new('Articulations'), ar.collections.new('Charnières et rails')
    for o, (p, c, l) in OS.items():
        W = NO[:, os_i[o]] @ L0[o]; B = inv(L0[o]) @ W if p is None else inv(NO[:, os_i[p]] @ L0[o]) @ W; can += mouvement(B, f'pose.bones["{o}"].')[:7]; pb = sq.pose.bones[o]; pb.rotation_mode = 'QUATERNION'; (c2 if l else c1).assign(ar.bones[o]); ar.bones[o].color.palette = 'THEME09' if l else 'THEME04'
        if l: pb['liaison'] = l[1]
    canaux(sq, can); print('squelette', len(OS), 'os', round(time.time() - t0, 1), 's', flush=True)
    def parente(ob, o):
        """Enfant de l'os : à repos nul, l'objet est exprimé dans le repère de la pose de repos."""
        ob.parent = sq; ob.parent_type = 'BONE'; ob.parent_bone = o; ob.matrix_parent_inverse = Matrix((L0[o] @ tr4([0, ar.bones[o].length, 0])).tolist()).inverted()
    # ---- maillages
    par = {}
    for o in T['objets']: par.setdefault(o['g'], []).append(o)
    lire = lambda t, d, n: np.frombuffer(BIN[d:d + n * np.dtype(t).itemsize].tobytes(), t); bilan = dict(faces=0, quads=0, tri=0)
    def maillage(nom, mat_centre=None, haut_sol=True):
        V, F, M, W, C, o0, ms = [], [], [], [], [], 0, []
        for o in par.get(nom, []):
            v = lire(np.float32, o['p'], o['n'] * 3).reshape(-1, 3) @ P3.astype(np.float32); f = lire(np.uint32, o['f'], o['i']).reshape(-1, 3).astype(np.int64); u, r = np.unique(np.round(v * 2e5).astype(np.int64), axis=0, return_inverse=True); r = r.ravel(); k = np.zeros(len(u), np.int64); k[r] = np.arange(len(v)); f = r[f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
            if o['m'] not in ms: ms.append(o['m'])
            V.append(v[k]); F.append(f + o0); M.append(np.full(len(f), ms.index(o['m']))); o0 += len(u)
            C.append(np.c_[lire(np.uint8, o['a'], o['n'] * 2).reshape(-1, 2)[k, 0], lire(np.uint8, o['u'], o['n'])[k] if o.get('u') is not None else np.zeros(len(k), np.uint8)])
            if 'w' in o: W.append(lire(np.float32, o['w'], o['n'])[k])
        if not V: return None
        V, F, M = np.vstack(V), np.vstack(F), np.concatenate(M); c = (V.min(0) + V.max(0)) / 2 if mat_centre is None else A(mat_centre, np.float32); me = bpy.data.meshes.new(nom); me.vertices.add(len(V)); me.vertices.foreach_set('co', (V - c).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(len(F), dtype=np.int32) * 3); me.polygons.foreach_set('material_index', M.astype(np.int32)); me.update(calc_edges=True); me.validate(); at = me.color_attributes.new(name='patine', type='BYTE_COLOR', domain='POINT'); C = np.vstack(C).astype(np.float32) / 255; bas = np.clip(1 - V[:, 2] / .95, 0, 1) if haut_sol else np.zeros(len(V), np.float32); at.data.foreach_set('color', np.c_[C, bas, np.ones(len(C), np.float32)].astype(np.float32).ravel())
        for k in ms: me.materials.append(matiere(k))
        n0 = len(me.polygons); me.polygons.foreach_set('use_smooth', np.ones(n0, bool)); me.set_sharp_from_angle(angle=np.radians(32)); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.join_triangles(bm, faces=bm.faces[:], cmp_seam=False, cmp_sharp=True, cmp_uvs=False, cmp_vcols=False, cmp_materials=True, angle_face_threshold=.30, angle_shape_threshold=.85, topology_influence=.8, deselect_joined=False); bm.to_mesh(me); bm.free()
        n = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', n); bilan['tri'] += n0; bilan['faces'] += len(n); bilan['quads'] += int((n == 4).sum()); return me, c.astype(float), W
    vv = {v['id']: v for v in T['verins']}; choix = set(noms) if not essai else {n for n in noms if n in ('face', 'capot_nez', 'paume_d', 'pied_noyau_d', 'biceps_corps_d', 'biceps_tige_d', 'porte_av1_d', 'roue_av_d', 'toit2', 'hayon', 'petale_g', 'petale_envers_g', 'aile_g', 'aile_envers_g') or n.startswith(('~cable_coude', 'leve_baie', 'compas_pet', 'axe_arr'))}; vides = {}; faits = 0; OB, ob_w = {}, {}
    from kit import frame
    def cible(vid, bout):
        """Point d'attache d'un vérin, enfant de l'os d'en face."""
        k = (vid, bout)
        if k not in vides: v = vv[vid]; o = vides[k] = bpy.data.objects.new(f'attache {vid} {bout}', None); o.empty_display_size = .03; col('Attaches des vérins').objects.link(o); parente(o, v[bout]); o.location = Vector([x / 1000 for x in v['p' + bout]])
        return vides[k]
    def pied_verin(v, bout):
        pa, pb = A(v['pa'], float), A(v['pb'], float); d0 = (pb - pa) / np.linalg.norm(pb - pa); M = np.eye(4); M[:3, :3] = frame(-d0 if bout else d0); M[:3, 3] = (pb if bout else pa) / 1000; return Matrix(M.tolist())
    def fond(vid):
        """Pied du dernier fourreau d'une colonne : à la longueur l en arrière de l'attache b, sur l'axe."""
        k = (vid, 'fond')
        if k not in vides:
            v = vv[vid]; o = bpy.data.objects.new(f'attache {vid} axe', None); q = vides[k] = bpy.data.objects.new(f'attache {vid} pied', None)
            for e in (o, q): e.empty_display_size = .02; col('Attaches des vérins').objects.link(e)
            parente(o, v['a']); o.matrix_basis = pied_verin(v, 0); c = o.constraints.new('COPY_LOCATION'); c.target = cible(vid, 'b'); c = o.constraints.new('DAMPED_TRACK'); c.target = cible(vid, 'a'); c.track_axis = 'TRACK_NEGATIVE_Z'; q.parent = o; q.location = (0, 0, -v['l'] / 1000)
        return vides[k]
    for i, g in enumerate(G):
        if g['nom'] not in choix or g['nom'] not in par: continue
        n = g['nom']; libre = 'os2' in g or 'verin' in g; r = maillage(n, [0, 0, 0] if libre else None, not libre)
        if r is None: continue
        me, c, W = r; ob = bpy.data.objects.new(n.strip('~'), me); ob['os'] = g['os']; faits += 1; OB[n] = (ob, c)
        if 'os2' in g:
            col('Durites et câbles').objects.link(ob); ob.parent = sq; w = ob_w[n] = np.concatenate(W) if W else np.zeros(len(me.vertices))
            for o, p in ((g['os'], 1 - w), (g['os2'], w)):
                q = np.round(p * 100).astype(int); vg = ob.vertex_groups.new(name=o)
                for z in np.unique(q[q > 0]): vg.add(np.flatnonzero(q == z).tolist(), z / 100, 'REPLACE')
            m = ob.modifiers.new('Squelette', 'ARMATURE'); m.object = sq
        elif 'verin' in g:
            vid, bout = g['verin']; v = vv[vid]; ob.rotation_mode = 'QUATERNION'; k = v.get('n')
            if k:      # colonne à k fourreaux : le premier au pied, le dernier sous l'attache b, les autres répartis entre les deux
                col('Bras télescopiques').objects.link(ob); parente(ob, v['a']); ob.matrix_basis = pied_verin(v, 0)
                if bout: q = ob.constraints.new('COPY_LOCATION'); q.target = fond(vid); q.influence = bout / (k - 1)
                q = ob.constraints.new('DAMPED_TRACK'); q.target = cible(vid, 'b'); q.track_axis = 'TRACK_Z'
            else: col('Vérins').objects.link(ob); parente(ob, v['b' if bout else 'a']); ob.matrix_basis = pied_verin(v, bout); q = ob.constraints.new('DAMPED_TRACK'); q.target = cible(vid, 'a' if bout else 'b'); q.track_axis = 'TRACK_Z'
        else:
            neuf = g.get('neuf'); col('Mécanique du robot' if neuf else 'Pièces de la voiture').objects.link(ob); parente(ob, g['os']); K = np.eye(4) if neuf else A(g['K'], float).reshape(4, 4).copy(); K[:3, 3] /= 1000; ob.matrix_basis = Matrix((K @ tr4(c)).tolist())
    print(faits, 'objets', bilan, round(time.time() - t0, 1), 's', flush=True)
    # ---- caméra qui tourne lentement, repères, studio
    ca = bpy.data.cameras.new('Caméra'); o = bpy.data.objects.new('Caméra', ca); col('Studio').objects.link(o); o.rotation_mode = 'QUATERNION'; ca.lens = 42; ca.clip_end = 300; k = np.linspace(0, 1, nf); az = np.radians(-38 + 70 * k); lv = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); h = 1. + 1.5 * lv((k * nf - 60) / 130); c = np.c_[np.full(nf, X.XF / 1000 + .25), np.zeros(nf), h]; p = c + np.c_[-np.cos(az) * 11.5, np.sin(az) * 11.5, np.full(nf, 1.3)]; q = np.zeros((nf, 4)); Rm = []
    for i in range(nf): z = (p[i] - c[i]) / np.linalg.norm(p[i] - c[i]); x = np.cross([0, 0, 1.], z); x /= np.linalg.norm(x); Rm.append(np.stack([x, np.cross(z, x), z], 1))
    q = quats(np.stack(Rm)); canaux(o, [('location', i, p[:, i], 0) for i in range(3)] + [('rotation_quaternion', i, q[:, i], 0) for i in range(4)]); sc.camera = o
    if film:      # caméra, yeux et phares du film ; la caméra du tour reste dans le fichier
        assert len(J) == nf, (len(J), nf); ca = bpy.data.cameras.new('Caméra du film'); o = bpy.data.objects.new('Caméra du film', ca); col('Studio').objects.link(o); o.rotation_mode = 'QUATERNION'; ca.clip_end = 300; ca.sensor_fit = 'VERTICAL'; ca.sensor_height = 24.
        p = np.array([e['cam']['p'] for e in J]) @ P3; c = np.array([e['cam']['c'] for e in J]) @ P3; Rm = []
        for i in range(nf): z = (p[i] - c[i]) / np.linalg.norm(p[i] - c[i]); x = np.cross([0, 0, 1.], z); x /= np.linalg.norm(x); y_ = np.cross(z, x); a_ = np.radians(J[i]['cam'].get('r', 0.)); Rm.append(np.stack([x * np.cos(a_) + y_ * np.sin(a_), y_ * np.cos(a_) - x * np.sin(a_), z], 1))
        q = quats(np.stack(Rm)); canaux(o, [('location', i, p[:, i], 0) for i in range(3)] + [('rotation_quaternion', i, q[:, i], 0) for i in range(4)]); canaux(ca, [('lens', 0, 12. / np.tan(np.radians([e['cam']['f'] for e in J]) / 2), 0)]); sc.camera = o; y = np.array([e['yeux'] for e in J])
        for k, f in (('oeil', 1.6), ('pupille', 7.)):
            if k in Mt: Mt[k].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = f; canaux(Mt[k].node_tree, [('nodes["Principled BSDF"].inputs["Emission Strength"].default_value', 0, f * y, 0)])
        m = bpy.data.materials.new('phare'); m.use_nodes = True; t_ = m.node_tree; t_.nodes.clear(); N = t_.nodes.new; li = t_.links.new; uv = N('ShaderNodeAttribute'); uv.attribute_name = 'rayon'; em, tr, ad, so = N('ShaderNodeEmission'), N('ShaderNodeBsdfTransparent'), N('ShaderNodeAddShader'), N('ShaderNodeOutputMaterial')
        ex = [N('ShaderNodeMath') for _ in range(5)]; ex[0].operation = 'MULTIPLY'; ex[0].inputs[1].default_value = -26.; ex[1].operation = 'EXPONENT'; ex[2].operation = 'MULTIPLY'; ex[2].inputs[1].default_value = -4.; ex[3].operation = 'EXPONENT'; ex[4].operation = 'MULTIPLY_ADD'; ex[4].inputs[1].default_value = 6.
        li(uv.outputs['Fac'], ex[0].inputs[0]); li(ex[0].outputs[0], ex[1].inputs[0]); li(uv.outputs['Fac'], ex[2].inputs[0]); li(ex[2].outputs[0], ex[3].inputs[0]); li(ex[1].outputs[0], ex[4].inputs[0]); li(ex[3].outputs[0], ex[4].inputs[2]); em.inputs['Color'].default_value = (1., .93, .80, 1); ph = np.array([e.get('phares', 1.) for e in J]) / (1. if scene else .45); vl = N('ShaderNodeMath'); vl.operation = 'MULTIPLY'; vl.name = 'Allumage'; vl.inputs[1].default_value = 1.; li(ex[4].outputs[0], vl.inputs[0]); li(vl.outputs[0], em.inputs['Strength']); canaux(t_, [('nodes["Allumage"].inputs[1].default_value', 0, ph, 0)]); li(em.outputs[0], ad.inputs[0]); li(tr.outputs[0], ad.inputs[1]); li(ad.outputs[0], so.inputs['Surface'])
        for s_, n in ((1, 'face_d'), (-1, 'face_g')):      # foyer lumineux derrière la glace du phare, bombé comme elle
            if n not in OB: continue
            u, v = (a.ravel() for a in np.meshgrid(np.linspace(-1, 1, 25), np.linspace(-1, 1, 17))); y_, z_ = u * 90, v * 61.2; x_ = -603.5 + .0894 * y_ + .1586 * z_ + .00069 * y_ ** 2 + .00115 * z_ ** 2 - 1.2; V = np.c_[x_, s_ * (684 + y_), 889 + z_] / 1000; F_ = [(j * 25 + i, j * 25 + i + 1, j * 25 + i + 26, j * 25 + i + 25) for j in range(16) for i in range(24)]
            me = bpy.data.meshes.new('Phare ' + n[-1]); me.from_pydata(V.tolist(), [], F_); me.attributes.new('rayon', 'FLOAT', 'POINT').data.foreach_set('value', (u ** 2 + (v * 1.32 * .68) ** 2).astype(np.float32)); me.materials.append(m); ob = bpy.data.objects.new('Phare ' + n[-1], me); col('Studio').objects.link(ob); parente(ob, G[noms.index(n)]['os']); K = A(G[noms.index(n)]['K'], float).reshape(4, 4).copy(); K[:3, 3] /= 1000; ob.matrix_basis = Matrix(K.tolist())
    for n, f in (('voiture', 1), ('transformation', repos + 1), ('robot', repos + nt + 1)): sc.timeline_markers.new(n, frame=f)
    me = bpy.data.meshes.new('Sol'); me.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)]); m = bpy.data.materials.new('sol'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF'].inputs; b['Base Color'].default_value = (.055, .06, .068, 1); b['Roughness'].default_value = .5; me.materials.append(m); col('Studio').objects.link(bpy.data.objects.new('Sol', me))
    for n, pos, t, e in (('Grande boîte', (-5, -5, 6.5), 5., 1500), ('Contre', (6, 4, 6), 4., 1300), ('Face', (-7, 4.5, 3), 3., 500)): l = bpy.data.lights.new(n, 'AREA'); l.size = t; l.energy = e; o = bpy.data.objects.new(n, l); o.location = pos; o.rotation_euler = (Vector((X.XF / 1000, 0, 1.8)) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); col('Studio').objects.link(o)
    w = bpy.data.worlds.new('Studio'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.32, .36, .42, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .35
    # ---- contrôle : objets évalués dans Blender contre le modèle, sur toute la transformation
    dg = bpy.context.evaluated_depsgraph_get(); pire = {}
    for k in (0, repos // 2, repos + 30, repos + 60, repos + 85, repos + 110, repos + 140, nf - 1):
        sc.frame_set(k + 1); dg.update()
        for i, g in enumerate(G):
            if g['nom'] not in OB: continue
            ob, c = OB[g['nom']]; ev = ob.evaluated_get(dg)
            if 'os2' in g:
                me = ev.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v0 = np.empty(len(v), np.float32); ob.data.vertices.foreach_get('co', v0); h = np.c_[v0.reshape(-1, 3), np.ones(len(v) // 3)]; w = ob_w[g['nom']][:, None]; ref = (h @ NO[k, os_i[g['os']]].T * (1 - w) + h @ NO[k, os_i[g['os2']]].T * w)[:, :3]; e = float(np.linalg.norm(v.reshape(-1, 3) - ref, axis=1).max()); t = 'câbles'
            else: W = A(ev.matrix_world, float); pts = A([[0, 0, 0], [0, 0, .3]]) if 'verin' in g else np.eye(3) * .3; e = max(float(np.linalg.norm((W @ np.r_[u, 1] - MG[k, i] @ np.r_[c + u, 1])[:3])) for u in pts); t = 'vérins' if 'verin' in g else 'pièces'
            pire[t] = max(pire.get(t, (0., 0, '')), (round(e * 1000, 4), k + 1, g['nom']))
    print('écart maximal Blender / modèle (mm, image, pièce) :', pire)
    sc.frame_set(nf - 30); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sortie), compress=True); print(sortie, round(os.path.getsize(sortie) / 1e6, 1), 'Mo', round(time.time() - t0, 1), 's')
if __name__ == '__main__': principal(sys.argv[1], sys.argv[2], '--essai' in sys.argv, next((a[7:] for a in sys.argv if a.startswith('--film=')), None))
