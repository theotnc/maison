"""Fichier Blender du robot, riggé et animé.

    python exporter_robot_blend.py dossier_du_modele sortie.blend [--essai]      (demande bpy ; dossier : robot.bin et robot.json)

Squelette : un os par articulation. Tôles et mécanique : objets enfants de leur os. Vérins : corps et tige se visent
l'un l'autre par une contrainte « Damped Track », ils suivent donc toute pose faite à la main. Durites et câbles : maillage
déformé entre deux os. Les sept plans du film se suivent sur la même ligne de temps, un repère et une caméra par plan."""
import json, os, sys, time, warnings
import numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); warnings.filterwarnings('ignore', category=DeprecationWarning); sys.path[:0] = [ICI, ICI + '/../generateur']
A = np.asarray; P3 = A([[1., 0, 0], [0, 0, 1], [0, -1, 0]])
FILM = dict(alu_robot=((.49, .50, .52), .32, .95, 0), acier_robot=((.24, .26, .28), .36, .94, 0), titane=((.27, .25, .22), .36, .95, 0), blindage=((.107, .122, .141), .36, .72, .45), graphite=((.047, .055, .061), .46, .8, 0), oeil=((.35, .67, 1.), .3, 0, 0), lueur=((1., .69, .36), .3, 0, 0))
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
def principal(dossier, sortie, essai=False):
    import animation as an, film, squelette as Q
    t0 = time.time(); T = json.load(open(f'{dossier}/robot.json')); BIN = np.memmap(f'{dossier}/robot.bin', np.uint8, 'r'); R = an.R0 if an.R0 else an.ouvrir(f'{dossier}/robot.json'); G = T['groupes']; noms = [g['nom'] for g in G]
    # ---- animation : matrices monde (mètres) des groupes et des os
    MG, NO, VI, CAMS, DEB = [], [], [], [], {}; f0 = 1
    for nom, _, _ in film.PLANS:
        E = film.trames(nom)[1:]; DEB[nom] = (f0, len(E)); f0 += len(E)
        for e in E:
            a = e['a'].astype(float); r = a[:, :12].reshape(-1, 3, 4); M = np.tile(np.eye(4), (len(G), 1, 1)); M[:, :3, :3] = P3.T @ r[:, :, :3] @ P3; M[:, :3, 3] = r[:, :, 3] @ P3; MG.append(M); VI.append(a[:, 24] > 0)
            R._e = {}; N = e['W'] if e['tr'] is None else R.telescope(e['W'], e['tr']); X = np.stack([N[o] for o in Q.OS]); X = X.copy(); X[:, :3, 3] /= 1000; NO.append(X); CAMS.append((nom, e['cam'], e.get('foyer', 6.), e.get('ouv', 0.), e.get('yeux', 1. if e['tr'] is None else 0.)))
    MG, NO, VI = np.stack(MG), np.stack(NO), np.stack(VI); nf = len(MG); os_i = {o: i for i, o in enumerate(Q.OS)}; print(nf, 'images', len(G), 'groupes', round(time.time() - t0, 1), 's', flush=True)
    import bpy, bmesh; from mathutils import Matrix, Vector
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; sc.render.fps = film.IPS; sc.frame_start, sc.frame_end = 1, nf; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    Co = {}
    def col(n):
        if n not in Co: Co[n] = bpy.data.collections.new(n); sc.collection.children.link(Co[n])
        return Co[n]
    act = bpy.data.actions.new('Film du robot'); strip = act.layers.new('Film').strips.new(type='KEYFRAME'); T_ = np.arange(1, nf + 1, dtype=np.float32)
    def canaux(ob, L):
        """L : liste de (chemin, indice, valeurs par image, constant ?) ; les paliers ne gardent que leurs deux bouts."""
        s = act.slots.new(id_type=ob.id_type, name=ob.name); cb = strip.channelbag(s, ensure=True); d = ob.animation_data_create(); d.action = act; d.action_slot = s
        for ch, i, v, const in L:
            v = np.round(A(v, np.float32), 6); g = np.ones(nf, bool); g[1:-1] = (v[1:-1] != v[:-2]) | (v[1:-1] != v[2:])
            if (v == v[0]).all(): g[:] = False; g[0] = True
            f = cb.fcurves.new(ch, index=i); p = f.keyframe_points; n = int(g.sum()); p.add(n); p.foreach_set('co', np.stack([T_[g], v[g]], 1).ravel()); p.foreach_set('interpolation', np.full(n, 0 if const else 1, np.int32)); f.update()
    def mouvement(M, pre=''):
        t, q, e = trs(M); return [(pre + 'location', i, t[:, i], 0) for i in range(3)] + [(pre + 'rotation_quaternion', i, q[:, i], 0) for i in range(4)] + [(pre + 'scale', i, e[:, i], 0) for i in range(3)]
    # ---- matières
    mt = json.load(open(f'{ICI}/../generateur/matieres.json')); Mt = {}
    def matiere(k):
        if k not in Mt:
            q = mt.get(k) or mt['acier']; c, r, me, v = FILM.get(k) or (q['c'], q['r'], q['m'], q.get('v', 0)); m = Mt[k] = bpy.data.materials.new(k); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF'].inputs; b['Base Color'].default_value = (*c, 1); b['Roughness'].default_value = r; b['Metallic'].default_value = me; b['Coat Weight'].default_value = v; o = q.get('o', 1) if k not in FILM else 1; m.diffuse_color = (*c, o); m.metallic = me; m.roughness = r
            if o < 1: b['Alpha'].default_value = o; m.surface_render_method = 'BLENDED'
            if k in ('oeil', 'lueur'): b['Emission Color'].default_value = (.018, .28, 1., 1) if k == 'oeil' else (1., .45, .1, 1); b['Emission Strength'].default_value = 6.
        return Mt[k]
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
    bpy.ops.object.mode_set(mode='OBJECT'); ar.display_type = 'STICK'; sq.show_in_front = True; L0 = {o: A(ar.bones[o].matrix_local, float) for o in Q.OS}; can = []
    for o, (p, c) in Q.OS.items():
        W = NO[:, os_i[o]] @ L0[o]; B = inv(L0[o]) @ W if p is None else inv(NO[:, os_i[p]] @ L0[o]) @ W; can += mouvement(B, f'pose.bones["{o}"].'); sq.pose.bones[o].rotation_mode = 'QUATERNION'
    canaux(sq, can); print('squelette', len(Q.OS), 'os', round(time.time() - t0, 1), 's', flush=True)
    def parente(ob, o):
        """Enfant de l'os : à repos nul, l'objet est exprimé dans le repère de la pose de repos."""
        ob.parent = sq; ob.parent_type = 'BONE'; ob.parent_bone = o; ob.matrix_parent_inverse = Matrix((L0[o] @ tr4([0, ar.bones[o].length, 0])).tolist()).inverted()
    # ---- maillages
    par = {}
    for o in T['objets']: par.setdefault(o['g'], []).append(o)
    lire = lambda t, d, n: np.frombuffer(BIN[d:d + n * np.dtype(t).itemsize].tobytes(), t); bilan = dict(faces=0, quads=0, tri=0)
    def maillage(nom, mat_centre=None):
        V, F, M, W, o0, ms = [], [], [], [], 0, []
        for o in par.get(nom, []):
            v = lire(np.float32, o['p'], o['n'] * 3).reshape(-1, 3) @ P3.astype(np.float32); f = lire(np.uint32, o['f'], o['i']).reshape(-1, 3).astype(np.int64); u, r = np.unique(np.round(v * 2e5).astype(np.int64), axis=0, return_inverse=True); r = r.ravel(); k = np.zeros(len(u), np.int64); k[r] = np.arange(len(v)); f = r[f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
            if o['m'] not in ms: ms.append(o['m'])
            V.append(v[k]); F.append(f + o0); M.append(np.full(len(f), ms.index(o['m']))); o0 += len(u)
            if 'w' in o: W.append(lire(np.float32, o['w'], o['n'])[k])
        if not V: return None
        V, F, M = np.vstack(V), np.vstack(F), np.concatenate(M); c = (V.min(0) + V.max(0)) / 2 if mat_centre is None else A(mat_centre, np.float32); me = bpy.data.meshes.new(nom); me.vertices.add(len(V)); me.vertices.foreach_set('co', (V - c).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(len(F), dtype=np.int32) * 3); me.polygons.foreach_set('material_index', M.astype(np.int32)); me.update(calc_edges=True); me.validate()
        for k in ms: me.materials.append(matiere(k))
        n0 = len(me.polygons); me.polygons.foreach_set('use_smooth', np.ones(n0, bool)); me.set_sharp_from_angle(angle=np.radians(32)); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.join_triangles(bm, faces=bm.faces[:], cmp_seam=False, cmp_sharp=True, cmp_uvs=False, cmp_vcols=False, cmp_materials=True, angle_face_threshold=.30, angle_shape_threshold=.85, topology_influence=.8, deselect_joined=False); bm.to_mesh(me); bm.free()
        n = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', n); bilan['tri'] += n0; bilan['faces'] += len(n); bilan['quads'] += int((n == 4).sum()); return me, c.astype(float), W
    vv = {v['id']: v for v in T['verins']}; choix = set(noms) if not essai else {n for n in noms if n in ('face', 'capot_nez', 'paume_d', 'avbras_noyau_d', 'pied_noyau_d', 'biceps_corps_d', 'biceps_tige_d', 'porte_av_d', 'roue_av_d') or n.startswith('~bras')}; vides = {}; faits = 0; OB, ob_w = {}, {}
    def cible(vid, bout):
        """Point d'attache d'un vérin, enfant de l'os d'en face."""
        k = (vid, bout)
        if k not in vides: v = vv[vid]; o = vides[k] = bpy.data.objects.new(f'attache {vid} {bout}', None); o.empty_display_size = .03; col('Attaches des vérins').objects.link(o); parente(o, v[bout]); o.location = Vector([x / 1000 for x in v['p' + bout]])
        return vides[k]
    from kit import frame
    for i, g in enumerate(G):
        if g['nom'] not in choix or g['nom'] not in par: continue
        n = g['nom']; c0 = [0, 0, 0] if 'os2' in g or 'verin' in g else None; r = maillage(n, c0)
        if r is None: continue
        me, c, W = r; ob = bpy.data.objects.new(n.strip('~'), me); ob.rotation_mode = 'QUATERNION'; ob['os'] = g['os']; faits += 1; OB[n] = (ob, c)
        if 'os2' in g:
            col('Durites et câbles').objects.link(ob); ob.parent = sq; w = ob_w[n] = np.concatenate(W) if W else np.zeros(len(me.vertices))
            for o, p in ((g['os'], 1 - w), (g['os2'], w)):
                q = np.round(p * 100).astype(int); vg = ob.vertex_groups.new(name=o)
                for z in np.unique(q[q > 0]): vg.add(np.flatnonzero(q == z).tolist(), z / 100, 'REPLACE')
            m = ob.modifiers.new('Squelette', 'ARMATURE'); m.object = sq; can = []
        elif 'verin' in g:
            vid, bout = g['verin']; v = vv[vid]; pa, pb = A(v['pa']), A(v['pb']); d0 = (pb - pa) / np.linalg.norm(pb - pa); M = np.eye(4); M[:3, :3] = frame(-d0 if bout else d0); M[:3, 3] = (pb if bout else pa) / 1000; col('Vérins').objects.link(ob); parente(ob, v['b' if bout else 'a']); ob.matrix_basis = Matrix(M.tolist()); k = ob.constraints.new('DAMPED_TRACK'); k.target = cible(vid, 'a' if bout else 'b'); k.track_axis = 'TRACK_Z'; can = []
        else:
            neuf = g.get('neuf'); col('Mécanique du robot' if neuf else 'Pièces de la Jeep').objects.link(ob); parente(ob, g['os']); can = []
            if neuf: ob.location = Vector(c)
            else: B = inv(NO[:, os_i[g['os']]]) @ MG[:, i] @ tr4(c); can = mouvement(B); t, q, e = trs(B[-1:]); ob.location, ob.rotation_quaternion, ob.scale = Vector(t[0]), q[0].tolist(), Vector(e[0])
        if not VI[:, i].all(): h = (~VI[:, i]).astype(np.float32); can += [('hide_render', 0, h, 1), ('hide_viewport', 0, h, 1)]
        if can: canaux(ob, can)
    print(faits, 'objets', bilan, round(time.time() - t0, 1), 's', flush=True)
    # ---- caméras, une par plan
    for nom, (d, n) in DEB.items():
        ca = bpy.data.cameras.new('Caméra ' + nom); o = bpy.data.objects.new('Caméra ' + nom, ca); col('Caméras').objects.link(o); o.rotation_mode = 'QUATERNION'; ca.sensor_fit = 'VERTICAL'; ca.sensor_height = 20.; ca.clip_end = 300; t, q, f = np.zeros((nf, 3)), np.zeros((nf, 4)), np.zeros(nf)
        for k in range(nf):
            c = CAMS[min(max(k, d - 1), d + n - 2)][1]; p, v = A(c['p']) @ P3, A(c['c']) @ P3; z = (p - v) / np.linalg.norm(p - v); x = np.cross([0, 0, 1.], z); x /= np.linalg.norm(x); y = np.cross(z, x); a = np.radians(c['r']); Rm = np.stack([x, y, z], 1) @ A([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); M = np.eye(4); M[:3, :3] = Rm; t[k] = p; q[k] = quats(Rm[None])[0]; f[k] = 10 / np.tan(np.radians(c['f']) / 2)
            if k and q[k] @ q[k - 1] < 0: q[k] *= -1
        canaux(o, [('location', i, t[:, i], 0) for i in range(3)] + [('rotation_quaternion', i, q[:, i], 0) for i in range(4)]); canaux(ca, [('lens', 0, f, 0)]); m = sc.timeline_markers.new(nom, frame=d); m.camera = o; sc.camera = sc.camera or o
    # ---- sol et lumière simples
    me = bpy.data.meshes.new('Sol'); me.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)]); me.materials.append(bpy.data.materials.new('sol')); me.materials[0].use_nodes = True; me.materials[0].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.16, .155, .15, 1); me.materials[0].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .85; o = bpy.data.objects.new('Sol', me); col('Décor').objects.link(o)
    l = bpy.data.lights.new('Soleil', 'SUN'); l.energy = 4; l.angle = .01; l.color = (1, .93, .82); o = bpy.data.objects.new('Soleil', l); o.rotation_euler = (np.radians(52), 0, np.radians(-150)); col('Décor').objects.link(o); w = bpy.data.worlds.new('Ciel'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.42, .56, .78, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .9
    sc.frame_set(DEB['pose'][0] + 20); bpy.context.view_layer.update()
    # ---- contrôle : objets évalués dans Blender contre matrices du film, au milieu de chaque plan
    dg = bpy.context.evaluated_depsgraph_get(); pire = {}
    for nom, (d, n) in DEB.items():
        k = d - 1 + n // 2; sc.frame_set(k + 1); dg.update()
        for i, g in enumerate(G):
            if g['nom'] not in OB or not VI[k, i]: continue
            ob, c = OB[g['nom']]; ev = ob.evaluated_get(dg)
            if 'os2' in g:
                me = ev.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v0 = np.empty(len(v), np.float32); ob.data.vertices.foreach_get('co', v0); h = np.c_[v0.reshape(-1, 3), np.ones(len(v) // 3)]; w = ob_w[g['nom']][:, None]; ref = (h @ NO[k, os_i[g['os']]].T * (1 - w) + h @ NO[k, os_i[g['os2']]].T * w)[:, :3]; e = float(np.linalg.norm(v.reshape(-1, 3) - ref, axis=1).max()); t = 'câbles'
            elif 'verin' in g and k < DEB['transfo'][0] + DEB['transfo'][1]: continue      # pendant la transformation, la taille du vérin suit l'os
            else: ce = np.r_[c, 1]; W = A(ev.matrix_world, float); e = max(float(np.linalg.norm((W @ np.r_[u, 1] - MG[k, i] @ np.r_[c + u, 1])[:3])) for u in np.eye(3) * .3); t = 'vérins' if 'verin' in g else 'pièces'
            pire[t] = max(pire.get(t, (0., '', '')), (round(e * 1000, 4), nom, g['nom']))
    print('écart maximal Blender / film (mm) :', pire)
    sc.frame_set(DEB['pose'][0] + 20); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sortie), compress=True); print(sortie, round(os.path.getsize(sortie) / 1e6, 1), 'Mo', round(time.time() - t0, 1), 's')
if __name__ == '__main__': principal(sys.argv[1], sys.argv[2], '--essai' in sys.argv)
