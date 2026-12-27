"""Décor réel : une route du Namaqualand au soleil couchant (HDRI « Goegap Road », Poly Haven), dont tout le premier plan est en 3D.

La caméra étant à vingt centimètres du sol, l'HDRI ne sert que de ciel et de lointain : la route gravillonnée (relief vrai), les bas-côtés,
les pierres, les buissons, les bornes et la ligne électrique sont modélisés ou instanciés autour de la voiture. Unités : mètres.
Textures et plantes : Poly Haven (CC0), rangées dans un dossier « tex » (un sous-dossier par matière ou par modèle)."""
import bpy, json, math, os, numpy as np
from mathutils import Vector
AXE = 1.70; DEMI = 4.25; VOIE = AXE - DEMI, AXE + DEMI      # la voiture roule à gauche : l'axe de la route passe à sa droite
A = np.asarray


def pas(a, b, fin, r, bout0, bout1):
    """Coordonnées serrées (fin) entre a et b, puis de plus en plus lâches jusqu'aux deux bouts."""
    m = np.arange(a, b, fin); g, d = [], []; x, h = a, fin
    while x > bout0: h *= r; x -= h; g.append(x)
    x, h = m[-1], fin
    while x < bout1: h *= r; x += h; d.append(x)
    return np.r_[g[::-1], m, d]


def relief(f, taille):
    import cv2; h = cv2.imread(f, cv2.IMREAD_UNCHANGED).astype(np.float32); h = h if h.ndim == 2 else h[:, :, 0]; lo, hi = np.percentile(h, (1, 99)); h = np.clip((h - lo) / (hi - lo), 0, 1.2); n = h.shape[0]
    def lire(x, y):      # même repère que la texture : u = x / taille, v = y / taille
        return cv2.remap(h, ((x / taille) % 1 * n).astype(np.float32), ((1 - (y / taille) % 1) * n).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    return lire


def bosses(x, y, ech, n=5, g=3):
    """Bruit doux (somme d'ondes tournées), sans dépendance."""
    r = np.random.default_rng(g); s = 0.
    for k in range(n * 3): a = r.uniform(0, 6.28); f = 2 * np.pi / ech * 1.7 ** (k // 3); s = s + np.sin((x * np.cos(a) + y * np.sin(a)) * f + r.uniform(0, 6.28)) / 1.7 ** (k // 3)
    return s / 3.


def grille(nom, X, Y, Z, mat, co):
    nx, ny = len(X), len(Y); V = np.empty((nx * ny, 3), np.float32); V[:, 0] = np.repeat(X, ny); V[:, 1] = np.tile(Y, nx); V[:, 2] = Z.ravel(); i = (np.arange(nx - 1)[:, None] * ny + np.arange(ny - 1)).ravel(); F = np.stack([i, i + ny, i + ny + 1, i + 1], 1).astype(np.int32); me = bpy.data.meshes.new(nom); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(len(F), dtype=np.int32) * 4); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.update(calc_edges=True); me.materials.append(mat); ob = bpy.data.objects.new(nom, me); co.objects.link(ob); return ob


def matiere(nom):
    m = bpy.data.materials.new(nom); m.use_nodes = True; return m, m.node_tree, m.node_tree.nodes['Principled BSDF']


class Noeuds:
    def __init__(s, nt): s.nt = nt; s.pos = s.n('ShaderNodeNewGeometry').outputs['Position']
    def n(s, t, **k):
        q = s.nt.nodes.new(t)
        for a, w in k.items(): setattr(q, a, w)
        return q
    def li(s, a, b): s.nt.links.new(a, b)
    def m(s, op, a, b=0., c=0., borne=False):
        q = s.n('ShaderNodeMath', operation=op, use_clamp=borne)
        for i, v in enumerate((a, b, c)):
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: s.li(v, q.inputs[i])
        return q.outputs[0]
    def plage(s, v, a, b, c=0., d=1.):
        q = s.n('ShaderNodeMapRange'); s.li(v, q.inputs['Value'])
        for k, w in (('From Min', a), ('From Max', b), ('To Min', c), ('To Max', d)): q.inputs[k].default_value = w
        return q.outputs[0]
    def image(s, f, taille, brut=True, tour=0., dec=(0, 0)):
        im = bpy.data.images.load(f, check_existing=True)
        if brut: im.colorspace_settings.name = 'Non-Color'
        mp = s.n('ShaderNodeMapping'); s.li(s.pos, mp.inputs[0]); mp.inputs['Scale'].default_value = (1 / taille,) * 3; mp.inputs['Rotation'].default_value = (0, 0, tour); mp.inputs['Location'].default_value = (*dec, 0); t = s.n('ShaderNodeTexImage'); t.image = im; s.li(mp.outputs[0], t.inputs[0]); return t.outputs[0]
    def mele(s, f, a, b, mode='MIX'):
        q = s.n('ShaderNodeMix', data_type='RGBA', blend_type=mode); e = [i for i in q.inputs if i.type == 'RGBA']
        for i, v in ((q.inputs[0], f), (e[0], a), (e[1], b)):
            if isinstance(v, (int, float, tuple)): i.default_value = v
            else: s.li(v, i)
        return next(o for o in q.outputs if o.type == 'RGBA')
    def bruit(s, ech, det=4.):
        mp = s.n('ShaderNodeMapping'); s.li(s.pos, mp.inputs[0]); mp.inputs['Scale'].default_value = ech if isinstance(ech, tuple) else (ech,) * 3; q = s.n('ShaderNodeTexNoise'); q.inputs['Detail'].default_value = det; q.inputs['Scale'].default_value = 1.; s.li(mp.outputs[0], q.inputs['Vector']); return q.outputs[0]


def route(tex, co):
    """Enduit gravillonné : cailloux en relief, bandes de roulement lissées, lignes peintes usées, sable qui gagne les bords."""
    m, nt, b = matiere('route'); q = Noeuds(nt); sp = q.n('ShaderNodeSeparateXYZ'); q.li(q.pos, sp.inputs[0]); x, y = sp.outputs[0], sp.outputs[1]; P = f'{tex}/gravel_stones/'; T = 1.3
    c = q.image(P + 'Diffuse.jpg', T, False); ro = q.image(P + 'Rough.jpg', T); no = q.image(P + 'nor_gl.jpg', T); h = q.image(P + 'Displacement.png', T)
    d = q.m('ABSOLUTE', q.m('SUBTRACT', y, AXE)); voie = q.m('ABSOLUTE', q.m('SUBTRACT', d, AXE + .02)); tr = q.m('SUBTRACT', 1., q.plage(q.m('ABSOLUTE', q.m('SUBTRACT', voie, .74)), .10, .42), borne=True)      # traces des roues, dans chaque voie
    t = q.bruit(.55, 6.); t2 = q.bruit((.05, 1.3, 1.), 4.); c = q.mele(1., c, (2.15, 2.0, 1.82, 1), 'MULTIPLY'); c = q.mele(q.plage(t, .30, .72), c, q.mele(1., c, (.62, .61, .62, 1), 'MULTIPLY')); c = q.mele(q.m('MULTIPLY', tr, .42), c, q.mele(1., c, (.50, .50, .52, 1), 'MULTIPLY'))
    creux = q.plage(h, .30, .62, 1., 0.); bord = q.plage(q.m('ADD', d, q.m('MULTIPLY', q.m('SUBTRACT', t, .5), 1.7)), DEMI - 1.5, DEMI + .10); sable = q.m('MINIMUM', q.m('ADD', q.m('MULTIPLY', creux, q.plage(t2, .35, .7, .12, .55)), q.m('MULTIPLY', bord, q.plage(h, .2, .9, 1.25, .35))), 1.)
    # peinture : tirets blancs dans l'axe, lignes jaunes au bord, usées sur les cailloux qui dépassent et dans les traces
    ti = q.m('LESS_THAN', q.m('FLOORED_MODULO', q.m('ADD', x, 1.2), 9.), 3.4); blanc = q.m('MULTIPLY', ti, q.m('LESS_THAN', d, .062)); jaune = q.m('LESS_THAN', q.m('ABSOLUTE', q.m('SUBTRACT', d, DEMI - .42)), .058); us = q.m('MULTIPLY', q.plage(q.bruit(5., 8.), .36, .58, .15, 1.), q.plage(h, .30, .52)); us = q.m('MULTIPLY', us, q.plage(q.bruit(60., 3.), .34, .46))
    c = q.mele(q.m('MULTIPLY', blanc, us), c, (.56, .55, .51, 1)); c = q.mele(q.m('MULTIPLY', jaune, us), c, (.50, .30, .055, 1)); c = q.mele(q.m('MULTIPLY', sable, .82), c, q.mele(q.plage(t, .3, .7), (.30, .215, .135, 1), (.40, .30, .20, 1))); q.li(c, b.inputs['Base Color'])
    r = q.m('SUBTRACT', q.plage(ro, 0., 1., .30, 1.), q.m('MULTIPLY', tr, .16)); r = q.m('ADD', r, q.m('MULTIPLY', sable, .35), borne=True); q.li(r, b.inputs['Roughness']); nm = q.n('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = .9; q.li(no, nm.inputs['Color']); q.li(nm.outputs[0], b.inputs['Normal'])
    X = pas(-7.2, -1.6, .008, 1.028, -70, 420); Y = np.r_[np.arange(VOIE[0], VOIE[1], .008), VOIE[1]]; xx, yy = np.meshgrid(X, Y, indexing='ij'); lire = relief(P + 'Displacement.png', T); pr = np.clip(1 - (np.maximum(np.abs(xx + 4.4) - 2.8, 0)) / 7., 0, 1); lis = np.clip(1 - np.abs(np.abs(np.abs(yy - AXE) - AXE - .02) - .74) / .35, 0, 1)
    z = (lire(xx, yy) - .86) * .0085 * pr * (1 - .45 * lis); e = np.minimum(yy - VOIE[0], VOIE[1] - yy); z -= .05 * np.clip(1 - e / .16, 0, 1) ** 2 + .012 * np.clip(1 - e / .5, 0, 1) * (1 + bosses(xx, yy, .7, 4, 9)); return grille('Route', X, Y, z.astype(np.float32), m, co)


def hauteur(x, y):
    """Terrain hors de la route : fossé peu profond, talus bas, puis la plaine."""
    e = np.maximum(VOIE[0] - y, y - VOIE[1]); return -.045 - .10 * np.exp(-((e - .9) / .55) ** 2) + .16 * np.clip((e - 1.3) / 2.5, 0, 1) + (.035 * bosses(x, y, 1.6, 4, 5) + .10 * bosses(x, y, 9., 3, 6) * np.clip((e - 1) / 6, 0, 1)) * np.clip(e / .8, 0, 1) - .16 * np.clip((e - 14) / 60, 0, 1)


def talus(tex, co):
    m, nt, b = matiere('bas_cote'); q = Noeuds(nt); P, S = f'{tex}/rocky_trail/', f'{tex}/gravelly_sand/'; f = q.plage(q.bruit(.8, 6.), .40, .60); c = q.mele(f, q.image(P + 'Diffuse.jpg', 1.7, False), q.image(S + 'Diffuse.jpg', 2.1, False, .6)); c = q.mele(1., c, q.mele(q.plage(q.bruit(.23, 5.), .3, .7), (1.05, 1.0, .92, 1), (.72, .70, .62, 1)), 'MULTIPLY'); q.li(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .9; b.inputs['Specular IOR Level'].default_value = .25
    no = q.mele(f, q.image(P + 'nor_gl.jpg', 1.7), q.image(S + 'nor_gl.jpg', 2.1, True, 0.)); nm = q.n('ShaderNodeNormalMap'); q.li(no, nm.inputs['Color']); q.li(nm.outputs[0], b.inputs['Normal']); lire = relief(P + 'Displacement.png', 1.7); X = pas(-7.5, 1., .012, 1.035, -80, 420)
    for nom, s in (('Bas-côté gauche', -1), ('Bas-côté droit', 1)):
        e = pas(0., 1.6, .012, 1.045, 0., 260); Y = VOIE[0] - e[::-1] if s < 0 else VOIE[1] + e; xx, yy = np.meshgrid(X, Y, indexing='ij'); pr = np.clip(1 - np.maximum(np.abs(xx + 3.2) - 4.5, 0) / 12, 0, 1); z = hauteur(xx, yy) + (lire(xx, yy) - .35) * .040 * pr * np.clip(np.where(s < 0, VOIE[0] - yy, yy - VOIE[1]) / .10, 0, 1); grille(nom, X, Y, z.astype(np.float32), m, co)


def modeles(tex, k):
    """Maillages d'un modèle Poly Haven, posés à l'origine."""
    avant = set(bpy.data.objects); g = next(f for f in os.listdir(f'{tex}/{k}') if f.endswith('.gltf')); bpy.ops.import_scene.gltf(filepath=f'{tex}/{k}/{g}'); L = [o for o in bpy.data.objects if o not in avant]; R = []
    for o in sorted(L, key=lambda o: o.name):
        if o.type == 'MESH': R.append((o.data, o.matrix_world.copy(), o.name))
    for o in L: bpy.data.objects.remove(o)
    return R


def semis(tex, co, cam):
    """Pierres, touffes et buissons, plus serrés au bord de la route ; rien sur la trajectoire de la caméra ni sous la voiture."""
    g = np.random.default_rng(12); n = 0
    def poser(me, x, y, z, e, tour, couche=0.):
        nonlocal n; o = bpy.data.objects.new(me.name, me); o.location = (x, y, z); o.scale = (e,) * 3; o.rotation_euler = (g.normal(0, couche), g.normal(0, couche), tour); co.objects.link(o); n += 1
    def bande(k, nb, e0, e1, tmin, tmax, long=(-9, 60), couche=.04, dz=0., serre=1.8, tri=None):
        M = [m for m, _, nm in modeles(tex, k) if tri is None or tri(nm)]
        for _ in range(nb):
            s = -1 if g.random() < .5 else 1; e = e0 + (e1 - e0) * g.random() ** serre; x = long[0] + (long[1] - long[0]) * g.random() ** 1.5; y = VOIE[0] - e if s < 0 else VOIE[1] + e
            if min(np.hypot(cam[:, 0] - x, cam[:, 1] - y)) < .9: continue
            t = g.uniform(tmin, tmax); poser(M[int(g.integers(len(M)))], x, y, float(hauteur(A([[x]]), A([[y]]))[0, 0]) + dz * t, t, g.uniform(0, 6.28), couche)
    bande('namaqualand_stones_01', 640, -.05, 5., .15, .9, couche=.5, dz=-.01); bande('namaqualand_rocks_01', 80, .8, 14., .3, 1.5, couche=.25, dz=-.03, serre=1.2)
    # rien de haut près de la caméra : une fleur qui dépasse la voiture à l'image ferait passer le robot pour un jouet
    bande('grass_medium_02', 760, .25, 8., .22, .62, serre=1.5); bande('flower_ursinia', 520, 1.1, 16., .45, .95, serre=1.1); bande('wild_rooibos_bush', 200, 2.6, 40., .5, 1.25, long=(3, 100), serre=1.1); bande('wild_rooibos_bush', 26, 2.6, 9., .3, .6, long=(-9, 4), serre=1.)
    b2 = modeles(tex, 'namaqualand_boulder_04')[0][0]; b3 = modeles(tex, 'namaqualand_boulder_02')[0][0]
    for me, x, y, e, r in ((b2, 11., -9.5, .8, .4), (b3, 5.5, -7.0, .9, 1.9), (b2, 34., 15.5, 1.3, 2.), (b3, 19., 11., 1.2, .3)): poser(me, x, y, float(hauteur(A([[x]]), A([[y]]))[0, 0]) - .12, e, r)
    M = [m for m, _, _ in modeles(tex, 'namaqualand_stones_01')]      # gravillons perdus sur la chaussée, à l'échelle du doigt
    for _ in range(260):
        x, y = g.uniform(-7.5, 14), g.uniform(VOIE[0], VOIE[1]); p = np.clip((np.abs(y - AXE) - 2.6) / 1.6, 0, 1) * .8 + .25
        if g.random() > p or min(np.hypot(cam[:, 0] - x, cam[:, 1] - y)) < .28 or (-1.5 < x < 4 and abs(y) < 1.4): continue
        poser(M[int(g.integers(len(M)))], x, y, -.001, g.uniform(.07, .24), g.uniform(0, 6.28), .4)
    print('semis', n, 'objets', flush=True)


def bornes(co):
    """Balises de bord de route d'un mètre, en plastique blanc un peu sale, à bande réfléchissante."""
    ma, nt, b = matiere('balise'); q = Noeuds(nt); q.li(q.mele(q.plage(q.bruit(7., 6.), .42, .75), (.62, .60, .55, 1), (.27, .21, .15, 1)), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .55; mr, _, br = matiere('balise_reflet'); br.inputs['Base Color'].default_value = (.45, .012, .008, 1); br.inputs['Roughness'].default_value = .22; mn, _, bn = matiere('balise_bande'); bn.inputs['Base Color'].default_value = (.02, .02, .02, 1); bn.inputs['Roughness'].default_value = .5
    def tube(p, z0, z1, r0, r1, ma_):
        t = np.linspace(0, 2 * np.pi, 21)[:-1]; V = [(r * np.cos(a) * .62, r * np.sin(a), z) for z, r in ((z0, r0), (z1, r1)) for a in t]; F = [(i, (i + 1) % 20, 20 + (i + 1) % 20, 20 + i) for i in range(20)] + [tuple(range(20, 40))]; me = bpy.data.meshes.new('balise'); me.from_pydata(V, [], F); me.materials.append(ma_); me.polygons.foreach_set('use_smooth', [True] * 20 + [False]); return me
    P = [tube(0, -.15, 1.02, .062, .056, ma), tube(0, .78, .90, .0605, .0602, mn), tube(0, .805, .875, .0625, .0622, mr)]; g = np.random.default_rng(4)
    for x in (-6.8, 1.9, 26.9, 51.9, 76.9, 101.9, 151.9, 201.9):
        for y in (VOIE[0] - .42, VOIE[1] + .42):
            r = g.normal(0, .035, 2), g.uniform(-.2, .2)
            for me in P: o = bpy.data.objects.new('Balise', me); o.location = (x, y, -.06); o.rotation_euler = (*r[0], r[1]); co.objects.link(o)


def ligne(tex, co):
    """Ligne électrique de campagne, le long de la route ; les fils pendent d'un poteau à l'autre."""
    L = modeles(tex, 'modular_electricity_poles'); X0 = 2.7; M = [(me, w) for me, w, n in L if abs(w.translation.x - X0) < .25]; print('poteau :', [n for me, w, n in L if abs(w.translation.x - X0) < .25][:12], round(max((w @ Vector(v)).z for me, w in M for v in ([p.co for p in list(me.vertices)[::40]])), 2), 'm', flush=True)
    mb, nt, b = matiere('bois_poteau'); q = Noeuds(nt); q.li(q.mele(q.plage(q.bruit((30., 30., 1.2), 6.), .3, .7), (.10, .072, .050, 1), (.23, .185, .145, 1)), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .85; t = np.linspace(0, 2 * np.pi, 17)[:-1]; fut = bpy.data.meshes.new('Fût'); fut.from_pydata([(r_ * np.cos(a), r_ * np.sin(a), z) for z, r_ in ((-.4, .145), (3.4, .125), (7.0, .10)) for a in t], [], [(j * 16 + k, j * 16 + (k + 1) % 16, (j + 1) * 16 + (k + 1) % 16, (j + 1) * 16 + k) for j in range(2) for k in range(16)] + [tuple(range(32, 48))]); fut.materials.append(mb); fut.polygons.foreach_set('use_smooth', [True] * 32 + [False])
    for i in range(9):
        x, y = 15 + 42 * i, VOIE[1] + 9.; o = bpy.data.objects.new('Fût', fut); o.location = (x, y, 0); o.rotation_euler = (0, 0, i); co.objects.link(o)
        for me, w in M: o = bpy.data.objects.new('Poteau', me); from_ = w.copy(); from_.translation.x -= X0; from mathutils import Matrix; o.matrix_world = Matrix.Translation((x, y, .05)) @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ Matrix.Scale(1.25, 4) @ from_; co.objects.link(o)
    cu = bpy.data.curves.new('Fils', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .012; mf, _, bf = matiere('fil'); bf.inputs['Base Color'].default_value = (.03, .03, .035, 1); bf.inputs['Metallic'].default_value = .6; cu.materials.append(mf)
    for i in range(-1, 8):
        for dy in (-.62, 0., .62):
            s = cu.splines.new('POLY'); s.points.add(16); t = np.linspace(0, 1, 17); X = 15 + 42 * (i + t)
            for k in range(17): s.points[k].co = (X[k], VOIE[1] + 9. + dy, 6.95 - 3.2 * t[k] * (1 - t[k]), 1)
    co.objects.link(bpy.data.objects.new('Fils', cu))


def ciel(hdr, u0, force=1., ouvre=.55):
    """HDRI sans son soleil, tourné pour que la caméra regarde vers u0 ; le soleil est une lampe de même puissance."""
    sc = bpy.context.scene; I = json.load(open(hdr.replace('.exr', '.json'))); w = sc.world or bpy.data.worlds.new('Ciel'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N = nt.nodes.new; tc, mp, e, bg, so = N('ShaderNodeTexCoord'), N('ShaderNodeMapping'), N('ShaderNodeTexEnvironment'), N('ShaderNodeBackground'), N('ShaderNodeOutputWorld'); mp.inputs['Rotation'].default_value = (0, 0, (.5 - u0) * 2 * math.pi); e.image = bpy.data.images.load(hdr); nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], so.inputs[0]); bg.inputs[1].default_value = force
    th, h = (u0 - I['u']) * 2 * math.pi, (.5 - I['v']) * math.pi; d = Vector((math.cos(th) * math.cos(h), math.sin(th) * math.cos(h), math.sin(h))); E = A(I['soleil']) * force; l = bpy.data.lights.new('Soleil', 'SUN'); l.energy = float(E.max()); l.color = tuple(float(x) for x in E / E.max()); l.angle = math.radians(ouvre); o = bpy.data.objects.new('Soleil', l); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(o); return d


def monter(tex, hdr, u0=.24, force=1., cam=None, leger=False):
    for ob in [ob for ob in bpy.data.objects if ob.type == 'LIGHT' or ob.name == 'Sol']: bpy.data.objects.remove(ob)
    co = bpy.data.collections.new('Décor'); bpy.context.scene.collection.children.link(co); d = ciel(hdr, u0, force); cam = A([[-4., 0.]]) if cam is None else A(cam)[:, :2]; route(tex, co); talus(tex, co); bornes(co)
    if not leger: semis(tex, co, cam[::12]); ligne(tex, co)
    print('soleil', [round(x, 2) for x in d], flush=True); return d
