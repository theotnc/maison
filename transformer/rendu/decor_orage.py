"""Décor de cinéma : une voie rapide après l'orage, soleil bas derrière le sujet (HDRI « Cedar Bridge Sunset 1 », Poly Haven, soleil compris).

Une carrosserie noire se dessine par ce qu'elle reflète : contre-jour chaud qui borde les formes, grand ciel doux en face, sol mouillé qui renvoie tout.
La chaussée porte de vraies flaques (niveau d'eau contre relief), des glissières en béton et des lampadaires de dix mètres donnent l'échelle. Unités : mètres."""
import bpy, math, os, sys, numpy as np
from mathutils import Matrix, Vector
sys.path.append(os.path.dirname(os.path.abspath(__file__))); from decor_route import A, AXE, Noeuds, bosses, grille, matiere, modeles, relief
BORD = -4.6, 8.0; U_SOLEIL = .59985      # chaussée : deux voies et une bande d'arrêt ; le sujet est sur la voie de y = 0


def pas_double(a, b, f, c, g, r, d, e):
    """Pas f de a à b, puis g jusqu'à c, puis de plus en plus lâche jusqu'à d ; vers l'arrière, lâche tout de suite jusqu'à e."""
    L = list(np.arange(a, b, f)) + list(np.arange(b, c, g)); h = g
    while L[-1] < d: h *= r; L.append(L[-1] + h)
    G = []; x, h = a, f
    while x > e: h *= 1.05; x -= h; G.append(x)
    return A(G[::-1] + L)


def eau(x, y):
    """Hauteur du fond de la chaussée sous le niveau de l'eau (mm) : ornières, creux au hasard, caniveau des bords."""
    orn = sum(np.exp(-((np.abs(y - v) - .76) / .26) ** 2) for v in (0., 3.4)); return 2.2 * orn + 5.2 * bosses(x, y * 1.7, 3.1, 4, 21) + 2.4 * bosses(x, y, .8, 3, 22) + 7. * np.exp(-np.minimum(y - BORD[0], BORD[1] - y) / .5) - 3.4 - 1.2 * np.abs(y - AXE) * 0


def ronds(q, temps):
    """Ronds que font les gouttes dans l'eau : trois semis de points, chacun relançant son anneau à son tour. Hauteur en mètres."""
    tot = None
    for ech, rate, dec in ((7.5, 1.9, 0.), (10.5, 2.4, 3.7), (15., 2.9, 8.1)):
        mp = q.n('ShaderNodeMapping'); q.li(q.pos, mp.inputs[0]); mp.inputs['Location'].default_value = (dec, dec * 1.7, 0); vo = q.n('ShaderNodeTexVoronoi', voronoi_dimensions='2D'); vo.inputs['Scale'].default_value = ech; q.li(mp.outputs[0], vo.inputs['Vector']); sp = q.n('ShaderNodeSeparateColor'); q.li(vo.outputs['Color'], sp.inputs[0])
        ph = q.m('ADD', q.m('MULTIPLY', temps, rate), q.m('MULTIPLY', sp.outputs[0], 7.)); wn = q.n('ShaderNodeTexWhiteNoise', noise_dimensions='2D'); cb = q.n('ShaderNodeCombineXYZ'); q.li(q.m('MULTIPLY', sp.outputs[1], 91.), cb.inputs[0]); q.li(q.m('FLOOR', ph), cb.inputs[1]); q.li(cb.outputs[0], wn.inputs['Vector']); u = q.m('FRACT', ph); d = q.m('SUBTRACT', q.m('DIVIDE', vo.outputs['Distance'], ech), q.m('MULTIPLY', u, .062))
        h = q.m('MULTIPLY', q.m('SINE', q.m('MULTIPLY', d, 2 * math.pi / .0125)), q.m('EXPONENT', q.m('MULTIPLY', q.m('POWER', q.m('DIVIDE', d, .011), 2.), -1.))); h = q.m('MULTIPLY', h, q.m('MULTIPLY', q.m('POWER', q.m('SUBTRACT', 1., u), 1.6), q.m('GREATER_THAN', wn.outputs['Value'], .30))); tot = h if tot is None else q.m('ADD', tot, h)
    return tot


def horloge(nt, n, ips=24.):
    """Nœud « Temps » : secondes écoulées depuis la première image, sur n images."""
    v = nt.nodes.new('ShaderNodeValue'); v.label = v.name = 'Temps'; s = v.outputs[0]
    for f in (1, n): s.default_value = (f - 1) / ips; s.keyframe_insert('default_value', frame=f)
    for c in _courbes(nt): 
        for k in c.keyframe_points: k.interpolation = 'LINEAR'
    return s


def _courbes(nt):
    a = nt.animation_data.action
    try: return list(a.fcurves)
    except AttributeError: return [c for l in a.layers for b in l.strips for g in b.channelbags for c in g.fcurves]


def route(tex, co, humide=1., pluie=0, rue=False):
    m, nt, b = matiere('route'); q = Noeuds(nt); sp = q.n('ShaderNodeSeparateXYZ'); q.li(q.pos, sp.inputs[0]); x, y = sp.outputs[0], sp.outputs[1]; P, R, T, U = f'{tex}/clean_asphalt/', f'{tex}/asphalt_track/', 1.55, 2.3
    f = q.plage(q.bruit(.21, 5.), .42, .58); c = q.mele(f, q.image(P + 'Diffuse.jpg', T, False), q.image(R + 'Diffuse.jpg', U, False, .4)); ro = q.mele(f, q.image(P + 'Rough.jpg', T), q.image(R + 'Rough.jpg', U, True, .4)); h = q.mele(f, q.image(P + 'Displacement.png', T), q.image(R + 'Displacement.png', U, True, .4)); no = q.image(P + 'nor_gl.jpg', T); PL = 1.7 if pluie else 0.      # sous l'averse, le niveau monte
    d = q.m('ABSOLUTE', q.m('SUBTRACT', y, AXE)); us = q.plage(q.bruit(9., 8.), .36, .56, .12, 1.); ti = q.m('LESS_THAN', q.m('FLOORED_MODULO', q.m('ADD', x, 5.), 12.), 4.); blanc = q.m('MULTIPLY', ti, q.m('LESS_THAN', d, .065)); bd = q.m('LESS_THAN', q.m('ABSOLUTE', q.m('SUBTRACT', d, 3.55)), .07); trait = q.m('MAXIMUM', blanc, bd)
    if rue:      # avenue : double ligne continue, files en tirets, passage piéton et ligne d'arrêt
        dl = q.m('LESS_THAN', q.m('ABSOLUTE', q.m('SUBTRACT', d, .13)), .055); fi = q.m('MULTIPLY', ti, q.m('LESS_THAN', q.m('ABSOLUTE', q.m('SUBTRACT', d, 3.42)), .06)); entre = lambda a_, b_: q.m('MULTIPLY', q.m('GREATER_THAN', x, a_), q.m('LESS_THAN', x, b_)); pp = q.m('MULTIPLY', q.m('MAXIMUM', entre(9.2, 12.0), entre(47.6, 50.4)), q.m('MULTIPLY', q.m('LESS_THAN', q.m('FLOORED_MODULO', y, 1.), .5), q.m('LESS_THAN', d, 9.4))); ar = q.m('MULTIPLY', q.m('MAXIMUM', entre(13.4, 13.75), entre(61., 61.35)), q.m('LESS_THAN', y, AXE)); libre = q.m('SUBTRACT', 1., q.m('MAXIMUM', entre(8.4, 13.4), entre(44., 61.))); trait = q.m('MAXIMUM', q.m('MULTIPLY', q.m('MAXIMUM', dl, fi), libre), q.m('MAXIMUM', pp, ar))
    pe = q.m('MULTIPLY', trait, q.m('MULTIPLY', us, q.plage(h, .25, .5)))
    joints = q.plage(q.m('ABSOLUTE', q.m('SUBTRACT', q.bruit((.35, .9, 1.), 9.), .5)), .0, .007, 1., 0.); joints = q.m('MULTIPLY', joints, q.plage(q.bruit(.13, 2.), .52, .60))      # fissures rebouchées au bitume
    at = q.n('ShaderNodeAttribute'); at.attribute_name = 'eau'; w = q.plage(q.m('SUBTRACT', at.outputs['Fac'], q.m('MULTIPLY', h, 2.6)), -1.2 - PL, .5 - PL); film = q.plage(at.outputs['Fac'], -9. - 4 * PL, -1. - 2 * PL, .35 + .2 * PL, 1.)      # flaque franche, puis simple film d'eau
    c = q.mele(1., c, (.80, .82, .86, 1), 'MULTIPLY'); c = q.mele(q.m('MULTIPLY', pe, .9), c, (.52, .52, .50, 1)); c = q.mele(joints, c, (.012, .012, .013, 1)); c = q.mele(q.m('MULTIPLY', film, .62 * humide), c, q.mele(1., c, (.30, .30, .32, 1), 'MULTIPLY')); q.li(c, b.inputs['Base Color'])
    r = q.plage(ro, .2, 1., .42, .92); r = q.m('MULTIPLY', r, q.plage(film, .3, 1., .95, .42)); r = q.m('MULTIPLY_ADD', r, q.m('SUBTRACT', 1., w), q.m('MULTIPLY', w, .018)); q.li(r, b.inputs['Roughness']); b.inputs['IOR'].default_value = 1.45
    nm = q.n('ShaderNodeNormalMap'); q.li(q.m('MULTIPLY', q.m('SUBTRACT', 1., w), .85), nm.inputs['Strength']); q.li(no, nm.inputs['Color']); bu = q.n('ShaderNodeBump'); bu.inputs['Distance'].default_value = .0011; q.li(q.m('MULTIPLY', w, .10), bu.inputs['Strength']); q.li(q.bruit(17., 2.), bu.inputs['Height']); q.li(nm.outputs[0], bu.inputs['Normal'])
    if pluie: br = q.n('ShaderNodeBump'); br.inputs['Distance'].default_value = .0016; q.li(q.m('ADD', .14, q.m('MULTIPLY', w, .62)), br.inputs['Strength']); q.li(ronds(q, horloge(nt, pluie)), br.inputs['Height']); q.li(bu.outputs[0], br.inputs['Normal']); bu = br
    q.li(bu.outputs[0], b.inputs['Normal'])
    X = pas_double(-9., 1.5, .011, 60., .05, 1.06, 600., -90.); Y = np.arange(BORD[0], BORD[1] + .01, .014) if not rue else np.r_[np.arange(BORD[0], -3.6, .06), np.arange(-3.6, 6.8, .014), np.arange(6.8, BORD[1] + .07, .06)]; xx, yy = np.meshgrid(X, Y, indexing='ij'); e = eau(xx, yy); lire = relief(P + 'Displacement.png', T); pr = np.clip(1 - np.maximum(np.abs(xx + 3.7) - 5.2, 0) / 5., 0, 1); s = np.clip((-e + .5) / 1.5, 0, 1); z = ((lire(xx, yy) - .6) * .0034 * pr * s).astype(np.float32); ob = grille('Route', X, Y, z, m, co); ob.data.attributes.new('eau', 'FLOAT', 'POINT').data.foreach_set('value', e.astype(np.float32).ravel()); return ob


def abords(tex, co):
    """Terre et gravier trempés derrière les glissières, jusqu'à l'horizon où la brume prend le relais."""
    m, nt, b = matiere('abords'); q = Noeuds(nt); P = f'{tex}/gravelly_sand/'; c = q.mele(1., q.image(P + 'Diffuse.jpg', 2.1, False), q.mele(q.plage(q.bruit(.12, 6.), .35, .65), (.20, .20, .17, 1), (.34, .31, .25, 1)), 'MULTIPLY'); q.li(c, b.inputs['Base Color']); q.li(q.plage(q.bruit(.3, 5.), .38, .55, .12, .75), b.inputs['Roughness']); nm = q.n('ShaderNodeNormalMap'); q.li(q.image(P + 'nor_gl.jpg', 2.1), nm.inputs['Color']); q.li(nm.outputs[0], b.inputs['Normal'])
    X = np.r_[np.linspace(-90, 120, 211), 120 * 1.12 ** np.arange(1, 18)]
    for nom, s in (('Abord gauche', -1), ('Abord droit', 1)):
        e = np.r_[np.linspace(0, 12, 41), 12 * 1.15 ** np.arange(1, 28)]; Y = BORD[0] - e[::-1] if s < 0 else BORD[1] + e; xx, yy = np.meshgrid(X, Y, indexing='ij'); k = np.where(s < 0, BORD[0] - yy, yy - BORD[1]); grille(nom, X, Y, (-.03 + .10 * bosses(xx, yy, 6., 4, 5) * np.clip(k / 3, 0, 1) - .10 * np.clip(k / 2, 0, 1)).astype(np.float32), m, co)


def pose(L, M, co, nom): 
    for me, w, _ in L: o = bpy.data.objects.new(nom, me); o.matrix_world = M @ w; co.objects.link(o)


def boite(L):
    P = A([w @ v.co for me, w, _ in L for v in me.vertices]); return P.min(0), P.max(0)


def glissieres(tex, co, pluie=0):
    """Séparateurs en béton d'un mètre dix, posés bout à bout un peu de travers."""
    L = modeles(tex, 'concrete_road_barrier_02'); a, b = boite(L); lg = b[0] - a[0]; print('séparateur', (b - a).round(2), flush=True); g = np.random.default_rng(3); C = Matrix.Translation((-(a[0] + b[0]) / 2, -(a[1] + b[1]) / 2, -a[2]))
    for m in {me.materials[0] for me, _, _ in L if me.materials}:      # béton mouillé : plus sombre, plus lisse
        n = m.node_tree.nodes['Principled BSDF']; e = n.inputs['Base Color']
        if e.links: s = e.links[0].from_socket; h = m.node_tree.nodes.new('ShaderNodeHueSaturation'); h.inputs['Value'].default_value = .42 if not pluie else .27; m.node_tree.links.new(s, h.inputs['Color']); m.node_tree.links.new(h.outputs[0], e)
        if pluie: n.inputs['Coat Weight'].default_value = .8; n.inputs['Coat IOR'].default_value = 1.33; n.inputs['Coat Roughness'].default_value = .16
    for y in (BORD[0] - .45, BORD[1] + .45):
        for i, x in enumerate(np.arange(-40, 190, lg + .03)): pose(L, Matrix.Translation((x, y + g.normal(0, .025), -.01)) @ Matrix.Rotation(g.normal(0, .012) + math.pi * (i % 2), 4, 'Z') @ C, co, 'Séparateur')


def garde_corps(co):
    """Main courante de pont au-dessus des séparateurs : deux tubes d'acier galvanisé mouillé sur des poteaux plats tous les deux mètres."""
    m, _, b = matiere('garde_corps'); b.inputs['Base Color'].default_value = (.20, .21, .22, 1); b.inputs['Metallic'].default_value = .85; b.inputs['Roughness'].default_value = .38; b.inputs['Coat Weight'].default_value = .7; b.inputs['Coat IOR'].default_value = 1.33; b.inputs['Coat Roughness'].default_value = .10; g = np.random.default_rng(8); an = np.linspace(0, 2 * np.pi, 13)[:-1]
    for c, y in ((-1, BORD[0] - .45), (1, BORD[1] + .45)):
        V, F = [], []; X = np.arange(-40, 190.1, 2.); D = np.cumsum(g.normal(0, .003, len(X))) * .4; D -= D.mean()
        for z, r in ((1.52, .045), (1.31, .027)):
            for i, x in enumerate(X):
                V += [(x, y + D[i] + r * np.cos(a), z + r * np.sin(a)) for a in an]; n = len(V)
                if i: F += [(n - 24 + k, n - 24 + (k + 1) % 12, n - 12 + (k + 1) % 12, n - 12 + k) for k in range(12)]
        k0 = len(F)
        for i, x in enumerate(X):
            for (x0, y0, z0), (dx, dy, dz) in (((x, y + D[i], 1.27), (.012, .045, .25)), ((x, y + D[i], 1.075), (.09, .075, .012)), ((x + .06, y + D[i] + .05, 1.095), (.014, .014, .014)), ((x - .06, y + D[i] + .05, 1.095), (.014, .014, .014)), ((x + .06, y + D[i] - .05, 1.095), (.014, .014, .014)), ((x - .06, y + D[i] - .05, 1.095), (.014, .014, .014))):
                n = len(V); V += [(x0 + u * dx, y0 + v * dy, z0 + w * dz) for w in (-1, 1) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; F += [(n + 3, n + 2, n + 1, n), (n + 4, n + 5, n + 6, n + 7), (n, n + 1, n + 5, n + 4), (n + 1, n + 2, n + 6, n + 5), (n + 2, n + 3, n + 7, n + 6), (n + 3, n, n + 4, n + 7)]
        me = bpy.data.meshes.new('Garde-corps'); me.from_pydata([tuple(map(float, v)) for v in V], [], F); me.polygons.foreach_set('use_smooth', [i < k0 for i in range(len(F))]); me.materials.append(m); co.objects.link(bpy.data.objects.new('Garde-corps', me))


def lampadaires(co, allume=1.):
    """Mâts d'autoroute de dix mètres à crosse, tête à LED allumée : l'échelle du plan."""
    ma, _, b = matiere('mat'); b.inputs['Base Color'].default_value = (.16, .17, .18, 1); b.inputs['Metallic'].default_value = .9; b.inputs['Roughness'].default_value = .45; ml = bpy.data.materials.new('led'); ml.use_nodes = True; nt = ml.node_tree; nt.nodes.clear(); e, o = nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeOutputMaterial'); e.inputs[0].default_value = (1., .66, .34, 1); e.inputs[1].default_value = 70. * allume; nt.links.new(e.outputs[0], o.inputs[0])
    V, F, n = [], [], 12; an = np.linspace(0, 2 * np.pi, n + 1)[:-1]; K = [(0, 0, .0, .13), (0, 0, .35, .125), (0, 0, 9.2, .065)] + [(0, 1.9 * np.sin(a), 9.2 + .75 * (1 - np.cos(a)), .055 - .012 * a) for a in np.linspace(.15, math.pi / 2, 9)]
    for i, (x, y, z, r) in enumerate(K):
        t = (0, 1) if i < 3 else (np.sin(np.linspace(.15, math.pi / 2, 9)[i - 3]), np.cos(np.linspace(.15, math.pi / 2, 9)[i - 3]))      # section perpendiculaire à la crosse
        V += [(r * np.cos(a), y + r * np.sin(a) * t[1], z - r * np.sin(a) * t[0] if i > 2 else z) for a in an]
        if i: F += [((i - 1) * n + k, (i - 1) * n + (k + 1) % n, i * n + (k + 1) % n, i * n + k) for k in range(n)]
    fut = bpy.data.meshes.new('Mât'); fut.from_pydata([tuple(map(float, v)) for v in V], [], F); fut.polygons.foreach_set('use_smooth', [True] * len(F)); fut.materials.append(ma)
    def pave(nom, c, d, mt):
        me = bpy.data.meshes.new(nom); me.from_pydata([(c[0] + sx * d[0], c[1] + sy * d[1], c[2] + sz * d[2]) for sz in (-1, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); me.materials.append(mt); return me
    T = [fut, pave('Tête', (0, 2.25, 9.94), (.15, .42, .05), ma), pave('Verre', (0, 2.27, 9.885), (.11, .30, .004), ml), pave('Embase', (0, 0, .02), (.20, .20, .02), ma)]
    for i in range(8):
        for y, s in ((BORD[0] - 1.1, 1), (BORD[1] + 1.1, -1)):
            for me in T: o_ = bpy.data.objects.new('Lampadaire', me); o_.location = (13 + 32 * i + (0 if s > 0 else 16), y, -.05); o_.rotation_euler = (0, 0, 0 if s > 0 else math.pi); co.objects.link(o_)
            if i < 4 and allume: l = bpy.data.lights.new('Lampadaire', 'SPOT'); l.color = (1., .70, .40); l.spot_size = math.radians(135); l.spot_blend = 1.; l.shadow_soft_size = .25; l.energy = 480 * allume; o_ = bpy.data.objects.new('Lumière de lampadaire', l); o_.location = (13 + 32 * i + (0 if s > 0 else 16), y + 2.27 * s, 9.8); co.objects.link(o_)      # chaque tête éclaire vraiment la route


def ciel(exr, az, force=1., face=1., vue=None):
    """HDRI entier, soleil compris, tourné pour le mettre à az degrés de l'axe +X. face < 1 : drapeau, assombrit le ciel situé derrière la caméra pour ce qui éclaire le sujet. vue : niveau du ciel que voit la caméra, s'il diffère de celui qui éclaire."""
    sc = bpy.context.scene; w = sc.world or bpy.data.worlds.new('Ciel'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N, li = nt.nodes.new, nt.links.new; u0 = U_SOLEIL + az / 360; tc, mp, e, bg, so = N('ShaderNodeTexCoord'), N('ShaderNodeMapping'), N('ShaderNodeTexEnvironment'), N('ShaderNodeBackground'), N('ShaderNodeOutputWorld'); mp.inputs['Rotation'].default_value = (0, 0, (.5 - u0) * 2 * math.pi); e.image = bpy.data.images.load(exr); li(tc.outputs['Generated'], mp.inputs[0]); li(mp.outputs[0], e.inputs[0]); li(e.outputs[0], bg.inputs[0]); li(bg.outputs[0], so.inputs[0]); bg.inputs[1].default_value = force
    if face < 1: sx, r, lp, mi = N('ShaderNodeSeparateXYZ'), N('ShaderNodeMapRange'), N('ShaderNodeLightPath'), N('ShaderNodeMix'); li(tc.outputs['Generated'], sx.inputs[0]); li(sx.outputs[0], r.inputs['Value']); r.interpolation_type = 'SMOOTHSTEP'; [setattr(r.inputs[k], 'default_value', v) for k, v in (('From Min', -.9), ('From Max', .25), ('To Min', face * force), ('To Max', force))]; li(lp.outputs['Is Camera Ray'], mi.inputs[0]); li(r.outputs[0], mi.inputs[2]); mi.inputs[3].default_value = force if vue is None else vue; li(mi.outputs[0], bg.inputs[1])
    w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 4096; return u0


def appoint(az=-30., E=0., ouvre=1.2, elev=22.):
    """Renfort de contre-jour, un peu plus haut que le soleil de la photo pour border les épaules et la tête : le miroir du chef opérateur."""
    a, e = math.radians(az), math.radians(elev); d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); l = bpy.data.lights.new('Contre-jour', 'SUN'); l.energy = E; l.color = (1., .60, .30); l.angle = math.radians(ouvre); o = bpy.data.objects.new('Contre-jour', l); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(o); return o


def faisceaux(J):
    """Feux de croisement : un vrai projecteur dans chaque phare, qui balaie la route mouillée."""
    for n in ('Phare d', 'Phare g'):
        p = bpy.data.objects.get(n)
        if not p: print('pas de', n); continue
        c = sum((Vector(v.co) for v in p.data.vertices), Vector()) / len(p.data.vertices); l = bpy.data.lights.new('Faisceau ' + n[-1], 'SPOT'); l.color = (1., .90, .74); l.spot_size = math.radians(58); l.spot_blend = .9; l.shadow_soft_size = .05; o = bpy.data.objects.new('Faisceau ' + n[-1], l); bpy.context.scene.collection.objects.link(o); o.parent = p; o.location = c + Vector((-.03, 0, 0)); o.rotation_euler = Vector((-1, 0, -.045)).to_track_quat('-Z', 'Y').to_euler()
        for i, e in enumerate(J): l.energy = 42. * e['phares']; l.keyframe_insert('energy', frame=i + 1)


def mouiller(bpy, mb):
    """Il vient de pleuvoir : la poussière est partie, le vernis est lisse, le métal un peu plus brillant ; les traces restent, en retrait."""
    for m in bpy.data.materials:
        for n in (m.node_tree.nodes if m.node_tree else ()):
            if n.type == 'GROUP' and n.node_tree and n.node_tree.name == 'Usure': k = m.name; e = n.inputs; p = 'peint' in k or 'vitre' in k or 'plast' in k; e['Crasse'].default_value = mb.PROPRE.get(k, .85) * (.5 if p else .75); e['Traces'].default_value = mb.TRACES.get(k, 1.) * (.30 if p else .85); e['Poussière'].default_value = mb.POUDRE.get(k, .55) * .10; e['Vernis'].default_value = .015


def perler(bpy):
    """Sous l'averse : un film d'eau sur toutes les matières usées, et des perles de deux tailles accrochées à la pièce, qui s'effacent avec la distance."""
    g = bpy.data.node_groups['Usure']; q = Noeuds.__new__(Noeuds); q.nt = g; tc = q.n('ShaderNodeTexCoord'); tot = None
    for ech, r0, r1, seuil in ((120., .16, .30, .42), (310., .18, .26, .35)):
        vo = q.n('ShaderNodeTexVoronoi', voronoi_dimensions='3D'); vo.inputs['Scale'].default_value = ech; q.li(tc.outputs['Object'], vo.inputs['Vector']); sp = q.n('ShaderNodeSeparateColor'); q.li(vo.outputs['Color'], sp.inputs[0]); R = q.m('ADD', r0, q.m('MULTIPLY', sp.outputs[0], r1)); d = q.m('DIVIDE', vo.outputs['Distance'], R); h = q.m('MULTIPLY', q.m('MULTIPLY', q.m('SQRT', q.m('MAXIMUM', q.m('SUBTRACT', 1., q.m('MULTIPLY', d, d)), 0.)), q.m('DIVIDE', R, ech)), q.m('GREATER_THAN', sp.outputs[1], seuil)); tot = h if tot is None else q.m('MAXIMUM', tot, h)
    ca = q.n('ShaderNodeCameraData'); fo = q.m('MINIMUM', q.m('DIVIDE', 1.6, ca.outputs['View Distance']), 1.); S = next(n for n in g.nodes if n.type == 'GROUP_OUTPUT')
    for nom, k in (('Relief du vernis', .26), ('Relief', .10)):
        e = S.inputs[nom]; s = e.links[0].from_socket; b = q.n('ShaderNodeBump'); b.inputs['Distance'].default_value = 1.; q.li(q.m('MULTIPLY', fo, k), b.inputs['Strength']); q.li(tot, b.inputs['Height']); q.li(s, b.inputs['Normal']); q.li(b.outputs[0], e)
    for m in bpy.data.materials:
        L = m.node_tree.nodes if m.node_tree else (); u = next((n for n in L if n.type == 'GROUP' and n.node_tree is g), None); b = next((n for n in L if n.type == 'BSDF_PRINCIPLED'), None)
        if u and b and not b.inputs['Coat Weight'].links: b.inputs['Coat Weight'].default_value = .6; b.inputs['Coat IOR'].default_value = 1.33; b.inputs['Coat Roughness'].default_value = .035; m.node_tree.links.new(u.outputs['Relief du vernis'], b.inputs['Coat Normal'])


def monter(tex, exr, J, az=-17., force=1., face=1., pluie=False, vue=None, rue=None, projo=1.):
    global BORD
    for ob in [ob for ob in bpy.data.objects if ob.type == 'LIGHT' or ob.name == 'Sol']: bpy.data.objects.remove(ob)
    robot = [ob for ob in bpy.data.objects if ob.type in ('MESH', 'CURVE')]; co = bpy.data.collections.new('Décor'); bpy.context.scene.collection.children.link(co); n = len(J) if pluie else 0; 
    if rue: BORD = -8.2, 11.6; import ville; route(tex, co, 1., n, True); sol = list(co.objects); ville.monter(rue, co, BORD); cible = bpy.data.collections.new('Éclairé par les projecteurs'); [cible.objects.link(ob) for ob in robot + [x for x in sol if x.type == 'MESH']]; ville.projecteurs(co, projo, cible=cible)
    else: route(tex, co, 1., n); abords(tex, co); glissieres(tex, co, n); garde_corps(co)
    if not rue and projo > 0: import ville; cible = bpy.data.collections.new('Éclairé par les projecteurs'); [cible.objects.link(ob) for ob in robot]; ville.projecteurs(co, projo, cible=cible)      # sur le pont, l'éclairage de tournage ne touche que le robot
    lampadaires(co); faisceaux(J); return ciel(exr, az, force, face, vue)
