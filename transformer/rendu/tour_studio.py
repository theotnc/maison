"""Le robot en studio clair, pour bien le voir : plateau tournant et images fixes (Cycles).

    python tour_studio.py robot.blend dossier LxH echantillons [--images=n] [--angles=30,150] [--pas=1] [--vue=entier|buste|jambes] [--pose=551] [--seuil=.03] [--hdr=studio.hdr] [--duree=secondes]

Le robot ne bouge pas : la caméra, les lampes et les reflets tournent ensemble autour de lui. À l'écran c'est un plateau tournant, et Cycles garde ses arbres de rayons d'une image à l'autre. Sort des film_XXXX.exr, à débruiter par debruite.py --suite."""
import bpy, math, os, sys, time
from mathutils import Matrix, Vector
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from studio_blender import reglages
opt = dict(a[2:].split('=') for a in sys.argv[1:] if a.startswith('--')); blend, D, cote, ech = [a for a in sys.argv[1:] if not a.startswith('--')]; os.makedirs(D, exist_ok=True); t0 = time.time(); DUREE = float(opt.get('duree', 1e9))
N_ = int(opt.get('images', 144)); L = [(i, 360. * i / N_) for i in range(0, N_, int(opt.get('pas', 1)))] if 'angles' not in opt else [(int(float(a)), float(a)) for a in opt['angles'].split(',')]
bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.context.scene; sc.frame_set(int(opt.get('pose', 551))); bpy.context.view_layer.update()
for o in [o for o in bpy.data.objects if o.type == 'LIGHT']: bpy.data.objects.remove(o)
# cadre : hauteur du centre visé, focale, distance
Z, FOC, DIST, EL = {'entier': (2.47, 85, 16.6, 2.5), 'buste': (3.75, 85, 7.2, -4.), 'jambes': (1.25, 85, 7.4, 5.)}[opt.get('vue', 'entier')]
sq = bpy.data.objects['Squelette']; M = sq.matrix_world @ sq.pose.bones['tete'].matrix @ sq.data.bones['tete'].matrix_local.inverted(); c = Vector(((M @ Vector((0, 0, 4.4))).x, 0, Z)); pivot = bpy.data.objects.new('Tour', None); sc.collection.objects.link(pivot); pivot.location = (c.x, 0, 0)


def fond(nt):
    """Fond de studio gris clair, un peu plus lumineux derrière le robot ; calé sur l'image."""
    N, li = nt.nodes.new, nt.links.new; tc, m, le, ra = N('ShaderNodeTexCoord'), N('ShaderNodeMapping'), N('ShaderNodeVectorMath'), N('ShaderNodeValToRGB'); m.inputs['Location'].default_value = (-.5, -.56, 0); li(tc.outputs['Window'], m.inputs[0]); le.operation = 'LENGTH'; li(m.outputs[0], le.inputs[0]); li(le.outputs['Value'], ra.inputs[0]); c_ = ra.color_ramp; c_.interpolation = 'EASE'; c_.elements[0].color = (.30, .315, .335, 1); c_.elements[1].color = (.060, .064, .072, 1); c_.elements[1].position = .80; return ra.outputs[0]


# sol : gris satiné sous les pieds, qui se fond dans le décor
nt = (bpy.data.materials.get('sol') or bpy.data.materials.new('sol')).node_tree; N, li = nt.nodes.new, nt.links.new; b = nt.nodes['Principled BSDF']
for x in [l for l in nt.links if l.to_node == b]: nt.links.remove(x)
b.inputs['Base Color'].default_value = (.115, .12, .128, 1); b.inputs['Roughness'].default_value = .34; b.inputs['Specular IOR Level'].default_value = .4; so = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
gp, v, f, lp, no, em, mi = N('ShaderNodeNewGeometry'), N('ShaderNodeVectorMath'), N('ShaderNodeMapRange'), N('ShaderNodeLightPath'), N('ShaderNodeMath'), N('ShaderNodeEmission'), N('ShaderNodeMixShader'); v.operation = 'DISTANCE'; v.inputs[1].default_value = (c.x, 0, 0); li(gp.outputs['Position'], v.inputs[0]); f.interpolation_type = 'SMOOTHERSTEP'; f.inputs['From Min'].default_value, f.inputs['From Max'].default_value = 1.8, 8.; li(v.outputs['Value'], f.inputs['Value']); no.operation = 'MULTIPLY'; li(f.outputs[0], no.inputs[0]); li(lp.outputs['Is Camera Ray'], no.inputs[1]); li(fond(nt), em.inputs['Color']); li(no.outputs[0], mi.inputs[0]); li(b.outputs[0], mi.inputs[1]); li(em.outputs[0], mi.inputs[2]); li(mi.outputs[0], so.inputs['Surface'])


def boite(nom, az, el, r, lx, ly, e, col=(1, 1, 1)):
    """Boîte à lumière, à l'angle az de la caméra (positif : à droite de l'image)."""
    a, h = math.radians(az), math.radians(el); q = Vector((-math.cos(a) * math.cos(h) * r, math.sin(a) * math.cos(h) * r, 2.4 + math.sin(h) * r)); l = bpy.data.lights.new(nom, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = lx, ly; l.energy = e; l.color = col; o = bpy.data.objects.new(nom, l); sc.collection.objects.link(o); o.parent = pivot; o.location = q; o.rotation_euler = (Vector((0, 0, 2.4)) - q).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False


boite('Clé', -50, 36, 8.6, 3.0, 4.2, 1200, (1., .955, .90)); boite('Débouchage', 62, 6, 9.5, 2.2, 6.5, 170, (.88, .94, 1.)); boite('Bande gauche', -124, 12, 8.4, .8, 6.5, 850, (.86, .93, 1.)); boite('Bande droite', 128, 16, 8.4, .8, 6.5, 950, (1., .93, .84)); boite('Contre-jour', 176, 44, 9., 5.0, 1.6, 620); boite('Plafond', 0, 86, 7.4, 4.0, 3.0, 230)
w = sc.world; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N, li = nt.nodes.new, nt.links.new; so, mx, lp, b1, b2 = N('ShaderNodeOutputWorld'), N('ShaderNodeMixShader'), N('ShaderNodeLightPath'), N('ShaderNodeBackground'), N('ShaderNodeBackground'); li(lp.outputs['Is Camera Ray'], mx.inputs[0]); li(b1.outputs[0], mx.inputs[1]); li(b2.outputs[0], mx.inputs[2]); li(mx.outputs[0], so.inputs[0]); mp = None
if 'hdr' in opt: e = N('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(opt['hdr']); tc, mp = N('ShaderNodeTexCoord'), N('ShaderNodeMapping'); li(tc.outputs['Generated'], mp.inputs[0]); li(mp.outputs[0], e.inputs[0]); li(e.outputs[0], b1.inputs[0])
else: b1.inputs[0].default_value = (.42, .44, .47, 1)
b1.inputs[1].default_value = .16; li(fond(nt), b2.inputs[0])
ca = bpy.data.cameras.new('Tour'); o = bpy.data.objects.new('Camera du tour', ca); sc.collection.objects.link(o); o.parent = pivot; h = math.radians(EL); q = Vector((-math.cos(h) * DIST, 0, Z + math.sin(h) * DIST)); o.location = q; o.rotation_euler = (Vector((0, 0, Z)) - q).to_track_quat('-Z', 'Y').to_euler(); ca.lens = FOC; ca.sensor_fit = 'VERTICAL'; ca.sensor_height = 36; ca.clip_start = .05; ca.dof.use_dof = False; sc.camera = o
for m in sc.timeline_markers: m.camera = None
for n, x in (('oeil', 1.6), ('pupille', 7.)):
    m = bpy.data.materials.get(n)
    if m: b = m.node_tree.nodes['Principled BSDF']; [m.node_tree.links.remove(l) for l in list(b.inputs['Emission Strength'].links)]; m.node_tree.animation_data_clear(); b.inputs['Emission Strength'].default_value = x
r, cy = reglages(int(ech), float(opt.get('seuil', .03)), 4, True); cy.max_bounces, cy.glossy_bounces, cy.diffuse_bounces = 6, 5, 3; cy.adaptive_min_samples = 8; r.resolution_x, r.resolution_y = (int(x) for x in cote.split('x')); r.resolution_percentage = 100; r.use_persistent_data = True; r.use_motion_blur = False; print('prêt', round(time.time() - t0), 's', flush=True)
for i, a in L:
    f = f'{D}/film_{i:04d}'
    if os.path.exists(f'{D}/net_{i:04d}.exr') or os.path.exists(f + '.exr'): continue
    if time.time() - t0 > DUREE: print('pause', flush=True); sys.exit(3)
    t = time.time(); pivot.rotation_euler.z = math.radians(a)
    if mp: mp.inputs['Rotation'].default_value = (0, 0, math.radians(110 - a))
    cy.seed = i; r.filepath = f + '.tmp.exr'; bpy.ops.render.render(write_still=True); os.rename(f + '.tmp.exr', f + '.exr'); print('image', i, round(time.time() - t, 1), 's', flush=True)
open(D + '/fini', 'w').close()
