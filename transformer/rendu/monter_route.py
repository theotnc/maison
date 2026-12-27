"""Ajoute le décor de la route au film exporté : python monter_route.py film.blend sortie.blend dossier_tex ciel.exr [--u0=.24] [--force=1] [--film=ras.json]

--film reprend la prise de vue et les phares de ras_du_sol.py --camera sans refaire l'export."""
import bpy, json, os, sys, time, numpy as np
from mathutils import Matrix, Vector
sys.path.append(os.path.dirname(os.path.abspath(__file__))); sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); import decor_route, matieres_blender as mb
opt = dict(a[2:].split('=') for a in sys.argv[1:] if a.startswith('--')); f, s, tex, hdr = [a for a in sys.argv[1:] if not a.startswith('--')]; t = time.time(); bpy.ops.wm.open_mainfile(filepath=f); sc = bpy.context.scene; ca = bpy.data.objects['Caméra du film']; C = []
if 'film' in opt:
    J = json.load(open(opt['film']))[1:]; assert len(J) == sc.frame_end; ca.animation_data_clear(); ca.data.animation_data_clear(); qa = None; b = lambda v: Vector((v[0], -v[2], v[1]))      # three.js -> Blender
    for i, e in enumerate(J):
        p, c = b(e['cam']['p']), b(e['cam']['c']); q = (c - p).to_track_quat('-Z', 'Y') @ Matrix.Rotation(np.radians(e['cam']['r']), 4, 'Z').to_quaternion()
        if qa and q.dot(qa) < 0: q.negate()
        qa = q; ca.location = p; ca.rotation_quaternion = q; ca.data.lens = 12. / np.tan(np.radians(e['cam']['f']) / 2); ca.keyframe_insert('location', frame=i + 1); ca.keyframe_insert('rotation_quaternion', frame=i + 1); ca.data.keyframe_insert('lens', frame=i + 1)
    nt = bpy.data.materials['phare'].node_tree; nt.animation_data_clear(); en = nt.nodes['Allumage'].inputs[1]
    for i, e in enumerate(J): en.default_value = e['phares']; en.keyframe_insert('default_value', frame=i + 1)
FC = sorted((fc for fc in ca.animation_data.action.layers[0].strips[0].channelbag(ca.animation_data.action_slot).fcurves if fc.data_path == 'location'), key=lambda x: x.array_index)
for i in range(1, sc.frame_end + 1): C.append([fc.evaluate(i) for fc in FC])
for m in bpy.data.materials:      # dosage des matières à jour, sans refaire l'export
    for n in (m.node_tree.nodes if m.node_tree else ()):
        if n.type == 'GROUP' and n.node_tree and n.node_tree.name == 'Usure': k = m.name; n.inputs['Crasse'].default_value = mb.PROPRE.get(k, .85); n.inputs['Traces'].default_value = mb.TRACES.get(k, 1.); n.inputs['Poussière'].default_value = mb.POUDRE.get(k, .55)
decor_route.monter(tex, hdr, float(opt.get('u0', .24)), float(opt.get('force', 1)), C); bpy.data.cameras['Caméra du film'].clip_start = .02; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(s), compress=False); print('décor', round(time.time() - t), 's', flush=True)
