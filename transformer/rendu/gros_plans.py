"""Ce que Blender doit savoir des prises écrites par roulage.py : la voiture qui roule, les matières vues de près, la caméra.

    film_cycles.py … --flou=.5 --prises=gp_phare.json,gp_passage.json      # flou de mouvement compris : la route et les roues filent, la voiture reste nette

habiller() prépare les matières une fois par rendu ; prise() pose la conduite, la caméra et les lumières d'une prise. Une prise du genre « robot » garde l'animation du film et ne change que la caméra.
Repère : mètres, origine sous l'essieu avant à l'arrêt, avant vers -X, droite vers +Y."""
import json, math, numpy as np
A = np.asarray; TRAINS = ('roue_', 'essieu_', 'fusee_')


def _suit(nom, noms):
    return next(x for x in noms[nom].node_tree.nodes if x.type == 'BSDF_PRINCIPLED')


def optique(ma, centres, r, S, fond, freins=False):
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
    e = m('MULTIPLY', t, m('ADD', .45, m('MULTIPLY', h, .75)))
    if freins: e = m('MULTIPLY', e, 1.); e.node.name = 'Freins'
    li(e, b.inputs['Emission Strength'])


def habiller(bpy, sc, roule=True):
    """Ce que la voiture demande vue de près. Une seule fois par rendu.
    Vitres : le reflet d'un vrai vitrage. Lampes : une file de luminaires vus par reflet seulement, qui glissent sur le vernis et les vitres. Optiques moulées, dégâts adoucis."""
    N = {m.name: m for m in bpy.data.materials}; prolonger(bpy, sc, roule)
    for m in N.values():
        u = next((x for x in (m.node_tree.nodes if m.node_tree else ()) if x.type == 'GROUP' and x.node_tree and 'Dégâts' in x.inputs), None)
        if u: u.inputs['Dégâts'].default_value *= .15 if m.name in ('miroir', 'vitre_noire') else .5
    b = _suit('vitre_noire', N); li = N['vitre_noire'].node_tree.links
    for k, v in (('Specular IOR Level', .6), ('Coat Weight', 1.), ('Coat Roughness', .015), ('Coat IOR', 1.65)):
        for l in list(b.inputs[k].links): li.remove(l)
        b.inputs[k].default_value = v
    optique(N['rouge'], [(.765, .80)], .055, 5., .22, True); optique(N['ambre'], [(.69, .745)], .05, 1.1, .05)
    rec = bpy.data.collections.get('Reçoit le filet')
    for k in range(28):
        l = bpy.data.lights.new('Lampe de reflet', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = .4, 1.5; l.color = (1., .74, .46); l.energy = 26 * math.pi * .6; l.diffuse_factor = .12; o = bpy.data.objects.new('Lampe de reflet', l); o.location = (k * 8.5, -4.2 if k % 2 else 2.8, 6.2); o['rang'] = k; o.visible_camera = False; sc.collection.objects.link(o)
        if rec: o.light_linking.receiver_collection = rec
    so = bpy.data.objects.get('Contre-jour'); V = bpy.data.collections.get('Éclairé par les projecteurs')
    if so and V:      # deux soleils, un pour le décor, un pour la voiture : on peut masquer le second comme avec un drapeau sur un tournage
        a, c = bpy.data.collections.new('Soleil : voiture'), bpy.data.collections.new('Soleil : sans la voiture'); q = so.copy(); q.data = so.data.copy(); q.name = 'Soleil sur la voiture'; sc.collection.objects.link(q)
        for o in V.all_objects: a.objects.link(o); c.objects.link(o)
        for x in c.collection_objects: x.light_linking.link_state = 'EXCLUDE'
        q.light_linking.receiver_collection = a; so.light_linking.receiver_collection = c
    for n, f in (('Banc doré', .30), ('Filet froid', .25)):
        if n in bpy.data.objects: bpy.data.objects[n].data.energy *= f


def prolonger(bpy, sc, roule):
    """À 90 km/h un plan parcourt plus de cent mètres : le pont continue plus loin des deux côtés, avec ses garde-corps et ses lampadaires allumés.
    Caméra embarquée : un poteau de garde-corps sur trois. À 1,04 m par image, des poteaux tous les 2 m paraissent immobiles ou reculent (l'effet des roues de diligence) ; tous les 6 m, ils filent."""
    for me in {o.data for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('Garde-corps')} if roule else ():
        import bmesh; b = bmesh.new(); b.from_mesh(me); V = list(b.verts); n0 = 2 * 12 * round((max(v.co.x for v in V) - min(v.co.x for v in V)) / 2 + .5); assert (len(V) - n0) % 48 == 0, (len(V), n0); bmesh.ops.delete(b, geom=[v for k, v in enumerate(V[n0:]) if k // 48 % 3], context='VERTS'); b.to_mesh(me); b.free()
    for o in list(bpy.data.objects):
        n = o.name.split('.')[0]; L = dict(Parapet=(299., -299.)).get(n) or ({'Garde-corps': (230., -230.)}.get(n) if o.type == 'MESH' else None) or ()
        if n == 'Lumière de lampadaire' and o.type == 'LIGHT': L = (128.,)
        for d in L: c = o.copy(); c.location.x += d; sc.collection.objects.link(c)


def _cles(o, chemin, f, v):
    setattr(o, chemin, v); o.keyframe_insert(chemin, frame=f)


def _droites(*X):
    """Clés reliées en ligne droite : sinon Blender amortit la première et la dernière, et la caméra glisse sur la voiture pendant que l'obturateur est ouvert (image floue au bord du plan)."""
    for x in X:
        ac = x.animation_data and x.animation_data.action
        for sac in (ac.layers[0].strips[0].channelbags if ac else ()):      # une action peut servir à la fois à l'objet et à ses données
            for c in sac.fcurves:
                for k in c.keyframe_points: k.interpolation = 'LINEAR'
                c.update()


def _oublier(x):
    """Retire l'animation d'un objet ou d'une donnée ; la dernière valeur calculée reste."""
    x.animation_data_clear()


def passages_de_roue(bpy, S, R0i):
    """Fonds noirs des passages de roue : sans eux, le soleil rasant allume la mécanique du robot derrière les roues."""
    ma = bpy.data.materials.new('passage de roue'); ma.use_nodes = True; b = _suit(ma.name, {ma.name: ma}); b.inputs['Base Color'].default_value = (.0012, .0012, .0013, 1); b.inputs['Roughness'].default_value = .9; b.inputs['Specular IOR Level'].default_value = .05; V, F = [], []
    for x in (0., 2.576):
        for c in (-1, 1):
            an = np.radians(np.linspace(14, 166, 40)); k = len(V)
            for a in an: V += [(x + .47 * math.cos(a), c * .85, .36 + .47 * math.sin(a)), (x + .364 * math.cos(a), c * .85, .36 + .364 * math.sin(a))]      # couronne au ras du pneu, dans l'ombre de l'aile : les membres repliés du robot arrivent jusque-là
            for i in range(len(an) - 1): j = k + 2 * i; F += [(j, j + 1, j + 3, j + 2)]
    me = bpy.data.meshes.new('Passages de roue'); me.from_pydata(V, [], F); me.materials.append(ma); o = bpy.data.objects.new('Passages de roue', me); bpy.context.scene.collection.objects.link(o); o.parent = S; o.matrix_parent_inverse = R0i


def rouler(bpy, sc, J, ref):
    """Fait rouler la voiture : toute la caisse suit la matrice écrite par roulage.py, les trains restent au contact de la route et les roues tournent sur leur vrai centre."""
    from mathutils import Euler, Matrix, Vector
    S = bpy.data.objects['Squelette']; mt = lambda v: Matrix([v[4 * k:4 * k + 4] for k in range(4)])
    if 'repos' not in S:      # une seule fois : fige la pose de la voiture fermée, détache les trains
        sc.frame_set(ref['image'] + 1); T = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(TRAINS)]; W = {o.name: o.matrix_world.copy() for o in T}; tem = {n: bpy.data.objects[n].matrix_world.copy() for n in ('capot_nez', 'hayon') if n in bpy.data.objects}; _oublier(S); bpy.context.view_layer.update()
        ec = max((tem[n].translation - bpy.data.objects[n].matrix_world.translation).length for n in tem); print('trains :', *sorted(W), '; écart de pose', round(ec * 1000, 3), 'mm', flush=True); assert ec < 1e-4
        S['repos'] = [x for l in (mt(ref['racine']).inverted() @ S.matrix_world) for x in l]
        passages_de_roue(bpy, S, mt(S['repos']).inverted())
        for o in T:
            m = W[o.name].copy(); m.translation.x -= ref['avance']; b = [m @ Vector(c) for c in o.bound_box]; c = Vector([(min(q[k] for q in b) + max(q[k] for q in b)) / 2 for k in range(3)]); o.parent = None; o.data.transform(Matrix.Translation(-c) @ m); o.rotation_mode = 'XYZ'; o.scale = (1, 1, 1); o.rotation_euler = (0, 0, 0); o['c'] = c; o.location = c
    R0 = mt(S['repos']); S.rotation_mode = 'QUATERNION'; av = None; T = [o for o in bpy.data.objects if 'c' in o]
    for x in [S, *T]: _oublier(x)
    for i, e in enumerate(J):
        f = i + 1; l, q, z = (mt(e['caisse']) @ R0).decompose(); q.make_compatible(av) if av is not None else None; av = q.copy(); S.scale = z; _cles(S, 'location', f, l); _cles(S, 'rotation_quaternion', f, q)
        for o in T:
            c = o['c']; _cles(o, 'location', f, (c[0] + e['avance'], c[1], c[2]))
            if o.name.startswith('roue_'): _cles(o, 'rotation_euler', f, (0, (e['avance'] - ref['avance']) / .354, 0))


def prise(bpy, sc, js):
    """Pose une prise : la voiture (si elle roule), la caméra, les phares, les feux stop, et les grandes sources de lumière qui voyagent avec elle."""
    from mathutils import Matrix, Vector
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'; T = json.load(open(js)); m = T[0]['_']; J = T[1:]; p = m['prise']; roule = p.get('genre') == 'roule'; ca = sc.camera; _oublier(ca); _oublier(ca.data); b = lambda v: Vector((v[0], -v[2], v[1])); av = None; I = range(p['de'] - 2, p['a'] + 2)
    if roule:
        rouler(bpy, sc, J, p['ref']); nt = bpy.data.materials['phare'].node_tree; _oublier(nt); nt.nodes['Allumage'].inputs[1].default_value = J[p['de']]['phares'] * 3
        for x in 'dg': l = bpy.data.objects['Faisceau ' + x].data; _oublier(l); l.energy = 42. * J[p['de']]['phares']
        fr = bpy.data.materials['rouge'].node_tree; _oublier(fr); fr.nodes['Freins'].inputs[1].default_value = 1.
        nr = bpy.data.materials['route'].node_tree      # l'eau de la route ondule au ralenti, comme le reste
        if nr.animation_data and 'ralenti' not in nr:
            nr['ralenti'] = 1; ac = nr.animation_data.action; C = getattr(ac, 'fcurves', None) or ac.layers[0].strips[0].channelbags[0].fcurves
            for c in C:
                for k in c.keyframe_points: k.co[1] *= 24. / m.get('ips', 24)
                c.update()
        x0 = [J[p['de']]['avance'], J[p['a']]['avance']]; so = bpy.data.objects.get('Contre-jour')
        if so: so['e0'] = so.get('e0', so.data.energy); bpy.data.objects['Soleil sur la voiture'].data.energy = so['e0'] * p.get('eclat', 1.)
        for x in bpy.data.materials:      # usure de la peinture, plan par plan
            u = next((q for q in (x.node_tree.nodes if x.node_tree else ()) if q.type == 'GROUP' and q.node_tree and 'Dégâts' in q.inputs), None)
            if u: u['d0'] = u.get('d0', u.inputs['Dégâts'].default_value); u.inputs['Dégâts'].default_value = u['d0'] * p.get('degats', 1.)
        for o in bpy.data.objects:
            if 'rang' in o: o.location.x = min(x0) - 70 + o['rang'] * 8.5
    for i in I:
        e = J[i]; o, c = b(e['cam']['p']), b(e['cam']['c']); f = i + 1; q = (c - o).to_track_quat('-Z', 'Y') @ Matrix.Rotation(math.radians(e['cam']['r']), 4, 'Z').to_quaternion()
        if av is not None: q.make_compatible(av)
        av = q; _cles(ca, 'location', f, o); _cles(ca, 'rotation_quaternion', f, q); _cles(ca.data, 'lens', f, 12. * m['surcadre'] / math.tan(math.radians(e['cam']['f']) / 2)); _cles(ca.data.dof, 'focus_distance', f, e['mise']); _cles(ca.data.dof, 'aperture_fstop', f, e['ouv'])
        if roule and 'frein' in e: _cles(fr.nodes['Freins'].inputs[1], 'default_value', f, 1. + 5. * e['frein'])
        for n in ('Banc doré', 'Filet froid') if roule else ():
            l = bpy.data.objects.get(n)
            if l: l['x0'] = l.get('x0', l.location.x); l['e0'] = l.get('e0', l.data.energy); l.data.energy = l['e0'] * p.get('banc' if n == 'Banc doré' else 'filet', 1.); _cles(l, 'location', f, (l['x0'] + (0. if p.get('fixe') else e['avance']), l.location.y, l.location.z))
    _droites(ca, ca.data, *(o for o in bpy.data.objects if roule and (o.name in ('Squelette', 'Banc doré', 'Filet froid') or 'c' in o)))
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

