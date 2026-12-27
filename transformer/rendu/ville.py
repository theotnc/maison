"""Avenue de centre-ville sous l'averse : immeubles à fenêtres éclairées, vitrines, enseignes, tours dans la brume, voitures garées, feux, arbres nus.

Les façades proches sont montées pièce par pièce avec le kit « modular_urban_apartments_facade » de Poly Haven (murs, fenêtres, corniches), chaque immeuble en un seul maillage ;
les tours du fond portent les façades de nuit d'ambientCG ; rez-de-chaussée, voitures, feux et arbres sont modelés ici. Tout est dans l'axe +X, celui du soleil. Unités : mètres."""
import bpy, math, os, numpy as np
from mathutils import Matrix, Vector
from decor_route import A, Noeuds, matiere, modeles, grille
TROT = 4.4      # largeur des trottoirs
KIT = 'modular_urban_apartments_facade'


class Amas:
    """Accumule des morceaux de maillage (sommets, faces, uv, matière, hasard par morceau) puis les écrit en un seul objet."""
    def __init__(s): s.V, s.L, s.N, s.U, s.M, s.R, s.C, s.n = [], [], [], [], [], [], [], 0
    def ajoute(s, co, lv, lt, no, uv, mi, al, M=None):
        if M is not None: M = A(M); co = co @ M[:3, :3].T + M[:3, 3]; R = np.linalg.inv(M[:3, :3]).T; no = no @ R.T; no = no / np.maximum(np.linalg.norm(no, axis=1, keepdims=True), 1e-9)
        s.V.append(co); s.L.append(lv + s.n); s.N.append(lt); s.C.append(no); s.U.append(uv); s.M.append(mi); s.R.append(np.full(len(lt), al, np.float32)); s.n += len(co)
    def quad(s, P, mat, al=0., uv=((0, 0), (1, 0), (1, 1), (0, 1))):
        P = A(P, float); n = np.cross(P[1] - P[0], P[3] - P[0]); n /= np.linalg.norm(n) + 1e-12; s.ajoute(P, np.arange(4), A([4]), np.tile(n, (4, 1)), A(uv, float), A([mat]), al)
    def boite(s, a, b, mat, al=0., M=None):
        a, b = A(a, float), A(b, float)
        for ax in range(3):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            for c, si in ((a, -1), (b, 1)):
                P = np.zeros((4, 3)); P[:, ax] = c[ax]; q = [(a[u], a[v]), (b[u], a[v]), (b[u], b[v]), (a[u], b[v])]; q = q if si > 0 else q[::-1]; P[:, u], P[:, v] = zip(*q)
                if M is not None: P = P @ A(M)[:3, :3].T + A(M)[:3, 3]
                s.quad(P, mat, al, uv=[(p[u], p[v]) for p in P])
    def tube(s, P, R, mat, n=10, al=0.):
        P = A(P, float); R = np.broadcast_to(R, len(P)); an = np.linspace(0, 2 * np.pi, n, endpoint=False); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12; h = A([0, 0, 1.]) if abs(T[0, 2]) < .8 else A([1., 0, 0]); u = np.cross(h, T); u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-9; v = np.cross(T, u)
        d = np.cos(an)[None, :, None] * u[:, None] + np.sin(an)[None, :, None] * v[:, None]; V = (P[:, None] + d * R[:, None, None]).reshape(-1, 3); i = np.arange(len(P) - 1)[:, None] * n; k = np.arange(n); F = np.stack([i + k, i + (k + 1) % n, i + n + (k + 1) % n, i + n + k], -1).reshape(-1); s.ajoute(V, F, np.full(len(F) // 4, 4), d.reshape(-1, 3)[F], np.zeros((len(F), 2)), np.full(len(F) // 4, mat), al)
    def objet(s, nom, mats, co, couleur=(1, 1, 1, 1)):
        V, L, N, U, C, M, R = (np.concatenate(x) for x in (s.V, s.L, s.N, s.U, s.C, s.M, s.R)); me = bpy.data.meshes.new(nom); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(len(L)); me.loops.foreach_set('vertex_index', L.astype(np.int32)); me.polygons.add(len(N)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(N)[:-1]].astype(np.int32)); me.polygons.foreach_set('loop_total', N.astype(np.int32)); me.polygons.foreach_set('material_index', M.astype(np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(N), bool))
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', U.astype(np.float32).ravel()); me.attributes.new('alea', 'FLOAT', 'FACE').data.foreach_set('value', R); [me.materials.append(m) for m in mats]; me.update(); me.validate(); me.normals_split_custom_set([tuple(x) for x in C.astype(float).round(4)]) if len(C) == len(me.loops) else None; o = bpy.data.objects.new(nom, me); o.color = couleur; co.objects.link(o); return o


def lire_kit(tex):
    """Pièces du kit en tableaux numpy, dans leur propre repère ; façade vers -Y."""
    B, noms = {}, []
    for me, w, nom in modeles(tex, KIT):
        w = np.array(w); w[:3, 3] = 0; n, l, f = len(me.vertices), len(me.loops), len(me.polygons); co, lv, lt, uv, no, mi = np.zeros(n * 3), np.zeros(l, int), np.zeros(f, int), np.zeros(l * 2), np.zeros(l * 3), np.zeros(f, int); me.vertices.foreach_get('co', co); me.loops.foreach_get('vertex_index', lv); me.polygons.foreach_get('loop_total', lt); me.uv_layers[0].data.foreach_get('uv', uv); me.corner_normals.foreach_get('vector', no); me.polygons.foreach_get('material_index', mi)
        for m in me.materials:
            if m.name not in noms: noms.append(m.name)
        g = A([noms.index(m.name) for m in me.materials]); B[nom.split(KIT + '_')[-1]] = (co.reshape(-1, 3) @ w[:3, :3].T, lv, lt, no.reshape(-1, 3) @ w[:3, :3].T, uv.reshape(-1, 2), g[mi])
    return B, [bpy.data.materials[n] for n in noms]


def teinter(m, mouille=.5):
    """Couleur de l'immeuble (couleur d'objet) sur la texture, façade détrempée : plus sombre et plus lisse."""
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; q = Noeuds(nt); oi = q.n('ShaderNodeObjectInfo'); s = b.inputs['Base Color'].links[0].from_socket; q.li(q.mele(1., s, oi.outputs['Color'], 'MULTIPLY'), b.inputs['Base Color']); sp = q.n('ShaderNodeSeparateXYZ'); q.li(q.pos, sp.inputs[0]); co = q.plage(q.bruit((.9, .9, .12), 6.), .38, .62, mouille, 1.)
    if b.inputs['Roughness'].links: r = b.inputs['Roughness'].links[0].from_socket; q.li(q.m('MULTIPLY', r, co), b.inputs['Roughness'])


INTERIEURS = dict(comfy_cafe=.48, decor_shop=.45, gear_store=.34, reading_room=.76, art_studio=.68, billiard_hall=.68, hotel_room=.92, combination_room=.70)      # panoramas de Poly Haven et leur luminance moyenne


def interieur(tex, k, fenetre=False):
    """Intérieur éclairé vu à travers une vitre : une vraie photo panoramique regardée dans la direction du regard, donc avec sa parallaxe. fenetre : une sur trois est allumée, rideaux tirés pour certaines."""
    m, nt, b = matiere(('fenetre ' if fenetre else 'vitrine ') + k); q = Noeuds(nt); at = q.n('ShaderNodeAttribute'); at.attribute_name = 'alea'; a = at.outputs['Fac']; ge = q.n('ShaderNodeNewGeometry'); vm = q.n('ShaderNodeVectorMath', operation='SCALE'); vm.inputs['Scale'].default_value = -1.; q.li(ge.outputs['Incoming'], vm.inputs[0]); ro = q.n('ShaderNodeVectorRotate', rotation_type='Z_AXIS'); q.li(vm.outputs[0], ro.inputs['Vector']); q.li(q.m('MULTIPLY', a, 43.), ro.inputs['Angle']); e = q.n('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(f'{tex}/int/{k}.hdr', check_existing=True); q.li(ro.outputs[0], e.inputs[0]); cl = q.n('ShaderNodeVectorMath', operation='MINIMUM'); cl.inputs[1].default_value = (7. * INTERIEURS[k],) * 3; q.li(e.outputs[0], cl.inputs[0]); c = cl.outputs[0]; b.inputs['IOR'].default_value = 1.5
    if fenetre:
        b.inputs['Base Color'].default_value = (.012, .014, .018, 1); b.inputs['Roughness'].default_value = .06; al = q.m('GREATER_THAN', a, .50); k1 = q.m('FRACT', q.m('MULTIPLY', a, 37.)); k2 = q.m('FRACT', q.m('MULTIPLY', a, 151.)); sp = q.n('ShaderNodeSeparateXYZ'); q.li(q.pos, sp.inputs[0]); u = q.m('ADD', sp.outputs[0], sp.outputs[1]); pli = q.m('ADD', .72, q.m('MULTIPLY', .28, q.m('SINE', q.m('ADD', q.m('MULTIPLY', u, 46.), q.m('MULTIPLY', q.bruit((3., 3., .4), 2.), 9.))))); h = q.m('FRACT', q.m('DIVIDE', q.m('SUBTRACT', sp.outputs[2], .15), 3.)); t = q.mele(k1, (1., .52, .22, 1), (1., .74, .46, 1)); t = q.mele(q.m('GREATER_THAN', k1, .86), t, (.58, .80, 1., 1)); L_ = INTERIEURS[k]
        rid = q.mele(1., t, q.n('ShaderNodeCombineColor').outputs[0], 'MULTIPLY'); cb = next(n for n in nt.nodes if n.type == 'COMBINE_COLOR'); g_ = q.m('MULTIPLY', pli, q.m('MULTIPLY', q.plage(h, .05, .95, .35, 1.15), L_ * .9)); [q.li(g_, cb.inputs[i]) for i in range(3)]; c = q.mele(q.m('GREATER_THAN', k2, .55), q.mele(1., c, t, 'MULTIPLY'), rid); f = q.m('MULTIPLY', al, q.m('ADD', .35, q.m('MULTIPLY', k2, 1.2)))
    else: b.inputs['Base Color'].default_value = (.03, .03, .03, 1); f = q.m('MULTIPLY', q.m('GREATER_THAN', a, .22), q.m('ADD', .7, q.m('MULTIPLY', a, .8)))
    hs = q.n('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .62; q.li(c, hs.inputs['Color']); c = q.mele(1., hs.outputs[0], (1.08, .98, .84, 1), 'MULTIPLY')      # néons et lampes d'intérieur : couleur retenue
    q.li(c, b.inputs['Emission Color']); q.li(q.m('MULTIPLY', f, (.75 if fenetre else 1.25) / INTERIEURS[k]), b.inputs['Emission Strength']); m.cycles.emission_sampling = 'NONE' if fenetre else 'FRONT'; return m


def simple(nom, c, r=.5, me=0., em=0., cem=None, coat=0.):
    m, nt, b = matiere(nom); b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; b.inputs['Metallic'].default_value = me
    if em: b.inputs['Emission Color'].default_value = (*(cem or c), 1); b.inputs['Emission Strength'].default_value = em
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .05
    return m


def glace():
    """Glace de vitrine : transparente de face, miroir en biais, ruisselante."""
    m = bpy.data.materials.new('glace'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, li = nt.nodes.new, nt.links.new; o, mi, t, g, f = N('ShaderNodeOutputMaterial'), N('ShaderNodeMixShader'), N('ShaderNodeBsdfTransparent'), N('ShaderNodeBsdfGlossy'), N('ShaderNodeFresnel'); f.inputs[0].default_value = 1.5; g.inputs['Roughness'].default_value = .04; t.inputs[0].default_value = (.82, .86, .86, 1); li(f.outputs[0], mi.inputs[0]); li(t.outputs[0], mi.inputs[1]); li(g.outputs[0], mi.inputs[2]); li(mi.outputs[0], o.inputs[0]); return m


ENSEIGNES = [('HOTEL', (1., .10, .05)), ('CAFE', (1., .42, .10)), ('BOOKS', (.85, .92, 1.)), ('BAR', (1., .08, .22)), ('MARKET', (.75, .95, 1.)), ('PHARMACY', (.10, 1., .35)), ('DINER', (1., .30, .08)), ('RECORDS', (.35, .60, 1.)), ('LAUNDRY', (.55, .85, 1.)), ('TAILOR', (1., .75, .40)), ('CINEMA', (1., .16, .08)), ('REPAIRS', (1., .85, .55))]


def texte(t, h, coul, force, co, M, prof=.03):
    k = f'neon {t} {round(force, 1)}'; m = bpy.data.materials.get(k) or simple(k, (.02, .02, .02), .4, em=force, cem=coul); c = bpy.data.curves.new(t, 'FONT'); c.body = t; c.size = h * 1.38; c.extrude = prof; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.resolution_u = 3; o = bpy.data.objects.new('Enseigne ' + t, c); o.data.materials.append(m); o.matrix_world = M; co.objects.link(o); return o


def objets():
    """Objets de rayon : une couleur par objet, tirée de son numéro, dans des tons passés."""
    m, nt, b = matiere('objets ville'); q = Noeuds(nt); at = q.n('ShaderNodeAttribute'); at.attribute_name = 'alea'; ra = q.n('ShaderNodeValToRGB'); ra.color_ramp.interpolation = 'CONSTANT'; q.li(at.outputs['Fac'], ra.inputs[0]); C = ((.42, .05, .04), (.05, .09, .20), (.55, .46, .32), (.06, .16, .11), (.62, .60, .55), (.32, .16, .05), (.02, .02, .025), (.50, .30, .06), (.20, .05, .10), (.13, .20, .24)); e = ra.color_ramp.elements
    while len(e) < len(C): e.new(.5)
    for i, c in enumerate(C): e[i].position = i / len(C); e[i].color = (*c, 1)
    q.li(ra.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .45; return m


def garnir(bo, tube, x0, x1, t, g, OBJ, BOIS, NOIR, LAMPE):
    """Ce qu'on voit derrière la vitre : tables, chaises et suspensions pour les cafés, rayonnages et objets pour les boutiques, affiches collées sur le verre."""
    L = x1 - x0 - .7; X = x0 + .35
    if t in ('CAFE', 'BAR', 'DINER', 'HOTEL'):
        for u in np.arange(.45, L, 1.15):
            x = X + u; tube([(x, .62, 3.05), (x, .62, 2.42)], .006, NOIR, 4); tube([(x, .62, 2.44), (x, .62, 2.36), (x, .62, 2.24)], [.02, .07, .17], NOIR, 14); tube([(x, .62, 2.27), (x, .62, 2.19)], [.055, .05], LAMPE, 10); y = .72 + g.uniform(-.08, .08); tube([(x, y, .50), (x, y, 1.18)], .03, NOIR, 8); tube([(x, y, 1.18), (x, y, 1.21)], [.33, .33], BOIS, 18); tube([(x, y, 1.21), (x, y, 1.2101)], [.33, .001], BOIS, 18)
            for d in (-1, 1): c = x + d * .46; bo((c - .19, y - .19, .90), (c + .19, y + .19, .94), BOIS); bo((c + d * .17, y - .19, .94), (c + d * .20, y + .19, 1.42), BOIS); [bo((c + a_ - .015, y + b_ - .015, .48), (c + a_ + .015, y + b_ + .015, .90), NOIR) for a_ in (-.17, .17) for b_ in (-.17, .17)]
            [bo((x + a_ - .04, y - .04, 1.21), (x + a_ + .04, y + .04, 1.21 + h), OBJ, float(g.random())) for a_, h in ((-.12, .11), (.13, .24))]
    else:
        for z in (.86, 1.30, 1.74, 2.18):
            bo((X, 1.05, z), (X + L, 1.42, z + .03), BOIS); u = X + .02
            while u < X + L - .1:
                l, h = (g.uniform(.025, .06), g.uniform(.19, .31)) if t in ('BOOKS', 'RECORDS') else (g.uniform(.09, .30), g.uniform(.10, .34))
                if g.random() > .12: bo((u, 1.08, z + .03), (u + l * .94, 1.08 + g.uniform(.18, .30), z + .03 + h), OBJ, float(g.random()))
                u += l
        for u in np.arange(0, L + .01, max(1.1, L / max(1, round(L / 1.4)))): bo((X + u - .02, 1.05, .48), (X + u + .02, 1.42, 2.62), NOIR)
        for u in np.arange(.5, L, .85):      # étalage près de la vitre
            h = g.uniform(.12, .55); bo((X + u - .26, .30, .48), (X + u + .26, .70, .48 + h), BOIS); bo((X + u - .15, .38, .48 + h), (X + u + .14, .62, .48 + h + g.uniform(.10, .42)), OBJ, float(g.random()))
        for u in np.arange(.4, L, 1.2): tube([(X + u, .45, 3.08), (X + u, .45, 2.96)], [.06, .06], LAMPE, 10)
    for _ in range(int(g.integers(0, 4))): u, z, w = X + g.uniform(0, max(.1, L - .6)), g.uniform(.6, 1.5), g.uniform(.28, .5); bo((u, .035, z), (u + w, .040, z + w * 1.4), OBJ, float(g.random()))


def immeuble(B, mats, X, co, nom, n, e, M, style, couleur, g, rdc='boutiques', dos=14.):
    """n travées de trois mètres, e étages sur un rez-de-chaussée de quatre mètres ; repère local : façade dans le plan y = 0 regardant -Y, x de 0 à 3 n."""
    a = Amas(); R = 4.; S = {1: ('window_centered_double_01', 'wall_window_centered_double_01'), 2: ('window_centered_large_02', 'wall_window_centered_large_02'), 3: ('window_centered_double_03', 'wall_window_centered_double_03'), 4: ('window_centered_small_02', 'wall_window_centered_small_02'), 5: ('window_centered_large_01', 'wall_window_centered_large_01')}
    p = lambda k, x, z, al=0.: a.ajoute(*B[k], al, M @ Matrix.Translation((x, 0, z)))
    nb = len(mats); FER, NOIR, GL, BAN, BET = range(nb, nb + 5); T = mats + [X['fer'], X['noir'], X['glace'], X['bandeau'], X['beton']] + X['vitrines'] + [X['objets'], X['bois'], X['lampe']]; OBJ = nb + 5 + len(X['vitrines']); L = 3. * n; H = R + 3 * e; bo = lambda p0, p1, m, al=0.: a.boite(p0, p1, m, al, M)
    qd = lambda P, m, al=0.: a.quad([tuple(M @ Vector(x)) for x in P], m, al)
    for j in range(e):
        z = R + 3 * j; f, w = S[style[min(j, len(style) - 1)]] if j < len(style) else S[style[-1]]
        for i in range(n):
            al = float(g.random()); al = al if g.random() > .25 else al * .5; p(w, 3 * (i + 1), z); p(f, 3 * (i + 1), z, al)
            if g.random() < .10 and j < e - 1: bo((3 * i + 1.1, -.62, z + .55), (3 * i + 1.95, -.05, z + 1.05), FER)      # climatiseur
        if j in (0, e - 1) or style[-1] == 4: [p('cornice_standard_standard_01', 3 * (i + 1), z - .1) for i in range(n)]
    for i in range(n): p('crown_standard_standard_01', 3 * (i + 1), H - .05)
    for i in range(0, n + 1, max(2, n // 3)):
        [p('wall_pier_standard_01', min(max(3 * i, .15), L - .15), R + 3 * j) for j in range(e)]; p('crown_pier_pedestal_01', min(max(3 * i, .35), L - .35), H - .05)
    BE = mats.index(next(m for m in mats if 'plaster' in m.name)); qd([(0, 0, H + .7), (L, 0, H + .7), (L, dos, H + .7), (0, dos, H + .7)], BET)
    for x, s in ((0, 1), (L, -1)): qd([(x, dos, 0), (x, 0, 0), (x, 0, H + .7), (x, dos, H + .7)][::s], BE)      # pignons aveugles
    qd([(L, dos, 0), (0, dos, 0), (0, dos, H + .7), (L, dos, H + .7)], BE)
    i = 0
    while i < n:      # rez-de-chaussée
        w = min(n - i, int(g.integers(1, 4))); x0, x1 = 3. * i, 3. * (i + w); i += w; al = float(g.random()); al = .3 + .7 * al if -20 < (M @ Vector((x0, 0, 0))).x < 50 and g.random() < .85 else al; VIT = nb + 5 + int(g.integers(len(X['vitrines'])))
        if rdc == 'boutiques' and (w > 1 or g.random() < .5):
            bo((x0, -.14, 0), (x0 + .28, .4, R), BET); bo((x1 - .28, -.14, 0), (x1, .4, R), BET); bo((x0, -.10, 3.02), (x1, .3, R), BAN); bo((x0 - .02, -.26, R - .16), (x1 + .02, .02, R + .04), BET); bo((x0 + .28, -.04, 0), (x1 - .28, .16, .48), NOIR); qd([(x0 + .28, .05, .48), (x1 - .28, .05, .48), (x1 - .28, .05, 3.02), (x0 + .28, .05, 3.02)], GL); qd([(x0 + .1, 1.6, 0), (x1 - .1, 1.6, 0), (x1 - .1, 1.6, 3.2), (x0 + .1, 1.6, 3.2)], VIT, al); qd([(x0 + .1, .1, 3.1), (x1 - .1, .1, 3.1), (x1 - .1, 1.6, 3.1), (x0 + .1, 1.6, 3.1)], VIT, al); [qd([(x, .1, .4), (x, 1.6, .4), (x, 1.6, 3.1), (x, .1, 3.1)], VIT, al) for x in (x0 + .12, x1 - .12)]; qd([(x0, .1, .47), (x1, .1, .47), (x1, 1.6, .47), (x0, 1.6, .47)], NOIR)
            for x in np.arange(x0 + .28, x1 - .2, (x1 - x0 - .56) / max(2, round((x1 - x0) / 1.3))): bo((x - .03, -.02, .44), (x + .03, .10, 3.04), FER)
            bo((x0 + .28, -.02, 2.52), (x1 - .28, .09, 2.58), FER); t, c = ENSEIGNES[X['k'] % len(ENSEIGNES)]; X['k'] += 1
            if al > .22 and w > 1: texte(t, .42, c, 9., co, M @ Matrix.Translation(((x0 + x1) / 2, -.13, 3.46)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
            loin = (M @ Vector((x0, 0, 0))).x
            if al > .22 and -20 < loin < 75: garnir(bo, lambda P, r_, m, k=8: a.tube([tuple(M @ Vector(p_)) for p_ in P], r_, m, k), x0, x1, t, g, OBJ, OBJ + 1, NOIR, OBJ + 2)
            if g.random() < .45:      # store
                d = 1.15; qd([(x0 + .1, -.1, 3.05), (x1 - .1, -.1, 3.05), (x1 - .1, -d, 2.62), (x0 + .1, -d, 2.62)][::-1], BAN); qd([(x0 + .1, -d, 2.62), (x1 - .1, -d, 2.62), (x1 - .1, -d, 2.42), (x0 + .1, -d, 2.42)][::-1], BAN)
        else:      # entrée d'immeuble, ou mur et rideau de fer
            for k in range(w):
                if k == w // 2: p('wall_door_centered_large_01', x0 + 3 * (k + 1), .16); p('door_centered_large_01', x0 + 3 * (k + 1), .16, .9)
                else: p('wall_window_centered_large_02', x0 + 3 * (k + 1), .16); p('window_centered_large_02', x0 + 3 * (k + 1), .16, float(g.random()))
            [p('base_standard_01', x0 + 3 * (k + 1), 0) for k in range(w) if k != w // 2]; bo((x0, -.10, 3.10), (x1, .05, R), BET)
    # toit : édicules, réservoir, antennes, gaines
    for _ in range(3 + n // 3): x, y, w, d, h = g.uniform(1, L - 3), g.uniform(1, dos - 4), g.uniform(1, 3), g.uniform(1, 3), g.uniform(.8, 2.6); bo((x, y, H + .6), (min(x + w, L - .3), y + d, H + .7 + h), FER if h < 1.5 else BET)
    if g.random() < .5:
        x, y = g.uniform(3, L - 3), 4.; r = 1.5; c = lambda *q: tuple(M @ Vector(q)); a.tube([c(x, y, H + 3.4), c(x, y, H + 6.4)], [r, r], FER, 20); a.tube([c(x, y, H + 6.4), c(x, y, H + 7.6)], [r * 1.05, .05], FER, 20); [a.tube([c(x + u, y + v, H + .7), c(x + u * .9, y + v * .9, H + 3.5)], .07, FER, 6) for u in (-1.1, 1.1) for v in (-1.1, 1.1)]
    for _ in range(3): x, h = g.uniform(.5, L - .5), g.uniform(2, 5); c = M @ Vector((x, g.uniform(.6, 5), H + .7)); a.tube([c, c + Vector((0, 0, h))], .025, FER, 6); [a.tube([c + Vector((-.45, 0, h - .2 - .25 * k)), c + Vector((.45, 0, h - .2 - .25 * k))], .012, FER, 5) for k in range(3)]
    return a.objet(nom, T, co, couleur), H


def tour(tex, co, k, x, y, L, D, H, ech, g, lum=1.6, sombre=.35):
    """Tour de l'arrière-plan : façade de nuit photographiée, édicule et feu rouge au sommet."""
    m = bpy.data.materials.get('tour ' + k)
    if not m:
        m, nt, b = matiere('tour ' + k); q = Noeuds(nt); uv = q.n('ShaderNodeUVMap'); im = lambda s, gris: q.n('ShaderNodeTexImage', image=bpy.data.images.load(f'{tex}/{k}/{k}_2K-JPG_{s}.jpg', check_existing=True)); T = {}
        for s in ('Color', 'Emission', 'Roughness', 'NormalGL'): T[s] = im(s, s in ('Roughness', 'NormalGL')); q.li(uv.outputs[0], T[s].inputs[0]); T[s].image.colorspace_settings.name = 'Non-Color' if s in ('Roughness', 'NormalGL') else 'sRGB'
        q.li(q.mele(1., T['Color'].outputs[0], (sombre,) * 3 + (1,), 'MULTIPLY'), b.inputs['Base Color']); q.li(q.m('MULTIPLY', T['Roughness'].outputs[0], .7), b.inputs['Roughness']); q.li(T['Emission'].outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = lum; nm = q.n('ShaderNodeNormalMap'); q.li(T['NormalGL'].outputs[0], nm.inputs['Color']); q.li(nm.outputs[0], b.inputs['Normal']); m.cycles.emission_sampling = 'NONE'
    a = Amas(); u0, v0 = g.random(2); P = [(x - L / 2, y - D / 2), (x + L / 2, y - D / 2), (x + L / 2, y + D / 2), (x - L / 2, y + D / 2)]; s = u0
    for i in range(4): p, q_ = P[i], P[(i + 1) % 4]; l = math.dist(p, q_); a.quad([(*p, 0), (*q_, 0), (*q_, H), (*p, H)], 0, uv=((s, v0), (s + l / ech, v0), (s + l / ech, v0 + H / ech), (s, v0 + H / ech))); s += l / ech
    a.quad([(*p, H) for p in P], 1); r = g.uniform(.4, .7); a.boite((x - L * r / 2, y - D * r / 2, H), (x + L * r / 2, y + D * r / 2, H + g.uniform(3, 9)), 1); a.tube([(x, y, H), (x, y, H + 22)], [.35, .08], 1, 6); a.boite((x - .5, y - .5, H + 21), (x + .5, y + .5, H + 22), 2); return a.objet('Tour', [m, bpy.data.materials['beton ville'], bpy.data.materials['feu rouge']], co)


def joints(X, a, noir):
    """Joints des ouvrants posés sur la caisse lissée, rétroviseurs, poignées, bas de caisse, essuie-glaces."""
    from mathutils.bvhtree import BVHTree
    o = bpy.data.objects.new('tmp', X['berline']); bpy.context.scene.collection.objects.link(o); mo = o.modifiers.new('l', 'SUBSURF'); mo.levels = mo.render_levels = 2; dg = bpy.context.evaluated_depsgraph_get(); me = o.evaluated_get(dg).to_mesh(); T = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); o.evaluated_get(dg).to_mesh_clear(); bpy.data.objects.remove(o)
    def trait(P, d, l=.0045):
        Q = [T.ray_cast(Vector(p) - Vector(d) * 3, Vector(d)) for p in P]; Q = [(q[0] + q[1] * .0015) for q in Q if q[0]]
        if len(Q) > 1: a.tube([tuple(q) for q in Q], l, noir, 5)
    for s in (-1, 1):
        d = (0, -s, 0); L_ = lambda p, q, n=14: [tuple(np.array(p) + (np.array(q) - np.array(p)) * t) for t in np.linspace(0, 1, n)]
        for p, q in (((-.86, 0, .34), (-.80, 0, .92)), ((.16, 0, .32), (.12, 0, 1.36)), ((1.16, 0, .50), (1.24, 0, .92)), ((-.84, 0, .34), (.98, 0, .33)), ((.98, 0, .33), (1.16, 0, .50)), ((-.80, 0, .93), (1.40, 0, .965)), ((-2.0, 0, .56), (-1.78, 0, .60)), ((1.78, 0, .62), (2.1, 0, .60))): trait(L_(p, q, 24), d)
        for x in (-.10, .92):
            h = T.ray_cast(Vector((x, s * 3, .82)), Vector(d))[0]
            if h: a.boite((x - .09, min(h.y, h.y + s * .022), .81), (x + .09, max(h.y, h.y + s * .022), .835), 3)
        a.tube([(-.66, s * .84, .97), (-.68, s * .98, 1.0)], .018, noir, 6); a.tube([(-.75, s * 1.00, 1.03), (-.72, s * 1.00, 1.03), (-.62, s * 1.00, 1.03), (-.59, s * 1.00, 1.03)], [.03, .085, .085, .06], 3, 14); a.boite((-1.0, min(s * .80, s * .885), .20), (1.0, max(s * .80, s * .885), .285), noir)
    trait([(x, 0, 3) for x in (-.80, -.79)], (0, 0, -1))
    for y0 in (-.45, .08): trait([(-.80 + .05 * t, y0 + .5 * t, 3) for t in np.linspace(0, 1, 9)], (0, 0, -1), .007)
    for s in (-1, 1): trait([(x, s * (.70 - .03 * (x + .8)), 3) for x in np.linspace(-2.02, -.86, 14)], (0, 0, -1)); trait([(x, s * .60, 3) for x in np.linspace(1.68, 2.12, 8)], (0, 0, -1))
    a.boite((-2.268, -.40, .50), (-2.20, .40, .60), noir); a.boite((-2.24, -.72, .27), (-2.13, .72, .36), noir); a.boite((2.15, -.72, .27), (2.262, .72, .37), noir)


def berline(co, x, y, sens, couleur, X, feux='', g=None, haut=0.):
    """Voiture anonyme de second plan : caisse lissée, vitrage, roues, blocs optiques. sens +1 : elle regarde vers +X."""
    if 'berline' not in X:
        ST = [(-2.25, .66, .56, .60, .50), (-2.12, .80, .66, .70, .66), (-1.45, .885, .78, .86, .74), (-.78, .90, .88, .97, .74), (.02, .905, .92, 1.42 + haut, .60), (.95, .905, .94, 1.41 + haut, .59), (1.62, .90, .96, 1.06 + haut, .70), (2.08, .87, .93, 1.00, .68), (2.24, .74, .72, .78, .58)]; V, F, M = [], [], []
        for x_, w, zb, zr, wr in ST: V += [(x_, s * a_, z) for s, L_ in ((-1, ((0, .24), (w * .86, .24), (w * .98, .36), (w, (.36 + zb) / 2), (w * .985, zb), (wr, zr - .02))), (1, ((wr, zr - .02), (w * .985, zb), (w, (.36 + zb) / 2), (w * .98, .36), (w * .86, .24)))) for a_, z in L_]
        k = 11
        for i in range(len(ST) - 1):
            for j in range(k): F.append((i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j)); c = j in (4, 6) and 2 < i < 6 or j == 5 and i in (3, 5); M.append(1 if c else 0)
        F += [tuple(range(k))[::-1], tuple((len(ST) - 1) * k + j for j in range(k))]; M += [0, 0]; me = bpy.data.meshes.new('Berline'); me.from_pydata(V, [], F); me.polygons.foreach_set('material_index', M); me.polygons.foreach_set('use_smooth', [True] * len(F)); me.materials.append(X['laque']); me.materials.append(X['vitre auto']); X['berline'] = me; a = Amas()
        for x_ in (-1.38, 1.36):
            for s in (-1, 1): r = .32; a.tube([(x_, s * .70, r), (x_, s * .74, r), (x_, s * .90, r), (x_, s * .915, r)], [r - .05, r, r, r - .04], 0, 26); a.tube([(x_, s * .905, r), (x_, s * .918, r)], [.21, .20], 1, 20); a.tube([(x_, s * .917, r), (x_, s * .92, r)], [.2, .001], 1, 12)
        joints(X, a, 2); X['roues'] = a.objet('Roues', [X['pneu'], X['jante'], X['noir'], X['laque']], co).data; bpy.data.objects.remove(bpy.data.objects['Roues'])
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.pi if sens > 0 else 0., 4, 'Z'); o = bpy.data.objects.new('Berline', X['berline']); o.matrix_world = M; o.color = couleur; mo = o.modifiers.new('lisse', 'SUBSURF'); mo.levels = mo.render_levels = 2; co.objects.link(o); r = bpy.data.objects.new('Roues berline', X['roues']); r.matrix_world = M; r.color = couleur; co.objects.link(r)
    a = Amas(); [a.boite((-2.235, s * .60 - .16, .555), (-2.12, s * .60 + .13, .665), 0 if 'phares' in feux else 2, M=M) for s in (-1, 1)]; [a.boite((2.10, s * .66 - .15, .74), (2.255, s * .66 + .14, .86), 1 if 'arriere' in feux else 3, M=M) for s in (-1, 1)]; a.boite((-2.27, -.26, .40), (-2.2, .26, .51), 4, M=M); a.objet('Feux berline', [X['phare v'], X['feu ar'], X['optique'], X['rouge ar'], X['noir']], co)


def feu(co, x, y, sens, X, vert=False):
    """Feu tricolore sur potence au-dessus de la chaussée, tourné vers -X (sens = -1) ou +X."""
    a = Amas(); a.tube([(x, y, 0), (x, y, 5.6)], [.10, .075], 0, 12); s = -1 if y > 0 else 1; a.tube([(x, y, 5.45), (x, y + s * 1.5, 5.75), (x, y + s * 5.2, 5.85)], [.06, .055, .04], 0, 10)
    for yy, z in ((y + s * 5., 5.3), (y + s * .28, 3.0)):
        a.boite((x - .13, yy - .17, z - .55), (x + .13, yy + .17, z + .55), 0)
        for k, m in enumerate((1 if not vert else 3, 3, 2 if vert else 3)): zc = z + .34 - .34 * k; f = x + sens * .135; a.tube([(f, yy, zc), (f + sens * .012, yy, zc), (f + sens * .014, yy, zc)], [.115, .115, .001], m, 18); a.tube([(f, yy, zc), (f + sens * .2, yy, zc + .01)], [.135, .13], 0, 14)
    a.objet('Feu', [X['noir'], X['feu rouge'], X['feu vert'], X['optique']], co)


def arbre(co, g, X, k):
    """Arbre d'alignement nu, en hiver : branches ramifiées jusqu'aux rameaux."""
    a = Amas()
    def branche(p, d, l, r, n):
        N = 5; P = [p]; q = Vector(p); e = Vector(d).normalized()
        for _ in range(N): e = (e + Vector(g.normal(0, .13, 3)) + Vector((0, 0, .05))).normalized(); q = q + e * l / N; P.append(tuple(q))
        a.tube(P, np.linspace(r, r * .62, N + 1), 0, 10 if n > 3 else 6 if n > 1 else 4)
        if n:
            for i in range(3 if n > 1 else 4): t = g.uniform(.45, 1.) if i else 1.; j = min(int(t * N), N); v = Vector(g.normal(0, 1, 3)); v = (v - v.dot(e) * e).normalized(); branche(P[j], e * .8 + v * g.uniform(.5, .95) + Vector((0, 0, .18)), l * g.uniform(.58, .80), r * .58, n - 1)
    branche((0, 0, 0), (0, 0, 1), 3.0, .13, 5); o = a.objet(f'Arbre {k}', [X['ecorce']], co); return o.data


def trottoirs(tex, co, bord, X0=-90., X1=700.):
    """Bordure de granit et dalles mouillées ; au-delà, le sol des immeubles."""
    m, nt, b = matiere('trottoir'); q = Noeuds(nt); P = f'{tex}/concrete_pavement/'; c = q.mele(1., q.image(P + 'Diffuse.jpg', 2.4, False), (.42, .43, .46, 1), 'MULTIPLY'); q.li(c, b.inputs['Base Color']); fl = q.plage(q.bruit(.55, 5.), .47, .56); q.li(q.m('ADD', q.m('MULTIPLY', q.image(P + 'Rough.jpg', 2.4), q.m('SUBTRACT', .55, q.m('MULTIPLY', fl, .45))), .03), b.inputs['Roughness']); nm = q.n('ShaderNodeNormalMap'); q.li(q.m('SUBTRACT', 1., q.m('MULTIPLY', fl, .85)), nm.inputs['Strength']); q.li(q.image(P + 'nor_gl.jpg', 2.4), nm.inputs['Color']); q.li(nm.outputs[0], b.inputs['Normal'])
    a = Amas()
    for y, s in ((bord[0], -1), (bord[1], 1)):
        lo, hi = sorted((y + s * .30, y + s * 60.)); a.quad([(X0, lo, .15), (X1, lo, .15), (X1, hi, .15), (X0, hi, .15)], 0)
        for x in np.arange(X0, 130., 1.0): lo, hi = sorted((y, y + s * .30)); a.boite((x + .004, lo, -.2), (x + .996, hi, .155), 1)
        lo, hi = sorted((y, y + s * .30)); a.boite((130., lo, -.2), (X1, hi, .155), 1)
    a.objet('Trottoirs', [m, bpy.data.materials['beton ville']], co)


def monter(tex, co, bord, graine=11):
    """tex : dossier « ville » ; bord : limites de la chaussée. Rend le nombre d'objets posés."""
    g = np.random.default_rng(graine); X = dict(k=0); n0 = len(bpy.data.objects)
    X.update(fer=simple('fer ville', (.10, .105, .11), .42, .7), noir=simple('noir ville', (.018, .018, .02), .35), beton=simple('beton ville', (.17, .165, .16), .55), bandeau=simple('bandeau', (.035, .04, .045), .28, coat=.4), vitrines=[interieur(tex, k) for k in ('comfy_cafe', 'decor_shop', 'gear_store', 'reading_room', 'billiard_hall')], glace=glace(), objets=objets(), bois=simple('bois ville', (.16, .085, .040), .42), lampe=simple('lampe ville', (.5, .4, .3), .3, em=32., cem=(1., .74, .44)), ecorce=simple('ecorce', (.045, .036, .028), .55))
    X.update({'feu rouge': simple('feu rouge', (.05, 0, 0), .3, em=26., cem=(1., .03, .015)), 'feu vert': simple('feu vert', (0, .05, .02), .3, em=16., cem=(.04, 1., .42)), 'optique': simple('optique ville', (.10, .10, .11), .08, .3), 'phare v': simple('phare ville', (.5, .5, .5), .2, em=95., cem=(1., .90, .74)), 'feu ar': simple('feu arriere ville', (.2, .01, .01), .2, em=11., cem=(1., .03, .02)), 'rouge ar': simple('cabochon', (.16, .008, .008), .1), 'pneu': simple('pneu ville', (.012, .012, .012), .6), 'jante': simple('jante ville', (.13, .13, .135), .42, .7), 'vitre auto': simple('vitre auto', (.008, .010, .012), .04)})
    m, nt, b = matiere('laque ville'); q = Noeuds(nt); q.li(q.n('ShaderNodeObjectInfo').outputs['Color'], b.inputs['Base Color']); b.inputs['Metallic'].default_value = .55; b.inputs['Roughness'].default_value = .32; b.inputs['Coat Weight'].default_value = 1.; b.inputs['Coat Roughness'].default_value = .03; X['laque'] = m
    B, mats = lire_kit(tex); KF = ('hotel_room', 'combination_room', 'art_studio'); FEN = [interieur(tex, k, True) for k in KF]; IV = next(i for i, m in enumerate(mats) if 'glass' in m.name); [teinter(m) for i, m in enumerate(mats) if i != IV]; [m.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].__setattr__('default_value', .35) for m in mats if 'plaster' in m.name]; [m.node_tree.nodes['Principled BSDF'].inputs['Coat Roughness'].__setattr__('default_value', .25) for m in mats if 'plaster' in m.name]
    trottoirs(tex, co, bord); yg, yd = bord[0] - TROT, bord[1] + TROT
    COUL = [(.62, .50, .40, 1), (.50, .22, .15, 1), (.74, .68, .58, 1), (.34, .35, .38, 1), (.58, .34, .24, 1), (.48, .46, .42, 1), (.66, .56, .44, 1), (.30, .24, .22, 1)]; ST = ((1, 2, 2, 3), (5, 2), (4, 4), (3, 3, 1), (2, 4), (1, 1, 3))
    # côté +Y : front continu ; côté -Y : plus bas au loin, le soleil passe par-dessus
    def rang(droit, X0, fin, etages):
        x = X0; k = 0
        while x < fin:
            if 46. < x < 58.: x = 58.; continue      # rue transversale
            n = int(g.integers(4, 9)); e = etages(x); L = 3. * n; M = Matrix.Translation((x, yd, .15)) if droit else Matrix.Translation((x + L, yg, .15)) @ Matrix.Rotation(math.pi, 4, 'Z')
            if x < 46. < x + L: n = max(2, int((46. - x) // 3)); L = 3. * n; M = M if droit else Matrix.Translation((x + L, yg, .15)) @ Matrix.Rotation(math.pi, 4, 'Z')
            i = int(g.integers(len(COUL))); j = (k + (3 if droit else 0)) % len(ST); immeuble(B, mats[:IV] + [FEN[k % 3]] + mats[IV + 1:], X, co, f"Immeuble {'d' if droit else 'g'}{k}", n, e, M, ST[j], COUL[(k * 3 + (1 if droit else 4)) % len(COUL)], g); x += L; k += 1
    rang(True, -34., 190., lambda x: int(g.integers(5, 9))); rang(False, -34., 190., lambda x: int(g.integers(5, 8)) if x < 60 else int(g.integers(3, 5)))
    # tours : derrière les immeubles, au bout de l'avenue, et derrière la caméra pour les reflets
    F = ['Facade012', 'Facade013', 'Facade014', 'Facade015', 'Facade016', 'Facade017']
    for x, y, L, D, H, k in ((38, 47, 26, 24, 92, 0), (82, 44, 30, 26, 124, 3), (128, 52, 24, 30, 76, 1), (176, 46, 34, 26, 150, 4), (236, 34, 30, 26, 98, 2), (300, 30, 36, 30, 172, 0), (390, 44, 40, 30, 130, 3), (520, 40, 50, 40, 210, 4), (24, -52, 24, 22, 74, 5), (74, -58, 28, 26, 112, 2), (150, -78, 30, 28, 96, 3), (230, -92, 34, 30, 140, 0), (340, -120, 44, 36, 165, 1), (470, -150, 50, 40, 120, 4), (700, 70, 60, 50, 240, 5), (640, -200, 60, 50, 200, 2), (-58, 40, 30, 26, 90, 1), (-96, -36, 34, 28, 120, 4), (-130, 14, 40, 30, 150, 0), (-70, -46, 26, 24, 70, 3)): tour(tex, co, F[k], x, y, L, D, H, 42. if F[k] == 'Facade017' else 112., g)
    # rue transversale : murs du fond
    for y, s in ((yd + 40, 1), (yg - 40, -1)): M = Matrix.Translation((40., y, .15)) if s > 0 else Matrix.Translation((64., y, .15)) @ Matrix.Rotation(math.pi, 4, 'Z'); immeuble(B, mats[:IV] + [FEN[1]] + mats[IV + 1:], X, co, 'Fond de rue', 8, 6, M, ST[2], COUL[4 if s > 0 else 6], g)
    # enseignes verticales au-dessus du trottoir, qui se reflètent dans l'eau
    for t, x, d, z, c, f in (('HOTEL', 17.5, 1, 9.2, (1., .07, .035), 13.), ('CINEMA', 31., -1, 9.0, (1., .45, .12), 10.), ('BAR', 9.5, -1, 6.4, (.25, .62, 1.), 10.), ('GARAGE', 66., 1, 9.5, (.20, 1., .55), 9.)):
        y = (yd - .95) if d > 0 else (yg + .95); a = Amas(); h = .78 * len(t); a.boite((x - .12, y - .46, z - h / 2 - .25), (x + .12, y + .46, z + h / 2 + .25), 0); [a.boite((x - .04, min(y, y + d * .95), z + s * h * .4 - .04), (x + .04, max(y, y + d * .95), z + s * h * .4 + .04), 0) for s in (-1, 1)]; a.objet('Caisson', [X['noir']], co)
        for i, l in enumerate(t): texte(l, .58, c, f, co, Matrix.Translation((x - .135, y, z + h / 2 - .39 - .78 * i)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X'), .02)
        lampe(co, 'Lueur ' + t, (x - .9, y + (.55 if y < 0 else -.55), z + h / 2), c, 130., .5)
    # voitures garées et files arrêtées au feu
    T = [(.018, .020, .024, 1), (.16, .165, .17, 1), (.42, .42, .41, 1), (.012, .022, .06, 1), (.13, .010, .010, 1), (.30, .29, .26, 1), (.02, .035, .03, 1)]; ba = modeles(tex, 'covered_car');
    for y, xs in ((bord[1] - 1.15, (11.5, 17.6, 23.2, 29.4, 62., 68., 74.5, 81., 92., 98.)), (bord[0] + 1.15, (14., 20.2, 26.4, 33., 39., 64., 70.6, 77., 88., 95.))):
        for i, x in enumerate(xs):
            if i in ((0, 6) if y > 0 else (1, 6)): continue
            berline(co, x + g.normal(0, .15), y + g.normal(0, .06), 1 if y > 0 else -1, T[int(g.integers(len(T)))], X, '', g)
        for i in ((0, 6) if y > 0 else (1, 6)):
            for me, w, n in ba: o = bpy.data.objects.new(n, me); o.matrix_world = Matrix.Translation((xs[i], y, 0)) @ Matrix.Rotation(math.pi / 2 + g.normal(0, .02), 4, 'Z') @ w; co.objects.link(o)
    for x, y, s, f in ((64., 0., -1, 'phares'), (71., -.1, -1, 'phares'), (80., .1, -1, 'phares'), (66., -3.9, -1, 'phares'), (75., -4., -1, 'phares'), (90., -3.9, -1, 'phares'), (104., 0., -1, 'phares'), (62., 4.1, 1, 'arriere'), (69., 4.2, 1, 'arriere'), (84., 4., 1, 'arriere'), (110., 4.1, 1, 'arriere'), (130., 0., -1, 'phares'), (150., 4., 1, 'arriere')): berline(co, x, y, s, T[int(g.integers(len(T)))], X, f, g)
    feu(co, 45., yd - TROT + .7, 1, X); feu(co, 59.5, yg + TROT - .7, 1, X); feu(co, 44.5, yg + TROT - .7, -1, X, True); feu(co, 13.2, yd - TROT + .7, -1, X)
    # arbres d'alignement et mobilier
    AR = [arbre(co, np.random.default_rng(k + 3), X, k) for k in range(3)]; [bpy.data.objects.remove(o) for o in [o for o in co.objects if o.name.startswith('Arbre')]]
    for y in (bord[0] - 1.35, bord[1] + 1.35):
        for i, x in enumerate(np.arange(8.5 if y > 0 else 5.5, 180., 12.4)):
            if 44 < x < 60: continue
            o = bpy.data.objects.new('Arbre', AR[int(g.integers(3))]); o.location = (x + g.normal(0, .4), y, .12); o.rotation_euler = (0, 0, g.uniform(0, 6.28)); o.scale = (g.uniform(.85, 1.15),) * 3; co.objects.link(o)
    for k, L in (('fire_hydrant', ((3.9, 1, 1.05, 0), (24.5, -1, 1.05, 0))), ('utility_box_02', ((6.9, 1, 3.9, 0), (12.5, -1, 3.9, math.pi))), ('metal_trash_can', ((9.8, 1, .9, .4), (3.2, -1, 1.0, .2), (16.3, -1, .9, 1.))), ('modular_street_seating', ()), ('korean_public_payphone_01', ()), ('trashbag', ((9.2, 1, 1.3, .3), (9.5, 1, .95, 2.), (3.8, -1, 1.2, 1.), (15.7, -1, 1.2, .8)))):
        if L: m_ = modeles(tex, k)
        for x, s, d, r in L:
            for me, w, n in (m_ if k != 'modular_street_seating' else m_[:1]): o = bpy.data.objects.new(n, me); o.matrix_world = Matrix.Translation((x, (bord[1] if s > 0 else bord[0]) + s * d, .15)) @ Matrix.Rotation(r, 4, 'Z') @ w; co.objects.link(o)
    esc = {n.replace('modular_fire_escape_', ''): (me, w) for me, w, n in modeles(tex, 'modular_fire_escape')}      # escaliers de secours sur deux façades
    for x, s in ((26., 1), (8., -1), (74., 1)):
        for j in range(4):
            for n in ('platform_middle', 'railing_middle', 'stairs'):
                me, w = esc[n]; o = bpy.data.objects.new(n, me); w0 = A(w).copy(); w0[:3, 3] = 0; o.matrix_world = Matrix.Translation((x, (yd - .85) if s > 0 else (yg + .85), 4.75 + 3 * j)) @ Matrix.Rotation(0 if s > 0 else math.pi, 4, 'Z') @ Matrix.Translation((0, 0, {'stairs': 1.6, 'railing_middle': .72, 'platform_middle': 0.}[n])) @ Matrix(w0.tolist()); co.objects.link(o)
    print('ville :', len(bpy.data.objects) - n0, 'objets', flush=True); return X


def lampe(co, nom, p, coul, w, r=.3):
    """Lueur d'une enseigne sur sa façade et sur le trottoir."""
    l = bpy.data.lights.new(nom, 'POINT'); l.shadow_soft_size = r; l.energy = w; l.color = coul[:3]; o = bpy.data.objects.new(nom, l); o.location = p; o.visible_camera = False; co.objects.link(o)


def projecteurs(co, k=1., x=0., cible=None):
    """Éclairage de tournage, invisible à l'image : une grande boîte froide côté caméra pour lire les volumes, deux contres hauts, l'un sodium, l'autre bleu, pour détacher la silhouette des façades."""
    for nom, p, but, cote, coul, w in (('Boîte froide', (-8.5, -8.5, 9.5), (0, 0, 2.6), 5., (.80, .90, 1.), 2300.), ('Contre sodium', (9.5, 8.5, 9.6), (0, 0, 3.0), 1.4, (1., .56, .24), 2600.), ('Contre bleu', (9., -8.5, 10.5), (0, 0, 3.2), 1.4, (.45, .72, 1.), 2200.), ('Débouchage', (-7., 9.5, 6.), (0, 0, 2.2), 4., (1., .74, .50), 420.)):
        l = bpy.data.lights.new(nom, 'AREA'); l.shape = 'DISK'; l.size = cote; l.energy = w * k; l.color = coul; o = bpy.data.objects.new(nom, l); o.location = (p[0] + x, p[1], p[2]); o.rotation_euler = (Vector(but) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; co.objects.link(o)
        if cible: o.light_linking.receiver_collection = cible
