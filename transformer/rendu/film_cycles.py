"""Le film en lancer de rayons (Cycles), image par image ; reprend là où il s'est arrêté.

    python film_cycles.py film.blend dossier cote echantillons [--hdr=studio.hdr] [--images=0,2,4…|--pas=2] [--fils=4] [--flou=.35]

Le fichier vient de exporter_robot_blend.py --film=… : caméra, yeux et phares y sont. Chaque image sort en EXR ; developpe.py la débruite et la tire."""
import bpy, os, sys, time
from mathutils import Vector
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from studio_blender import studio, reglages
opt = dict(a[2:].split('=') for a in sys.argv[1:] if a.startswith('--')); blend, D, cote, ech = [a for a in sys.argv[1:] if not a.startswith('--')]; os.makedirs(D, exist_ok=True); t0 = time.time()
bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.context.scene; print('ouvert', round(time.time() - t0), 's', flush=True)
studio(Vector((.9, 0, 2.1)), True, opt.get('hdr'), sol=(.4, 7.2)); r, cy = reglages(int(ech), float(opt.get('seuil', .04)), int(opt.get('fils', 4)), True); r.resolution_x = r.resolution_y = int(cote); r.resolution_percentage = 100; cy.adaptive_min_samples = 6
cy.max_bounces, cy.glossy_bounces, cy.diffuse_bounces = 5, 4, 2; r.use_persistent_data = opt.get('garde', '1') == '1'
if opt.get('dyn', '0') == '1': cy.debug_bvh_type = 'DYNAMIC_BVH'
fl = float(opt.get('flou', 0)); r.use_motion_blur = fl > 0; r.motion_blur_shutter = fl or .5
nf = sc.frame_end; L = [int(x) for x in opt['images'].split(',')] if 'images' in opt else [i for p in sorted({int(opt.get('pas', 1)), 1}, reverse=True) for i in range(0, nf, p)]; vus = set()
for i in L:
    f = f'{D}/film_{i:04d}'
    if i in vus or os.path.exists(f'{D}/net_{i:04d}.exr') or os.path.exists(f + '.exr'): vus.add(i); continue
    vus.add(i); t = time.time(); sc.frame_set(i + 1); cy.seed = i; r.filepath = f + '.tmp.exr'; bpy.ops.render.render(write_still=True); os.rename(f + '.tmp.exr', f + '.exr'); print('image', i, round(time.time() - t, 1), 's', flush=True)
open(f'{D}/fini', 'w').close()
