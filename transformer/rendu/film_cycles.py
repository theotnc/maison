"""Le film en lancer de rayons (Cycles), image par image ; reprend là où il s'est arrêté.

    python film_cycles.py film.blend dossier cote|LxH echantillons [--hdr=studio.hdr | --decor=1 (décor déjà dans le fichier) --ouverture=2.8] [--images=0,2,4…|--pas=2] [--prises=gp_roue.json,gp_phare.json… : gros plans, un sous-dossier chacun, avec --flou=.5] [--fils=4] [--flou=.35] [--fin=1]

Le fichier vient de exporter_robot_blend.py --film=… : caméra, yeux et phares y sont. Chaque image sort en EXR ; developpe.py la débruite et la tire."""
import bpy, os, sys, time
from mathutils import Matrix, Vector
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from studio_blender import studio, reglages
opt = dict(a[2:].split('=') for a in sys.argv[1:] if a.startswith('--')); blend, D, cote, ech = [a for a in sys.argv[1:] if not a.startswith('--')]; os.makedirs(D, exist_ok=True); t0 = time.time(); DUREE = float(opt.get('duree', 1e9))      # --duree=3600 : s'arrête proprement entre deux images ; relancer la même commande pour continuer
bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.context.scene; print('ouvert', round(time.time() - t0), 's', flush=True)
decor = opt.get('decor') in ('1', '2'); cle = opt.get('decor') == '2'      # 2 : film « après l'orage », mise au point et ouverture animées dans le fichier
if not decor: studio(Vector((.9, 0, 2.1)), True, opt.get('hdr'), sol=(.4, 7.2))
r, cy = reglages(int(ech), float(opt.get('seuil', .04)), int(opt.get('fils', 4)), True); r.resolution_x, r.resolution_y = (int(x) for x in (cote.split('x') if 'x' in cote else (cote, cote))); r.resolution_percentage = 100; cy.adaptive_min_samples = 6
cy.max_bounces, cy.glossy_bounces, cy.diffuse_bounces = 5, 4, 2; r.use_persistent_data = opt.get('garde', '1') == '1'
if decor:      # en extérieur : le soleil fait l'essentiel, le feuillage est percé, le premier plan est flou
    cy.transparent_max_bounces = 12; cy.sample_clamp_indirect = 3; ca = sc.camera.data; N = float(opt.get('ouverture', 2.8)); ca.dof.use_dof = N > 0
    if not cle: ca.dof.aperture_fstop = max(N, .1)
    else: cy.max_bounces = 6; cy.sample_clamp_indirect = 4
    if opt.get('fin') == '1': cy.max_bounces, cy.glossy_bounces, cy.diffuse_bounces = 10, 8, 4; cy.sample_clamp_indirect = 24; cy.blur_glossy = .05; cy.adaptive_min_samples = 48      # image poussée : reflets de reflets, éclats gardés
    fo = lambda: max(1.2, (sc.camera.matrix_world.translation - Vector((max(-.9, sc.camera.matrix_world.translation.x + 1.2) if not avance() else avance() - .9, 0, .9))).length)
if opt.get('dyn', '0') == '1': cy.debug_bvh_type = 'DYNAMIC_BVH'
if opt.get('compact', '0') == '1': cy.debug_use_compact_bvh = True      # mémoire
if opt.get('jumeaux', '1' if cle else '0') == '1':      # un double minuscule et caché de chaque maillage : Cycles le traite comme une instance et ne rebâtit pas ses arbres de rayons à chaque image
    c_ = bpy.data.collections.new('Jumeaux'); sc.collection.children.link(c_); m_ = Matrix.Translation((0, 0, -900)) @ Matrix.Scale(.001, 4)
    for o_ in list(bpy.data.objects):
        if o_.type == 'MESH' and not o_.modifiers and o_.data.users == 1: q_ = bpy.data.objects.new('jumeau', o_.data); q_.matrix_world = m_; c_.objects.link(q_)
def avance():
    """Distance de la voiture à son point d'arrêt."""
    return max(0., OB_R.matrix_world.translation.x - X0_R) if OB_R else 0.
OB_R = bpy.data.objects.get('capot_nez'); sc.frame_set(sc.timeline_markers['transformation'].frame if 'transformation' in sc.timeline_markers else 1); X0_R = OB_R.matrix_world.translation.x if OB_R else 0.
fl = float(opt.get('flou', 0)); r.use_motion_blur = fl > 0; r.motion_blur_shutter = fl or .5


if 'prises' in opt:      # chaque gros plan dans son dossier : D/nom/film_XXXX.exr
    for o_ in bpy.data.objects:
        if o_.type == 'MESH' and o_.modifiers and fl > 0: o_.cycles.use_deform_motion = False
    import gros_plans, json; L_ = opt['prises'].split(','); p0 = json.load(open(L_[0]))[0]['_']['prise']; robot = p0.get('genre') == 'robot'
    if not robot: gros_plans.habiller(bpy, sc, p0.get('embarquee', False))
    for js in L_:
        p = gros_plans.prise(bpy, sc, js); d_ = f"{D}/{p['nom']}"; os.makedirs(d_, exist_ok=True)
        for i in ([int(x) for x in opt['images'].split(',')] if 'images' in opt else range(p['de'], p['a'], int(opt.get('pas', 1)))):
            f = f'{d_}/film_{i:04d}'
            if os.path.exists(f'{d_}/net_{i:04d}.exr') or os.path.exists(f + '.exr'): continue
            if time.time() - t0 > DUREE: print('pause', flush=True); sys.exit(3)
            t = time.time(); sc.frame_set(i + 1); cy.seed = i; r.filepath = f + '.tmp.exr'; bpy.ops.render.render(write_still=True); os.rename(f + '.tmp.exr', f + '.exr'); print('image', p['nom'], i, round(time.time() - t, 1), 's', flush=True)
        open(f'{d_}/fini', 'w').close()
    sys.exit()
nf = sc.frame_end; L = [int(x) for x in opt['images'].split(',')] if 'images' in opt else [i for p in sorted({int(opt.get('pas', 1)), 1}, reverse=True) for i in range(0, nf, p)]; vus = set()
for i in L:
    f = f'{D}/film_{i:04d}'
    if i in vus or os.path.exists(f'{D}/net_{i:04d}.exr') or os.path.exists(f + '.exr'): vus.add(i); continue
    if time.time() - t0 > DUREE: print('pause', flush=True); sys.exit(3)
    vus.add(i); t = time.time(); sc.frame_set(i + 1); cy.seed = i
    if cle: pass
    elif decor and i < sc.timeline_markers['transformation'].frame: sc.camera.data.dof.focus_distance = fo()
    elif decor: sc.camera.data.dof.focus_distance = max(1.5, (sc.camera.matrix_world.translation - Vector((-.2, 0, 1.6))).length - .3)
    r.filepath = f + '.tmp.exr'; bpy.ops.render.render(write_still=True); os.rename(f + '.tmp.exr', f + '.exr'); print('image', i, round(time.time() - t, 1), 's', flush=True)
open(f'{D}/fini', 'w').close()
