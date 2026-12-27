"""Gros plans de la voiture qui roule : caméra fixée à la carrosserie, sur le passage à vitesse constante du film.

    python rendu/gros_plans.py [orage_cote.json] [dossier]      # écrit gp_<nom>.json : le même film, avec une autre caméra sur les images 4 à 28

Chaque fichier garde les 552 images de l'original (pluie, brouillard et embruns s'y lisent sans rien changer) ; `prise` donne le nom et les images utiles, `vcam` la vitesse de la caméra, pour que la pluie file dans l'objectif.
Se calcule avec film_cycles.py --prises=…, flou de mouvement compris : la route et les roues filent, la voiture reste nette. Repère : mètres, origine sous l'essieu avant, avant vers -X, droite vers +Y."""
import json, math, os, sys, numpy as np
A = np.asarray; IPS = 24; P3 = A([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float); DE, FIN = 4, 28
# nom : œil et visée au début, œil et visée à la fin, champ vertical, roulis, point sur lequel on fait la mise au point, ouverture, force des phares, exposition
PRISES = {
    'phare': ((-1.50, -1.16, .72), (-.56, -.50, .885), (-1.36, -1.06, .75), (-.55, -.58, .885), 24, 0, (-.62, -.69, .90), 5.6, .9, 1.05),
    'roue': ((-.98, -1.56, .25), (.06, -.72, .345), (-.86, -1.50, .23), (.06, -.72, .345), 35, -2, (0, -.82, .36), 5.6, 4.5, 1.35),
    'retro': ((1.50, -1.15, 1.255), (.74, -.985, 1.185), (1.42, -1.11, 1.25), (.74, -.985, 1.185), 22, 0, (.45, -.92, 1.17), 14., 4.5, 1.10),
    'parebrise': ((-.66, -.36, 1.22), (1.0, .10, 1.36), (-.54, -.30, 1.25), (1.0, .10, 1.36), 36, 2, (.75, .05, 1.32), 5.6, 4.5, 1.15),
    'vitres': ((2.95, -1.36, 1.20), (.90, -.80, 1.245), (2.70, -1.30, 1.21), (.85, -.80, 1.245), 34, 0, (1.7, -.76, 1.25), 5.6, 4.5, 1.05),
    'feu': ((4.40, -1.36, .34), (3.25, -.66, .76), (4.22, -1.28, .38), (3.25, -.66, .76), 33, 2, (3.38, -.76, .80), 5.6, 4.5, 1.35),
    'calandre': ((-2.10, .54, .20), (-.5, -.08, .78), (-1.80, .46, .24), (-.5, -.08, .78), 40, -2, (-.70, 0., .75), 5.6, 2.2, 1.10)}


def principal(src, D):
    T = json.load(open(src)); m, J = T[0]['_'], T[1:]; sur = m['surcadre']; av = A([e['avance'] for e in J])
    for q, (nom, (o0, v0, o1, v1, ch, ro, pt, ouv, phares, expo)) in enumerate(PRISES.items()):
        K = [dict(e) for e in J]; r = np.random.default_rng(40 + q); ph = r.uniform(0, 6.28, (5, 3)); t = np.arange(len(J)) / IPS; tr = [sum(a * np.sin(2 * np.pi * f * t + p) for a, f, p in zip((.5, .3, .2), (3.1, 7.3, 11.2), ph[k])) for k in range(5)]; O = {}
        for i in range(DE - 2, FIN + 3):
            u = np.clip((i - DE) / (FIN - DE), 0, 1); o = A(o0) * (1 - u) + A(o1) * u + [av[i], 0, 0]; v = A(v0) * (1 - u) + A(v1) * u + [av[i], 0, 0]; o = o + [tr[0][i] * .0012, tr[1][i] * .0015, tr[2][i] * .0022]; v = v + [0, tr[3][i] * .0030, tr[4][i] * .0036]; O[i] = o      # la caméra est vissée sur la voiture : petite vibration, pas de flottement
            K[i].update(cam=dict(p=(P3 @ o).tolist(), c=(P3 @ v).tolist(), f=float(np.degrees(2 * np.arctan(sur * np.tan(np.radians(ch) / 2)))), r=float(ro + tr[2][i] * .10)), mise=float(np.linalg.norm(A(pt) + [av[i], 0, 0] - o)), ouv=ouv, optique=.55, phares=phares, brume=.34, expo=expo, sat=1., plan=0)
        for i in range(DE - 1, FIN + 2): K[i]['vcam'] = ((O[i + 1] - O[i - 1]) * IPS / 2).tolist()
        json.dump([dict(_=dict(m, coupes=[DE, FIN], prise=dict(nom=nom, de=DE, a=FIN, decalage=[float(a) for a in av[DE - 1:FIN + 2]])))] + K, open(f'{D}/gp_{nom}.json', 'w')); print(nom, 'œil à', round(K[DE]['mise'], 2), 'm du sujet,', round(K[DE]['vcam'][0], 1), 'm/s')


def _suit(nom, noms):
    return next(x for x in noms[nom].node_tree.nodes if x.type == 'BSDF_PRINCIPLED')


def optique(ma, centres, r, S, fond):
    """Verre de feu : petits prismes moulés et ampoule derrière, au lieu d'une couleur lumineuse unie."""
    nt, li, b = ma.node_tree.nodes, ma.node_tree.links.new, _suit(ma.name, {ma.name: ma}); g = nt.new('ShaderNodeNewGeometry'); q = nt.new('ShaderNodeSeparateXYZ'); li(g.outputs['Position'], q.inputs[0])
    def m(op, *v):
        x = nt.new('ShaderNodeMath'); x.operation = op
        for i, a in enumerate(v):
            if isinstance(a, (int, float)): x.inputs[i].default_value = a
            else: li(a, x.inputs[i])
        return x.outputs[0]
    y, z = m('ABSOLUTE', q.outputs[1]), q.outputs[2]; h = m('ADD', m('MULTIPLY', m('ABSOLUTE', m('SINE', m('MULTIPLY', y, math.pi / .0085))), .7), m('MULTIPLY', m('ABSOLUTE', m('SINE', m('MULTIPLY', z, math.pi / .0085))), .7)); bu = nt.new('ShaderNodeBump'); bu.inputs['Distance'].default_value = .0016; bu.inputs['Strength'].default_value = .9; li(h, bu.inputs['Height']); li(bu.outputs[0], b.inputs['Normal'])
    t = fond
    for yc, zc in centres: d2 = m('ADD', m('POWER', m('SUBTRACT', y, yc), 2.), m('POWER', m('SUBTRACT', z, zc), 2.)); t = m('ADD', t, m('MULTIPLY', S, m('EXPONENT', m('MULTIPLY', d2, -1 / r ** 2))))
    li(m('MULTIPLY', t, m('ADD', .45, m('MULTIPLY', h, .75))), b.inputs['Emission Strength'])


def habiller(bpy, sc):
    """Ce que la voiture demande vue de près. Une seule fois par rendu.
    Roues : 104° par image ; reprises sur leur vrai centre et par quarts d'image, sans quoi le flou de mouvement les tord. Vitres : le reflet d'un vrai vitrage. Lampes : une file de luminaires vus par reflet seulement, qui glissent sur le vernis et les vitres. Optiques moulées, dégâts adoucis."""
    from mathutils import Matrix, Vector
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'; R = [o for o in bpy.data.objects if o.name in ('roue_av_d', 'roue_av_g', 'roue_ar_d', 'roue_ar_g')]; M = {o.name: {} for o in R}; av = bpy.data.objects['capot_nez']; X = {}
    for f in range(DE - 1, FIN + 4):
        sc.frame_set(f); X[f] = av.matrix_world.translation.x
        for o in R: M[o.name][f] = o.matrix_world.copy()
    for o in R:
        c = A([v[:] for v in o.bound_box]); c = Vector((c.min(0) + c.max(0)) / 2); o.parent = None; o.data.transform(Matrix.Translation(-c)); o.rotation_mode = 'QUATERNION'; o.scale = (1, 1, 1); K = M[o.name]; av_ = None
        for f in sorted(K)[:-1]:
            a, b = K[f], K[f + 1]; qa, qb = a.to_quaternion(), b.to_quaternion()
            for k in (0., .25, .5, .75):
                q = qa.slerp(qb, k); q.make_compatible(av_) if av_ is not None else None; av_ = q.copy(); o.rotation_quaternion = q; o.location = (a @ c).lerp(b @ c, k); o.keyframe_insert('rotation_quaternion', frame=f + k); o.keyframe_insert('location', frame=f + k)
    N = {m.name: m for m in bpy.data.materials}
    for m in N.values():
        u = next((x for x in (m.node_tree.nodes if m.node_tree else ()) if x.type == 'GROUP' and x.node_tree and 'Dégâts' in x.inputs), None)
        if u: u.inputs['Dégâts'].default_value *= .15 if m.name in ('miroir', 'vitre_noire') else .5
    b = _suit('vitre_noire', N); li = N['vitre_noire'].node_tree.links
    for k, v in (('Specular IOR Level', .6), ('Coat Weight', 1.), ('Coat Roughness', .015), ('Coat IOR', 1.65)):
        for l in list(b.inputs[k].links): li.remove(l)
        b.inputs[k].default_value = v
    optique(N['rouge'], [(.765, .80)], .055, 5., .22); optique(N['ambre'], [(.69, .745)], .05, 1.1, .05)
    rec = bpy.data.collections.get('Reçoit le filet'); x0 = X[DE + 1]
    for k in range(-9, 10):
        l = bpy.data.lights.new('Lampe de reflet', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = .4, 1.5; l.color = (1., .74, .46); l.energy = 26 * math.pi * .6; l.diffuse_factor = .12; o = bpy.data.objects.new('Lampe de reflet', l); o.location = (x0 - 9 + k * 8.5, -4.2 if k % 2 else 2.8, 6.2); o.visible_camera = False; sc.collection.objects.link(o)
        if rec: o.light_linking.receiver_collection = rec
    for n, f in (('Banc doré', .30), ('Filet froid', .25)):
        if n in bpy.data.objects: bpy.data.objects[n].data.energy *= f


def prise(bpy, sc, js):
    """Remplace la caméra du fichier par celle d'un gros plan ; les grandes sources de lumière voyagent avec la voiture."""
    from mathutils import Matrix, Vector
    T = json.load(open(js)); m = T[0]['_']; J = T[1:]; p = m['prise']; ca = sc.camera; ca.animation_data_clear(); ca.data.animation_data_clear(); b = lambda v: Vector((v[0], -v[2], v[1])); av = None; nt = bpy.data.materials['phare'].node_tree; nt.animation_data_clear(); nt.nodes['Allumage'].inputs[1].default_value = J[p['de']]['phares'] * 3
    for i in range(p['de'] - 1, p['a'] + 2):
        e = J[i]; o, c = b(e['cam']['p']), b(e['cam']['c']); f = i + 1; q = (c - o).to_track_quat('-Z', 'Y') @ Matrix.Rotation(math.radians(e['cam']['r']), 4, 'Z').to_quaternion()
        if av is not None: q.make_compatible(av)
        av = q; ca.location = o; ca.rotation_quaternion = q; ca.data.lens = 12. * m['surcadre'] / math.tan(math.radians(e['cam']['f']) / 2); ca.data.dof.focus_distance = e['mise']; ca.data.dof.aperture_fstop = e['ouv']
        ca.keyframe_insert('location', frame=f); ca.keyframe_insert('rotation_quaternion', frame=f); ca.data.keyframe_insert('lens', frame=f); ca.data.dof.keyframe_insert('focus_distance', frame=f)
        for n in ('Banc doré', 'Filet froid'):
            l = bpy.data.objects.get(n)
            if l: l['x0'] = l.get('x0', l.location.x); l.location.x = l['x0'] + e['avance']; l.keyframe_insert('location', frame=f)
    mi, r = bpy.data.materials['miroir'], bpy.data.objects['retro_g']; bs = _suit('miroir', {'miroir': mi}); k = r.material_slots.find('miroir')
    if p['nom'] == 'retro' and 'Vers la route' not in mi.node_tree.nodes:      # la glace se règle vers la route derrière, un peu de flanc au bord
        i = (p['de'] + p['a']) // 2; sc.frame_set(i + 1); P = [q for q in r.data.polygons if q.material_index == k]; w = r.matrix_world; n = sum((q.normal * q.area for q in P), Vector()); n = (w.to_3x3() @ n).normalized(); c = w @ (sum((q.center * q.area for q in P), Vector()) / sum(q.area for q in P)); d = (c - b(J[i]['cam']['p'])).normalized(); n = n if n.dot(d) < 0 else -n; v = (Vector((1, -.05, .015)).normalized() - d).normalized(); print('glace tournée de', round(math.degrees(n.angle(v)), 1), '°', flush=True)
        L = mi.node_tree.links
        for e, v_ in (('Roughness', .012), ('Coat Weight', 0.), ('Metallic', 1.), ('Base Color', (.88, .91, .93, 1.))):
            for l in list(bs.inputs[e].links): L.remove(l)
            bs.inputs[e].default_value = v_
        for e in ('Normal',):      # les gouttes restent, trois fois plus plates
            x = mi.node_tree.nodes.new('ShaderNodeVectorMath'); x.operation = 'ADD'; x.name = 'Vers la route'; x.inputs[1].default_value = v - n
            q = mi.node_tree.nodes.new('ShaderNodeMix'); q.data_type = 'VECTOR'; q.inputs[0].default_value = .3 if bs.inputs[e].is_linked else 0.; I = [j for j in q.inputs if j.enabled and j.type == 'VECTOR']; L.new(mi.node_tree.nodes.new('ShaderNodeNewGeometry').outputs['Normal'], I[0]); L.new(bs.inputs[e].links[0].from_socket, I[1]) if bs.inputs[e].is_linked else None; L.new(next(j for j in q.outputs if j.enabled), x.inputs[0])
            z = mi.node_tree.nodes.new('ShaderNodeVectorMath'); z.operation = 'NORMALIZE'; mi.node_tree.links.new(x.outputs[0], z.inputs[0]); mi.node_tree.links.new(z.outputs[0], bs.inputs[e])
    return p


if __name__ == '__main__': D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'travail', 'trames'); a = sys.argv[1:]; a += [D + '/orage_cote.json', D][len(a):]; principal(*a[:2])
