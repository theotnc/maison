"""Met le studio du film dans le fichier Blender à livrer : il s'ouvre prêt à rendre (F12), avec la caméra, les lumières et l'HDRI du film.

    python preparer_blend.py robot.blend sortie.blend studio.hdr"""
import bpy, os, sys
from mathutils import Vector
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from studio_blender import studio, reglages
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); sc = bpy.context.scene; studio(Vector((.9, 0, 2.1)), True, sys.argv[3], sol=(.4, 7.2)); r, cy = reglages(128, .02, 0, True)
r.threads_mode = 'AUTO'; cy.use_denoising = True; cy.max_bounces = 8; vl = bpy.context.view_layer; vl.cycles.denoising_store_passes = False; vl.use_pass_vector = vl.use_pass_z = vl.use_pass_normal = False; r.use_motion_blur = True; r.motion_blur_shutter = .36; r.use_persistent_data = True
r.resolution_x = r.resolution_y = 1080; r.resolution_percentage = 100; s = r.image_settings
try: s.media_type = 'IMAGE'
except Exception: pass
s.file_format = 'PNG'; s.color_depth = '8'; r.filepath = '//rendu/robot_'
try: sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception as x: print(x)
L = bpy.data.collections.new('Lumières du film'); sc.collection.children.link(L)
for o in [o for o in bpy.data.objects if o.type == 'LIGHT']:
    for c in list(o.users_collection): c.objects.unlink(o)
    L.objects.link(o)
for i in bpy.data.images:
    if i.source == 'FILE' and not i.packed_file: i.pack()
sc.frame_set(400); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[2]), compress=True); print(sys.argv[2], round(os.path.getsize(sys.argv[2]) / 1e6), 'Mo')
