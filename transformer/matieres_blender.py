"""Matières usées pour Blender (Cycles et EEVEE) : un seul groupe de nœuds, « Usure », partagé par toutes les matières du robot.

Métal brossé, taches, arêtes mises à nu, rayures, crasse dans les creux, et par-dessus de vraies cartes d'imperfections projetées en boîte
(aucun dépliage UV) : micro-rayures, traces de chiffon et coulures (textures/imperfections_a.jpg), voile de saleté, gouttes séchées et éraflures
(textures/imperfections_b.jpg). Elles jouent d'abord sur la rugosité : celle du métal et, sur la carrosserie, celle du vernis, qui fait le reflet.
L'attribut « patine » du maillage donne le creux (R, 1 = dégagé), l'arête (V, 1 = sur un chanfrein) et la proximité du sol (B, 1 = au ras de la route)."""
import os

CRASSE = (.036, .028, .021, 1); POUSSIERE = (.27, .195, .125, 1); ICI = os.path.dirname(os.path.abspath(__file__))


def _outils(nt):
    def nd(t, x, y, **z):
        n = nt.nodes.new(t); n.location = (x, y)
        for a, w in z.items(): setattr(n, a, w)
        return n
    def li(a, b): nt.links.new(a, b)
    def fixe(n, **k):
        for a, w in k.items(): n.inputs[a.replace('_', ' ')].default_value = w
        return n
    def math(op, a, b=None, x=0, y=0, borne=False):
        n = nd('ShaderNodeMath', x, y, operation=op, use_clamp=borne)
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: li(v, n.inputs[i])
        return n.outputs[0]
    def plage(v, a, b, c=0., d=1., x=0, y=0):
        n = nd('ShaderNodeMapRange', x, y); li(v, n.inputs['Value'])
        for k, w in (('From Min', a), ('From Max', b), ('To Min', c), ('To Max', d)): n.inputs[k].default_value = w
        return n.outputs[0]
    def mele(f, a, b, x=0, y=0, mode='MIX'):
        n = nd('ShaderNodeMix', x, y, data_type='RGBA', blend_type=mode); e = [s for s in n.inputs if s.type == 'RGBA']
        for s, v in ((n.inputs[0], f), (e[0], a), (e[1], b)):
            if isinstance(v, (int, float, tuple)): s.default_value = v
            else: li(v, s)
        return next(s for s in n.outputs if s.type == 'RGBA')
    def melf(f, a, b, x=0, y=0):
        n = nd('ShaderNodeMix', x, y, data_type='FLOAT'); e = [s for s in n.inputs if s.type == 'VALUE']
        for s, v in ((e[0], f), (e[1], a), (e[2], b)):
            if isinstance(v, (int, float)): s.default_value = v
            else: li(v, s)
        return next(s for s in n.outputs if s.type == 'VALUE')
    return nd, li, fixe, math, plage, mele, melf


def groupe(bpy):
    """Couleur, rugosité et métal d'origine -> les mêmes, usés, avec un relief fin."""
    g = bpy.data.node_groups.get('Usure')
    if g: return g
    g = bpy.data.node_groups.new('Usure', 'ShaderNodeTree'); I = g.interface
    for n, t, v in (('Couleur', 'NodeSocketColor', (.5, .5, .5, 1)), ('Rugosité', 'NodeSocketFloat', .4), ('Métal', 'NodeSocketFloat', 1.), ('Métal à nu', 'NodeSocketColor', (.6, .6, .6, 1)), ('Usure des arêtes', 'NodeSocketFloat', 0.), ('Brossage', 'NodeSocketFloat', 0.), ('Crasse', 'NodeSocketFloat', 1.), ('Vernis', 'NodeSocketFloat', .03), ('Traces', 'NodeSocketFloat', 1.), ('Poussière', 'NodeSocketFloat', 1.)):
        s = I.new_socket(n, in_out='INPUT', socket_type=t); s.default_value = v
    for n, t in (('Couleur', 'NodeSocketColor'), ('Rugosité', 'NodeSocketFloat'), ('Métal', 'NodeSocketFloat'), ('Relief', 'NodeSocketVector'), ('Vernis', 'NodeSocketFloat'), ('Couverture', 'NodeSocketFloat'), ('Relief du vernis', 'NodeSocketVector')): I.new_socket(n, in_out='OUTPUT', socket_type=t)
    nd, li, fixe, math, plage, mele, melf = _outils(g); E = nd('NodeGroupInput', -1900, 0).outputs; S = nd('NodeGroupOutput', 900, 0).inputs
    # repère de la pièce, décalé au hasard pour que deux pièces voisines n'aient pas les mêmes taches
    tc = nd('ShaderNodeTexCoord', -1900, -500); inf = nd('ShaderNodeObjectInfo', -1900, -760); de = nd('ShaderNodeVectorMath', -1700, -500, operation='ADD'); li(tc.outputs['Object'], de.inputs[0]); li(math('MULTIPLY', inf.outputs['Random'], 40., -1800, -760), de.inputs[1]); P = de.outputs[0]
    def bruit(ech, detail, x, y, tour=(0, 0, 0), rug=.6):
        m = nd('ShaderNodeMapping', x, y); li(P, m.inputs['Vector']); m.inputs['Rotation'].default_value = tour; m.inputs['Scale'].default_value = ech
        n = nd('ShaderNodeTexNoise', x + 180, y); fixe(n, Scale=1., Detail=detail, Roughness=rug); li(m.outputs[0], n.inputs['Vector']); return n.outputs[0]
    brosse = bruit((22, 22, 1500), 2., -1450, -100); tache = bruit((7, 7, 7), 8., -1450, -400); grain = bruit((70, 70, 70), 5., -1450, -700); raie = bruit((14, 14, 520), 1., -1450, -1000, (.62, .4, .2)); raie2 = bruit((420, 16, 16), 1., -1450, -1300, (.3, .9, .5)); zone = bruit((3.5, 3.5, 3.5), 3., -1450, -1600)
    at = nd('ShaderNodeAttribute', -1450, 300, attribute_name='patine'); sp = nd('ShaderNodeSeparateColor', -1270, 300); li(at.outputs['Color'], sp.inputs[0]); creux, arete, bas = sp.outputs[0], sp.outputs[1], sp.outputs[2]
    # cartes d'imperfections, projetées en boîte dans le repère de la pièce
    def carte(nom, taille, y):
        m = nd('ShaderNodeVectorMath', -1450, y, operation='SCALE'); li(P, m.inputs[0]); m.inputs['Scale'].default_value = 1 / taille; t = nd('ShaderNodeTexImage', -1270, y, projection='BOX', projection_blend=.25)
        im = bpy.data.images.get(nom) or bpy.data.images.load(f'{ICI}/textures/{nom}'); im.colorspace_settings.name = 'Non-Color'; t.image = im; li(m.outputs[0], t.inputs['Vector']); q = nd('ShaderNodeSeparateColor', -1000, y); li(t.outputs['Color'], q.inputs[0]); return q.outputs
    ray, trace, coul = carte('imperfections_a.jpg', .62, 900); nuage, goutte, erafl = carte('imperfections_b.jpg', .85, 1200); T = E['Traces']
    nz = nd('ShaderNodeSeparateXYZ', -1000, 1500); li(tc.outputs['Normal'], nz.inputs[0]); dessus = plage(nz.outputs[2], .25, .95, x=-820, y=1500); pres = math('POWER', bas, 1.6, -820, 1650)
    voile_p = math('MULTIPLY', math('ADD', math('MULTIPLY', dessus, .34, -640, 1500), math('MULTIPLY', pres, .60, -640, 1650), -460, 1500), plage(nuage, .15, .85, .25, 1.15, x=-640, y=1350), -280, 1500)
    boue = math('MULTIPLY', math('MULTIPLY', pres, plage(goutte, .18, .55, x=-640, y=1800), -460, 1800), .75, -280, 1800); pous = math('MULTIPLY', math('MAXIMUM', math('ADD', voile_p, math('MULTIPLY', math('MULTIPLY', coul, coul, -460, 1950), math('ADD', .10, pres, -460, 2050), -280, 1950), -100, 1500), boue, 80, 1600), E['Poussière'], 260, 1600, True)
    # masques
    rayures = math('MULTIPLY', math('MAXIMUM', plage(raie, .705, .735, x=-1000, y=-1000), plage(raie2, .715, .745, x=-1000, y=-1300), -820, -1100), plage(zone, .46, .60, x=-1000, y=-1600), -640, -1100)
    nu = math('MULTIPLY', math('MAXIMUM', math('MULTIPLY', arete, plage(grain, .40, .58, x=-1000, y=-700), -820, -600), math('MULTIPLY', rayures, .55, -640, -900), -460, -700), E['Usure des arêtes'], -280, -700, True)
    sale = math('MULTIPLY', math('MULTIPLY', math('POWER', math('SUBTRACT', 1., creux, -1000, 200, True), 1.15, -820, 200), plage(tache, .30, .62, .25, 1., x=-1000, y=0), -640, 100), E['Crasse'], -460, 100, True)
    voile = math('MULTIPLY', plage(tache, .52, .74, 0., .16, x=-1000, y=-220), E['Crasse'], -460, -120); sale = math('MAXIMUM', math('MULTIPLY', sale, .82, -280, 100), voile, -100, 60)
    # couleur, rugosité, métal
    ton = plage(tache, .28, .72, .80, 1.10, x=-820, y=460); gris = nd('ShaderNodeCombineColor', -640, 460); [li(ton, gris.inputs[i]) for i in range(3)]
    c = mele(1., E['Couleur'], gris.outputs[0], -460, 460, 'MULTIPLY'); c = mele(nu, c, E['Métal à nu'], -60, 460); li(mele(math('MULTIPLY', pous, .80, 140, 700), mele(sale, c, CRASSE, 140, 460), POUSSIERE, 320, 460), S['Couleur'])
    r = math('ADD', E['Rugosité'], math('MULTIPLY', math('MULTIPLY', math('SUBTRACT', brosse, .5, -1000, -100), .46, -820, -100), E['Brossage'], -640, -100), -460, 260); r = math('ADD', r, math('MULTIPLY', math('SUBTRACT', tache, .5, -820, -300), math('MULTIPLY', E['Crasse'], 1.1, -820, -380, True), -640, -300), -280, 260, True)
    v = math('ADD', math('ADD', math('MULTIPLY', math('SUBTRACT', trace, .22, -820, 900), .55, -640, 900), math('MULTIPLY', math('SUBTRACT', nuage, .5, -820, 1200), .44, -640, 1200), -460, 1000), math('ADD', math('MULTIPLY', erafl, .34, -820, 1300), math('ADD', math('MULTIPLY', ray, .30, -820, 1000), math('MULTIPLY', goutte, .22, -820, 1100), -640, 1050), -640, 1300), -280, 1000)      # cartes -> écart de rugosité du métal
    r = melf(nu, r, .27, -60, 260); r = math('ADD', r, math('MULTIPLY', v, T, -100, 1000), 40, 260, True); r = melf(sale, r, .88, 140, 260); r = melf(pous, r, .86, 230, 260); li(math('MAXIMUM', r, .05, 320, 260), S['Rugosité'])
    w = math('ADD', math('ADD', math('MULTIPLY', math('POWER', trace, 1.4, -820, 2200), .26, -640, 2200), math('MULTIPLY', math('POWER', nuage, 2., -820, 2300), .13, -640, 2300), -460, 2200), math('ADD', math('MULTIPLY', goutte, .22, -640, 2400), math('ADD', math('MULTIPLY', ray, .30, -640, 2500), math('MULTIPLY', erafl, .16, -640, 2600), -460, 2500), -280, 2400), -100, 2200)      # cartes -> rugosité du vernis
    li(math('MINIMUM', math('ADD', math('ADD', E['Vernis'], math('MULTIPLY', w, T, 80, 2200), 260, 2200), math('MULTIPLY', pous, .55, 260, 2300), 440, 2200), .8, 600, 2200), S['Vernis']); li(math('SUBTRACT', 1., math('MULTIPLY', pous, .75, 440, 2350), 600, 2350), S['Couverture'])
    bv = nd('ShaderNodeBump', 600, 2500); fixe(bv, Strength=.10, Distance=.0004); li(math('SUBTRACT', math('MULTIPLY', grain, .10, 260, 2600), math('MULTIPLY', math('MULTIPLY', ray, T, 80, 2700), .9, 260, 2700), 440, 2600), bv.inputs['Height']); li(bv.outputs[0], S['Relief du vernis'])
    li(melf(sale, melf(nu, E['Métal'], 1., -60, 100), 0., 140, 100), S['Métal'])
    h = math('ADD', math('MULTIPLY', math('MULTIPLY', brosse, E['Brossage'], -100, -300), .55, 80, -300), math('MULTIPLY', grain, .22, 80, -450), 260, -300); h = math('SUBTRACT', h, math('ADD', math('MULTIPLY', rayures, .8, 80, -600), math('MULTIPLY', math('MULTIPLY', ray, T, -100, -750), .9, 80, -750), 260, -600), 420, -300); h = math('ADD', h, math('MULTIPLY', math('MULTIPLY', goutte, bas, 80, -900), 1.2, 260, -900), 500, -400)
    b = nd('ShaderNodeBump', 600, -300); fixe(b, Strength=.16, Distance=.0006); li(h, b.inputs['Height']); li(b.outputs[0], S['Relief']); return g


BROSSE = dict(alu_robot=1., acier_robot=1., titane=.9, bronze=.9, dore=.9, blindage=.6, carrosse=.35, fonte_robot=.4, alu_brut=.6, alu=.6, tole_alu=.6, acier=.6, acier_brut=.6)
PROPRE = dict(peinture=.14, peinture_noire=.18, peinture_int=.3, carrosse=.55, miroir=.2, chrome=.3, reflecteur=.2, dore=.6, vitre_noire=.03, blanc_plaque=.3, jaune_plaque=.3)      # la carrosserie reste noire et vernie
TRACES = dict(vitre_noire=.45, miroir=.25, chrome=.6, reflecteur=.2, dore=.8, blanc_plaque=.8, jaune_plaque=.8); POUDRE = dict(peinture=.34, peinture_noire=.45, vitre_noire=.26, miroir=.15, chrome=.5, carrosse=.55, blanc_plaque=.7, jaune_plaque=.7, reflecteur=.2, pneu=1.)      # cartes d'imperfections, poussière de la route


def brancher(bpy, nt, k, c, r, me, us, vernis=0.):
    """Relie le groupe « Usure » au Principled BSDF de la matière k. us : clarté du métal mis à nu (0 : pas d'usure)."""
    b = nt.nodes['Principled BSDF']; n = nt.nodes.new('ShaderNodeGroup'); n.node_tree = groupe(bpy); n.location = (-320, 200); e = n.inputs; u = us ** 2.2 if us else .5
    e['Couleur'].default_value = (*c, 1); e['Rugosité'].default_value = r; e['Métal'].default_value = me; e['Métal à nu'].default_value = (u, u * .985, u * .96, 1); e['Usure des arêtes'].default_value = .85 if us else 0.; e['Brossage'].default_value = BROSSE.get(k, 0.); e['Crasse'].default_value = PROPRE.get(k, .85); e['Vernis'].default_value = .028; e['Traces'].default_value = TRACES.get(k, 1.); e['Poussière'].default_value = POUDRE.get(k, .55)
    for a, s in (('Couleur', 'Base Color'), ('Rugosité', 'Roughness'), ('Métal', 'Metallic'), ('Relief', 'Normal')):
        if s == 'Normal' and k == 'vitre_noire': continue      # un verre reste plan
        nt.links.new(n.outputs[a], b.inputs[s])
    if vernis:
        q = nt.nodes.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; q.location = (-60, -300); q.inputs[1].default_value = vernis if k != 'vitre_noire' else .3; nt.links.new(n.outputs['Couverture'], q.inputs[0]); nt.links.new(q.outputs[0], b.inputs['Coat Weight']); nt.links.new(n.outputs['Vernis'], b.inputs['Coat Roughness'])
        if k != 'vitre_noire': nt.links.new(n.outputs['Relief du vernis'], b.inputs['Coat Normal'])
    if BROSSE.get(k, 0) > .5: b.inputs['Anisotropic'].default_value = .4
    if k in ('peinture', 'peinture_noire', 'peinture_int'): b.inputs['Specular IOR Level'].default_value = .10      # sous le vernis, un noir profond
    if k == 'vitre_noire': b.inputs['Specular IOR Level'].default_value = .2     # verre teinté : le projecteur ne le blanchit pas
