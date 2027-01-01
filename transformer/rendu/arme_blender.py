"""Pose dans Blender les pièces de arme.py : maillages, matière lumineuse, montage sur l'os de l'avant-bras droit."""
import json, os, sys, numpy as np
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'outils')]
A = np.asarray; P3 = A([[1., 0, 0], [0, 0, 1], [0, -1, 0]])
def tr4(c): M = np.eye(4); M[:3, 3] = c; return M


def base():
    """Repère du canon -> pose de repos, en mètres."""
    import arme; B = np.eye(4); B[:3, :3] = arme.BASE; B[:3, 3] = arme.W0 / 1000; return B
def metres(D): D = D.copy(); D[:3, 3] /= 1000; return D


def plasma(bpy, couleur=(.05, .38, 1.)):
    """Lumière du canon : une émission dont la force est animée (nœud « Charge »)."""
    m = bpy.data.materials.get('plasma')
    if m: return m
    m = bpy.data.materials.new('plasma'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); e, o, c = t.nodes.new('ShaderNodeEmission'), t.nodes.new('ShaderNodeOutputMaterial'), t.nodes.new('ShaderNodeValue'); c.name = 'Charge'; c.outputs[0].default_value = 0.; e.inputs[0].default_value = (*couleur, 1); t.links.new(c.outputs[0], e.inputs[1]); t.links.new(e.outputs[0], o.inputs[0]); return m


def maillages(bpy, bmesh, dossier, prefixe='', centre=True):
    """robot.json/robot.bin -> {pièce: (objet, centre)} ; mêmes attributs « patine » que le reste du robot."""
    T = json.load(open(f'{dossier}/robot.json')); BIN = np.memmap(f'{dossier}/robot.bin', np.uint8, 'r'); par = {}; R = {}
    for o in T['objets']: par.setdefault(o['g'], []).append(o)
    lire = lambda t, d, n: np.frombuffer(BIN[d:d + n * np.dtype(t).itemsize].tobytes(), t)
    for nom, L in par.items():
        V, F, M, C, o0, ms = [], [], [], [], 0, []
        for o in L:
            v = lire(np.float32, o['p'], o['n'] * 3).reshape(-1, 3) @ P3.astype(np.float32); f = lire(np.uint32, o['f'], o['i']).reshape(-1, 3).astype(np.int64); u, r = np.unique(np.round(v * 2e5).astype(np.int64), axis=0, return_inverse=True); r = r.ravel(); k = np.zeros(len(u), np.int64); k[r] = np.arange(len(v)); f = r[f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; ms.append(o['m']) if o['m'] not in ms else None
            V.append(v[k]); F.append(f + o0); M.append(np.full(len(f), ms.index(o['m']))); o0 += len(u); C.append(np.c_[lire(np.uint8, o['a'], o['n'] * 2).reshape(-1, 2)[k, 0], lire(np.uint8, o['u'], o['n'])[k] if o.get('u') is not None else np.zeros(len(k), np.uint8)])
        V, F, M = np.vstack(V), np.vstack(F), np.concatenate(M); c = (V.min(0) + V.max(0)) / 2 if centre else np.zeros(3, np.float32); me = bpy.data.meshes.new(prefixe + nom); me.vertices.add(len(V)); me.vertices.foreach_set('co', (V - c).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(len(F), dtype=np.int32) * 3); me.polygons.foreach_set('material_index', M.astype(np.int32)); me.update(calc_edges=True); me.validate()
        at = me.color_attributes.new(name='patine', type='BYTE_COLOR', domain='POINT'); C = np.vstack(C).astype(np.float32) / 255; at.data.foreach_set('color', np.c_[C, np.zeros(len(C), np.float32), np.ones(len(C), np.float32)].astype(np.float32).ravel())
        for k in ms: me.materials.append(plasma(bpy) if k == 'plasma' else bpy.data.materials.get(k) or bpy.data.materials['acier_robot'])
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.set_sharp_from_angle(angle=np.radians(32)); ob = bpy.data.objects.new(prefixe + nom, me); R[nom] = (ob, c.astype(float))
    return R


def parente(ob, sq, os_):
    """Enfant de l'os, exprimé dans le repère de la pose de repos."""
    from mathutils import Matrix
    b = sq.data.bones[os_]; ob.parent = sq; ob.parent_type = 'BONE'; ob.parent_bone = os_; ob.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()


def emission(bpy, nom, couleur, force=0.):
    m = bpy.data.materials.get(nom)
    if m: return m
    m = plasma(bpy, couleur) if nom == 'plasma' else None or bpy.data.materials.new(nom); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); e, o, c = t.nodes.new('ShaderNodeEmission'), t.nodes.new('ShaderNodeOutputMaterial'), t.nodes.new('ShaderNodeValue'); c.name = 'Charge'; c.outputs[0].default_value = force; e.inputs[0].default_value = (*couleur, 1); t.links.new(c.outputs[0], e.inputs[1]); t.links.new(e.outputs[0], o.inputs[0]); return m


class Cles:
    """Pose des clés par paquets ; T : numéros d'image. Les valeurs constantes ne gardent qu'une clé."""
    def __init__(s, bpy, T): s.T = A(T, np.float32); s.act = bpy.data.actions.new('Le bras-canon'); s.st = s.act.layers.new('Le bras-canon').strips.new(type='KEYFRAME')
    def poser(s, id_, L):
        id_.animation_data_clear(); sl = s.act.slots.new(id_type=id_.id_type, name=id_.name); cb = s.st.channelbag(sl, ensure=True); d = id_.animation_data_create(); d.action = s.act; d.action_slot = sl
        for ch, i, v, const in L:
            v = np.round(A(v, np.float32), 6); g = np.ones(len(v), bool); g[1:-1] = (v[1:-1] != v[:-2]) | (v[1:-1] != v[2:])
            if (v == v[0]).all(): g[:] = False; g[0] = True
            f = cb.fcurves.new(ch, index=i); p = f.keyframe_points; p.add(int(g.sum())); p.foreach_set('co', np.stack([s.T[g], v[g]], 1).ravel()); p.foreach_set('interpolation', np.full(int(g.sum()), 0 if const else 1, np.int32)); f.update()
    @staticmethod
    def trs(M):
        from scipy.spatial.transform import Rotation; t = M[:, :3, 3]; e = np.linalg.norm(M[:, :3, :3], axis=1); q = Rotation.from_matrix(M[:, :3, :3] / e[:, None]).as_quat()[:, [3, 0, 1, 2]]
        for i in range(1, len(q)):
            if q[i] @ q[i - 1] < 0: q[i] *= -1
        return t, q, e
    @classmethod
    def mouvement(c, M, pre=''): t, q, e = c.trs(M); return [(pre + 'location', i, t[:, i], 0) for i in range(3)] + [(pre + 'rotation_quaternion', i, q[:, i], 0) for i in range(4)] + [(pre + 'scale', i, e[:, i], 0) for i in range(3)]


def calmer(bpy, objet, matiere):
    """La vitre au premier plan du visage renvoie la grande source presque comme un miroir : un reflet brûlé, plein de grain. On la ternit : reflet large et faible."""
    ob = bpy.data.objects.get(objet); m = bpy.data.materials.get(matiere)
    if not ob or not m: return print('vitre introuvable', objet)
    ob.data = ob.data.copy() if ob.data.users > 1 else ob.data; c = m.copy(); c.name = matiere + '_calme'; t = c.node_tree; t.nodes.clear(); d, g, x, o = (t.nodes.new('ShaderNode' + k) for k in ('BsdfDiffuse', 'BsdfGlossy', 'MixShader', 'OutputMaterial')); d.inputs[0].default_value = (.006, .008, .011, 1); g.inputs[0].default_value = (1, 1, 1, 1); g.inputs['Roughness'].default_value = .20
    x.inputs[0].default_value = .04; t.links.new(d.outputs[0], x.inputs[1]); t.links.new(g.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], o.inputs[0])      # un reflet faible et constant : vue presque par la tranche, une vraie vitre renverrait toute la source
    for n in ('Reçoit le filet', 'Éclairé par les projecteurs'):
        f = bpy.data.collections.get(n)
        if f and objet in f.objects: f.objects.unlink(ob)      # elle renvoyait le contre-jour bleu droit dans l'objectif
    for i, q in enumerate(ob.data.materials):
        if q and q.name == matiere: ob.data.materials[i] = c; print('vitre calmée :', objet)


def principal(src, sortie, modele, film):
    """Reprend la scène du film à la dernière image et y joue le dernier plan : 1 à n, sans le reste du film."""
    import bpy, bmesh, math, time, visee, arme; from mathutils import Matrix, Vector
    t0 = time.time(); bpy.ops.wm.open_mainfile(filepath=src); sc = bpy.context.scene; sq = bpy.data.objects['Squelette']; J = json.load(open(film)); sur = J[0]['_']['surcadre']; J = J[1:]; n = len(J); sc.frame_set(552); I = list(range(-1, n + 1)); T = [i + 1 for i in I]; K = Cles(bpy, T); L = [visee.corps(i / 24) for i in I]; m_ = lambda M: metres(A(M, float))
    # ---- os
    os_ = [b.name for b in sq.data.bones]; pere = {b.name: b.parent.name if b.parent else None for b in sq.data.bones}; L0 = {b.name: A(b.matrix_local) for b in sq.data.bones}; W = {}
    for o in os_:      # les os sortent parents d'abord
        W[o] = np.stack([m_(x[0][o]) for x in L]) if o in L[0][0] else W[pere[o]]
    C = []
    for o in os_: p = pere[o]; B = np.linalg.inv(W[p] @ L0[o]) @ (W[o] @ L0[o]) if p else np.linalg.inv(L0[o]) @ W[o] @ L0[o]; C += K.mouvement(B, f'pose.bones["{o}"].')
    K.poser(sq, C)
    for b in sq.pose.bones: b.rotation_mode = 'QUATERNION'
    # ---- visage : globes, paupières et arcades détachés de la tête
    import visage; rep, pts = visage.reperes(); te = bpy.data.objects['tete']; VI = visage.detacher(bpy, te, rep, pts); PO = [visage.pose(rep, x[2]['visage']) for x in L]; ce = tr4(A(te.matrix_basis.translation))
    for nom, ob in VI.items(): ob.rotation_mode = 'QUATERNION'; K.poser(ob, K.mouvement(np.stack([m_(p[nom]) for p in PO]) @ ce))
    calmer(bpy, 'porte_av_cadre_g', 'vitre_noire')
    # ---- canon et autoradio
    for k in ('afficheur', 'radio_oeil'): emission(bpy, k, (.22, 1., .50))
    if 'ecran' not in bpy.data.materials: m = bpy.data.materials.new('ecran'); m.use_nodes = True; e = m.node_tree.nodes['Principled BSDF'].inputs; e['Base Color'].default_value = (.002, .003, .003, 1); e['Roughness'].default_value = .12
    OB = maillages(bpy, bmesh, modele); B = base(); Bi = np.linalg.inv(B); co = bpy.data.collections.new('Bras-canon'); sc.collection.children.link(co); cr = bpy.data.collections.new('Autoradio'); sc.collection.children.link(cr); eclaire = [c for c in bpy.data.collections if c.name in ('Éclairé par les projecteurs', 'Reçoit le filet')]
    vu = A([x[2]['visible'] for x in L], float); ra = visee.pose_radio(visee.RADIO)
    for nom, (ob, c) in OB.items():
        for q in eclaire: q.objects.link(ob)
        ob.rotation_mode = 'QUATERNION'
        if nom.startswith('radio_'): cr.objects.link(ob); K.poser(ob, K.mouvement(ra @ np.stack([m_(x[2]['petit'][nom[6:]]) for x in L]) @ tr4(c))); continue
        co.objects.link(ob); parente(ob, sq, 'avbras_d'); M = np.stack([m_(x[1][nom[5:]]) for x in L]) @ tr4(c); K.poser(ob, K.mouvement(M) + [('hide_render', 0, 1 - vu, 1), ('hide_viewport', 0, 1 - vu, 1)])
    ch = A([x[2]['charge'] for x in L]); K.poser(plasma(bpy).node_tree, [('nodes["Charge"].outputs[0].default_value', 0, .08 + 4. * ch, 0)]); K.poser(bpy.data.materials['afficheur'].node_tree, [('nodes["Charge"].outputs[0].default_value', 0, .02 + 7. * A([x[2]['radio'] for x in L]), 0)])
    l = bpy.data.lights.new('Bouche du canon', 'POINT'); l.color = (.10, .45, 1.); l.shadow_soft_size = .07; o = bpy.data.objects.new('Bouche du canon', l); co.objects.link(o); parente(o, sq, 'avbras_d'); M = np.stack([m_(x[1]['bouche']) for x in L]) @ tr4((B @ np.r_[0, 0, (arme.ZP + 40) / 1000, 1])[:3]); K.poser(o, K.mouvement(M)); o.rotation_mode = 'QUATERNION'; K.poser(l, [('energy', 0, 1.1 * ch ** 1.5, 0)])
    l = bpy.data.lights.new("Écran de l'autoradio", 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = .10, .022; l.color = (.22, 1., .50); o = bpy.data.objects.new("Écran de l'autoradio", l); cr.objects.link(o); o.rotation_mode = 'QUATERNION'; K.poser(o, K.mouvement(ra @ np.stack([m_(x[2]['petit']['thorax']) for x in L]) @ tr4([-.0115, -.018, .039]) @ A([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]]))); K.poser(bpy.data.materials['radio_oeil'].node_tree, [('nodes["Charge"].outputs[0].default_value', 0, 2.4 * A([x[2]['petits_yeux'] for x in L]), 0)]); K.poser(l, [('energy', 0, .55 * A([x[2]['radio'] for x in L]), 0)])
    # ---- le petit robot tournait le dos à la lumière : une source chaude, de trois quarts, pour lui seul ; elle monte pendant qu'il se lève
    for nom, p, w, c, t_ in (('Petit robot, trois quarts', (-6.45, -.35, .95), 30., (1., .74, .46), .5), ('Petit robot, ciel', (-5.5, 1.7, 1.4), 8., (.48, .66, 1.), .9)):
        l = bpy.data.lights.new(nom, 'AREA'); l.size = t_; l.color = c; o = bpy.data.objects.new(nom, l); cr.objects.link(o); o.location = p; o.rotation_euler = (Vector((-5.16, .37, .2)) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); o.light_linking.receiver_collection = cr; K.poser(l, [('energy', 0, w * A([visee.doucement(x[2]['t'], visee.T_RADIO + .5, visee.T_RADIO + 2.9) for x in L]), 0)])
    # ---- yeux, phares, eau de la route
    for k in ('oeil', 'pupille'):
        if k in bpy.data.materials: t = bpy.data.materials[k].node_tree; e = t.nodes['Principled BSDF'].inputs['Emission Strength'].default_value; K.poser(t, [('nodes["Principled BSDF"].inputs["Emission Strength"].default_value', 0, e * A([x[2]['yeux'] for x in L]), 0)])
    for x in [bpy.data.lights.get('Faisceau d'), bpy.data.lights.get('Faisceau g'), bpy.data.materials['phare'].node_tree if 'phare' in bpy.data.materials else None]:
        if x: v = x.energy if hasattr(x, 'energy') else None; x.animation_data_clear(); setattr(x, 'energy', v) if v is not None else None
    r = bpy.data.materials.get('route'); d = r and r.node_tree.animation_data
    if d and d.action:
        sc.frame_set(1); a = r.node_tree.nodes['Temps'].outputs[0].default_value; sc.frame_set(552); b = r.node_tree.nodes['Temps'].outputs[0].default_value; v = (b - a) / 551; K.poser(r.node_tree, [('nodes["Temps"].outputs[0].default_value', 0, b + v * (A(T) - 552 + 424), 0)])
    # ---- caméra
    if sc.camera is None: sc.camera = bpy.data.objects.new('Caméra du film', bpy.data.cameras.new('Caméra du film')); sc.collection.objects.link(sc.camera)
    ca = sc.camera; ca.animation_data_clear(); ca.data.animation_data_clear(); ca.rotation_mode = 'QUATERNION'; b = lambda v: Vector((v[0], -v[2], v[1])); X = []
    for i in I: e = J[min(max(i, 0), n - 1)]; c = e['cam']; p, q = b(c['p']), b(c['c']); X.append((*p, *((q - p).to_track_quat('-Z', 'Y') @ Matrix.Rotation(math.radians(c['r']), 4, 'Z').to_quaternion()), 12. * sur / math.tan(math.radians(c['f']) / 2), e['mise'], e['ouv']))
    X = A(X); ca.data.clip_start, ca.data.clip_end = .02, 3000; ca.data.sensor_fit = 'VERTICAL'; ca.data.sensor_height = 24. * sur; ca.data.dof.use_dof = True
    K.poser(ca, [('location', i, X[:, i], 1) for i in range(3)] + [('rotation_quaternion', i, X[:, 3 + i], 1) for i in range(4)]); K.poser(ca.data, [('lens', 0, X[:, 7], 1), ('dof.focus_distance', 0, X[:, 8], 1), ('dof.aperture_fstop', 0, X[:, 9], 1)])
    sc.frame_start, sc.frame_end = 1, n; sc.frame_set(1); [sc.timeline_markers.remove(x) for x in list(sc.timeline_markers)]
    if sortie != '-': bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sortie), compress=False)
    print('scène du bras-canon', n, 'images', round(time.time() - t0), 's', flush=True); return sc
if __name__ == '__main__': principal(*sys.argv[1:5])
