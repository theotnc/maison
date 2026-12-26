"""Image fixe en lancer de rayons (Cycles) à partir du fichier Blender du robot.

    python image_cycles.py robot.blend sortie.exr image vue largeur hauteur echantillons [studio.hdr]

Sort un EXR à passes (couleur, teinte, normale) ; debruite.py en fait un JPEG."""
import bpy, os, sys, time, math
from mathutils import Vector, Matrix
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from studio_blender import studio, reglages
VUES = {'face': (0, .02, 0, 0, 4.49, 108, 3.6), 'trois': (34, .03, 0, 0, 4.48, 108, 3.6), 'trois_g': (-36, -.05, 0, 0, 4.48, 108, 3.6), 'regard': (22, .0, -.24, .01, 4.55, 185, 3.0), 'oeil': (26, .02, -.25, .098, 4.557, 300, 1.9), 'buste': (28, -.10, 0, 0, 4.15, 62, 6.0), 'entier': (30, -.02, 0, 0, 2.38, 72, 12.5)}
t0 = time.time(); blend, sortie, im, vue, l, h, ech = sys.argv[1:8]; hdr = sys.argv[8] if len(sys.argv) > 8 else None
bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.context.scene; sc.frame_set(int(im)); print('ouvert', round(time.time() - t0), 's', flush=True)
sq = bpy.data.objects['Squelette']; M = sq.matrix_world @ sq.pose.bones['tete'].matrix @ sq.data.bones['tete'].matrix_local.inverted()      # repos -> pose
az, el, x, y, z, foc, dist = VUES[vue]; ent = vue == 'entier'
if ent: M = Matrix.Translation(((M @ Vector((-.1, 0, 4.4))).x, 0, 0))      # robot entier : repère du sol
a = math.radians(az); c = M @ Vector((x, y, z)); d = M.to_3x3() @ Vector((-math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
ca = bpy.data.cameras.new('Portrait'); o = bpy.data.objects.new('Portrait', ca); sc.collection.objects.link(o); p = c + d * dist; o.matrix_world = Matrix.Translation(p) @ (p - c).to_track_quat('Z', 'Y').to_matrix().to_4x4(); ca.lens = foc; ca.clip_start = .02; sc.camera = o
oe = M @ Vector((-.258, .098 if az >= 0 else -.098, 4.557)); ca.dof.use_dof = not ent; ca.dof.focus_distance = (oe - p).length; ca.dof.aperture_fstop = {'oeil': 11, 'regard': 8}.get(vue, 4.); ca.dof.aperture_blades = 7
studio(c, ent, hdr)
for n, f in (('oeil', 1.6), ('pupille', 7.)):
    m = bpy.data.materials.get(n)
    if m: m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = f
r, cy = reglages(int(ech))
r.resolution_x, r.resolution_y, r.resolution_percentage = int(l), int(h), 100; r.filepath = sortie; bpy.ops.render.render(write_still=True); print('rendu', round(time.time() - t0), 's', flush=True)
